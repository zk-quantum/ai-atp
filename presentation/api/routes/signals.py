"""Signal Generation API Routes"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.domain.entities import User, Signal, SignalStrength, MarketData
from core.domain.interfaces import ISignalRepository, IMarketDataProvider
from infrastructure.persistence.postgresql.database import get_db
from infrastructure.persistence.postgresql.signal_repository import PostgresSignalRepository
from infrastructure.data_ingestion.yahoo_adapter.yahoo_market_data import YahooFinanceAdapter
from infrastructure.ai_models.strategies.sma_strategy import SMAStrategy
from infrastructure.notifications.event_broadcaster import broadcaster
from presentation.api.routes.auth import get_current_user

router = APIRouter()


# --- Request/Response Models ---

class GenerateSignalRequest(BaseModel):
    """Request to generate trading signal"""
    symbol: str
    strategy: str = "sma"  # Default to SMA strategy
    fast_period: Optional[int] = 10
    slow_period: Optional[int] = 30
    confidence_threshold: Optional[float] = 0.6


class SignalResponse(BaseModel):
    """Signal information response"""
    id: str
    symbol: str
    direction: str
    strength: SignalStrength
    confidence: float
    target_entry: Optional[Decimal]
    target_exit: Optional[Decimal]
    stop_loss: Optional[Decimal]
    model_name: str
    model_version: str
    features_used: List[str]
    explanation: Optional[str]
    feature_importance: Dict[str, float]
    generated_at: datetime
    expires_at: Optional[datetime]
    metadata: Dict[str, Any]

    class Config:
        from_attributes = True


class BacktestRequest(BaseModel):
    """Request to backtest strategy"""
    symbol: str
    strategy: str = "sma"
    fast_period: Optional[int] = 10
    slow_period: Optional[int] = 30
    initial_capital: Optional[float] = 100000.0
    lookback_days: Optional[int] = 365


class BacktestResponse(BaseModel):
    """Backtest results response"""
    symbol: str
    strategy: str
    initial_capital: float
    final_equity: float
    total_return: float
    total_return_pct: float
    num_trades: int
    sharpe_ratio: float
    trades: List[Dict[str, Any]]
    equity_curve: List[Dict[str, Any]]


# --- Dependencies ---

async def get_signal_repository(
    session: AsyncSession = Depends(get_db)
) -> ISignalRepository:
    """Dependency injection for signal repository"""
    return PostgresSignalRepository(session)


def get_market_data_provider() -> IMarketDataProvider:
    """Dependency injection for market data provider"""
    return YahooFinanceAdapter()


def get_signal_generator(
    strategy: str = "sma",
    fast_period: int = 10,
    slow_period: int = 30,
    confidence_threshold: float = 0.6
):
    """Factory for signal generators based on strategy type"""
    if strategy.lower() == "sma":
        return SMAStrategy(
            fast_period=fast_period,
            slow_period=slow_period,
            confidence_threshold=confidence_threshold
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown strategy: {strategy}. Supported strategies: sma"
        )


# --- Routes ---

@router.post("/generate", response_model=SignalResponse, status_code=status.HTTP_201_CREATED)
async def generate_signal(
    request: GenerateSignalRequest,
    current_user: User = Depends(get_current_user),
    signal_repo: ISignalRepository = Depends(get_signal_repository),
    market_data_provider: IMarketDataProvider = Depends(get_market_data_provider)
):
    """
    Generate trading signal for a symbol.

    Args:
        request: Signal generation request
        current_user: Current authenticated user
        signal_repo: Signal repository
        market_data_provider: Market data provider

    Returns:
        Generated signal

    Raises:
        HTTPException: If signal generation fails
    """
    # Get signal generator
    signal_generator = get_signal_generator(
        strategy=request.strategy,
        fast_period=request.fast_period or 10,
        slow_period=request.slow_period or 30,
        confidence_threshold=request.confidence_threshold or 0.6
    )

    # Fetch historical data
    try:
        # Get enough historical data for the strategy
        lookback_days = max(request.slow_period or 30, 60) + 10
        historical_data = await market_data_provider.get_historical_data(
            symbol=request.symbol,
            days=lookback_days
        )

        if not historical_data or len(historical_data) < (request.slow_period or 30):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient historical data for {request.symbol}"
            )

        # Generate signal
        signal = await signal_generator.generate_signal(
            symbol=request.symbol,
            market_data=historical_data
        )

        # Save signal to database
        saved_signal = await signal_repo.save(signal)

        # Broadcast new signal via WebSocket (non-blocking)
        try:
            await broadcaster.broadcast_new_signal(saved_signal, user_id=current_user.id)
        except Exception as e:
            # Log but don't fail the request
            print(f"Failed to broadcast signal via WebSocket: {e}")

        return SignalResponse(
            id=saved_signal.id,
            symbol=saved_signal.symbol,
            direction=saved_signal.direction,
            strength=saved_signal.strength,
            confidence=saved_signal.confidence,
            target_entry=saved_signal.target_entry,
            target_exit=saved_signal.target_exit,
            stop_loss=saved_signal.stop_loss,
            model_name=saved_signal.model_name,
            model_version=saved_signal.model_version,
            features_used=saved_signal.features_used,
            explanation=saved_signal.explanation,
            feature_importance=saved_signal.feature_importance or {},
            generated_at=saved_signal.generated_at,
            expires_at=saved_signal.expires_at,
            metadata=saved_signal.metadata or {}
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Signal generation failed: {str(e)}"
        )


@router.get("/", response_model=List[SignalResponse])
async def list_signals(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    symbol: Optional[str] = None,
    model_name: Optional[str] = None,
    min_confidence: Optional[float] = None,
    current_user: User = Depends(get_current_user),
    signal_repo: ISignalRepository = Depends(get_signal_repository)
):
    """
    List trading signals with optional filters.

    Args:
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        symbol: Filter by symbol (optional)
        model_name: Filter by model name (optional)
        min_confidence: Filter by minimum confidence (optional)
        current_user: Current authenticated user
        signal_repo: Signal repository

    Returns:
        List of signals
    """
    if min_confidence is not None:
        # Get active signals with minimum confidence
        signals = await signal_repo.find_active_signals(min_confidence=min_confidence)
        # Apply additional filters
        if symbol:
            signals = [s for s in signals if s.symbol == symbol]
        if model_name:
            signals = [s for s in signals if s.model_name == model_name]
        # Apply pagination
        signals = signals[skip:skip + limit]
    elif symbol:
        signals = await signal_repo.find_by_symbol(symbol, skip=skip, limit=limit)
        if model_name:
            signals = [s for s in signals if s.model_name == model_name]
    elif model_name:
        signals = await signal_repo.find_by_model(model_name, skip=skip, limit=limit)
    else:
        # Get active signals with default confidence
        signals = await signal_repo.find_active_signals(min_confidence=0.5)
        signals = signals[skip:skip + limit]

    return [
        SignalResponse(
            id=s.id,
            symbol=s.symbol,
            direction=s.direction,
            strength=s.strength,
            confidence=s.confidence,
            target_entry=s.target_entry,
            target_exit=s.target_exit,
            stop_loss=s.stop_loss,
            model_name=s.model_name,
            model_version=s.model_version,
            features_used=s.features_used,
            explanation=s.explanation,
            feature_importance=s.feature_importance or {},
            generated_at=s.generated_at,
            expires_at=s.expires_at,
            metadata=s.metadata or {}
        )
        for s in signals
    ]


@router.get("/{signal_id}", response_model=SignalResponse)
async def get_signal(
    signal_id: str,
    current_user: User = Depends(get_current_user),
    signal_repo: ISignalRepository = Depends(get_signal_repository)
):
    """
    Get specific signal by ID.

    Args:
        signal_id: Signal ID
        current_user: Current authenticated user
        signal_repo: Signal repository

    Returns:
        Signal information

    Raises:
        HTTPException: If signal not found
    """
    signal = await signal_repo.find_by_id(signal_id)

    if not signal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Signal not found"
        )

    return SignalResponse(
        id=signal.id,
        symbol=signal.symbol,
        direction=signal.direction,
        strength=signal.strength,
        confidence=signal.confidence,
        target_entry=signal.target_entry,
        target_exit=signal.target_exit,
        stop_loss=signal.stop_loss,
        model_name=signal.model_name,
        model_version=signal.model_version,
        features_used=signal.features_used,
        explanation=signal.explanation,
        feature_importance=signal.feature_importance or {},
        generated_at=signal.generated_at,
        expires_at=signal.expires_at,
        metadata=signal.metadata or {}
    )


@router.get("/{signal_id}/explain", response_model=Dict[str, Any])
async def explain_signal(
    signal_id: str,
    current_user: User = Depends(get_current_user),
    signal_repo: ISignalRepository = Depends(get_signal_repository)
):
    """
    Get detailed explanation of signal (XAI - Explainable AI).

    Args:
        signal_id: Signal ID
        current_user: Current authenticated user
        signal_repo: Signal repository

    Returns:
        Detailed signal explanation

    Raises:
        HTTPException: If signal not found
    """
    signal = await signal_repo.find_by_id(signal_id)

    if not signal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Signal not found"
        )

    # Get signal generator to provide explanation
    signal_generator = get_signal_generator(strategy="sma")  # Default to SMA
    explanation = await signal_generator.explain_signal(signal)

    return explanation


@router.post("/backtest", response_model=BacktestResponse)
async def backtest_strategy(
    request: BacktestRequest,
    current_user: User = Depends(get_current_user),
    market_data_provider: IMarketDataProvider = Depends(get_market_data_provider)
):
    """
    Backtest trading strategy on historical data.

    Args:
        request: Backtest request
        current_user: Current authenticated user
        market_data_provider: Market data provider

    Returns:
        Backtest results with performance metrics

    Raises:
        HTTPException: If backtesting fails
    """
    # Get signal generator
    signal_generator = get_signal_generator(
        strategy=request.strategy,
        fast_period=request.fast_period or 10,
        slow_period=request.slow_period or 30
    )

    try:
        # Fetch historical data
        historical_data = await market_data_provider.get_historical_data(
            symbol=request.symbol,
            days=request.lookback_days or 365
        )

        if not historical_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No historical data available for {request.symbol}"
            )

        # Run backtest
        results = await signal_generator.backtest(
            symbol=request.symbol,
            historical_data=historical_data,
            initial_capital=request.initial_capital or 100000.0
        )

        return BacktestResponse(**results)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Backtesting failed: {str(e)}"
        )


@router.delete("/expired", status_code=status.HTTP_200_OK)
async def delete_expired_signals(
    current_user: User = Depends(get_current_user),
    signal_repo: ISignalRepository = Depends(get_signal_repository)
):
    """
    Delete all expired signals (cleanup operation).

    Args:
        current_user: Current authenticated user
        signal_repo: Signal repository

    Returns:
        Number of signals deleted
    """
    # Only admins can delete expired signals
    # For now, allow any authenticated user
    count = await signal_repo.delete_expired()

    return {
        "deleted_count": count,
        "message": f"Successfully deleted {count} expired signal(s)"
    }

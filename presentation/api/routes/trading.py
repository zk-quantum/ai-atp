"""Trading API Routes"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional, Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.domain.entities import User, Trade, TradeDirection, TradeStatus
from core.domain.interfaces import ITradeRepository
from infrastructure.persistence.postgresql.database import get_db
from infrastructure.persistence.postgresql.trade_repository import PostgresTradeRepository
from infrastructure.notifications.event_broadcaster import broadcaster
from presentation.api.routes.auth import get_current_user

router = APIRouter()


# --- Request/Response Models ---

class CreateTradeRequest(BaseModel):
    """Request to create a new trade"""
    symbol: str
    direction: TradeDirection
    quantity: Decimal
    entry_price: Optional[Decimal] = None
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None
    signal_id: Optional[str] = None
    strategy_name: Optional[str] = None
    confidence_score: Optional[float] = None


class TradeResponse(BaseModel):
    """Trade information response"""
    id: str
    user_id: str
    symbol: str
    direction: TradeDirection
    quantity: Decimal
    entry_price: Optional[Decimal]
    exit_price: Optional[Decimal]
    stop_loss: Optional[Decimal]
    take_profit: Optional[Decimal]
    status: TradeStatus
    filled_quantity: Decimal
    average_fill_price: Optional[Decimal]
    signal_id: Optional[str]
    strategy_name: Optional[str]
    confidence_score: Optional[float]
    created_at: datetime
    submitted_at: Optional[datetime]
    filled_at: Optional[datetime]
    risk_score: float
    max_loss: Optional[Decimal]
    execution_venue: Optional[str]
    order_id: Optional[str]

    class Config:
        from_attributes = True


class UpdateTradeStatusRequest(BaseModel):
    """Request to update trade status"""
    status: TradeStatus
    filled_quantity: Optional[Decimal] = None
    average_fill_price: Optional[Decimal] = None
    exit_price: Optional[Decimal] = None
    order_id: Optional[str] = None
    execution_venue: Optional[str] = None


# --- Dependencies ---

async def get_trade_repository(
    session: AsyncSession = Depends(get_db)
) -> ITradeRepository:
    """Dependency injection for trade repository"""
    return PostgresTradeRepository(session)


# --- Routes ---

@router.post("/", response_model=TradeResponse, status_code=status.HTTP_201_CREATED)
async def create_trade(
    request: CreateTradeRequest,
    current_user: User = Depends(get_current_user),
    trade_repo: ITradeRepository = Depends(get_trade_repository)
):
    """
    Create a new trade.

    Args:
        request: Trade creation data
        current_user: Current authenticated user
        trade_repo: Trade repository

    Returns:
        Created trade information

    Raises:
        HTTPException: If validation fails
    """
    # Validate trade size against user's max position
    if request.quantity * (request.entry_price or Decimal("0")) > Decimal(str(current_user.max_position_size)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Trade size exceeds maximum position size of {current_user.max_position_size}"
        )

    # Calculate risk score (simplified - should use proper risk model)
    risk_score = 0.5  # Placeholder
    if request.confidence_score:
        risk_score = 1.0 - request.confidence_score

    # Calculate max loss
    max_loss = None
    if request.stop_loss and request.entry_price:
        if request.direction == TradeDirection.BUY:
            max_loss = (request.entry_price - request.stop_loss) * request.quantity
        else:
            max_loss = (request.stop_loss - request.entry_price) * request.quantity

    # Create trade entity
    trade = Trade(
        user_id=current_user.id,
        symbol=request.symbol,
        direction=request.direction,
        quantity=request.quantity,
        entry_price=request.entry_price,
        stop_loss=request.stop_loss,
        take_profit=request.take_profit,
        status=TradeStatus.PENDING,
        filled_quantity=Decimal("0"),
        signal_id=request.signal_id,
        strategy_name=request.strategy_name,
        confidence_score=request.confidence_score,
        created_at=datetime.utcnow(),
        risk_score=risk_score,
        max_loss=max_loss
    )

    # Save trade
    saved_trade = await trade_repo.save(trade)

    # Broadcast new trade via WebSocket (non-blocking)
    try:
        await broadcaster.broadcast_trade_update(saved_trade, user_id=current_user.id)
    except Exception as e:
        # Log but don't fail the request
        print(f"Failed to broadcast trade via WebSocket: {e}")

    return TradeResponse.model_validate(saved_trade)


@router.get("/", response_model=List[TradeResponse])
async def get_user_trades(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    status: Optional[TradeStatus] = None,
    symbol: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    trade_repo: ITradeRepository = Depends(get_trade_repository)
):
    """
    Get trades for current user.

    Args:
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        status: Filter by trade status (optional)
        symbol: Filter by symbol (optional)
        current_user: Current authenticated user
        trade_repo: Trade repository

    Returns:
        List of user's trades
    """
    if status:
        trades = await trade_repo.find_by_status(status, skip=skip, limit=limit)
        # Filter by user
        trades = [t for t in trades if t.user_id == current_user.id]
    elif symbol:
        trades = await trade_repo.find_by_symbol(symbol, skip=skip, limit=limit)
        # Filter by user
        trades = [t for t in trades if t.user_id == current_user.id]
    else:
        trades = await trade_repo.find_by_user(current_user.id, skip=skip, limit=limit)

    return [TradeResponse.model_validate(t) for t in trades]


@router.get("/{trade_id}", response_model=TradeResponse)
async def get_trade(
    trade_id: str,
    current_user: User = Depends(get_current_user),
    trade_repo: ITradeRepository = Depends(get_trade_repository)
):
    """
    Get specific trade by ID.

    Args:
        trade_id: Trade ID
        current_user: Current authenticated user
        trade_repo: Trade repository

    Returns:
        Trade information

    Raises:
        HTTPException: If trade not found or user not authorized
    """
    trade = await trade_repo.find_by_id(trade_id)

    if not trade:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trade not found"
        )

    # Verify user owns this trade
    if trade.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this trade"
        )

    return TradeResponse.model_validate(trade)


@router.patch("/{trade_id}/status", response_model=TradeResponse)
async def update_trade_status(
    trade_id: str,
    request: UpdateTradeStatusRequest,
    current_user: User = Depends(get_current_user),
    trade_repo: ITradeRepository = Depends(get_trade_repository)
):
    """
    Update trade status (e.g., cancel, mark as filled).

    Args:
        trade_id: Trade ID
        request: Status update data
        current_user: Current authenticated user
        trade_repo: Trade repository

    Returns:
        Updated trade information

    Raises:
        HTTPException: If trade not found or update invalid
    """
    trade = await trade_repo.find_by_id(trade_id)

    if not trade:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trade not found"
        )

    # Verify user owns this trade
    if trade.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to modify this trade"
        )

    # Update trade status
    trade.status = request.status

    if request.filled_quantity is not None:
        trade.filled_quantity = request.filled_quantity

    if request.average_fill_price is not None:
        trade.average_fill_price = request.average_fill_price

    if request.exit_price is not None:
        trade.exit_price = request.exit_price

    if request.order_id is not None:
        trade.order_id = request.order_id

    if request.execution_venue is not None:
        trade.execution_venue = request.execution_venue

    # Update timestamps based on status
    if request.status == TradeStatus.SUBMITTED and not trade.submitted_at:
        trade.submitted_at = datetime.utcnow()
    elif request.status == TradeStatus.FILLED and not trade.filled_at:
        trade.filled_at = datetime.utcnow()

    # Save updated trade
    updated_trade = await trade_repo.save(trade)

    # Broadcast trade update via WebSocket (non-blocking)
    try:
        await broadcaster.broadcast_trade_update(updated_trade, user_id=current_user.id)
    except Exception as e:
        # Log but don't fail the request
        print(f"Failed to broadcast trade update via WebSocket: {e}")

    return TradeResponse.model_validate(updated_trade)


@router.delete("/{trade_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_trade(
    trade_id: str,
    current_user: User = Depends(get_current_user),
    trade_repo: ITradeRepository = Depends(get_trade_repository)
):
    """
    Delete a trade (only if PENDING or CANCELLED).

    Args:
        trade_id: Trade ID
        current_user: Current authenticated user
        trade_repo: Trade repository

    Raises:
        HTTPException: If trade not found, unauthorized, or cannot be deleted
    """
    trade = await trade_repo.find_by_id(trade_id)

    if not trade:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trade not found"
        )

    # Verify user owns this trade
    if trade.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this trade"
        )

    # Only allow deletion of pending or cancelled trades
    if trade.status not in [TradeStatus.PENDING, TradeStatus.CANCELLED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete trade with status {trade.status.value}"
        )

    # Delete trade
    await trade_repo.delete(trade_id)

    return None


@router.get("/pending/all", response_model=List[TradeResponse])
async def get_pending_trades(
    current_user: User = Depends(get_current_user),
    trade_repo: ITradeRepository = Depends(get_trade_repository)
):
    """
    Get all pending trades for execution.

    Args:
        current_user: Current authenticated user
        trade_repo: Trade repository

    Returns:
        List of pending trades
    """
    # Note: This endpoint might be restricted to admin/system users in production
    pending_trades = await trade_repo.get_pending_trades()

    # Filter by current user (unless admin)
    user_pending_trades = [t for t in pending_trades if t.user_id == current_user.id]

    return [TradeResponse.model_validate(t) for t in user_pending_trades]

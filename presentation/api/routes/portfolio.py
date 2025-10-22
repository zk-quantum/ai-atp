"""Portfolio API Routes"""

from datetime import datetime
from decimal import Decimal
from typing import List, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.domain.entities import User, Portfolio, Position
from core.domain.interfaces import IPortfolioRepository
from infrastructure.persistence.postgresql.database import get_db
from infrastructure.persistence.postgresql.portfolio_repository import PostgresPortfolioRepository
from presentation.api.routes.auth import get_current_user

router = APIRouter()


# --- Request/Response Models ---

class PositionResponse(BaseModel):
    """Position information response"""
    symbol: str
    quantity: Decimal
    average_cost: Decimal
    current_price: Optional[Decimal]
    unrealized_pnl: Optional[Decimal]

    @classmethod
    def from_position(cls, position: Position):
        """Create response from Position entity"""
        unrealized_pnl = None
        if position.current_price:
            unrealized_pnl = (position.current_price - position.average_cost) * position.quantity

        return cls(
            symbol=position.symbol,
            quantity=position.quantity,
            average_cost=position.average_cost,
            current_price=position.current_price,
            unrealized_pnl=unrealized_pnl
        )


class PortfolioResponse(BaseModel):
    """Portfolio information response"""
    id: str
    user_id: str
    name: str
    cash_balance: Decimal
    positions: Dict[str, PositionResponse]
    total_value: Decimal
    daily_pnl: Decimal
    total_pnl: Decimal
    var_95: Optional[Decimal]
    sharpe_ratio: Optional[float]
    max_drawdown: Optional[float]
    created_at: datetime
    last_updated: datetime

    @classmethod
    def from_portfolio(cls, portfolio: Portfolio):
        """Create response from Portfolio entity"""
        positions_response = {
            symbol: PositionResponse.from_position(pos)
            for symbol, pos in portfolio.positions.items()
        }

        return cls(
            id=portfolio.id,
            user_id=portfolio.user_id,
            name=portfolio.name,
            cash_balance=portfolio.cash_balance,
            positions=positions_response,
            total_value=portfolio.total_value,
            daily_pnl=portfolio.daily_pnl,
            total_pnl=portfolio.total_pnl,
            var_95=portfolio.var_95,
            sharpe_ratio=portfolio.sharpe_ratio,
            max_drawdown=portfolio.max_drawdown,
            created_at=portfolio.created_at,
            last_updated=portfolio.last_updated
        )


class CreatePortfolioRequest(BaseModel):
    """Request to create a new portfolio"""
    name: str
    initial_cash: Decimal = Decimal("100000.00")


class PortfolioSummaryResponse(BaseModel):
    """Portfolio summary without detailed positions"""
    id: str
    name: str
    total_value: Decimal
    daily_pnl: Decimal
    total_pnl: Decimal
    position_count: int
    sharpe_ratio: Optional[float]


# --- Dependencies ---

async def get_portfolio_repository(
    session: AsyncSession = Depends(get_db)
) -> IPortfolioRepository:
    """Dependency injection for portfolio repository"""
    return PostgresPortfolioRepository(session)


# --- Routes ---

@router.post("/", response_model=PortfolioResponse, status_code=status.HTTP_201_CREATED)
async def create_portfolio(
    request: CreatePortfolioRequest,
    current_user: User = Depends(get_current_user),
    portfolio_repo: IPortfolioRepository = Depends(get_portfolio_repository)
):
    """
    Create a new portfolio for the current user.

    Args:
        request: Portfolio creation data
        current_user: Current authenticated user
        portfolio_repo: Portfolio repository

    Returns:
        Created portfolio information
    """
    portfolio = Portfolio(
        user_id=current_user.id,
        name=request.name,
        cash_balance=request.initial_cash,
        total_value=request.initial_cash,
        daily_pnl=Decimal("0"),
        total_pnl=Decimal("0"),
        created_at=datetime.utcnow(),
        last_updated=datetime.utcnow()
    )

    saved_portfolio = await portfolio_repo.save(portfolio)

    return PortfolioResponse.from_portfolio(saved_portfolio)


@router.get("/", response_model=List[PortfolioSummaryResponse])
async def get_user_portfolios(
    current_user: User = Depends(get_current_user),
    portfolio_repo: IPortfolioRepository = Depends(get_portfolio_repository)
):
    """
    Get all portfolios for the current user.

    Args:
        current_user: Current authenticated user
        portfolio_repo: Portfolio repository

    Returns:
        List of user's portfolios (summary view)
    """
    portfolios = await portfolio_repo.find_by_user(current_user.id)

    return [
        PortfolioSummaryResponse(
            id=p.id,
            name=p.name,
            total_value=p.total_value,
            daily_pnl=p.daily_pnl,
            total_pnl=p.total_pnl,
            position_count=len(p.positions),
            sharpe_ratio=p.sharpe_ratio
        )
        for p in portfolios
    ]


@router.get("/{portfolio_id}", response_model=PortfolioResponse)
async def get_portfolio(
    portfolio_id: str,
    current_user: User = Depends(get_current_user),
    portfolio_repo: IPortfolioRepository = Depends(get_portfolio_repository)
):
    """
    Get specific portfolio by ID with full details.

    Args:
        portfolio_id: Portfolio ID
        current_user: Current authenticated user
        portfolio_repo: Portfolio repository

    Returns:
        Portfolio information with all positions

    Raises:
        HTTPException: If portfolio not found or user not authorized
    """
    portfolio = await portfolio_repo.find_by_id(portfolio_id)

    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )

    # Verify user owns this portfolio
    if portfolio.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this portfolio"
        )

    return PortfolioResponse.from_portfolio(portfolio)


@router.get("/{portfolio_id}/positions", response_model=Dict[str, PositionResponse])
async def get_portfolio_positions(
    portfolio_id: str,
    current_user: User = Depends(get_current_user),
    portfolio_repo: IPortfolioRepository = Depends(get_portfolio_repository)
):
    """
    Get all positions for a specific portfolio.

    Args:
        portfolio_id: Portfolio ID
        current_user: Current authenticated user
        portfolio_repo: Portfolio repository

    Returns:
        Dictionary of positions (symbol -> position data)

    Raises:
        HTTPException: If portfolio not found or user not authorized
    """
    portfolio = await portfolio_repo.find_by_id(portfolio_id)

    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )

    # Verify user owns this portfolio
    if portfolio.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this portfolio"
        )

    return {
        symbol: PositionResponse.from_position(pos)
        for symbol, pos in portfolio.positions.items()
    }


@router.get("/{portfolio_id}/positions/{symbol}", response_model=PositionResponse)
async def get_position(
    portfolio_id: str,
    symbol: str,
    current_user: User = Depends(get_current_user),
    portfolio_repo: IPortfolioRepository = Depends(get_portfolio_repository)
):
    """
    Get specific position for a symbol in portfolio.

    Args:
        portfolio_id: Portfolio ID
        symbol: Stock/crypto symbol
        current_user: Current authenticated user
        portfolio_repo: Portfolio repository

    Returns:
        Position information

    Raises:
        HTTPException: If portfolio or position not found, or user not authorized
    """
    portfolio = await portfolio_repo.find_by_id(portfolio_id)

    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )

    # Verify user owns this portfolio
    if portfolio.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this portfolio"
        )

    # Get specific position
    if symbol not in portfolio.positions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No position found for symbol {symbol}"
        )

    return PositionResponse.from_position(portfolio.positions[symbol])


@router.post("/{portfolio_id}/refresh-prices", response_model=PortfolioResponse)
async def refresh_portfolio_prices(
    portfolio_id: str,
    current_user: User = Depends(get_current_user),
    portfolio_repo: IPortfolioRepository = Depends(get_portfolio_repository)
):
    """
    Refresh current prices for all positions in portfolio.

    Args:
        portfolio_id: Portfolio ID
        current_user: Current authenticated user
        portfolio_repo: Portfolio repository

    Returns:
        Updated portfolio information

    Raises:
        HTTPException: If portfolio not found or user not authorized
    """
    portfolio = await portfolio_repo.find_by_id(portfolio_id)

    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )

    # Verify user owns this portfolio
    if portfolio.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to modify this portfolio"
        )

    # Refresh prices (this will fetch latest market data)
    updated_portfolio = await portfolio_repo.update_position_prices(portfolio_id)

    return PortfolioResponse.from_portfolio(updated_portfolio)


@router.delete("/{portfolio_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_portfolio(
    portfolio_id: str,
    current_user: User = Depends(get_current_user),
    portfolio_repo: IPortfolioRepository = Depends(get_portfolio_repository)
):
    """
    Delete a portfolio (only if no active positions).

    Args:
        portfolio_id: Portfolio ID
        current_user: Current authenticated user
        portfolio_repo: Portfolio repository

    Raises:
        HTTPException: If portfolio not found, unauthorized, or has active positions
    """
    portfolio = await portfolio_repo.find_by_id(portfolio_id)

    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )

    # Verify user owns this portfolio
    if portfolio.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this portfolio"
        )

    # Check for active positions
    if len(portfolio.positions) > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete portfolio with active positions. Close all positions first."
        )

    # Delete portfolio
    await portfolio_repo.delete(portfolio_id)

    return None

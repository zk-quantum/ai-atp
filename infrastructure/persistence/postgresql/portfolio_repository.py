"""PostgreSQL Portfolio Repository Implementation"""

from typing import Optional, List
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.domain.interfaces import IPortfolioRepository
from core.domain.entities import Portfolio, Position
from .models import PortfolioModel


class PostgresPortfolioRepository(IPortfolioRepository):
    """PostgreSQL implementation of IPortfolioRepository"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_by_id(self, portfolio_id: str) -> Optional[Portfolio]:
        """Find portfolio by ID"""
        model = await self.session.get(PortfolioModel, portfolio_id)
        return self._to_entity(model) if model else None

    async def find_by_user(self, user_id: str) -> List[Portfolio]:
        """Find all portfolios for a user"""
        result = await self.session.execute(
            select(PortfolioModel)
            .where(PortfolioModel.user_id == user_id)
            .order_by(PortfolioModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def save(self, portfolio: Portfolio) -> Portfolio:
        """Create or update portfolio"""
        existing = await self.session.get(PortfolioModel, portfolio.id)

        if existing:
            self._update_model(existing, portfolio)
        else:
            model = self._to_model(portfolio)
            self.session.add(model)

        await self.session.commit()

        if existing:
            await self.session.refresh(existing)
            return self._to_entity(existing)
        else:
            await self.session.refresh(model)
            return self._to_entity(model)

    async def delete(self, portfolio_id: str) -> bool:
        """Delete portfolio"""
        model = await self.session.get(PortfolioModel, portfolio_id)
        if not model:
            return False

        await self.session.delete(model)
        await self.session.commit()
        return True

    async def update_position_prices(self, portfolio_id: str) -> Portfolio:
        """Update current prices for all positions"""
        # This would typically fetch latest prices from market data
        # For now, just return the portfolio as-is
        portfolio = await self.find_by_id(portfolio_id)
        if not portfolio:
            raise ValueError(f"Portfolio {portfolio_id} not found")
        return portfolio

    # --- Helper methods ---

    def _to_entity(self, model: PortfolioModel) -> Portfolio:
        """Convert ORM model to domain entity"""
        # Convert JSON positions to Position objects
        positions_dict = {}
        for symbol, pos_data in (model.positions or {}).items():
            positions_dict[symbol] = Position(
                symbol=symbol,
                quantity=Decimal(str(pos_data.get("quantity", 0))),
                average_cost=Decimal(str(pos_data.get("average_cost", 0))),
                current_price=Decimal(str(pos_data.get("current_price", 0))) if pos_data.get("current_price") else None,
            )

        return Portfolio(
            id=model.id,
            user_id=model.user_id,
            name=model.name,
            cash_balance=model.cash_balance,
            positions=positions_dict,
            total_value=model.total_value,
            daily_pnl=model.daily_pnl,
            total_pnl=model.total_pnl,
            var_95=model.var_95,
            sharpe_ratio=model.sharpe_ratio,
            max_drawdown=model.max_drawdown,
            created_at=model.created_at,
            last_updated=model.last_updated,
        )

    def _to_model(self, portfolio: Portfolio) -> PortfolioModel:
        """Convert domain entity to ORM model"""
        # Convert Position objects to JSON
        positions_json = {}
        for symbol, position in portfolio.positions.items():
            positions_json[symbol] = {
                "quantity": str(position.quantity),
                "average_cost": str(position.average_cost),
                "current_price": str(position.current_price) if position.current_price else None,
            }

        return PortfolioModel(
            id=portfolio.id,
            user_id=portfolio.user_id,
            name=portfolio.name,
            cash_balance=portfolio.cash_balance,
            positions=positions_json,
            total_value=portfolio.total_value,
            daily_pnl=portfolio.daily_pnl,
            total_pnl=portfolio.total_pnl,
            var_95=portfolio.var_95,
            sharpe_ratio=portfolio.sharpe_ratio,
            max_drawdown=portfolio.max_drawdown,
            created_at=portfolio.created_at,
            last_updated=portfolio.last_updated,
        )

    def _update_model(self, model: PortfolioModel, portfolio: Portfolio) -> None:
        """Update ORM model from domain entity"""
        model.name = portfolio.name
        model.cash_balance = portfolio.cash_balance

        # Update positions
        positions_json = {}
        for symbol, position in portfolio.positions.items():
            positions_json[symbol] = {
                "quantity": str(position.quantity),
                "average_cost": str(position.average_cost),
                "current_price": str(position.current_price) if position.current_price else None,
            }
        model.positions = positions_json

        model.total_value = portfolio.total_value
        model.daily_pnl = portfolio.daily_pnl
        model.total_pnl = portfolio.total_pnl
        model.var_95 = portfolio.var_95
        model.sharpe_ratio = portfolio.sharpe_ratio
        model.max_drawdown = portfolio.max_drawdown
        model.last_updated = portfolio.last_updated

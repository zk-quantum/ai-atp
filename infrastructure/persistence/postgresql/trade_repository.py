"""PostgreSQL Trade Repository Implementation"""

from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from core.domain.interfaces import ITradeRepository
from core.domain.entities import Trade, TradeStatus, TradeDirection
from .models import TradeModel, TradeStatusEnum, TradeDirectionEnum


class PostgresTradeRepository(ITradeRepository):
    """PostgreSQL implementation of ITradeRepository"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_by_id(self, trade_id: str) -> Optional[Trade]:
        """Find trade by ID"""
        model = await self.session.get(TradeModel, trade_id)
        return self._to_entity(model) if model else None

    async def find_by_user(
        self,
        user_id: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[Trade]:
        """Find all trades for a user"""
        result = await self.session.execute(
            select(TradeModel)
            .where(TradeModel.user_id == user_id)
            .offset(skip)
            .limit(limit)
            .order_by(TradeModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def find_by_status(
        self,
        status: TradeStatus,
        skip: int = 0,
        limit: int = 100
    ) -> List[Trade]:
        """Find trades by status"""
        status_enum = self._status_to_enum(status)
        result = await self.session.execute(
            select(TradeModel)
            .where(TradeModel.status == status_enum)
            .offset(skip)
            .limit(limit)
            .order_by(TradeModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def find_by_symbol(
        self,
        symbol: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[Trade]:
        """Find trades for a specific symbol"""
        result = await self.session.execute(
            select(TradeModel)
            .where(TradeModel.symbol == symbol)
            .offset(skip)
            .limit(limit)
            .order_by(TradeModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def find_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        user_id: Optional[str] = None
    ) -> List[Trade]:
        """Find trades within date range"""
        query = select(TradeModel).where(
            and_(
                TradeModel.created_at >= start_date,
                TradeModel.created_at <= end_date
            )
        )

        if user_id:
            query = query.where(TradeModel.user_id == user_id)

        result = await self.session.execute(query.order_by(TradeModel.created_at))
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def save(self, trade: Trade) -> Trade:
        """Create or update trade"""
        existing = await self.session.get(TradeModel, trade.id)

        if existing:
            self._update_model(existing, trade)
        else:
            model = self._to_model(trade)
            self.session.add(model)

        await self.session.commit()

        if existing:
            await self.session.refresh(existing)
            return self._to_entity(existing)
        else:
            await self.session.refresh(model)
            return self._to_entity(model)

    async def delete(self, trade_id: str) -> bool:
        """Delete trade"""
        model = await self.session.get(TradeModel, trade_id)
        if not model:
            return False

        await self.session.delete(model)
        await self.session.commit()
        return True

    async def get_pending_trades(self) -> List[Trade]:
        """Get all pending trades for execution"""
        result = await self.session.execute(
            select(TradeModel)
            .where(TradeModel.status == TradeStatusEnum.PENDING)
            .order_by(TradeModel.created_at)
        )
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    # --- Helper methods ---

    def _to_entity(self, model: TradeModel) -> Trade:
        """Convert ORM model to domain entity"""
        return Trade(
            id=model.id,
            user_id=model.user_id,
            symbol=model.symbol,
            direction=self._enum_to_direction(model.direction),
            quantity=model.quantity,
            entry_price=model.entry_price,
            exit_price=model.exit_price,
            stop_loss=model.stop_loss,
            take_profit=model.take_profit,
            status=self._enum_to_status(model.status),
            filled_quantity=model.filled_quantity,
            average_fill_price=model.average_fill_price,
            signal_id=model.signal_id,
            strategy_name=model.strategy_name,
            confidence_score=model.confidence_score,
            created_at=model.created_at,
            submitted_at=model.submitted_at,
            filled_at=model.filled_at,
            risk_score=model.risk_score,
            max_loss=model.max_loss,
            execution_venue=model.execution_venue,
            order_id=model.order_id,
        )

    def _to_model(self, trade: Trade) -> TradeModel:
        """Convert domain entity to ORM model"""
        return TradeModel(
            id=trade.id,
            user_id=trade.user_id,
            symbol=trade.symbol,
            direction=self._direction_to_enum(trade.direction),
            quantity=trade.quantity,
            entry_price=trade.entry_price,
            exit_price=trade.exit_price,
            stop_loss=trade.stop_loss,
            take_profit=trade.take_profit,
            status=self._status_to_enum(trade.status),
            filled_quantity=trade.filled_quantity,
            average_fill_price=trade.average_fill_price,
            signal_id=trade.signal_id,
            strategy_name=trade.strategy_name,
            confidence_score=trade.confidence_score,
            created_at=trade.created_at,
            submitted_at=trade.submitted_at,
            filled_at=trade.filled_at,
            risk_score=trade.risk_score,
            max_loss=trade.max_loss,
            execution_venue=trade.execution_venue,
            order_id=trade.order_id,
        )

    def _update_model(self, model: TradeModel, trade: Trade) -> None:
        """Update ORM model from domain entity"""
        model.symbol = trade.symbol
        model.direction = self._direction_to_enum(trade.direction)
        model.quantity = trade.quantity
        model.entry_price = trade.entry_price
        model.exit_price = trade.exit_price
        model.stop_loss = trade.stop_loss
        model.take_profit = trade.take_profit
        model.status = self._status_to_enum(trade.status)
        model.filled_quantity = trade.filled_quantity
        model.average_fill_price = trade.average_fill_price
        model.signal_id = trade.signal_id
        model.strategy_name = trade.strategy_name
        model.confidence_score = trade.confidence_score
        model.submitted_at = trade.submitted_at
        model.filled_at = trade.filled_at
        model.risk_score = trade.risk_score
        model.max_loss = trade.max_loss
        model.execution_venue = trade.execution_venue
        model.order_id = trade.order_id

    @staticmethod
    def _status_to_enum(status: TradeStatus) -> TradeStatusEnum:
        """Convert domain status to SQLAlchemy enum"""
        mapping = {
            TradeStatus.PENDING: TradeStatusEnum.PENDING,
            TradeStatus.SUBMITTED: TradeStatusEnum.SUBMITTED,
            TradeStatus.FILLED: TradeStatusEnum.FILLED,
            TradeStatus.PARTIALLY_FILLED: TradeStatusEnum.PARTIALLY_FILLED,
            TradeStatus.CANCELLED: TradeStatusEnum.CANCELLED,
            TradeStatus.REJECTED: TradeStatusEnum.REJECTED,
            TradeStatus.FAILED: TradeStatusEnum.FAILED,
        }
        return mapping[status]

    @staticmethod
    def _enum_to_status(status_enum: TradeStatusEnum) -> TradeStatus:
        """Convert SQLAlchemy enum to domain status"""
        mapping = {
            TradeStatusEnum.PENDING: TradeStatus.PENDING,
            TradeStatusEnum.SUBMITTED: TradeStatus.SUBMITTED,
            TradeStatusEnum.FILLED: TradeStatus.FILLED,
            TradeStatusEnum.PARTIALLY_FILLED: TradeStatus.PARTIALLY_FILLED,
            TradeStatusEnum.CANCELLED: TradeStatus.CANCELLED,
            TradeStatusEnum.REJECTED: TradeStatus.REJECTED,
            TradeStatusEnum.FAILED: TradeStatus.FAILED,
        }
        return mapping[status_enum]

    @staticmethod
    def _direction_to_enum(direction: TradeDirection) -> TradeDirectionEnum:
        """Convert domain direction to SQLAlchemy enum"""
        mapping = {
            TradeDirection.BUY: TradeDirectionEnum.BUY,
            TradeDirection.SELL: TradeDirectionEnum.SELL,
        }
        return mapping[direction]

    @staticmethod
    def _enum_to_direction(direction_enum: TradeDirectionEnum) -> TradeDirection:
        """Convert SQLAlchemy enum to domain direction"""
        mapping = {
            TradeDirectionEnum.BUY: TradeDirection.BUY,
            TradeDirectionEnum.SELL: TradeDirection.SELL,
        }
        return mapping[direction_enum]

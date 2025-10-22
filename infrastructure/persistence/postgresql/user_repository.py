"""PostgreSQL User Repository Implementation"""

from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from core.domain.interfaces import IUserRepository
from core.domain.entities import User, UserRole
from .models import UserModel, UserRoleEnum


class PostgresUserRepository(IUserRepository):
    """
    PostgreSQL implementation of IUserRepository.

    Converts between domain entities (User) and ORM models (UserModel).
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def find_by_id(self, user_id: str) -> Optional[User]:
        """Find user by ID"""
        result = await self.session.execute(
            select(UserModel).where(UserModel.id == user_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def find_by_email(self, email: str) -> Optional[User]:
        """Find user by email"""
        result = await self.session.execute(
            select(UserModel).where(UserModel.email == email)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def find_by_role(self, role: UserRole) -> List[User]:
        """Find all users with specific role"""
        role_enum = self._role_to_enum(role)
        result = await self.session.execute(
            select(UserModel).where(UserModel.role == role_enum)
        )
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    async def save(self, user: User) -> User:
        """Create or update user"""
        # Check if exists
        existing = await self.session.get(UserModel, user.id)

        if existing:
            # Update existing
            self._update_model(existing, user)
        else:
            # Create new
            model = self._to_model(user)
            self.session.add(model)

        try:
            await self.session.commit()
            if existing:
                await self.session.refresh(existing)
                return self._to_entity(existing)
            else:
                await self.session.refresh(model)
                return self._to_entity(model)
        except IntegrityError as e:
            await self.session.rollback()
            raise ValueError(f"User with email {user.email} already exists") from e

    async def delete(self, user_id: str) -> bool:
        """Delete user"""
        model = await self.session.get(UserModel, user_id)
        if not model:
            return False

        await self.session.delete(model)
        await self.session.commit()
        return True

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[User]:
        """List all users with pagination"""
        result = await self.session.execute(
            select(UserModel)
            .offset(skip)
            .limit(limit)
            .order_by(UserModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._to_entity(m) for m in models]

    # --- Helper methods for entity-model conversion ---

    def _to_entity(self, model: UserModel) -> User:
        """Convert ORM model to domain entity"""
        return User(
            id=model.id,
            email=model.email,
            name=model.name,
            role=self._enum_to_role(model.role),
            risk_tolerance=model.risk_tolerance,
            max_position_size=model.max_position_size,
            enabled_strategies=model.enabled_strategies or [],
            created_at=model.created_at,
            last_login=model.last_login,
            is_active=model.is_active,
        )

    def _to_model(self, user: User) -> UserModel:
        """Convert domain entity to ORM model"""
        return UserModel(
            id=user.id,
            email=user.email,
            name=user.name,
            hashed_password="",  # Will be set by auth service
            role=self._role_to_enum(user.role),
            risk_tolerance=user.risk_tolerance,
            max_position_size=user.max_position_size,
            enabled_strategies=user.enabled_strategies,
            created_at=user.created_at,
            last_login=user.last_login,
            is_active=user.is_active,
        )

    def _update_model(self, model: UserModel, user: User) -> None:
        """Update ORM model from domain entity"""
        model.email = user.email
        model.name = user.name
        model.role = self._role_to_enum(user.role)
        model.risk_tolerance = user.risk_tolerance
        model.max_position_size = user.max_position_size
        model.enabled_strategies = user.enabled_strategies
        model.last_login = user.last_login
        model.is_active = user.is_active

    @staticmethod
    def _role_to_enum(role: UserRole) -> UserRoleEnum:
        """Convert domain role to SQLAlchemy enum"""
        mapping = {
            UserRole.PORTFOLIO_MANAGER: UserRoleEnum.PORTFOLIO_MANAGER,
            UserRole.QUANT_DEVELOPER: UserRoleEnum.QUANT_DEVELOPER,
            UserRole.COMPLIANCE_OFFICER: UserRoleEnum.COMPLIANCE_OFFICER,
            UserRole.ADMIN: UserRoleEnum.ADMIN,
        }
        return mapping[role]

    @staticmethod
    def _enum_to_role(role_enum: UserRoleEnum) -> UserRole:
        """Convert SQLAlchemy enum to domain role"""
        mapping = {
            UserRoleEnum.PORTFOLIO_MANAGER: UserRole.PORTFOLIO_MANAGER,
            UserRoleEnum.QUANT_DEVELOPER: UserRole.QUANT_DEVELOPER,
            UserRoleEnum.COMPLIANCE_OFFICER: UserRole.COMPLIANCE_OFFICER,
            UserRoleEnum.ADMIN: UserRole.ADMIN,
        }
        return mapping[role_enum]

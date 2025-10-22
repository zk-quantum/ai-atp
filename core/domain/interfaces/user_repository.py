"""User Repository Interface"""

from abc import ABC, abstractmethod
from typing import Optional, List
from core.domain.entities import User, UserRole


class IUserRepository(ABC):
    """
    Interface for user persistence.

    Infrastructure adapters (PostgreSQL, etc.) must implement this interface.
    """

    @abstractmethod
    async def find_by_id(self, user_id: str) -> Optional[User]:
        """Find user by ID"""
        pass

    @abstractmethod
    async def find_by_email(self, email: str) -> Optional[User]:
        """Find user by email"""
        pass

    @abstractmethod
    async def find_by_role(self, role: UserRole) -> List[User]:
        """Find all users with specific role"""
        pass

    @abstractmethod
    async def save(self, user: User) -> User:
        """Create or update user"""
        pass

    @abstractmethod
    async def delete(self, user_id: str) -> bool:
        """Delete user"""
        pass

    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[User]:
        """List all users with pagination"""
        pass

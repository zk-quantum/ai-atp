"""User Entity - Portfolio Manager and Developer personas"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from datetime import datetime
import uuid


class UserRole(Enum):
    """User roles matching PRD personas"""
    PORTFOLIO_MANAGER = "portfolio_manager"
    QUANT_DEVELOPER = "quant_developer"
    COMPLIANCE_OFFICER = "compliance_officer"
    ADMIN = "admin"


@dataclass
class User:
    """
    User entity representing system users.

    Primary Personas:
    - Portfolio Manager (Alex, 45): Needs oversight dashboards
    - Quant Developer (Jordan, 32): Needs API access for custom strategies
    - Compliance Officer (Sam, 50): Needs audit logs and bias reports
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    email: str = ""
    name: str = ""
    role: UserRole = UserRole.PORTFOLIO_MANAGER

    # Settings and preferences
    risk_tolerance: float = 0.5  # 0.0 (conservative) to 1.0 (aggressive)
    max_position_size: float = 10000.0  # USD
    enabled_strategies: list[str] = field(default_factory=list)

    # Audit trail
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None
    is_active: bool = True

    def __post_init__(self):
        """Validate user data"""
        if not self.email:
            raise ValueError("Email is required")
        if self.risk_tolerance < 0.0 or self.risk_tolerance > 1.0:
            raise ValueError("Risk tolerance must be between 0.0 and 1.0")
        if self.max_position_size <= 0:
            raise ValueError("Max position size must be positive")

    def can_execute_trade(self, trade_size: float) -> bool:
        """Check if user can execute trade based on position limits"""
        return trade_size <= self.max_position_size and self.is_active

    def update_login(self) -> None:
        """Update last login timestamp"""
        self.last_login = datetime.utcnow()

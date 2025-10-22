"""Signal Entity - AI-generated trading signals"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Dict, Any
from datetime import datetime
from decimal import Decimal
import uuid


class SignalStrength(Enum):
    """Signal strength classification"""
    WEAK = "weak"          # 0.0-0.4: Low confidence
    MODERATE = "moderate"  # 0.4-0.7: Medium confidence
    STRONG = "strong"      # 0.7-0.9: High confidence
    VERY_STRONG = "very_strong"  # 0.9-1.0: Very high confidence


@dataclass
class Signal:
    """
    AI-generated trading signal.

    Represents pattern recognition output from ML models,
    including MoE (Mixture-of-Experts) routing metadata.
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    symbol: str = ""

    # Signal details
    direction: str = "buy"  # buy, sell, hold
    strength: SignalStrength = SignalStrength.MODERATE
    confidence: float = 0.5  # 0.0-1.0 from model

    # Price targets
    target_entry: Optional[Decimal] = None
    target_exit: Optional[Decimal] = None
    stop_loss: Optional[Decimal] = None

    # AI model attribution
    model_name: str = "unknown"
    model_version: str = "1.0.0"
    features_used: list[str] = field(default_factory=list)

    # MoE metadata
    expert_id: Optional[int] = None  # Which expert in MoE generated this
    expert_activation: Optional[float] = None  # Expert activation weight

    # Explainability (XAI)
    explanation: Optional[str] = None
    feature_importance: Dict[str, float] = field(default_factory=dict)

    # Validation
    backtested_sharpe: Optional[float] = None
    historical_accuracy: Optional[float] = None

    # Timestamps
    generated_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate signal data"""
        if not self.symbol:
            raise ValueError("Symbol is required")
        if self.confidence < 0.0 or self.confidence > 1.0:
            raise ValueError("Confidence must be between 0.0 and 1.0")
        if self.direction not in {"buy", "sell", "hold"}:
            raise ValueError("Direction must be buy, sell, or hold")

    @classmethod
    def from_confidence(cls, confidence: float, **kwargs) -> "Signal":
        """Create signal with automatic strength classification"""
        if confidence < 0.4:
            strength = SignalStrength.WEAK
        elif confidence < 0.7:
            strength = SignalStrength.MODERATE
        elif confidence < 0.9:
            strength = SignalStrength.STRONG
        else:
            strength = SignalStrength.VERY_STRONG

        return cls(confidence=confidence, strength=strength, **kwargs)

    def is_expired(self) -> bool:
        """Check if signal has expired"""
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at

    def should_execute(self, risk_threshold: float = 0.7) -> bool:
        """Determine if signal is strong enough to execute"""
        return (
            not self.is_expired() and
            self.confidence >= risk_threshold and
            self.direction != "hold"
        )

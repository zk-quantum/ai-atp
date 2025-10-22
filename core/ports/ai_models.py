"""AI Model Ports - Machine learning model interfaces"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import torch
from core.domain.entities import Signal, MarketData


class ISignalGenerator(ABC):
    """
    Interface for AI signal generation models.

    Implemented by PyTorch models, MoE routers, etc.
    """

    @abstractmethod
    async def generate_signal(
        self,
        symbol: str,
        market_data: List[MarketData],
        features: Optional[Dict[str, Any]] = None
    ) -> Signal:
        """
        Generate trading signal from market data.

        Args:
            symbol: Trading symbol
            market_data: Historical market data for analysis
            features: Additional features for prediction

        Returns:
            Generated Signal with confidence and explanation
        """
        pass

    @abstractmethod
    async def generate_batch_signals(
        self,
        symbols: List[str],
        market_data_by_symbol: Dict[str, List[MarketData]]
    ) -> List[Signal]:
        """Generate signals for multiple symbols in batch"""
        pass

    @abstractmethod
    def get_model_info(self) -> Dict[str, Any]:
        """Get model metadata (name, version, architecture)"""
        pass

    @abstractmethod
    async def explain_signal(self, signal: Signal) -> Dict[str, Any]:
        """
        Generate explanation for signal (XAI).

        Returns feature importance, SHAP values, etc.
        """
        pass


class IModelTrainer(ABC):
    """
    Interface for model training infrastructure.

    Handles training, validation, and model versioning.
    """

    @abstractmethod
    async def train_model(
        self,
        model: torch.nn.Module,
        train_data: Any,
        val_data: Any,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Train model on provided data.

        Returns training metrics (loss, accuracy, etc.)
        """
        pass

    @abstractmethod
    async def backtest_model(
        self,
        model: torch.nn.Module,
        test_data: Any,
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Backtest model on historical data.

        Returns performance metrics (Sharpe, returns, etc.)
        """
        pass

    @abstractmethod
    async def save_model(
        self,
        model: torch.nn.Module,
        metadata: Dict[str, Any]
    ) -> str:
        """
        Save model with versioning.

        Returns model version ID.
        """
        pass

    @abstractmethod
    async def load_model(self, model_id: str) -> torch.nn.Module:
        """Load model by version ID"""
        pass


class IRiskAnalyzer(ABC):
    """
    Interface for risk analysis models.

    VaR calculation, portfolio optimization, etc.
    """

    @abstractmethod
    async def calculate_var(
        self,
        portfolio_positions: Dict[str, float],
        confidence_level: float = 0.95,
        time_horizon_days: int = 1
    ) -> float:
        """
        Calculate Value at Risk (VaR).

        Args:
            portfolio_positions: Dict of symbol -> quantity
            confidence_level: Confidence level (default 95%)
            time_horizon_days: Time horizon in days

        Returns:
            VaR in USD
        """
        pass

    @abstractmethod
    async def calculate_sharpe_ratio(
        self,
        returns: List[float],
        risk_free_rate: float = 0.02
    ) -> float:
        """Calculate Sharpe ratio from returns"""
        pass

    @abstractmethod
    async def optimize_portfolio(
        self,
        expected_returns: Dict[str, float],
        covariance_matrix: Any,
        constraints: Dict[str, Any]
    ) -> Dict[str, float]:
        """
        Optimize portfolio allocation.

        Returns optimal weights for each symbol.
        """
        pass

    @abstractmethod
    async def assess_trade_risk(
        self,
        symbol: str,
        quantity: float,
        current_portfolio: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        Assess risk of proposed trade.

        Returns risk score, concentration risk, etc.
        """
        pass

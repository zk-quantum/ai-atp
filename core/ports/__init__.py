"""
Ports - Interfaces for External Services

These ports define contracts for infrastructure adapters:
- Data providers (Bloomberg, Quandl, etc.)
- AI models (prediction, analysis)
- Execution venues (Alpaca, exchanges)
"""

from .data_providers import IMarketDataProvider, IAlternativeDataProvider
from .ai_models import ISignalGenerator, IModelTrainer, IRiskAnalyzer
from .execution import IOrderExecutor, IExchangeAdapter

__all__ = [
    "IMarketDataProvider",
    "IAlternativeDataProvider",
    "ISignalGenerator",
    "IModelTrainer",
    "IRiskAnalyzer",
    "IOrderExecutor",
    "IExchangeAdapter",
]

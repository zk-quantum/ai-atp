"""Simple Moving Average (SMA) Crossover Strategy

A basic but effective momentum trading strategy based on two moving averages:
- Fast SMA (short period): Reacts quickly to price changes
- Slow SMA (long period): Captures longer-term trend

Signals:
- BUY: When fast SMA crosses above slow SMA (golden cross)
- SELL: When fast SMA crosses below slow SMA (death cross)
"""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Dict, Any, Optional
import numpy as np
from dataclasses import asdict

from core.domain.entities import Signal, SignalStrength, MarketData
from core.ports.ai_models import ISignalGenerator


class SMAStrategy(ISignalGenerator):
    """
    Simple Moving Average Crossover Strategy.

    Parameters:
        fast_period: Period for fast SMA (default: 10 days)
        slow_period: Period for slow SMA (default: 30 days)
        confidence_threshold: Minimum confidence to generate signal (default: 0.6)
    """

    def __init__(
        self,
        fast_period: int = 10,
        slow_period: int = 30,
        confidence_threshold: float = 0.6
    ):
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.confidence_threshold = confidence_threshold
        self.model_name = "SMA_Crossover"
        self.model_version = "1.0.0"

    async def generate_signal(
        self,
        symbol: str,
        market_data: List[MarketData]
    ) -> Signal:
        """
        Generate trading signal based on SMA crossover.

        Args:
            symbol: Stock/crypto symbol
            market_data: Historical market data (sorted oldest to newest)

        Returns:
            Signal entity with direction, confidence, and feature importance

        Raises:
            ValueError: If insufficient data for calculation
        """
        # Validate sufficient data
        min_required = max(self.fast_period, self.slow_period)
        if len(market_data) < min_required:
            raise ValueError(
                f"Insufficient data: need {min_required} periods, got {len(market_data)}"
            )

        # Extract closing prices
        prices = np.array([float(md.last_price) for md in market_data])

        # Calculate SMAs
        fast_sma = self._calculate_sma(prices, self.fast_period)
        slow_sma = self._calculate_sma(prices, self.slow_period)

        # Get latest values
        current_fast = fast_sma[-1]
        current_slow = slow_sma[-1]
        previous_fast = fast_sma[-2] if len(fast_sma) > 1 else current_fast
        previous_slow = slow_sma[-2] if len(slow_sma) > 1 else current_slow

        # Detect crossover
        signal_direction, crossover_type = self._detect_crossover(
            current_fast, current_slow, previous_fast, previous_slow
        )

        # Calculate confidence based on:
        # 1. Separation between SMAs (stronger signal when further apart)
        # 2. Trend consistency (price movement direction)
        # 3. Volume confirmation (if available)
        confidence = self._calculate_confidence(
            prices, fast_sma, slow_sma, market_data
        )

        # Determine signal strength
        strength = self._determine_strength(confidence)

        # Calculate feature importance for XAI
        feature_importance = self._calculate_feature_importance(
            prices, fast_sma, slow_sma, market_data
        )

        # Calculate target prices (basic risk management)
        current_price = Decimal(str(prices[-1]))
        target_entry = current_price
        target_exit = None
        stop_loss = None

        if signal_direction == "buy":
            # For buy signals, set take profit 3% above entry
            target_exit = current_price * Decimal("1.03")
            # Stop loss 2% below entry
            stop_loss = current_price * Decimal("0.98")
        elif signal_direction == "sell":
            # For sell signals, set take profit 3% below entry
            target_exit = current_price * Decimal("0.97")
            # Stop loss 2% above entry
            stop_loss = current_price * Decimal("1.02")

        # Create signal
        signal = Signal(
            symbol=symbol,
            direction=signal_direction,
            strength=strength,
            confidence=confidence,
            target_entry=target_entry,
            target_exit=target_exit,
            stop_loss=stop_loss,
            model_name=self.model_name,
            model_version=self.model_version,
            features_used=[
                f"sma_{self.fast_period}",
                f"sma_{self.slow_period}",
                "price_momentum",
                "volume_trend"
            ],
            expert_id=None,  # Not using MoE for simple strategy
            expert_activation=None,
            explanation=self._generate_explanation(
                signal_direction, crossover_type, confidence, current_fast, current_slow
            ),
            feature_importance=feature_importance,
            backtested_sharpe=None,  # Would require historical backtesting
            historical_accuracy=None,  # Would require tracking past signals
            generated_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(hours=24),
            metadata={
                "fast_sma": float(current_fast),
                "slow_sma": float(current_slow),
                "crossover_type": crossover_type,
                "fast_period": self.fast_period,
                "slow_period": self.slow_period
            }
        )

        return signal

    def _calculate_sma(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate Simple Moving Average"""
        sma = np.convolve(prices, np.ones(period) / period, mode='valid')
        return sma

    def _detect_crossover(
        self,
        current_fast: float,
        current_slow: float,
        previous_fast: float,
        previous_slow: float
    ) -> tuple[str, str]:
        """
        Detect crossover event.

        Returns:
            (signal_direction, crossover_type)
        """
        # Golden cross: fast crosses above slow (bullish)
        if previous_fast <= previous_slow and current_fast > current_slow:
            return "buy", "golden_cross"

        # Death cross: fast crosses below slow (bearish)
        if previous_fast >= previous_slow and current_fast < current_slow:
            return "sell", "death_cross"

        # No crossover, check current position
        if current_fast > current_slow:
            return "buy", "continuation_bullish"
        elif current_fast < current_slow:
            return "sell", "continuation_bearish"
        else:
            return "hold", "neutral"

    def _calculate_confidence(
        self,
        prices: np.ndarray,
        fast_sma: np.ndarray,
        slow_sma: np.ndarray,
        market_data: List[MarketData]
    ) -> float:
        """
        Calculate signal confidence score (0.0 to 1.0).

        Factors:
        1. SMA separation (wider = stronger signal)
        2. Price momentum consistency
        3. Volume confirmation (if available)
        """
        # 1. SMA separation (normalize to 0-1)
        current_price = prices[-1]
        sma_diff = abs(fast_sma[-1] - slow_sma[-1])
        separation_score = min(sma_diff / current_price, 1.0)  # Cap at 100%

        # 2. Price momentum (last 5 periods)
        momentum_periods = min(5, len(prices) - 1)
        price_change = (prices[-1] - prices[-momentum_periods]) / prices[-momentum_periods]
        momentum_score = min(abs(price_change), 1.0)

        # 3. Volume confirmation (if available)
        volume_score = 0.5  # Default neutral
        if len(market_data) > 1:
            recent_volumes = [md.volume or 0 for md in market_data[-5:]]
            if len(recent_volumes) >= 2 and sum(recent_volumes) > 0:
                avg_volume = sum(recent_volumes[:-1]) / len(recent_volumes[:-1])
                current_volume = recent_volumes[-1]
                if avg_volume > 0:
                    volume_ratio = current_volume / avg_volume
                    volume_score = min(volume_ratio / 2, 1.0)  # Higher volume = higher confidence

        # Weighted combination
        confidence = (
            separation_score * 0.4 +
            momentum_score * 0.4 +
            volume_score * 0.2
        )

        return min(max(confidence, 0.0), 1.0)  # Ensure 0-1 range

    def _determine_strength(self, confidence: float) -> SignalStrength:
        """Map confidence score to signal strength"""
        if confidence >= 0.8:
            return SignalStrength.VERY_STRONG
        elif confidence >= 0.7:
            return SignalStrength.STRONG
        elif confidence >= 0.5:
            return SignalStrength.MODERATE
        else:
            return SignalStrength.WEAK

    def _calculate_feature_importance(
        self,
        prices: np.ndarray,
        fast_sma: np.ndarray,
        slow_sma: np.ndarray,
        market_data: List[MarketData]
    ) -> Dict[str, float]:
        """
        Calculate feature importance for XAI (Explainable AI).

        Returns importance scores for each feature used in decision.
        """
        # For SMA strategy, feature importance is based on:
        # 1. How much each SMA contributed to the signal
        # 2. Price momentum contribution
        # 3. Volume contribution (if available)

        current_price = prices[-1]
        sma_diff = abs(fast_sma[-1] - slow_sma[-1])

        # Calculate relative importance
        total_movement = abs(fast_sma[-1] - current_price) + abs(slow_sma[-1] - current_price)
        if total_movement == 0:
            total_movement = 1  # Avoid division by zero

        fast_importance = abs(fast_sma[-1] - current_price) / total_movement
        slow_importance = abs(slow_sma[-1] - current_price) / total_movement

        # Momentum importance
        momentum_periods = min(5, len(prices) - 1)
        price_change = abs(prices[-1] - prices[-momentum_periods])
        momentum_importance = min(price_change / current_price, 0.3)

        # Volume importance
        volume_importance = 0.1  # Base importance
        if len(market_data) > 1:
            recent_volumes = [md.volume or 0 for md in market_data[-5:]]
            if sum(recent_volumes) > 0:
                volume_importance = 0.15

        # Normalize to sum to 1.0
        total = fast_importance + slow_importance + momentum_importance + volume_importance
        if total > 0:
            fast_importance /= total
            slow_importance /= total
            momentum_importance /= total
            volume_importance /= total

        return {
            f"sma_{self.fast_period}": round(fast_importance, 4),
            f"sma_{self.slow_period}": round(slow_importance, 4),
            "price_momentum": round(momentum_importance, 4),
            "volume_trend": round(volume_importance, 4)
        }

    def _generate_explanation(
        self,
        direction: str,
        crossover_type: str,
        confidence: float,
        fast_sma: float,
        slow_sma: float
    ) -> str:
        """Generate human-readable explanation of the signal"""
        explanations = {
            "golden_cross": f"BULLISH: Fast SMA ({self.fast_period}d) crossed above Slow SMA ({self.slow_period}d), indicating upward momentum. Confidence: {confidence:.1%}",
            "death_cross": f"BEARISH: Fast SMA ({self.fast_period}d) crossed below Slow SMA ({self.slow_period}d), indicating downward momentum. Confidence: {confidence:.1%}",
            "continuation_bullish": f"BULLISH: Fast SMA ({fast_sma:.2f}) remains above Slow SMA ({slow_sma:.2f}), trend continuation. Confidence: {confidence:.1%}",
            "continuation_bearish": f"BEARISH: Fast SMA ({fast_sma:.2f}) remains below Slow SMA ({slow_sma:.2f}), trend continuation. Confidence: {confidence:.1%}",
            "neutral": f"NEUTRAL: SMAs converged, no clear signal. Confidence: {confidence:.1%}"
        }

        return explanations.get(crossover_type, f"{direction.upper()} signal with {confidence:.1%} confidence")

    async def explain_signal(self, signal: Signal) -> Dict[str, Any]:
        """
        Provide detailed explanation of signal (XAI).

        Args:
            signal: Signal to explain

        Returns:
            Detailed explanation with feature contributions
        """
        return {
            "model": self.model_name,
            "version": self.model_version,
            "signal_direction": signal.direction,
            "confidence": signal.confidence,
            "strength": signal.strength.value,
            "explanation": signal.explanation,
            "feature_importance": signal.feature_importance,
            "metadata": signal.metadata,
            "risk_management": {
                "entry_price": str(signal.target_entry) if signal.target_entry else None,
                "take_profit": str(signal.target_exit) if signal.target_exit else None,
                "stop_loss": str(signal.stop_loss) if signal.stop_loss else None
            },
            "validity": {
                "generated_at": signal.generated_at.isoformat(),
                "expires_at": signal.expires_at.isoformat() if signal.expires_at else None,
                "is_expired": signal.is_expired()
            }
        }

    async def backtest(
        self,
        symbol: str,
        historical_data: List[MarketData],
        initial_capital: float = 100000.0
    ) -> Dict[str, Any]:
        """
        Backtest strategy on historical data.

        Args:
            symbol: Stock/crypto symbol
            historical_data: Historical market data
            initial_capital: Starting capital for backtest

        Returns:
            Backtest results with performance metrics
        """
        if len(historical_data) < self.slow_period + 10:
            raise ValueError("Insufficient data for backtesting")

        capital = initial_capital
        position = 0  # Number of shares held
        trades = []
        equity_curve = []

        # Iterate through data
        for i in range(self.slow_period, len(historical_data)):
            # Get historical window
            window = historical_data[max(0, i - self.slow_period - 10):i + 1]

            # Generate signal
            try:
                signal = await self.generate_signal(symbol, window)

                current_price = float(historical_data[i].last_price)
                timestamp = historical_data[i].timestamp

                # Execute trades based on signal
                if signal.direction == "buy" and signal.confidence >= self.confidence_threshold and position == 0:
                    # Buy with all capital
                    shares_to_buy = capital / current_price
                    position = shares_to_buy
                    capital = 0
                    trades.append({
                        "type": "buy",
                        "price": current_price,
                        "shares": shares_to_buy,
                        "timestamp": timestamp,
                        "confidence": signal.confidence
                    })

                elif signal.direction == "sell" and position > 0:
                    # Sell all shares
                    capital = position * current_price
                    pnl = capital - initial_capital
                    trades.append({
                        "type": "sell",
                        "price": current_price,
                        "shares": position,
                        "timestamp": timestamp,
                        "confidence": signal.confidence,
                        "pnl": pnl
                    })
                    position = 0

                # Track equity
                current_equity = capital + (position * current_price)
                equity_curve.append({
                    "timestamp": timestamp,
                    "equity": current_equity
                })

            except ValueError:
                continue  # Skip if insufficient data

        # Calculate final equity
        final_price = float(historical_data[-1].last_price)
        final_equity = capital + (position * final_price)

        # Calculate metrics
        total_return = (final_equity - initial_capital) / initial_capital
        num_trades = len([t for t in trades if t["type"] == "buy"])

        # Calculate Sharpe ratio (simplified)
        if len(equity_curve) > 1:
            returns = [(equity_curve[i]["equity"] - equity_curve[i-1]["equity"]) / equity_curve[i-1]["equity"]
                      for i in range(1, len(equity_curve))]
            if returns:
                avg_return = np.mean(returns)
                std_return = np.std(returns)
                sharpe_ratio = (avg_return / std_return * np.sqrt(252)) if std_return > 0 else 0
            else:
                sharpe_ratio = 0
        else:
            sharpe_ratio = 0

        return {
            "symbol": symbol,
            "strategy": self.model_name,
            "initial_capital": initial_capital,
            "final_equity": final_equity,
            "total_return": total_return,
            "total_return_pct": total_return * 100,
            "num_trades": num_trades,
            "sharpe_ratio": sharpe_ratio,
            "trades": trades,
            "equity_curve": equity_curve[-100:]  # Last 100 points
        }

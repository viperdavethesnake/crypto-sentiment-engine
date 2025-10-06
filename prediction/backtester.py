import os
import logging
import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import Optional, Dict

logger = logging.getLogger(__name__)


@dataclass
class BacktestResult:
    total_return: float
    annualized_sharpe: float
    max_drawdown: float
    win_rate: float

    def to_markdown(self) -> str:
        return (
            "| Metric | Value |\n"
            "|---|---:|\n"
            f"| Total Return | {self.total_return:.2%} |\n"
            f"| Annualized Sharpe Ratio | {self.annualized_sharpe:.2f} |\n"
            f"| Maximum Drawdown | {self.max_drawdown:.2%} |\n"
            f"| Win Rate | {self.win_rate:.2%} |\n"
        )


class Backtester:
    """
    Comprehensive backtesting framework for LSTM-based crypto trading strategy.
    
    Strategy:
    - Buy on 'Strong Up' signal (confidence > 0.75)
    - Hold for exactly 48 hours (non-leveraged)
    - Sell after 48 hours regardless of performance
    - No leverage, no shorting
    
    This tests the LSTM's ability to predict short-term (48h) positive price movements
    with high confidence, which is critical for profitable trading.
    
    Assumptions:
    - Features parquet contains columns: timestamp, price, prediction, confidence
    - Price data is in consistent intervals (e.g., 4-hour candles)
    - Returns are calculated on close-to-close basis
    """

    def __init__(self, validation_days: int = 30, confidence_threshold: float = 0.75, hold_hours: int = 48):
        """
        Initialize the backtester with strategy parameters.
        
        Args:
            validation_days: Number of days to use for backtesting (default: 30)
            confidence_threshold: Minimum confidence to trigger buy signal (default: 0.75)
            hold_hours: Hours to hold position before selling (default: 48)
        """
        self.validation_days = validation_days
        self.confidence_threshold = confidence_threshold
        self.hold_hours = hold_hours
        logger.info(
            f"Backtester initialized: {validation_days} days, "
            f"confidence threshold={confidence_threshold}, hold={hold_hours}h"
        )

    def _load_parquet(self, path: str) -> pd.DataFrame:
        if not os.path.exists(path):
            logger.error(f"Parquet not found: {path}")
            return pd.DataFrame()
        try:
            df = pd.read_parquet(path, engine="fastparquet")
            if "timestamp" in df.columns:
                df["timestamp"] = pd.to_datetime(df["timestamp"])
                df = df.sort_values("timestamp")
            return df
        except Exception as e:
            logger.error(f"Failed to read parquet {path}: {e}")
            return pd.DataFrame()

    def run(
        self, 
        features_parquet_path: str, 
        predictions: Optional[pd.DataFrame] = None,
        confidence: Optional[pd.Series] = None
    ) -> Optional[BacktestResult]:
        """
        Run backtest with 'Strong Up' signal strategy.
        
        Strategy Rules:
        1. Buy when prediction = 'Up' AND confidence > threshold (default 0.75)
        2. Hold for exactly 48 hours
        3. Sell after 48 hours regardless of performance
        4. No leverage, no shorting, no pyramiding
        
        Args:
            features_parquet_path: Path to Parquet file with features and price data
            predictions: Optional DataFrame with 'prediction' and 'confidence' columns
            confidence: Optional Series with confidence scores
        
        Returns:
            BacktestResult with performance metrics, or None if insufficient data
        """
        # Load data
        df = self._load_parquet(features_parquet_path)
        if df.empty:
            logger.error("Failed to load data for backtesting")
            return None

        # Restrict to validation window
        if "timestamp" in df.columns:
            cutoff = df["timestamp"].max() - pd.Timedelta(days=self.validation_days)
            df = df[df["timestamp"] >= cutoff]
            logger.info(f"Backtesting period: {df['timestamp'].min()} to {df['timestamp'].max()}")
        
        if len(df) < 20:
            logger.warning(f"Insufficient data for backtesting: only {len(df)} rows")
            return None

        # Require price column
        if "price" not in df.columns:
            logger.error("Expected column 'price' not found in features parquet")
            return None

        # Attach predictions and confidence if provided
        if predictions is not None:
            df = df.copy()
            if isinstance(predictions, pd.DataFrame):
                if 'prediction' in predictions.columns:
                    df["prediction"] = predictions["prediction"].values
                if 'confidence' in predictions.columns:
                    df["confidence"] = predictions["confidence"].values
            else:
                df["prediction"] = predictions.values
        
        if confidence is not None:
            df["confidence"] = confidence.values
        
        # Validate required columns
        if "prediction" not in df.columns:
            logger.error("No 'prediction' column available")
            return None
        
        if "confidence" not in df.columns:
            logger.warning("No 'confidence' column - using default confidence of 0.8 for all predictions")
            df["confidence"] = 0.8

        # Calculate interval between timestamps (for determining hold period)
        if "timestamp" in df.columns and len(df) > 1:
            median_interval = df["timestamp"].diff().median()
            interval_hours = median_interval / pd.Timedelta(hours=1)
            periods_to_hold = int(self.hold_hours / interval_hours)
            logger.info(f"Detected interval: {interval_hours:.1f}h, holding for {periods_to_hold} periods ({self.hold_hours}h)")
        else:
            # Default: assume 4-hour intervals
            periods_to_hold = int(self.hold_hours / 4)
            logger.warning(f"Could not detect interval, assuming 4h candles. Holding {periods_to_hold} periods")

        # Implement trading strategy
        df = df.reset_index(drop=True)
        df["signal"] = 0  # 0 = no action, 1 = buy, -1 = sell
        df["position"] = 0  # 0 = no position, 1 = holding
        df["trade_return"] = 0.0
        
        # Generate buy signals: prediction == 'Up' AND confidence > threshold
        buy_mask = (
            (df["prediction"].astype(str).str.lower() == "up") &
            (df["confidence"] > self.confidence_threshold)
        )
        
        # Track trades
        trades = []
        current_position = None
        
        for i in range(len(df)):
            if buy_mask.iloc[i] and current_position is None:
                # Enter long position
                current_position = {
                    'entry_idx': i,
                    'entry_price': df.loc[i, 'price'],
                    'entry_time': df.loc[i, 'timestamp'] if 'timestamp' in df.columns else i,
                    'confidence': df.loc[i, 'confidence']
                }
                df.loc[i, 'signal'] = 1
                df.loc[i:, 'position'] = 1  # Will be corrected when we exit
            
            elif current_position is not None:
                # Check if we should exit (48 hours elapsed)
                if i >= current_position['entry_idx'] + periods_to_hold:
                    # Exit position
                    exit_price = df.loc[i, 'price']
                    trade_return = (exit_price - current_position['entry_price']) / current_position['entry_price']
                    
                    trades.append({
                        'entry_idx': current_position['entry_idx'],
                        'exit_idx': i,
                        'entry_price': current_position['entry_price'],
                        'exit_price': exit_price,
                        'return': trade_return,
                        'confidence': current_position['confidence'],
                        'hold_periods': i - current_position['entry_idx']
                    })
                    
                    df.loc[i, 'signal'] = -1
                    df.loc[i:, 'position'] = 0
                    df.loc[current_position['entry_idx']:i, 'trade_return'] = trade_return / (i - current_position['entry_idx'])
                    
                    current_position = None

        # Calculate performance metrics
        if not trades:
            logger.warning("No trades executed during backtesting period")
            return BacktestResult(
                total_return=0.0,
                annualized_sharpe=0.0,
                max_drawdown=0.0,
                win_rate=0.0
            )
        
        logger.info(f"Executed {len(trades)} trades during backtesting period")
        
        # Convert trades to DataFrame for analysis
        trades_df = pd.DataFrame(trades)
        
        # Total return (compounded)
        total_return = (1.0 + trades_df['return']).prod() - 1.0
        
        # Annualized Sharpe Ratio
        mean_trade_return = trades_df['return'].mean()
        std_trade_return = trades_df['return'].std(ddof=1) if len(trades_df) > 1 else 1e-9
        
        # Estimate trades per year based on validation period
        days_in_backtest = self.validation_days
        trades_per_year = (len(trades) / days_in_backtest) * 365
        
        annualized_sharpe = (mean_trade_return / std_trade_return) * np.sqrt(trades_per_year)
        
        # Maximum Drawdown
        cumulative_returns = (1.0 + trades_df['return']).cumprod()
        running_max = cumulative_returns.cummax()
        drawdown = cumulative_returns / running_max - 1.0
        max_drawdown = abs(drawdown.min()) if len(drawdown) > 0 else 0.0
        
        # Win Rate
        wins = (trades_df['return'] > 0).sum()
        win_rate = wins / len(trades_df)
        
        # Log detailed statistics
        logger.info(f"\nBacktest Statistics:")
        logger.info(f"  Total Trades: {len(trades_df)}")
        logger.info(f"  Winning Trades: {wins} ({win_rate:.1%})")
        logger.info(f"  Losing Trades: {len(trades_df) - wins} ({(1-win_rate):.1%})")
        logger.info(f"  Avg Trade Return: {mean_trade_return:.2%}")
        logger.info(f"  Best Trade: {trades_df['return'].max():.2%}")
        logger.info(f"  Worst Trade: {trades_df['return'].min():.2%}")
        logger.info(f"  Avg Confidence: {trades_df['confidence'].mean():.2f}")
        
        return BacktestResult(
            total_return=float(total_return),
            annualized_sharpe=float(annualized_sharpe),
            max_drawdown=float(max_drawdown),
            win_rate=float(win_rate)
        )

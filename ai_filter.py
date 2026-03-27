import numpy as np
from typing import Tuple, Optional
from config import TradingConfig
from mt5_connector import MT5Connector

class AIFilter:
    """AI-based trading filter using technical analysis"""
    
    def __init__(self, config: TradingConfig, mt5_connector: MT5Connector):
        self.config = config
        self.mt5 = mt5_connector
    
    def calculate_ema(self, period: int = 20) -> Optional[float]:
        """Calculate Exponential Moving Average"""
        try:
            # Get enough candles for EMA calculation
            candles = self.mt5.get_candle_data(period + 10)
            if len(candles) < period:
                return None
            
            closes = [candle['close'] for candle in candles]
            closes_array = np.array(closes)
            
            # Calculate EMA using numpy
            ema = self._calculate_ema_numpy(closes_array, period)
            return ema[-1] if ema is not None else None
            
        except Exception as e:
            print(f"Error calculating EMA: {e}")
            return None
    
    def _calculate_ema_numpy(self, data: np.ndarray, period: int) -> Optional[np.ndarray]:
        """Calculate EMA using numpy for better performance"""
        try:
            alpha = 2 / (period + 1)
            ema = np.zeros_like(data)
            ema[0] = data[0]
            
            for i in range(1, len(data)):
                ema[i] = alpha * data[i] + (1 - alpha) * ema[i-1]
            
            return ema
        except Exception:
            return None
    
    def calculate_rsi(self, period: int = 14) -> Optional[float]:
        """Calculate Relative Strength Index"""
        try:
            # Get enough candles for RSI calculation
            candles = self.mt5.get_candle_data(period + 10)
            if len(candles) < period + 1:
                return None
            
            closes = [candle['close'] for candle in candles]
            closes_array = np.array(closes)
            
            # Calculate price changes
            deltas = np.diff(closes_array)
            
            # Separate gains and losses
            gains = np.where(deltas > 0, deltas, 0)
            losses = np.where(deltas < 0, -deltas, 0)
            
            # Calculate average gains and losses
            avg_gains = np.mean(gains[-period:])
            avg_losses = np.mean(losses[-period:])
            
            if avg_losses == 0:
                return 100.0
            
            rs = avg_gains / avg_losses
            rsi = 100 - (100 / (1 + rs))
            
            return rsi
            
        except Exception as e:
            print(f"Error calculating RSI: {e}")
            return None
    
    def calculate_volatility(self, period: int = 20) -> Optional[float]:
        """Calculate price volatility (standard deviation of returns)"""
        try:
            candles = self.mt5.get_candle_data(period)
            if len(candles) < period:
                return None
            
            closes = [candle['close'] for candle in candles]
            returns = np.diff(closes) / closes[:-1]
            
            volatility = np.std(returns) * 100  # Convert to percentage
            return volatility
            
        except Exception as e:
            print(f"Error calculating volatility: {e}")
            return None
    
    def get_trend_direction(self) -> str:
        """Determine trend direction using EMA"""
        if not self.config.use_ai_filter:
            return "NEUTRAL"
        
        ema = self.calculate_ema(self.config.ema_period)
        if ema is None:
            return "NEUTRAL"
        
        bid, ask = self.mt5.get_current_price()
        if bid is None or ask is None:
            return "NEUTRAL"
        
        current_price = (bid + ask) / 2
        
        if current_price > ema * 1.001:  # 0.1% threshold
            return "BULLISH"
        elif current_price < ema * 0.999:  # 0.1% threshold
            return "BEARISH"
        else:
            return "NEUTRAL"
    
    def get_rsi_signal(self) -> str:
        """Get RSI-based trading signal"""
        if not self.config.use_ai_filter:
            return "NEUTRAL"
        
        rsi = self.calculate_rsi(self.config.rsi_period)
        if rsi is None:
            return "NEUTRAL"
        
        if rsi > self.config.rsi_overbought:
            return "OVERBOUGHT"
        elif rsi < self.config.rsi_oversold:
            return "OVERSOLD"
        else:
            return "NEUTRAL"
    
    def is_extreme_volatility(self, threshold: float = 2.0) -> bool:
        """Check if volatility is too high"""
        if not self.config.use_ai_filter:
            return False
        
        volatility = self.calculate_volatility()
        if volatility is None:
            return False
        
        return volatility > threshold
    
    def should_allow_buy(self) -> bool:
        """AI filter decision for BUY trades"""
        if not self.config.use_ai_filter:
            return True
        
        # Check trend
        trend = self.get_trend_direction()
        if trend == "BEARISH":
            return False
        
        # Check RSI
        rsi_signal = self.get_rsi_signal()
        if rsi_signal == "OVERBOUGHT":
            return False
        
        # Check volatility
        if self.is_extreme_volatility():
            return False
        
        return True
    
    def should_allow_sell(self) -> bool:
        """AI filter decision for SELL trades"""
        if not self.config.use_ai_filter:
            return True
        
        # Check trend
        trend = self.get_trend_direction()
        if trend == "BULLISH":
            return False
        
        # Check RSI
        rsi_signal = self.get_rsi_signal()
        if rsi_signal == "OVERSOLD":
            return False
        
        # Check volatility
        if self.is_extreme_volatility():
            return False
        
        return True
    
    def get_market_analysis(self) -> dict:
        """Get comprehensive market analysis"""
        return {
            "trend": self.get_trend_direction(),
            "rsi_signal": self.get_rsi_signal(),
            "rsi_value": self.calculate_rsi(self.config.rsi_period),
            "ema_value": self.calculate_ema(self.config.ema_period),
            "volatility": self.calculate_volatility(),
            "extreme_volatility": self.is_extreme_volatility(),
            "buy_allowed": self.should_allow_buy(),
            "sell_allowed": self.should_allow_sell()
        }

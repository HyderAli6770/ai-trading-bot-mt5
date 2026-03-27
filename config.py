import json
import os
from dataclasses import dataclass
from typing import Dict, Any

@dataclass
class TradingConfig:
    """Configuration for the AI trading bot"""
    
    # Basic settings
    symbol: str = "XAUUSD"
    timeframe: str = "M1"
    lot_size: float = 0.02
    take_profit_dollars: float = 2.0
    lot_multiplier: float = 1.26
    
    # Grid settings
    grid_pip_distance: int = 50
    max_grid_trades: int = 10
    
    # Risk management
    max_total_trades: int = 20
    max_spread_points: float = 50
    trading_sessions: list = None
    
    # AI filter settings
    use_ai_filter: bool = True
    ema_period: int = 20
    rsi_period: int = 14
    rsi_overbought: float = 70
    rsi_oversold: float = 30
    
    # State management
    state_file: str = "trading_state.json"
    
    def __post_init__(self):
        if self.trading_sessions is None:
            self.trading_sessions = [
                {"start": "00:00", "end": "23:59"}  # 24/7 by default
            ]
    
    @classmethod
    def from_file(cls, config_path: str = "config.json"):
        """Load configuration from JSON file"""
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                data = json.load(f)
            return cls(**data)
        return cls()
    
    def to_file(self, config_path: str = "config.json"):
        """Save configuration to JSON file"""
        data = {
            "symbol": self.symbol,
            "timeframe": self.timeframe,
            "lot_size": self.lot_size,
            "take_profit_dollars": self.take_profit_dollars,
            "lot_multiplier": self.lot_multiplier,
            "grid_pip_distance": self.grid_pip_distance,
            "max_grid_trades": self.max_grid_trades,
            "max_total_trades": self.max_total_trades,
            "max_spread_points": self.max_spread_points,
            "trading_sessions": self.trading_sessions,
            "use_ai_filter": self.use_ai_filter,
            "ema_period": self.ema_period,
            "rsi_period": self.rsi_period,
            "rsi_overbought": self.rsi_overbought,
            "rsi_oversold": self.rsi_oversold,
            "state_file": self.state_file
        }
        with open(config_path, 'w') as f:
            json.dump(data, f, indent=4)
    
    def get_pip_value(self):
        """Get pip value for the symbol"""
        if "JPY" in self.symbol:
            return 0.01
        return 0.0001
    
    def calculate_tp_points(self, lot_size: float) -> float:
        """Calculate take profit points based on lot size"""
        # 0.01 lot = $1 profit, so TP in points = (target_profit / lot_size) * 10
        return (self.take_profit_dollars / lot_size) * 10

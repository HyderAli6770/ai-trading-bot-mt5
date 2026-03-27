import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum

class TradeType(Enum):
    BUY = "BUY"
    SELL = "SELL"

class TradeCategory(Enum):
    INITIAL = "INITIAL"
    GRID = "GRID"

@dataclass
class TradeRecord:
    """Record of a trade"""
    ticket: int
    symbol: str
    type: TradeType
    lot_size: float
    open_price: float
    open_time: datetime
    category: TradeCategory
    grid_level: int = 0
    is_active: bool = True
    close_price: Optional[float] = None
    close_time: Optional[datetime] = None
    profit: Optional[float] = None

@dataclass
class GridState:
    """State for grid trading"""
    last_grid_level: int = 0
    grid_trades: List[TradeRecord] = None
    basket_tp_triggered: bool = False
    
    def __post_init__(self):
        if self.grid_trades is None:
            self.grid_trades = []

@dataclass
class TradingState:
    """Complete trading state"""
    initialized: bool = False
    buy_grid: GridState = None
    sell_grid: GridState = None
    last_candle_time: Optional[datetime] = None
    pending_reentry: Dict[str, bool] = None
    active_trades: List[TradeRecord] = None
    
    def __post_init__(self):
        if self.buy_grid is None:
            self.buy_grid = GridState()
        if self.sell_grid is None:
            self.sell_grid = GridState()
        if self.pending_reentry is None:
            self.pending_reentry = {"buy": False, "sell": False}
        if self.active_trades is None:
            self.active_trades = []

class StateManager:
    """Manages persistent trading state"""
    
    def __init__(self, state_file: str = "trading_state.json"):
        self.state_file = state_file
        self.state = self.load_state()
    
    def load_state(self) -> TradingState:
        """Load state from file"""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    data = json.load(f)
                
                # Convert datetime strings back to datetime objects
                if 'last_candle_time' in data and data['last_candle_time']:
                    data['last_candle_time'] = datetime.fromisoformat(data['last_candle_time'])
                
                # Convert trade records
                if 'active_trades' in data:
                    for trade_data in data['active_trades']:
                        trade_data['open_time'] = datetime.fromisoformat(trade_data['open_time'])
                        if trade_data['close_time']:
                            trade_data['close_time'] = datetime.fromisoformat(trade_data['close_time'])
                        trade_data['type'] = TradeType(trade_data['type'])
                        trade_data['category'] = TradeCategory(trade_data['category'])
                
                # Convert grid states
                if 'buy_grid' in data and 'grid_trades' in data['buy_grid']:
                    for trade_data in data['buy_grid']['grid_trades']:
                        trade_data['open_time'] = datetime.fromisoformat(trade_data['open_time'])
                        if trade_data['close_time']:
                            trade_data['close_time'] = datetime.fromisoformat(trade_data['close_time'])
                        trade_data['type'] = TradeType(trade_data['type'])
                        trade_data['category'] = TradeCategory(trade_data['category'])
                
                if 'sell_grid' in data and 'grid_trades' in data['sell_grid']:
                    for trade_data in data['sell_grid']['grid_trades']:
                        trade_data['open_time'] = datetime.fromisoformat(trade_data['open_time'])
                        if trade_data['close_time']:
                            trade_data['close_time'] = datetime.fromisoformat(trade_data['close_time'])
                        trade_data['type'] = TradeType(trade_data['type'])
                        trade_data['category'] = TradeCategory(trade_data['category'])
                
                return TradingState(**data)
            except Exception as e:
                print(f"Error loading state: {e}")
        
        return TradingState()
    
    def save_state(self):
        """Save state to file"""
        try:
            # Convert datetime objects to strings for JSON serialization
            state_dict = asdict(self.state)
            
            if state_dict['last_candle_time']:
                state_dict['last_candle_time'] = self.state.last_candle_time.isoformat()
            
            # Convert trade records
            for trade_data in state_dict['active_trades']:
                trade_data['open_time'] = trade_data['open_time'].isoformat()
                if trade_data['close_time']:
                    trade_data['close_time'] = trade_data['close_time'].isoformat()
                trade_data['type'] = trade_data['type'].value
                trade_data['category'] = trade_data['category'].value
            
            # Convert grid states
            for grid_key in ['buy_grid', 'sell_grid']:
                if 'grid_trades' in state_dict[grid_key]:
                    for trade_data in state_dict[grid_key]['grid_trades']:
                        trade_data['open_time'] = trade_data['open_time'].isoformat()
                        if trade_data['close_time']:
                            trade_data['close_time'] = trade_data['close_time'].isoformat()
                        trade_data['type'] = trade_data['type'].value
                        trade_data['category'] = trade_data['category'].value
            
            with open(self.state_file, 'w') as f:
                json.dump(state_dict, f, indent=2)
        except Exception as e:
            print(f"Error saving state: {e}")
    
    def add_trade(self, trade: TradeRecord):
        """Add a new trade to state"""
        self.state.active_trades.append(trade)
        
        if trade.category == TradeCategory.GRID:
            if trade.type == TradeType.BUY:
                self.state.buy_grid.grid_trades.append(trade)
                self.state.buy_grid.last_grid_level = max(self.state.buy_grid.last_grid_level, trade.grid_level)
            else:
                self.state.sell_grid.grid_trades.append(trade)
                self.state.sell_grid.last_grid_level = max(self.state.sell_grid.last_grid_level, trade.grid_level)
        
        self.save_state()
    
    def remove_trade(self, ticket: int):
        """Remove a trade from state"""
        self.state.active_trades = [t for t in self.state.active_trades if t.ticket != ticket]
        
        # Also remove from grid trades
        self.state.buy_grid.grid_trades = [t for t in self.state.buy_grid.grid_trades if t.ticket != ticket]
        self.state.sell_grid.grid_trades = [t for t in self.state.sell_grid.grid_trades if t.ticket != ticket]
        
        self.save_state()
    
    def get_active_trades(self, trade_type: Optional[TradeType] = None, category: Optional[TradeCategory] = None) -> List[TradeRecord]:
        """Get active trades with optional filters"""
        trades = [t for t in self.state.active_trades if t.is_active]
        
        if trade_type:
            trades = [t for t in trades if t.type == trade_type]
        
        if category:
            trades = [t for t in trades if t.category == category]
        
        return trades
    
    def get_grid_trades(self, trade_type: TradeType) -> List[TradeRecord]:
        """Get grid trades for a specific type"""
        if trade_type == TradeType.BUY:
            return [t for t in self.state.buy_grid.grid_trades if t.is_active]
        else:
            return [t for t in self.state.sell_grid.grid_trades if t.is_active]
    
    def update_last_candle_time(self, candle_time: datetime):
        """Update the last processed candle time"""
        self.state.last_candle_time = candle_time
        self.save_state()
    
    def set_pending_reentry(self, trade_type: TradeType, pending: bool):
        """Set pending reentry flag"""
        key = "buy" if trade_type == TradeType.BUY else "sell"
        self.state.pending_reentry[key] = pending
        self.save_state()
    
    def is_pending_reentry(self, trade_type: TradeType) -> bool:
        """Check if there's a pending reentry"""
        key = "buy" if trade_type == TradeType.BUY else "sell"
        return self.state.pending_reentry.get(key, False)

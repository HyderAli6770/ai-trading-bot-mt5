import MetaTrader5 as mt5
import time
from datetime import datetime
from typing import Optional, List, Dict, Any
from config import TradingConfig
from state_manager import TradeRecord, TradeType, TradeCategory

class MT5Connector:
    """Handles all MT5 operations"""
    
    def __init__(self, config: TradingConfig):
        self.config = config
        self.connected = False
        self.symbol_info = None
    
    def connect(self, login: int = None, password: str = None, server: str = None) -> bool:
        """Connect to MT5 terminal"""
        try:
            if not mt5.initialize():
                print("MT5 initialization failed")
                return False
            
            if login and password and server:
                if not mt5.login(login, password=password, server=server):
                    print(f"Login failed: {mt5.last_error()}")
                    return False
            
            # Test connection
            account_info = mt5.account_info()
            if account_info is None:
                print(f"Failed to get account info: {mt5.last_error()}")
                return False
            
            self.connected = True
            print(f"Connected to MT5. Account: {account_info.login}")
            
            # Get symbol info
            self.symbol_info = mt5.symbol_info(self.config.symbol)
            if self.symbol_info is None:
                print(f"Symbol {self.config.symbol} not found")
                return False
            
            # Enable symbol for trading
            if not self.symbol_info.visible:
                if not mt5.symbol_select(self.config.symbol, True):
                    print(f"Failed to select symbol {self.config.symbol}")
                    return False
            
            return True
            
        except Exception as e:
            print(f"Connection error: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from MT5"""
        if self.connected:
            mt5.shutdown()
            self.connected = False
    
    def get_current_price(self) -> tuple:
        """Get current bid/ask prices"""
        if not self.connected:
            return None, None
        
        tick = mt5.symbol_info_tick(self.config.symbol)
        if tick is None:
            return None, None
        
        return tick.bid, tick.ask
    
    def get_spread_points(self) -> float:
        """Get current spread in points"""
        if not self.connected or not self.symbol_info:
            return 0
        
        tick = mt5.symbol_info_tick(self.config.symbol)
        if tick is None:
            return 0
        
        return tick.ask - tick.bid
    
    def get_candle_data(self, count: int = 2) -> List[Dict]:
        """Get candle data"""
        if not self.connected:
            return []
        
        # Convert timeframe string to MT5 constant
        timeframe_map = {
            "M1": mt5.TIMEFRAME_M1,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1
        }
        
        timeframe = timeframe_map.get(self.config.timeframe, mt5.TIMEFRAME_M1)
        
        candles = mt5.copy_rates_from_pos(self.config.symbol, timeframe, 0, count)
        if candles is None:
            print(f"Failed to get candle data: {mt5.last_error()}")
            return []
        
        return [{
            'time': datetime.fromtimestamp(candle['time']),
            'open': candle['open'],
            'high': candle['high'],
            'low': candle['low'],
            'close': candle['close'],
            'volume': candle['tick_volume']
        } for candle in candles]
    
    def get_open_trades(self) -> List[Dict]:
        """Get all open trades"""
        if not self.connected:
            return []
        
        positions = mt5.positions_get(symbol=self.config.symbol)
        if positions is None:
            return []
        
        trades = []
        for pos in positions:
            trades.append({
                'ticket': pos.ticket,
                'symbol': pos.symbol,
                'type': TradeType.BUY if pos.type == mt5.POSITION_TYPE_BUY else TradeType.SELL,
                'lot_size': pos.volume,
                'open_price': pos.price_open,
                'current_price': pos.price_current,
                'profit': pos.profit,
                'open_time': datetime.fromtimestamp(pos.time),
                'comment': pos.comment
            })
        
        return trades
    
    def open_trade(self, trade_type: TradeType, lot_size: float, tp_points: float, 
                   comment: str = "", magic: int = 12345) -> Optional[int]:
        """Open a new trade"""
        if not self.connected:
            return None
        
        bid, ask = self.get_current_price()
        if bid is None or ask is None:
            return None
        
        # Determine price and TP based on trade type
        if trade_type == TradeType.BUY:
            price = ask
            tp = price + (tp_points * self.config.get_pip_value())
        else:
            price = bid
            tp = price - (tp_points * self.config.get_pip_value())
        
        # Prepare request
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": self.config.symbol,
            "volume": lot_size,
            "type": mt5.ORDER_TYPE_BUY if trade_type == TradeType.BUY else mt5.ORDER_TYPE_SELL,
            "price": price,
            "sl": 0.0,
            "tp": tp,
            "deviation": 20,
            "magic": magic,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        
        # Send order
        result = mt5.order_send(request)
        
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            print(f"Order failed: {result.retcode}, {result.comment}")
            return None
        
        print(f"Order placed successfully: {result.order}, ticket: {result.order}")
        return result.order
    
    def close_trade(self, ticket: int) -> bool:
        """Close a specific trade"""
        if not self.connected:
            return False
        
        position = mt5.positions_get(ticket=ticket)
        if not position:
            print(f"Position {ticket} not found")
            return False
        
        position = position[0]
        
        # Prepare close request
        if position.type == mt5.POSITION_TYPE_BUY:
            order_type = mt5.ORDER_TYPE_SELL
            price = mt5.symbol_info_tick(self.config.symbol).bid
        else:
            order_type = mt5.ORDER_TYPE_BUY
            price = mt5.symbol_info_tick(self.config.symbol).ask
        
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": position.symbol,
            "volume": position.volume,
            "type": order_type,
            "position": position.ticket,
            "price": price,
            "deviation": 20,
            "magic": position.magic,
            "comment": "Close trade",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        
        result = mt5.order_send(request)
        
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            print(f"Close order failed: {result.retcode}, {result.comment}")
            return False
        
        print(f"Position {ticket} closed successfully")
        return True
    
    def close_trades_by_type(self, trade_type: TradeType, category: Optional[TradeCategory] = None) -> List[int]:
        """Close multiple trades by type and optionally category"""
        positions = mt5.positions_get(symbol=self.config.symbol)
        if not positions:
            return []
        
        closed_tickets = []
        
        for pos in positions:
            pos_type = TradeType.BUY if pos.type == mt5.POSITION_TYPE_BUY else TradeType.SELL
            
            if pos_type == trade_type:
                # Check category if specified
                if category:
                    # Extract category from comment
                    pos_category = TradeCategory.INITIAL
                    if "GRID" in pos.comment:
                        pos_category = TradeCategory.GRID
                    
                    if pos_category != category:
                        continue
                
                if self.close_trade(pos.ticket):
                    closed_tickets.append(pos.ticket)
                    time.sleep(0.1)  # Small delay between closes
        
        return closed_tickets
    
    def get_indicator_data(self, indicator_type: str, **params) -> List[float]:
        """Get technical indicator data"""
        if not self.connected:
            return []
        
        try:
            if indicator_type == "EMA":
                return mt5.technical_indicator(
                    self.config.symbol, 
                    mt5.TIMEFRAME_M1, 
                    mt5.IND_EMA, 
                    params.get('period', 20)
                )
            elif indicator_type == "RSI":
                return mt5.technical_indicator(
                    self.config.symbol, 
                    mt5.TIMEFRAME_M1, 
                    mt5.IND_RSI, 
                    params.get('period', 14)
                )
        except Exception as e:
            print(f"Error getting {indicator_type} data: {e}")
        
        return []
    
    def is_trading_allowed(self) -> bool:
        """Check if trading is allowed"""
        if not self.connected:
            return False
        
        # Check if market is open
        if not mt5.symbol_info(self.config.symbol).visible:
            return False
        
        # Check spread
        spread = self.get_spread_points()
        if spread > self.config.max_spread_points * self.config.get_pip_value():
            return False
        
        return True

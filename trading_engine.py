import time
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from config import TradingConfig
from state_manager import StateManager, TradingState, TradeRecord, TradeType, TradeCategory
from mt5_connector import MT5Connector
from ai_filter import AIFilter

class TradingEngine:
    """Core trading engine implementing the strategy logic"""
    
    def __init__(self, config: TradingConfig):
        self.config = config
        self.mt5 = MT5Connector(config)
        self.state_manager = StateManager(config.state_file)
        self.ai_filter = AIFilter(config, self.mt5) if config.use_ai_filter else None
        
        # Trading state
        self.last_candle_time = None
        self.running = False
    
    def start(self) -> bool:
        """Start the trading engine"""
        if not self.mt5.connect():
            print("Failed to connect to MT5")
            return False
        
        self.running = True
        print("Trading engine started")
        
        # Initialize if needed
        if not self.state_manager.state.initialized:
            self.initialize_trading()
        
        return True
    
    def stop(self):
        """Stop the trading engine"""
        self.running = False
        self.mt5.disconnect()
        print("Trading engine stopped")
    
    def initialize_trading(self):
        """Initialize trading with initial BUY and SELL trades"""
        print("Initializing trading...")
        
        # Check if we already have trades
        existing_trades = self.mt5.get_open_trades()
        if len(existing_trades) >= 2:
            print("Trades already exist, skipping initialization")
            self.state_manager.state.initialized = True
            self.state_manager.save_state()
            return
        
        # Open initial BUY trade
        tp_points = self.config.calculate_tp_points(self.config.lot_size)
        buy_ticket = self.mt5.open_trade(
            TradeType.BUY, 
            self.config.lot_size, 
            tp_points, 
            "INITIAL"
        )
        
        if buy_ticket:
            buy_trade = TradeRecord(
                ticket=buy_ticket,
                symbol=self.config.symbol,
                type=TradeType.BUY,
                lot_size=self.config.lot_size,
                open_price=self.mt5.get_current_price()[1],  # Ask price
                open_time=datetime.now(),
                category=TradeCategory.INITIAL
            )
            self.state_manager.add_trade(buy_trade)
            print(f"Initial BUY trade opened: {buy_ticket}")
        
        time.sleep(0.5)  # Small delay between trades
        
        # Open initial SELL trade
        sell_ticket = self.mt5.open_trade(
            TradeType.SELL, 
            self.config.lot_size, 
            tp_points, 
            "INITIAL"
        )
        
        if sell_ticket:
            sell_trade = TradeRecord(
                ticket=sell_ticket,
                symbol=self.config.symbol,
                type=TradeType.SELL,
                lot_size=self.config.lot_size,
                open_price=self.mt5.get_current_price()[0],  # Bid price
                open_time=datetime.now(),
                category=TradeCategory.INITIAL
            )
            self.state_manager.add_trade(sell_trade)
            print(f"Initial SELL trade opened: {sell_ticket}")
        
        self.state_manager.state.initialized = True
        self.state_manager.save_state()
    
    def run_trading_loop(self):
        """Main trading loop"""
        print("Starting trading loop...")
        
        while self.running:
            try:
                # Check if trading is allowed
                if not self.mt5.is_trading_allowed():
                    time.sleep(1)
                    continue
                
                # Get current candle data
                candles = self.mt5.get_candle_data(2)
                if len(candles) < 2:
                    time.sleep(1)
                    continue
                
                current_candle = candles[-1]
                current_candle_time = current_candle['time']
                
                # Check if we have a new closed candle
                if self.is_new_candle(current_candle_time):
                    print(f"New candle: {current_candle_time}")
                    self.process_new_candle(current_candle)
                    self.state_manager.update_last_candle_time(current_candle_time)
                
                # Monitor existing trades
                self.monitor_trades()
                
                time.sleep(0.5)  # Check every 0.5 seconds
                
            except Exception as e:
                print(f"Error in trading loop: {e}")
                time.sleep(5)  # Wait before retrying
    
    def is_new_candle(self, current_candle_time: datetime) -> bool:
        """Check if this is a new candle"""
        last_time = self.state_manager.state.last_candle_time
        return last_time is None or current_candle_time > last_time
    
    def process_new_candle(self, candle: Dict):
        """Process logic for a new closed candle"""
        candle_time = candle['time']
        close_price = candle['close']
        
        # Check for pending re-entries
        self.check_pending_reentries(candle_time)
        
        # Check for grid entries
        self.check_grid_entries(candle_time, close_price)
        
        # Check for basket TP conditions
        self.check_basket_take_profits()
    
    def check_pending_reentries(self, candle_time: datetime):
        """Check and execute pending re-entries after TP"""
        for trade_type in [TradeType.BUY, TradeType.SELL]:
            if self.state_manager.is_pending_reentry(trade_type):
                # AI filter check
                if self.ai_filter:
                    if trade_type == TradeType.BUY and not self.ai_filter.should_allow_buy():
                        print(f"AI filter blocked BUY re-entry")
                        continue
                    elif trade_type == TradeType.SELL and not self.ai_filter.should_allow_sell():
                        print(f"AI filter blocked SELL re-entry")
                        continue
                
                # Open new trade
                tp_points = self.config.calculate_tp_points(self.config.lot_size)
                ticket = self.mt5.open_trade(
                    trade_type,
                    self.config.lot_size,
                    tp_points,
                    "REENTRY"
                )
                
                if ticket:
                    trade = TradeRecord(
                        ticket=ticket,
                        symbol=self.config.symbol,
                        type=trade_type,
                        lot_size=self.config.lot_size,
                        open_price=self.mt5.get_current_price()[1] if trade_type == TradeType.BUY else self.mt5.get_current_price()[0],
                        open_time=candle_time,
                        category=TradeCategory.INITIAL
                    )
                    self.state_manager.add_trade(trade)
                    print(f"Re-entry {trade_type.value} trade opened: {ticket}")
                
                # Clear pending flag
                self.state_manager.set_pending_reentry(trade_type, False)
    
    def check_grid_entries(self, candle_time: datetime, close_price: float):
        """Check for grid trade opportunities"""
        for trade_type in [TradeType.BUY, TradeType.SELL]:
            grid_trades = self.state_manager.get_grid_trades(trade_type)
            
            if len(grid_trades) >= self.config.max_grid_trades:
                continue
            
            # Find the furthest grid level
            if not grid_trades:
                # Check against initial trades
                initial_trades = self.state_manager.get_active_trades(trade_type, TradeCategory.INITIAL)
                if not initial_trades:
                    continue
                
                base_price = initial_trades[0].open_price
                grid_level = 1
            else:
                # Find the trade with highest grid level
                furthest_trade = max(grid_trades, key=lambda t: t.grid_level)
                base_price = furthest_trade.open_price
                grid_level = furthest_trade.grid_level + 1
            
            # Calculate grid entry price
            pip_value = self.config.get_pip_value()
            grid_distance = self.config.grid_pip_distance * pip_value
            
            if trade_type == TradeType.BUY:
                entry_price = base_price - grid_distance
                if close_price > entry_price:
                    continue  # Price hasn't reached grid level
            else:
                entry_price = base_price + grid_distance
                if close_price < entry_price:
                    continue  # Price hasn't reached grid level
            
            # AI filter check
            if self.ai_filter:
                if trade_type == TradeType.BUY and not self.ai_filter.should_allow_buy():
                    continue
                elif trade_type == TradeType.SELL and not self.ai_filter.should_allow_sell():
                    continue
            
            # Calculate lot size for this grid level
            lot_size = self.config.lot_size * (self.config.lot_multiplier ** (grid_level - 1))
            lot_size = round(lot_size, 2)
            
            # Open grid trade
            tp_points = self.config.calculate_tp_points(lot_size)
            ticket = self.mt5.open_trade(
                trade_type,
                lot_size,
                tp_points,
                f"GRID_L{grid_level}"
            )
            
            if ticket:
                trade = TradeRecord(
                    ticket=ticket,
                    symbol=self.config.symbol,
                    type=trade_type,
                    lot_size=lot_size,
                    open_price=entry_price,
                    open_time=candle_time,
                    category=TradeCategory.GRID,
                    grid_level=grid_level
                )
                self.state_manager.add_trade(trade)
                print(f"Grid {trade_type.value} trade opened at level {grid_level}: {ticket}")
    
    def check_basket_take_profits(self):
        """Check and execute basket take profits for grid trades"""
        for trade_type in [TradeType.BUY, TradeType.SELL]:
            grid_trades = self.state_manager.get_grid_trades(trade_type)
            
            if len(grid_trades) < 2:  # Need at least 2 trades for basket
                continue
            
            # Calculate total lots and floating profit
            total_lots = sum(trade.lot_size for trade in grid_trades)
            target_profit = total_lots * 100  # $1 per 0.01 lot
            
            # Get current profit from MT5
            mt5_trades = self.mt5.get_open_trades()
            grid_profit = 0
            
            for mt5_trade in mt5_trades:
                if mt5_trade['type'] == trade_type and "GRID" in mt5_trade['comment']:
                    grid_profit += mt5_trade['profit']
            
            # Check if basket TP is reached
            if grid_profit >= target_profit:
                print(f"Basket TP reached for {trade_type.value} grid: ${grid_profit:.2f} >= ${target_profit:.2f}")
                
                # Close all grid trades for this type
                closed_tickets = self.mt5.close_trades_by_type(trade_type, TradeCategory.GRID)
                
                # Update state
                for ticket in closed_tickets:
                    self.state_manager.remove_trade(ticket)
                
                print(f"Closed {len(closed_tickets)} grid {trade_type.value} trades")
    
    def monitor_trades(self):
        """Monitor existing trades for TP hits and other conditions"""
        mt5_trades = self.mt5.get_open_trades()
        
        for mt5_trade in mt5_trades:
            # Check if trade hit TP (closed by MT5)
            if mt5_trade['ticket'] not in [t.ticket for t in self.state_manager.state.active_trades]:
                continue  # Trade not in our state, skip
            
            # Check if trade was closed (profit indicates TP hit)
            if mt5_trade['profit'] >= self.config.take_profit_dollars * 0.95:  # 95% threshold
                # This is likely a TP hit
                self.handle_take_profit(mt5_trade)
    
    def handle_take_profit(self, mt5_trade: Dict):
        """Handle a trade that hit take profit"""
        ticket = mt5_trade['ticket']
        trade_type = mt5_trade['type']
        
        # Find the trade in our state
        state_trade = None
        for trade in self.state_manager.state.active_trades:
            if trade.ticket == ticket:
                state_trade = trade
                break
        
        if not state_trade:
            return
        
        print(f"Take profit hit for {trade_type.value} trade: {ticket}")
        
        # Remove from state
        self.state_manager.remove_trade(ticket)
        
        # Set pending re-entry if it was an initial trade
        if state_trade.category == TradeCategory.INITIAL:
            self.state_manager.set_pending_reentry(trade_type, True)
            print(f"Pending re-entry set for {trade_type.value}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current trading status"""
        mt5_trades = self.mt5.get_open_trades()
        
        total_profit = sum(trade['profit'] for trade in mt5_trades)
        buy_trades = [t for t in mt5_trades if t['type'] == TradeType.BUY]
        sell_trades = [t for t in mt5_trades if t['type'] == TradeType.SELL]
        
        status = {
            "connected": self.mt5.connected,
            "running": self.running,
            "total_trades": len(mt5_trades),
            "buy_trades": len(buy_trades),
            "sell_trades": len(sell_trades),
            "total_profit": total_profit,
            "initialized": self.state_manager.state.initialized,
            "pending_reentry_buy": self.state_manager.is_pending_reentry(TradeType.BUY),
            "pending_reentry_sell": self.state_manager.is_pending_reentry(TradeType.SELL),
            "grid_buy_trades": len(self.state_manager.get_grid_trades(TradeType.BUY)),
            "grid_sell_trades": len(self.state_manager.get_grid_trades(TradeType.SELL)),
        }
        
        if self.ai_filter:
            status["ai_analysis"] = self.ai_filter.get_market_analysis()
        
        return status

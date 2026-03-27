#!/usr/bin/env python3
"""
AI Trading Bot for MetaTrader 5
Production-grade automated trading system

Author: Senior Quantitative Developer
Version: 1.0.0
"""

import sys
import signal
import time
import argparse
from datetime import datetime
from config import TradingConfig
from trading_engine import TradingEngine

class TradingBot:
    """Main trading bot application"""
    
    def __init__(self, config_path: str = None):
        self.config = TradingConfig.from_file(config_path) if config_path else TradingConfig()
        self.engine = None
        self.running = False
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        print("\nShutdown signal received...")
        self.shutdown()
        sys.exit(0)
    
    def start(self, login: int = None, password: str = None, server: str = None):
        """Start the trading bot"""
        print("=" * 60)
        print("AI TRADING BOT FOR METATRADER 5")
        print("=" * 60)
        print(f"Symbol: {self.config.symbol}")
        print(f"Timeframe: {self.config.timeframe}")
        print(f"Lot Size: {self.config.lot_size}")
        print(f"Take Profit: ${self.config.take_profit_dollars}")
        print(f"Grid Distance: {self.config.grid_pip_distance} pips")
        print(f"Lot Multiplier: {self.config.lot_multiplier}")
        print(f"AI Filter: {'Enabled' if self.config.use_ai_filter else 'Disabled'}")
        print("=" * 60)
        
        # Set up signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        # Initialize trading engine
        self.engine = TradingEngine(self.config)
        
        if not self.engine.start():
            print("Failed to start trading engine")
            return False
        
        # Connect to MT5 with credentials if provided
        if login and password and server:
            if not self.engine.mt5.connect(login, password, server):
                print("Failed to connect with provided credentials")
                return False
        
        self.running = True
        print("Trading bot started successfully!")
        
        try:
            # Start the main trading loop
            self.engine.run_trading_loop()
        except KeyboardInterrupt:
            print("\nKeyboard interrupt received...")
        except Exception as e:
            print(f"Error in main loop: {e}")
        finally:
            self.shutdown()
        
        return True
    
    def shutdown(self):
        """Shutdown the trading bot"""
        if self.running:
            print("Shutting down trading bot...")
            self.running = False
            
            if self.engine:
                self.engine.stop()
            
            print("Trading bot shutdown complete")
    
    def show_status(self):
        """Show current trading status"""
        if not self.engine:
            print("Engine not initialized")
            return
        
        status = self.engine.get_status()
        
        print("\n" + "=" * 50)
        print("TRADING STATUS")
        print("=" * 50)
        print(f"Connected: {status['connected']}")
        print(f"Running: {status['running']}")
        print(f"Initialized: {status['initialized']}")
        print(f"Total Trades: {status['total_trades']}")
        print(f"Buy Trades: {status['buy_trades']}")
        print(f"Sell Trades: {status['sell_trades']}")
        print(f"Grid Buy Trades: {status['grid_buy_trades']}")
        print(f"Grid Sell Trades: {status['grid_sell_trades']}")
        print(f"Total Profit: ${status['total_profit']:.2f}")
        print(f"Pending Re-entry Buy: {status['pending_reentry_buy']}")
        print(f"Pending Re-entry Sell: {status['pending_reentry_sell']}")
        
        if 'ai_analysis' in status:
            ai = status['ai_analysis']
            print("\nAI Analysis:")
            print(f"  Trend: {ai['trend']}")
            print(f"  RSI Signal: {ai['rsi_signal']}")
            print(f"  RSI Value: {ai['rsi_value']:.2f}" if ai['rsi_value'] else "  RSI Value: N/A")
            print(f"  Volatility: {ai['volatility']:.2f}%" if ai['volatility'] else "  Volatility: N/A")
            print(f"  Buy Allowed: {ai['buy_allowed']}")
            print(f"  Sell Allowed: {ai['sell_allowed']}")
        
        print("=" * 50)

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='AI Trading Bot for MetaTrader 5')
    parser.add_argument('--config', type=str, help='Path to configuration file')
    parser.add_argument('--login', type=int, help='MT5 account login')
    parser.add_argument('--password', type=str, help='MT5 account password')
    parser.add_argument('--server', type=str, help='MT5 server name')
    parser.add_argument('--create-config', action='store_true', help='Create default configuration file')
    parser.add_argument('--status', action='store_true', help='Show current status')
    
    args = parser.parse_args()
    
    # Create default config if requested
    if args.create_config:
        config = TradingConfig()
        config.to_file("config.json")
        print("Default configuration created: config.json")
        return
    
    # Initialize bot
    bot = TradingBot(args.config)
    
    # Show status if requested
    if args.status:
        # Initialize engine just for status
        bot.engine = TradingEngine(bot.config)
        if bot.engine.mt5.connect():
            bot.show_status()
            bot.engine.stop()
        else:
            print("Failed to connect to MT5")
        return
    
    # Start the bot
    try:
        bot.start(args.login, args.password, args.server)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Quick launcher for the AI Trading Bot
Simplified interface for easy deployment
"""

import os
import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 10):
        print("❌ Python 3.10 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    return True

def check_dependencies():
    """Check if required packages are installed"""
    try:
        import MetaTrader5
        import numpy
        print("✅ All dependencies are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Run: pip install -r requirements.txt")
        return False

def check_mt5_connection():
    """Check if MT5 is available"""
    try:
        import MetaTrader5 as mt5
        if mt5.initialize():
            mt5.shutdown()
            print("✅ MetaTrader 5 is available")
            return True
        else:
            print("❌ MetaTrader 5 initialization failed")
            print("Make sure MT5 terminal is installed and running")
            return False
    except Exception as e:
        print(f"❌ MT5 connection error: {e}")
        return False

def create_default_config():
    """Create default configuration if it doesn't exist"""
    if not Path("config.json").exists():
        print("📝 Creating default configuration...")
        try:
            from config import TradingConfig
            config = TradingConfig()
            config.to_file("config.json")
            print("✅ Default configuration created: config.json")
            return True
        except Exception as e:
            print(f"❌ Failed to create config: {e}")
            return False
    else:
        print("✅ Configuration file exists")
        return True

def main():
    """Main launcher function"""
    print("🚀 AI Trading Bot Launcher")
    print("=" * 40)
    
    # Change to script directory
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    
    # System checks
    print("\n🔍 System Checks:")
    
    if not check_python_version():
        return False
    
    if not check_dependencies():
        return False
    
    if not check_mt5_connection():
        return False
    
    if not create_default_config():
        return False
    
    print("\n✅ All checks passed!")
    
    # Start the bot
    print("\n🎯 Starting AI Trading Bot...")
    print("Press Ctrl+C to stop the bot")
    print("-" * 40)
    
    try:
        # Import and start the main bot
        from main import TradingBot
        
        bot = TradingBot()
        success = bot.start()
        
        if success:
            print("\n🎉 Bot started successfully!")
        else:
            print("\n❌ Failed to start bot")
            return False
            
    except KeyboardInterrupt:
        print("\n\n⏹️  Bot stopped by user")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"❌ Launcher error: {e}")
        sys.exit(1)

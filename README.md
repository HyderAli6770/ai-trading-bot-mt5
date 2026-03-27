# AI Trading Bot for MetaTrader 5

A production-grade, fully automated AI trading bot for MetaTrader 5 (MT5) that implements a sophisticated grid trading strategy with AI-powered filtering.

## 🚀 Features

- **Automated Grid Trading**: Intelligent grid system with dynamic lot sizing
- **AI-Powered Filtering**: Technical analysis using EMA and RSI to filter trades
- **Basket Take Profit**: Smart profit management for grid positions
- **Risk Management**: Built-in safety features and trade limits
- **Persistent State**: Survives restarts and connection losses
- **Real-time Monitoring**: Live status and performance tracking

## 📋 Strategy Overview

### Initial Setup
- Opens exactly 2 trades: 1 BUY + 1 SELL (0.02 lots each, $2 TP)
- Trades are opened only when bot starts (no duplicates on restart)

### Re-entry Logic
- When any trade hits TP → Wait for current M1 candle to close
- After candle close → Open new trade in same direction
- Maintains constant market exposure

### Grid System
- Triggers when price moves 50 pips against open position
- Waits for candle close before opening grid trades
- Progressive lot sizing: New Lot = Previous Lot × 1.26
- Maximum 10 grid trades per side

### Basket Take Profit
- Monitors total profit of all grid trades
- Target: $1 profit per 0.01 total lots
- Closes all grid trades when target reached

### AI Filter (Optional)
- EMA trend analysis
- RSI overbought/oversold detection
- Volatility filtering
- Prevents trades in unfavorable conditions

## 🛠️ Installation

### Prerequisites
- Python 3.10 or higher
- MetaTrader 5 terminal installed
- MT5 trading account (demo or live)

### Setup Steps

1. **Clone/Download the bot files**
   ```bash
   # Extract all files to your desired directory
   cd "ai humanizer"
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure MT5**
   - Open MetaTrader 5 terminal
   - Go to Tools → Options → Expert Advisors
   - Enable "Allow algorithmic trading"
   - Enable "Allow DLL imports"

4. **Configure the bot**
   ```bash
   # Create default configuration
   python main.py --create-config
   
   # Edit config.json as needed
   ```

5. **Run the bot**
   ```bash
   # Basic usage (uses existing MT5 connection)
   python main.py
   
   # With specific account credentials
   python main.py --login YOUR_LOGIN --password YOUR_PASSWORD --server YOUR_SERVER
   
   # Check status
   python main.py --status
   ```

## ⚙️ Configuration

Edit `config.json` to customize the bot:

```json
{
    "symbol": "XAUUSD",           // Trading symbol
    "timeframe": "M1",             // Timeframe (M1, M5, M15, etc.)
    "lot_size": 0.02,              // Initial lot size
    "take_profit_dollars": 2.0,    // TP target in dollars
    "lot_multiplier": 1.26,        // Grid lot multiplier
    "grid_pip_distance": 50,       // Distance between grid levels (pips)
    "max_grid_trades": 10,         // Maximum grid trades per side
    "max_total_trades": 20,        // Maximum total trades
    "max_spread_points": 50,       // Maximum allowed spread
    "use_ai_filter": true,         // Enable/disable AI filtering
    "ema_period": 20,              // EMA period for trend analysis
    "rsi_period": 14,              // RSI period
    "rsi_overbought": 70,          // RSI overbought level
    "rsi_oversold": 30             // RSI oversold level
}
```

## 📊 Monitoring

### Real-time Status
```bash
python main.py --status
```

### Status Output
```
==================================================
TRADING STATUS
==================================================
Connected: True
Running: True
Initialized: True
Total Trades: 4
Buy Trades: 2
Sell Trades: 2
Grid Buy Trades: 1
Grid Sell Trades: 0
Total Profit: $15.50
Pending Re-entry Buy: False
Pending Re-entry Sell: True

AI Analysis:
  Trend: BULLISH
  RSI Signal: NEUTRAL
  RSI Value: 45.32
  Volatility: 1.25%
  Buy Allowed: True
  Sell Allowed: True
==================================================
```

## 🔧 Command Line Options

```bash
python main.py [OPTIONS]

Options:
  --config PATH       Path to configuration file
  --login INT         MT5 account login
  --password STR      MT5 account password
  --server STR        MT5 server name
  --create-config     Create default configuration file
  --status            Show current trading status
```

## 📁 File Structure

```
ai humanizer/
├── main.py              # Main application entry point
├── config.py            # Configuration management
├── state_manager.py     # Persistent state management
├── mt5_connector.py     # MT5 API wrapper
├── ai_filter.py         # AI-based trading filter
├── trading_engine.py    # Core trading logic
├── requirements.txt     # Python dependencies
├── config.json          # Configuration file
├── trading_state.json   # Persistent state (auto-generated)
└── README.md           # This file
```

## ⚠️ Risk Warning

- **Trading involves substantial risk of loss**
- Test extensively on demo accounts before live trading
- Monitor the bot regularly, especially during high volatility
- Use appropriate position sizing based on your account balance
- The bot is not responsible for trading losses

## 🔒 Safety Features

- **Connection monitoring**: Automatic reconnection on MT5 disconnects
- **Trade limits**: Maximum number of trades to prevent overexposure
- **Spread filtering**: Avoids trading during high spreads
- **State persistence**: Recovers from crashes and restarts
- **AI filtering**: Optional market condition filtering

## 🐛 Troubleshooting

### Common Issues

1. **MT5 Connection Failed**
   - Ensure MT5 terminal is running
   - Check if you're logged into your account
   - Verify "Allow algorithmic trading" is enabled

2. **Symbol Not Found**
   - Check if symbol is available in your MT5 broker
   - Ensure symbol is enabled in Market Watch

3. **High Spread Filter**
   - Increase `max_spread_points` in config
   - Check if market is open (weekends/holidays)

4. **Permission Errors**
   - Run Python as administrator
   - Check antivirus/firewall settings

### Debug Mode

Add print statements or use Python logging for detailed debugging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 📈 Performance Tips

1. **Low Latency**: Use VPS near your broker's server
2. **Stable Internet**: Ensure reliable internet connection
3. **Optimal Settings**: Adjust parameters for your trading style
4. **Regular Monitoring**: Check bot performance daily

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Review log files for error messages
3. Verify MT5 terminal configuration
4. Test with demo account first

---

**Disclaimer**: This software is for educational and research purposes. Past performance does not guarantee future results. Trade at your own risk.

# Installation Guide

## Quick Start (5 Minutes)

### 1. Extract Files
Extract all files to a folder (e.g., `C:\ai-trading-bot`)

### 2. Install Python
Download and install Python 3.10+ from https://www.python.org

### 3. Install Dependencies
Open Command Prompt in the folder and run:
```bash
pip install -r requirements.txt
```

### 4. Configure MT5
- Open MetaTrader 5
- Go to Tools → Options → Expert Advisors
- Enable "Allow algorithmic trading"
- Enable "Allow DLL imports"

### 5. Run the Bot
```bash
python run_bot.py
```

## Detailed Setup

### System Requirements
- Windows 10/11 (recommended)
- Python 3.10 or higher
- MetaTrader 5 terminal
- Stable internet connection
- MT5 trading account (demo recommended for testing)

### Step-by-Step Installation

#### 1. Python Installation
1. Visit https://www.python.org/downloads/
2. Download Python 3.10+ (64-bit recommended)
3. Run installer
4. ✅ Check "Add Python to PATH"
5. Click "Install Now"

#### 2. Verify Python Installation
Open Command Prompt and run:
```bash
python --version
```
Should show Python 3.10.x or higher

#### 3. Install Required Packages
```bash
cd "C:\ai-trading-bot"  # or your installation folder
pip install -r requirements.txt
```

#### 4. MetaTrader 5 Setup
1. Install MT5 if not already installed
2. Launch MT5 terminal
3. Login to your trading account
4. Go to Tools → Options
5. Navigate to Expert Advisors tab
6. Enable these options:
   - ✅ Allow algorithmic trading
   - ✅ Allow DLL imports
   - ✅ Confirm trade execution
7. Click OK

#### 5. Test MT5 Connection
Run this test command:
```bash
python -c "import MetaTrader5 as mt5; print('✅ MT5 Connection OK' if mt5.initialize() else '❌ MT5 Connection Failed')"
```

#### 6. Configure the Bot
Edit `config.json` if needed:
- `symbol`: Trading symbol (default: XAUUSD)
- `lot_size`: Initial lot size (default: 0.02)
- `take_profit_dollars`: TP target (default: $2)
- `use_ai_filter`: Enable/disable AI filtering (default: true)

#### 7. Launch the Bot
```bash
python run_bot.py
```

## Alternative Launch Methods

### Method 1: Direct Launch
```bash
python main.py
```

### Method 2: With Account Credentials
```bash
python main.py --login YOUR_LOGIN --password YOUR_PASSWORD --server YOUR_SERVER
```

### Method 3: Check Status
```bash
python main.py --status
```

## Verification

After installation, verify everything works:

1. **Python Check**: `python --version`
2. **Dependencies Check**: `pip list | findstr MetaTrader5`
3. **MT5 Check**: Run the test command above
4. **Bot Launch**: `python run_bot.py`

## Troubleshooting

### Common Issues

#### "Python is not recognized"
- Reinstall Python with "Add to PATH" enabled
- Or add Python to PATH manually

#### "MetaTrader5 module not found"
- Run: `pip install MetaTrader5`
- Ensure you're using correct Python installation

#### "MT5 initialization failed"
- Make sure MT5 terminal is running
- Check if you're logged into MT5
- Enable algorithmic trading in MT5 options

#### "Permission denied"
- Run Command Prompt as Administrator
- Check antivirus/firewall settings

#### "Symbol not found"
- Verify symbol exists in your MT5 broker
- Add symbol to Market Watch if needed

### Advanced Troubleshooting

#### Check Python Path
```bash
where python
```
Should point to your Python 3.10+ installation

#### Check MT5 Terminal Path
The bot should automatically find MT5. If not:
1. Find MT5 installation path
2. Add to Windows PATH if needed

#### Debug Mode
Enable detailed logging:
```bash
python run_bot.py > debug.log 2>&1
```

## Next Steps

1. **Test on Demo Account**: Always test with demo money first
2. **Monitor Performance**: Watch the bot for the first few hours
3. **Adjust Settings**: Modify config.json based on your preferences
4. **Regular Checks**: Monitor bot performance daily

## Support Resources

- README.md: Full documentation
- config.json: Configuration options
- run_bot.py: Launcher with system checks
- main.py: Main application

---

⚠️ **Important**: Test extensively on demo accounts before using real money. Trading involves substantial risk.

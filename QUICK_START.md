# AI-ATP Quick Start Guide

Get the AI-Driven Algorithmic Trading Platform running in **5 minutes**!

## Prerequisites

- Python 3.11+
- Docker Desktop (for PostgreSQL)
- Alpaca account (optional, for trade execution)

## Step 1: Install Dependencies

```bash
cd ai-atp
pip install -r requirements.txt
```

## Step 2: Start Services

### Option A: Docker Compose (Recommended)
```bash
# Start PostgreSQL, Redis, and monitoring stack
docker-compose up -d postgres redis

# Verify services are running
docker ps
```

### Option B: Local PostgreSQL
```bash
# If you have PostgreSQL installed locally
createdb ai_atp_db
```

## Step 3: Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your settings
nano .env
```

**Minimum required** (others have defaults):
```bash
# Database
DATABASE_URL=postgresql+asyncpg://ai_atp:changeme@localhost:5432/ai_atp_db

# JWT Secret (change this!)
JWT_SECRET_KEY=your-secret-key-change-me

# Alpaca (optional - for paper trading)
ALPACA_API_KEY=your_alpaca_paper_key
ALPACA_SECRET_KEY=your_alpaca_paper_secret
```

### Get Alpaca Keys (Free)
1. Sign up at https://alpaca.markets/
2. Navigate to Paper Trading section
3. Generate API keys
4. Add to `.env`

## Step 4: Initialize Database

```bash
# Run migrations
alembic upgrade head
```

You should see:
```
INFO  [alembic.runtime.migration] Running upgrade  -> 001_initial, Initial database schema
```

## Step 5: Start the API

```bash
uvicorn presentation.api.main:app --reload
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
🚀 Starting AI-ATP API...
```

## Step 6: Test the API

### Open Swagger UI
Navigate to: http://localhost:8000/api/docs

### 1. Register a User

**Endpoint**: `POST /api/auth/register`

```json
{
  "email": "trader@example.com",
  "password": "SecurePassword123!",
  "name": "Test Trader",
  "role": "portfolio_manager",
  "risk_tolerance": 0.7,
  "max_position_size": 50000
}
```

**Response**: User created successfully ✅

### 2. Login

**Endpoint**: `POST /api/auth/login`

**Form data**:
- `username`: trader@example.com
- `password`: SecurePassword123!

**Response**: Copy the `access_token`
```json
{
  "access_token": "eyJhbGci...",
  "refresh_token": "eyJhbGci...",
  "token_type": "bearer"
}
```

### 3. Authorize in Swagger

Click **"Authorize"** button at top of Swagger UI.

Enter: `Bearer YOUR_ACCESS_TOKEN`

Click **"Authorize"** then **"Close"**

### 4. Generate Your First Signal

**Endpoint**: `POST /api/signals/generate`

```json
{
  "symbol": "AAPL",
  "strategy": "sma",
  "fast_period": 10,
  "slow_period": 30,
  "confidence_threshold": 0.6
}
```

**Response**: AI-generated trading signal! 🎯
```json
{
  "id": "uuid",
  "symbol": "AAPL",
  "direction": "buy",
  "strength": "strong",
  "confidence": 0.87,
  "target_entry": "150.50",
  "target_exit": "155.02",
  "stop_loss": "147.49",
  "explanation": "BULLISH: Fast SMA (10d) crossed above Slow SMA (30d)...",
  "feature_importance": {
    "sma_10": 0.42,
    "sma_30": 0.38,
    "price_momentum": 0.15,
    "volume_trend": 0.05
  }
}
```

### 5. Backtest the Strategy

**Endpoint**: `POST /api/signals/backtest`

```json
{
  "symbol": "AAPL",
  "strategy": "sma",
  "fast_period": 10,
  "slow_period": 30,
  "initial_capital": 100000,
  "lookback_days": 365
}
```

**Response**: Historical performance metrics 📈
```json
{
  "symbol": "AAPL",
  "total_return": 0.23,
  "total_return_pct": 23.0,
  "num_trades": 12,
  "sharpe_ratio": 1.8,
  "trades": [...],
  "equity_curve": [...]
}
```

### 6. Create a Portfolio

**Endpoint**: `POST /api/portfolio/`

```json
{
  "name": "My Trading Portfolio",
  "initial_cash": 100000
}
```

### 7. Execute a Trade

**Endpoint**: `POST /api/trading/`

```json
{
  "symbol": "AAPL",
  "direction": "buy",
  "quantity": 100,
  "entry_price": 150.50,
  "stop_loss": 145.00,
  "take_profit": 160.00,
  "signal_id": "YOUR_SIGNAL_ID"
}
```

## Common Issues & Solutions

### Issue: Database connection fails
```
sqlalchemy.exc.OperationalError: could not connect to server
```

**Solution**:
1. Verify PostgreSQL is running: `docker ps`
2. Check DATABASE_URL in `.env`
3. Restart PostgreSQL: `docker-compose restart postgres`

### Issue: Import errors
```
ModuleNotFoundError: No module named 'xyz'
```

**Solution**:
```bash
pip install -r requirements.txt
```

### Issue: Alembic migration fails
```
alembic.util.exc.CommandError: Can't locate revision identified by 'xxx'
```

**Solution**:
```bash
# Reset database
docker-compose down -v
docker-compose up -d postgres
alembic upgrade head
```

### Issue: Signal generation fails
```
"Insufficient historical data for AAPL"
```

**Solution**:
- Symbol might be invalid
- Try different symbol: "MSFT", "TSLA", "GOOGL"
- Yahoo Finance might be rate-limiting (wait 1 minute)

## Using the Platform

### Generate Signals for Different Stocks

```bash
# Tech stocks
AAPL, MSFT, GOOGL, AMZN, META, NVDA, TSLA

# Finance
JPM, BAC, GS, MS

# Index ETFs
SPY, QQQ, IWM
```

### Adjust Strategy Parameters

**More Conservative** (slower signals):
```json
{
  "fast_period": 20,
  "slow_period": 50,
  "confidence_threshold": 0.8
}
```

**More Aggressive** (faster signals):
```json
{
  "fast_period": 5,
  "slow_period": 15,
  "confidence_threshold": 0.5
}
```

### Backtest Before Trading

**Always backtest your strategy first!**

```bash
POST /api/signals/backtest
{
  "symbol": "YOUR_SYMBOL",
  "strategy": "sma",
  "lookback_days": 365
}
```

Review:
- `total_return_pct`: Did it make money?
- `sharpe_ratio`: Risk-adjusted returns (>1.0 is good)
- `num_trades`: Frequency of trading
- `equity_curve`: Visualize performance over time

## Paper Trading with Alpaca

If you configured Alpaca keys:

### 1. Validate Your Account
```python
from infrastructure.execution.alpaca_adapter.alpaca_executor import AlpacaExecutor

executor = AlpacaExecutor()
account = await executor.get_account_info()
print(f"Buying Power: ${account['buying_power']}")
```

### 2. Execute Trades via API

The trading endpoint automatically uses Alpaca if configured:

```bash
POST /api/trading/
{
  "symbol": "AAPL",
  "direction": "buy",
  "quantity": 10,
  "entry_price": 150.50
}
```

Check trade status:
```bash
GET /api/trading/{trade_id}
```

### 3. Monitor Positions
```python
positions = await executor.get_positions()
for pos in positions:
    print(f"{pos['symbol']}: {pos['unrealized_pl']} P&L")
```

## Next Steps

1. **Explore API Documentation**: http://localhost:8000/api/docs
2. **Read Architecture Guide**: `docs/ARCHITECTURE.md`
3. **Review Phase Completion**: `PHASE_3_COMPLETE.md`
4. **Customize Strategies**: Modify `infrastructure/ai_models/strategies/`
5. **Add More Models**: Implement RSI, MACD, or ML models

## Development Workflow

### Run Tests
```bash
pytest tests/ -v
```

### Check Code Quality
```bash
# Formatting
black .

# Linting
ruff check .

# Type checking
mypy .
```

### Database Migrations

After modifying models:
```bash
alembic revision --autogenerate -m "Description"
alembic upgrade head
```

### View Logs
```bash
# API logs (console)
# Database logs
docker logs ai-atp-postgres-1

# All services
docker-compose logs -f
```

## Production Deployment

See `docs/ARCHITECTURE.md` for:
- Kubernetes deployment
- Scaling strategies
- Monitoring setup
- Security hardening

## Getting Help

- **API Errors**: Check Swagger UI error messages
- **Database Issues**: Review `docker logs`
- **Strategy Questions**: Read `PHASE_3_COMPLETE.md`
- **Architecture**: See `docs/ARCHITECTURE.md`

## Success! 🎉

You now have:
- ✅ Working API with authentication
- ✅ AI signal generation (SMA strategy)
- ✅ Backtesting capabilities
- ✅ Paper trading integration
- ✅ Portfolio management
- ✅ Complete trading infrastructure

**Happy Trading!** 📈

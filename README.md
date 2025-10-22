# AI-Driven Algorithmic Trading Platform (AI-ATP)

An intelligent algorithmic trading platform powered by AI, designed for retail traders and portfolio managers to generate, backtest, and execute trading strategies with real-time performance monitoring.

## 🎯 Overview

AI-ATP is a production-ready trading platform that combines artificial intelligence with modern financial technology to deliver:

- **AI-Powered Signal Generation**: Machine learning models analyze market data to generate trading signals
- **Strategy Backtesting**: Comprehensive historical performance analysis with detailed metrics
- **Real-Time Execution**: Paper trading integration with Alpaca broker
- **Portfolio Management**: Track positions, P&L, and portfolio performance
- **Risk Management**: Automated risk calculations and position sizing
- **Explainable AI (XAI)**: Transparency into AI decision-making process

## ✨ Features

### Core Capabilities
- ✅ **User Authentication**: JWT-based authentication with role-based access control
- ✅ **Trading Signals**: AI-generated buy/sell/hold signals with confidence scores
- ✅ **Backtesting Engine**: Test strategies against historical data with comprehensive metrics
- ✅ **Trade Management**: Create, monitor, and manage trades with real-time status updates
- ✅ **Portfolio Tracking**: Real-time portfolio valuation and performance metrics
- ✅ **WebSocket Updates**: Real-time notifications for signals, trades, and portfolio changes
- ✅ **Explainable AI**: Feature importance and reasoning transparency for all signals

### Technical Features
- 🏗️ **Clean Architecture**: Domain-driven design with clear separation of concerns
- 🔒 **Security**: JWT authentication, password hashing, role-based permissions
- 📊 **Comprehensive API**: RESTful endpoints with OpenAPI documentation
- 🔄 **Real-Time Updates**: WebSocket connections with multi-channel subscriptions
- 🧪 **Test Coverage**: ~64 integration tests covering all major workflows
- 📈 **Scalable Design**: PostgreSQL database with Alembic migrations

## 🛠️ Tech Stack

### Backend
- **Framework**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL with asyncpg
- **ORM**: SQLAlchemy 2.0 (async)
- **Migrations**: Alembic
- **Authentication**: JWT tokens with passlib
- **WebSocket**: Native FastAPI WebSocket support

### AI/ML
- **Data**: Yahoo Finance API (yfinance)
- **Strategy**: Simple Moving Average (SMA) Crossover
- **Analysis**: NumPy, pandas for technical indicators
- **XAI**: Feature importance and signal explanations

### Trading
- **Broker**: Alpaca Markets (paper trading)
- **Execution**: Real-time order management
- **Risk**: Automated position sizing and stop-loss management

### Testing
- **Framework**: pytest with pytest-asyncio
- **Coverage**: pytest-cov
- **Mocking**: unittest.mock for external dependencies

## 🚀 Getting Started

### Prerequisites

- Python 3.11 or higher
- PostgreSQL 14 or higher
- Alpaca Markets account (for paper trading)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/ai-atp.git
   cd ai-atp
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scriptsctivate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**

   Create a `.env` file in the root directory:
   ```env
   # Database
   DATABASE_URL=postgresql+asyncpg://ai_atp:changeme@localhost:5432/ai_atp_db
   TEST_DATABASE_URL=postgresql+asyncpg://ai_atp:changeme@localhost:5432/ai_atp_test_db

   # JWT
   SECRET_KEY=your-secret-key-here-change-in-production
   ALGORITHM=HS256
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   REFRESH_TOKEN_EXPIRE_DAYS=7

   # Alpaca (Paper Trading)
   ALPACA_API_KEY=your-alpaca-api-key
   ALPACA_SECRET_KEY=your-alpaca-secret-key
   ALPACA_BASE_URL=https://paper-api.alpaca.markets
   ```

5. **Set up database**
   ```bash
   # Create database
   createdb ai_atp_db
   createdb ai_atp_test_db

   # Run migrations
   alembic upgrade head
   ```

### Running the Application

**Development Server**
```bash
uvicorn presentation.api.main:app --reload --host 0.0.0.0 --port 8000
```

**Access the API**
- API: http://localhost:8000
- Interactive API Docs: http://localhost:8000/docs
- Alternative API Docs: http://localhost:8000/redoc

## 🧪 Testing

**Run all tests**
```bash
pytest tests/ -v
```

**Run with coverage**
```bash
pytest tests/ -v --cov=. --cov-report=html
```

**Test Coverage**
- ~64 comprehensive integration tests
- Authentication: 13 tests
- Signal Generation: 15 tests
- Trading: 16 tests
- WebSocket: 20 tests

See [TESTING_GUIDE.md](TESTING_GUIDE.md) for detailed testing documentation.

## 📡 API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login and get JWT tokens
- `POST /api/auth/refresh` - Refresh access token
- `GET /api/users/me` - Get current user profile

### Signals
- `POST /api/signals/generate` - Generate trading signal
- `POST /api/signals/backtest` - Backtest strategy
- `GET /api/signals/` - List signals with filters
- `GET /api/signals/{id}` - Get signal by ID
- `GET /api/signals/{id}/explain` - Get XAI explanation

### Trading
- `POST /api/trading/` - Create new trade
- `GET /api/trading/` - List trades with filters
- `GET /api/trading/{id}` - Get trade by ID
- `PATCH /api/trading/{id}/status` - Update trade status
- `DELETE /api/trading/{id}` - Delete pending trade

### Portfolio
- `GET /api/portfolio/` - Get user portfolio
- `GET /api/portfolio/performance` - Get performance metrics

### WebSocket
- `WS /api/ws/realtime` - Multi-channel real-time updates
- `WS /api/ws/signals` - Dedicated signals channel
- `WS /api/ws/trades` - Dedicated trades channel
- `WS /api/ws/portfolio` - Dedicated portfolio channel

## 📝 Documentation

- [TESTING_GUIDE.md](TESTING_GUIDE.md) - Comprehensive testing guide
- [PHASE_4_WEBSOCKET_COMPLETE.md](PHASE_4_WEBSOCKET_COMPLETE.md) - WebSocket implementation details
- [PRD.md](PRD.md) - Product Requirements Document

## 📄 License

This project is licensed under the MIT License.

---

**Built with ❤️ using FastAPI, SQLAlchemy, and AI**

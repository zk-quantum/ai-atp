# Getting Started with AI-ATP Development

## Quick Start (5 Minutes)

```bash
# 1. Clone and setup
git clone <repo-url>
cd ai-atp
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
# Edit .env with your API keys (Alpaca paper trading)

# 3. Start services
docker-compose up -d

# 4. Run tests
pytest tests/ -v

# 5. Start API
uvicorn presentation.api.main:app --reload
```

Visit http://localhost:8000/docs for API documentation.

## What We Built

### Phase 1 Complete ✅

**Core Architecture** (Wall Street-grade foundation):
- ✅ Hexagonal architecture with modular monolith
- ✅ Domain entities (User, Trade, Signal, Portfolio, MarketData)
- ✅ Repository interfaces (clean separation)
- ✅ External service ports (data, AI, execution)

**Infrastructure** (Production-ready setup):
- ✅ PostgreSQL + TimescaleDB (time-series optimized)
- ✅ Redis (caching and sessions)
- ✅ Kafka (data streaming)
- ✅ Prometheus + Grafana (monitoring)

**Sample Implementations**:
- ✅ Yahoo Finance adapter (free market data)
- ✅ Complete test suite examples
- ✅ Docker Compose orchestration

**Documentation** (Comprehensive):
- ✅ Setup guide (SETUP.md)
- ✅ Architecture documentation (ARCHITECTURE.md)
- ✅ Development workflow (Makefile)

## Next Steps: Phase 2 Implementation

### Priority 1: Core API (Week 1)

Create FastAPI application with authentication:

```python
# presentation/api/main.py
from fastapi import FastAPI, Depends
from presentation.api.routes import auth, trading, portfolio

app = FastAPI(title="AI-ATP", version="1.0.0")

app.include_router(auth.router)
app.include_router(trading.router)
app.include_router(portfolio.router)
```

**Tasks**:
- [ ] User authentication (JWT tokens)
- [ ] Trading endpoints (create/cancel trades)
- [ ] Portfolio endpoints (view positions)
- [ ] WebSocket for real-time updates

### Priority 2: Database Layer (Week 1)

Implement PostgreSQL repositories:

```python
# infrastructure/persistence/postgresql/user_repository.py
class PostgresUserRepository(IUserRepository):
    async def find_by_id(self, user_id: str) -> Optional[User]:
        # Implementation using asyncpg
        pass
```

**Tasks**:
- [ ] Database migrations (Alembic)
- [ ] User repository implementation
- [ ] Trade repository implementation
- [ ] Portfolio repository implementation
- [ ] Signal repository implementation

### Priority 3: Basic AI Model (Week 2)

Simple moving average crossover strategy:

```python
# infrastructure/ai_engine/models/sma_strategy.py
class SMAStrategy(ISignalGenerator):
    async def generate_signal(
        self, symbol: str, market_data: List[MarketData]
    ) -> Signal:
        # Calculate SMA(20) and SMA(50)
        # Generate signal on crossover
        pass
```

**Tasks**:
- [ ] Simple moving average model
- [ ] Backtesting framework
- [ ] Model versioning
- [ ] Signal generation pipeline

### Priority 4: Execution Layer (Week 2)

Alpaca paper trading integration:

```python
# infrastructure/execution/alpaca_adapter/alpaca_executor.py
class AlpacaOrderExecutor(IOrderExecutor):
    async def submit_order(self, trade: Trade) -> Trade:
        # Submit to Alpaca paper trading
        pass
```

**Tasks**:
- [ ] Alpaca API integration
- [ ] Order management system
- [ ] Risk controls (position limits, VaR)
- [ ] Paper trading mode

## Architecture Decisions Made

Based on optimization framework analysis:

| Decision | Choice | Score | Rationale |
|----------|--------|-------|-----------|
| **Core Language** | Python + TypeScript | 0.7775 | Team capability + ML ecosystem |
| **Architecture** | Modular Monolith | 0.8075 | Small team, faster development |
| **Database** | PostgreSQL + TimescaleDB | 0.915 | Time-series optimization |
| **Deployment** | Docker Compose → K8s | - | Progressive scaling |

Alternative considered:
- ❌ OCaml core: 0.708 (lower team capability fit)
- ❌ Microservices: 0.6075 (33% worse for small team)

See `docs/ARCHITECTURE.md` for detailed analysis.

## Project Structure Overview

```
ai-atp/
├── core/                   # ⭐ Business logic (framework-agnostic)
│   ├── domain/            # Entities, value objects
│   ├── use_cases/         # Application services
│   └── ports/             # Interface definitions
│
├── infrastructure/         # ⚙️  External adapters
│   ├── data_ingestion/    # Market data providers
│   ├── ai_engine/         # ML models
│   ├── execution/         # Trade execution
│   └── persistence/       # Databases
│
├── presentation/          # 🎨 User interfaces
│   ├── api/              # REST API (FastAPI)
│   └── web_dashboard/    # React SPA
│
├── security/              # 🔒 Auth, compliance, audit
├── monitoring/            # 📊 Metrics, logging
├── tests/                 # ✅ Comprehensive tests
└── docs/                  # 📚 Documentation
```

## Development Workflow

### Daily Development Loop

```bash
# Morning: Start services
make docker-up

# Activate environment
source venv/bin/activate

# Run tests continuously
pytest tests/ -v --watch

# In another terminal: Run API with hot reload
make run-dev
```

### Before Committing

```bash
# Format code
make format

# Run all checks
make check  # lint + type-check + test

# If all pass, commit
git commit -m "feat: implement user authentication"
```

## Key Implementation Patterns

### 1. Hexagonal Architecture (Ports & Adapters)

```python
# Core defines interface (port)
class IUserRepository(ABC):
    async def find_by_id(self, user_id: str) -> Optional[User]:
        pass

# Infrastructure implements (adapter)
class PostgresUserRepository(IUserRepository):
    async def find_by_id(self, user_id: str) -> Optional[User]:
        # PostgreSQL implementation
        pass
```

### 2. Dependency Injection

```python
# Use case depends on abstractions
class CreateTradeUseCase:
    def __init__(
        self,
        trade_repo: ITradeRepository,  # Interface, not implementation
        executor: IOrderExecutor
    ):
        self.trade_repo = trade_repo
        self.executor = executor
```

### 3. Entity-First Design

```python
# Rich domain entities with business logic
class Portfolio:
    def add_position(self, symbol: str, quantity: Decimal, price: Decimal):
        # Business logic in entity, not service layer
        pass
```

## Performance Targets

| Metric | Target | Current | Status |
|--------|--------|---------|--------|
| API Response (p95) | <100ms | - | 🔜 To measure |
| Model Inference | <100ms | - | 🔜 To implement |
| Trade Execution | <1ms | - | 🔜 To implement |
| Test Coverage | >90% | 0% | 🔜 To build |
| Uptime | 99.99% | - | 🔜 Production |

## Resources

### Documentation
- 📖 [Setup Guide](SETUP.md)
- 🏗️  [Architecture](ARCHITECTURE.md)
- 🎯 [PRD (Original Requirements)](../README.md)

### External APIs
- [Alpaca API Docs](https://alpaca.markets/docs/)
- [Yahoo Finance](https://github.com/ranaroussi/yfinance)
- [PyTorch Tutorials](https://pytorch.org/tutorials/)

### Learning Resources
- [Clean Architecture](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)
- [Domain-Driven Design](https://martinfowler.com/bliki/DomainDrivenDesign.html)
- [Quantitative Trading](https://www.quantstart.com/)

## Getting Help

1. Check documentation in `docs/`
2. Review test files for usage examples
3. Explore adapter implementations
4. Ask in team channels

## Success Metrics

**Phase 1 (Complete)**:
- ✅ Architecture foundation designed
- ✅ Core entities implemented
- ✅ Sample adapter working
- ✅ Tests passing

**Phase 2 (Next 4 weeks)**:
- [ ] API responding to requests
- [ ] Data flowing from Yahoo Finance to DB
- [ ] Simple AI model generating signals
- [ ] Paper trades executing on Alpaca
- [ ] >80% test coverage

**Phase 3 (Weeks 5-8)**:
- [ ] Live paper trading for 1 month
- [ ] Positive Sharpe ratio in backtests
- [ ] Dashboard showing real-time data
- [ ] Full compliance documentation

Let's build something amazing! 🚀

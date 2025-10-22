# AI-ATP Architecture Documentation

## System Overview

AI-ATP follows **Hexagonal Architecture** (Ports & Adapters) with a **Modular Monolith** deployment pattern. This provides:
- Clear separation of concerns
- Easy testing and mocking
- Future microservices extraction if needed
- Framework independence

## Architecture Decisions

### Decision Log

| Decision | Choice | Rationale | U(S) Score |
|----------|--------|-----------|------------|
| Core Language | Python + TypeScript | Team capability, ML ecosystem | 0.7775 |
| Architecture | Modular Monolith | Small team, simpler ops | 0.8075 |
| Database | PostgreSQL + TimescaleDB | Time-series optimization | 0.915 |
| Deployment | Docker Compose → K8s | Progressive scaling | - |

See `docs/architecture_optimization_framework.md` for detailed scoring methodology.

## Layers

### 1. Core (Business Logic)

**Location**: `core/`

**Purpose**: Framework-agnostic business logic

**Rules**:
- ✅ No external dependencies (except Python stdlib)
- ✅ Only depends on interfaces (ports)
- ✅ Pure business logic only
- ❌ No web frameworks, databases, or external APIs

**Components**:
```
core/
├── domain/
│   ├── entities/          # Business objects (User, Trade, Signal, Portfolio)
│   └── interfaces/        # Repository contracts
├── use_cases/             # Application services
│   ├── trading/          # Trading workflows
│   ├── risk_management/  # Risk calculations
│   └── portfolio/        # Portfolio management
└── ports/                 # External service interfaces
    ├── data_providers/   # Market data contracts
    ├── ai_models/        # ML model contracts
    └── execution/        # Trade execution contracts
```

### 2. Infrastructure (Adapters)

**Location**: `infrastructure/`

**Purpose**: Implement core interfaces with external dependencies

**Rules**:
- ✅ Implements port interfaces from core
- ✅ Contains all external dependencies
- ✅ Swappable implementations (e.g., PostgreSQL → MongoDB)
- ❌ Business logic belongs in core, not here

**Components**:
```
infrastructure/
├── data_ingestion/
│   ├── yahoo_adapter/      # Yahoo Finance (free)
│   ├── alpaca_adapter/     # Alpaca market data
│   └── stream_processor/   # Kafka consumer
│
├── ai_engine/
│   ├── models/            # PyTorch model implementations
│   ├── training/          # Training pipelines
│   ├── inference/         # Inference engine
│   └── moe_router/        # Mixture-of-Experts routing
│
├── execution/
│   ├── alpaca_adapter/    # Alpaca execution
│   ├── ccxt_adapter/      # Multi-exchange (crypto)
│   └── order_management/  # Order lifecycle
│
└── persistence/
    ├── postgresql/        # User, trade repositories
    ├── timescaledb/       # Market data time-series
    └── redis/             # Caching and sessions
```

### 3. Presentation (User Interfaces)

**Location**: `presentation/`

**Purpose**: User-facing APIs and interfaces

**Components**:
```
presentation/
├── api/                   # REST API (FastAPI)
│   ├── routes/           # Endpoint definitions
│   ├── middleware/       # Auth, CORS, rate limiting
│   └── validators/       # Request validation
│
└── web_dashboard/         # React SPA
    ├── components/       # UI components
    ├── pages/            # Page layouts
    └── state/            # Redux/Context state
```

### 4. Cross-Cutting Concerns

**Security**: Authentication, authorization, audit logging
**Monitoring**: Metrics (Prometheus), logging (structlog), alerting
**Testing**: Unit, integration, E2E test suites

## Data Flow

### Trading Signal Generation Flow

```
1. Market Data Ingestion
   Yahoo/Alpaca API → Kafka → TimescaleDB
                             ↓
2. Signal Generation
   Market Data → AI Model → Signal Entity
                            ↓
3. Risk Assessment
   Signal + Portfolio → Risk Analyzer → Risk Score
                                       ↓
4. Trade Decision
   If risk < threshold → Create Trade Entity
                        ↓
5. Execution
   Trade → Order Executor → Alpaca/Exchange
                           ↓
6. Update Portfolio
   Filled Trade → Portfolio Manager → Update Positions
```

### Dependency Direction

```
Presentation Layer
       ↓ (depends on)
    Core Layer  ← (implements interfaces)
       ↓                ↑
    Ports          Infrastructure
                   (adapters)
```

**Key Rule**: Dependencies point INWARD. Core never depends on infrastructure.

## Key Patterns

### 1. Repository Pattern

```python
# Core defines interface
class IUserRepository(ABC):
    async def find_by_id(self, user_id: str) -> Optional[User]:
        pass

# Infrastructure implements
class PostgresUserRepository(IUserRepository):
    async def find_by_id(self, user_id: str) -> Optional[User]:
        # PostgreSQL implementation
        pass
```

### 2. Dependency Injection

```python
# Use case depends on interface (port)
class CreateTradeUseCase:
    def __init__(
        self,
        trade_repo: ITradeRepository,  # Interface
        executor: IOrderExecutor       # Interface
    ):
        self.trade_repo = trade_repo
        self.executor = executor

# Runtime: inject concrete implementations
use_case = CreateTradeUseCase(
    trade_repo=PostgresTradeRepository(),  # Adapter
    executor=AlpacaOrderExecutor()         # Adapter
)
```

### 3. Adapter Pattern

```python
# Core port
class IMarketDataProvider(ABC):
    async def get_realtime_quote(self, symbol: str) -> MarketData:
        pass

# Multiple adapters
class YahooFinanceAdapter(IMarketDataProvider):
    async def get_realtime_quote(self, symbol: str) -> MarketData:
        # Yahoo Finance API call
        pass

class AlpacaDataAdapter(IMarketDataProvider):
    async def get_realtime_quote(self, symbol: str) -> MarketData:
        # Alpaca API call
        pass
```

## Testing Strategy

### Test Pyramid

```
      E2E Tests (5%)
         ↑
    Integration Tests (20%)
         ↑
    Unit Tests (75%)
```

### Test Categories

**Unit Tests** (`tests/unit/`):
- Test domain entities in isolation
- Mock all external dependencies
- Target: 90%+ coverage

**Integration Tests** (`tests/integration/`):
- Test adapters with real services (Docker)
- Test database repositories
- Test API endpoints

**E2E Tests** (`tests/e2e/`):
- Full workflow tests (signal → trade → execution)
- Paper trading validation
- Target: Critical paths only

## Performance Targets

| Metric | Target | Measurement |
|--------|--------|-------------|
| API Response | <100ms p95 | Prometheus |
| Model Inference | <100ms | Timing decorator |
| Trade Execution | <1ms (HFT) | Exchange timestamps |
| Database Query | <50ms | Query logging |
| System Uptime | 99.99% | Grafana |

## Security Architecture

### Authentication Flow
```
User → FastAPI → JWT Validation → User Context
                        ↓
                  Permission Check
                        ↓
                  Execute Use Case
```

### Audit Trail
- All trades logged to immutable audit table
- User actions logged with timestamps
- API requests logged for compliance
- Daily audit reports generated

### Data Protection
- Passwords: bcrypt hashing
- Secrets: Environment variables + encryption at rest
- API Keys: Encrypted in database
- Communications: TLS 1.3

## Scalability Strategy

### Current (Phase 1-3): Modular Monolith
- Single deployment
- Shared database
- Vertical scaling (bigger servers)

### Future (Phase 5+): Selective Extraction
Extract hot paths to microservices:
1. **Execution Service**: Sub-millisecond latency required
2. **AI Engine**: Heavy compute, GPU clusters
3. **Data Ingestion**: High throughput streaming

Keep cold paths in monolith (user management, reporting).

## Monitoring & Observability

### Metrics (Prometheus)
- Request rates and latencies
- Trade execution metrics
- Model inference times
- Error rates

### Logging (structlog)
- Structured JSON logs
- Request tracing
- Error tracking
- Audit events

### Dashboards (Grafana)
- System health overview
- Trading performance
- Risk metrics
- Portfolio analytics

## Deployment

### Development
```bash
docker-compose up  # All services locally
python run.py      # FastAPI with hot reload
```

### Production
```bash
# Kubernetes deployment (Phase 5)
kubectl apply -f k8s/
```

## Next Steps

1. **Phase 1**: Implement core adapters (database, data ingestion)
2. **Phase 2**: Build AI engine infrastructure
3. **Phase 3**: Implement execution layer
4. **Phase 4**: Build dashboard
5. **Phase 5**: Production hardening

See `docs/ROADMAP.md` for detailed timeline.

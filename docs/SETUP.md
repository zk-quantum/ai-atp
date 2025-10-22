# AI-ATP Development Environment Setup

## Prerequisites

### Required Software
- **Python 3.11+** (3.12 recommended)
- **Docker & Docker Compose** (for databases and services)
- **Git**
- **Make** (optional, for convenience commands)

### Optional
- **NVIDIA GPU** with CUDA 12.1+ (for model training)
- **Alpaca Paper Trading Account** (free)
- **Bloomberg Terminal** (enterprise only)

## Quick Start

### 1. Clone and Setup

```bash
# Clone repository
git clone <repository-url>
cd ai-atp

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
make install  # or: pip install -r requirements.txt

# Setup project (creates .env and directories)
make setup
```

### 2. Configure Environment

Edit `.env` file with your credentials:

```bash
# Required: Update these
SECRET_KEY=your-secret-key-min-32-chars-long
POSTGRES_PASSWORD=secure_password_here
REDIS_PASSWORD=secure_password_here

# Trading APIs (Paper trading - safe for development)
ALPACA_API_KEY=your_alpaca_paper_api_key
ALPACA_SECRET_KEY=your_alpaca_paper_secret_key
```

**Get Alpaca Paper Trading Keys** (Free):
1. Sign up at https://alpaca.markets
2. Go to Paper Trading section
3. Generate API keys

### 3. Start Services

```bash
# Start PostgreSQL, Redis, Kafka, Prometheus, Grafana
make docker-up

# Wait ~30 seconds for services to initialize
# Check status: docker-compose ps
```

### 4. Initialize Database

```bash
# Run migrations
make migrate

# Optional: Seed with sample data
python scripts/seed_data.py
```

### 5. Verify Installation

```bash
# Run tests
make test

# Start API server
make run-api
```

Visit http://localhost:8000/docs for API documentation (Swagger UI).

## Project Structure

```
ai-atp/
├── core/                    # Business logic (domain-driven design)
│   ├── domain/             # Entities, value objects
│   ├── use_cases/          # Application logic
│   └── ports/              # Interface definitions
│
├── infrastructure/          # External adapters
│   ├── data_ingestion/     # Market data adapters
│   ├── ai_engine/          # ML models and training
│   ├── execution/          # Trade execution adapters
│   └── persistence/        # Database implementations
│
├── presentation/            # User interfaces
│   ├── api/                # REST API
│   └── web_dashboard/      # React dashboard
│
├── security/               # Authentication, audit, compliance
├── monitoring/             # Metrics, logging, alerting
├── tests/                  # Comprehensive test suite
└── docs/                   # Documentation
```

## Development Workflow

### Daily Development

```bash
# Start services
make docker-up

# Activate virtual environment
source venv/bin/activate

# Run API with auto-reload
make run-dev

# In another terminal: run tests
make test
```

### Code Quality

```bash
# Format code
make format

# Run linting
make lint

# Type checking
make type-check

# Run all checks
make check
```

### Database Management

```bash
# Create new migration
make migrate-create

# Apply migrations
make migrate

# Rollback last migration
make migrate-rollback
```

## Testing

### Run All Tests
```bash
make test
```

### Test Categories
```bash
make test-unit          # Unit tests (fast)
make test-integration   # Integration tests (slower)
make test-e2e          # End-to-end tests (slowest)
```

### Coverage Report
```bash
pytest --cov=core --cov=infrastructure --cov-report=html
# Open htmlcov/index.html in browser
```

## Services Overview

| Service | URL | Purpose |
|---------|-----|---------|
| API | http://localhost:8000 | REST API + Swagger docs |
| PostgreSQL | localhost:5432 | Primary database |
| Redis | localhost:6379 | Caching and sessions |
| Kafka | localhost:9092 | Data streaming |
| Prometheus | http://localhost:9090 | Metrics collection |
| Grafana | http://localhost:3001 | Dashboards (admin/admin) |

## Common Issues

### Port Already in Use
```bash
# Check what's using port 5432
lsof -i :5432  # Linux/Mac
netstat -ano | findstr :5432  # Windows

# Either kill the process or change port in .env
```

### Database Connection Failed
```bash
# Check if PostgreSQL is running
docker ps | grep postgres

# Check logs
docker logs ai-atp-postgres

# Restart services
make docker-restart
```

### Permission Denied (Docker)
```bash
# Add user to docker group (Linux)
sudo usermod -aG docker $USER
# Logout and login again
```

## Next Steps

1. **Read Architecture Documentation**: `docs/ARCHITECTURE.md`
2. **Review Domain Entities**: Start with `core/domain/entities/`
3. **Explore API**: http://localhost:8000/docs
4. **Run Sample Backtests**: `python examples/simple_backtest.py`
5. **Deploy Paper Trading Bot**: `python examples/paper_trading.py`

## Getting Help

- **Documentation**: `docs/`
- **API Reference**: http://localhost:8000/docs
- **Issues**: GitHub Issues
- **Team Chat**: [Your team communication channel]

## Production Deployment

See `docs/DEPLOYMENT.md` for production deployment guide (Phase 5).

**WARNING**: Never commit `.env` file or API keys to version control!

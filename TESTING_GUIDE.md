# AI-ATP Testing Guide

Comprehensive guide for running and understanding the integration test suite for the AI-Driven Algorithmic Trading Platform.

## Table of Contents

1. [Test Overview](#test-overview)
2. [Prerequisites](#prerequisites)
3. [Running Tests](#running-tests)
4. [Test Categories](#test-categories)
5. [Test Coverage](#test-coverage)
6. [Writing New Tests](#writing-new-tests)
7. [Troubleshooting](#troubleshooting)

## Test Overview

The AI-ATP test suite provides comprehensive integration testing across all platform components:

- **Authentication**: User registration, login, token management
- **Signal Generation**: AI model signal generation, backtesting, XAI
- **Trading**: Trade creation, execution, status updates
- **WebSocket**: Real-time updates, channel subscriptions, broadcasting
- **Portfolio**: Portfolio management and tracking

**Total Test Files**: 4 integration test modules
**Test Framework**: pytest with FastAPI TestClient
**Database**: Isolated test database with automatic setup/teardown

## Prerequisites

### 1. Install Test Dependencies

```bash
pip install pytest pytest-asyncio pytest-cov httpx
```

### 2. Set Up Test Database

Create a separate test database to avoid affecting development data:

```bash
# PostgreSQL
createdb ai_atp_test_db

# Or using psql
psql -U postgres
CREATE DATABASE ai_atp_test_db;
\q
```

### 3. Configure Test Environment

Set the test database URL in your environment:

```bash
# .env or environment
export TEST_DATABASE_URL="postgresql+asyncpg://ai_atp:changeme@localhost:5432/ai_atp_test_db"
```

**Note**: The test suite automatically creates and drops all tables for each test, ensuring complete isolation.

## Running Tests

### Run All Tests

```bash
# Run entire test suite with verbose output
pytest tests/ -v

# Run with coverage report
pytest tests/ -v --cov=. --cov-report=html
```

### Run Specific Test Categories

```bash
# Run only authentication tests
pytest tests/test_auth_integration.py -v

# Run only signal generation tests
pytest tests/test_signals_integration.py -v

# Run only trading tests
pytest tests/test_trading_integration.py -v

# Run only WebSocket tests
pytest tests/test_websocket_integration.py -v
```

### Run Specific Test Classes

```bash
# Run authentication flow tests
pytest tests/test_auth_integration.py::TestAuthenticationFlow -v

# Run signal generation flow tests
pytest tests/test_signals_integration.py::TestSignalGenerationFlow -v

# Run WebSocket connection tests
pytest tests/test_websocket_integration.py::TestWebSocketConnection -v
```

### Run Specific Test Functions

```bash
# Run single test function
pytest tests/test_auth_integration.py::TestAuthenticationFlow::test_user_registration_success -v

# Run specific WebSocket test
pytest tests/test_websocket_integration.py::TestWebSocketConnection::test_websocket_connection_with_valid_token -v
```

### Using Test Markers

```bash
# Run only integration tests
pytest -m integration -v

# Run only WebSocket tests
pytest -m websocket -v

# Run only auth tests
pytest -m auth -v

# Exclude slow tests
pytest -m "not slow" -v
```

### Parallel Execution (Optional)

For faster test execution across multiple CPU cores:

```bash
# Install pytest-xdist
pip install pytest-xdist

# Run tests in parallel
pytest tests/ -v -n auto
```

## Test Categories

### 1. Authentication Tests (`test_auth_integration.py`)

**Location**: `tests/test_auth_integration.py`

**Test Coverage**:
- User registration (success, duplicate email, weak password)
- User login (success, invalid credentials)
- JWT token generation and validation
- Token refresh
- Protected endpoint access
- Complete authentication flow

**Key Test Classes**:
```python
TestAuthenticationFlow
  ├── test_user_registration_success
  ├── test_user_registration_duplicate_email
  ├── test_login_success
  ├── test_get_current_user
  ├── test_refresh_token_success
  └── test_complete_auth_flow
```

**Example Usage**:
```bash
# Run all auth tests
pytest tests/test_auth_integration.py -v

# Run specific auth workflow
pytest tests/test_auth_integration.py::TestAuthenticationFlow::test_complete_auth_flow -v
```

### 2. Signal Generation Tests (`test_signals_integration.py`)

**Location**: `tests/test_signals_integration.py`

**Test Coverage**:
- Signal generation with SMA strategy
- Backtesting historical performance
- Signal persistence and retrieval
- XAI (Explainable AI) features
- Signal strength classification
- Filtering and pagination

**Key Test Classes**:
```python
TestSignalGenerationFlow
  ├── test_generate_signal_success
  ├── test_backtest_strategy_success
  ├── test_list_signals
  ├── test_get_signal_by_id
  └── test_explain_signal

TestSignalStrengthClassification
  └── test_signal_strength_very_strong

TestSignalPersistence
  └── test_signal_saved_to_database
```

**Example Usage**:
```bash
# Run all signal tests
pytest tests/test_signals_integration.py -v

# Test signal generation
pytest tests/test_signals_integration.py::TestSignalGenerationFlow::test_generate_signal_success -v
```

### 3. Trading Tests (`test_trading_integration.py`)

**Location**: `tests/test_trading_integration.py`

**Test Coverage**:
- Trade creation and validation
- Trade status updates
- Risk management calculations
- Signal-trade integration
- Trade filtering and retrieval
- Position size validation

**Key Test Classes**:
```python
TestTradingWorkflow
  ├── test_create_trade_success
  ├── test_list_user_trades
  ├── test_update_trade_status
  └── test_delete_pending_trade

TestTradeRiskManagement
  ├── test_risk_score_calculation
  ├── test_max_loss_calculation_buy
  └── test_max_loss_calculation_sell

TestSignalTradingIntegration
  └── test_create_trade_from_signal
```

**Example Usage**:
```bash
# Run all trading tests
pytest tests/test_trading_integration.py -v

# Test risk management
pytest tests/test_trading_integration.py::TestTradeRiskManagement -v
```

### 4. WebSocket Tests (`test_websocket_integration.py`)

**Location**: `tests/test_websocket_integration.py`

**Test Coverage**:
- WebSocket connection lifecycle
- JWT authentication over WebSocket
- Channel subscription/unsubscription
- Multi-channel subscriptions
- Dedicated channel endpoints
- Ping/pong heartbeat
- Message format validation
- Error handling

**Key Test Classes**:
```python
TestWebSocketConnection
  ├── test_websocket_connection_with_valid_token
  ├── test_websocket_connection_invalid_token
  └── test_websocket_ping_pong

TestWebSocketChannelSubscription
  ├── test_subscribe_to_signals_channel
  ├── test_multiple_channel_subscriptions
  └── test_unsubscribe_from_channel

TestDedicatedWebSocketEndpoints
  ├── test_signals_websocket_auto_subscribe
  ├── test_trades_websocket_auto_subscribe
  └── test_portfolio_websocket_auto_subscribe

TestWebSocketStatistics
  └── test_websocket_stats_endpoint
```

**Example Usage**:
```bash
# Run all WebSocket tests
pytest tests/test_websocket_integration.py -v

# Test connection lifecycle
pytest tests/test_websocket_integration.py::TestWebSocketConnection -v
```

## Test Coverage

### Viewing Coverage Reports

After running tests with coverage:

```bash
# Generate HTML coverage report
pytest tests/ --cov=. --cov-report=html

# Open coverage report (creates htmlcov/index.html)
# Linux/Mac
open htmlcov/index.html

# Windows
start htmlcov/index.html
```

### Coverage Targets

- **Overall**: >80% code coverage
- **Core Domain**: >90% coverage
- **API Routes**: >85% coverage
- **WebSocket**: >75% coverage
- **Infrastructure**: >70% coverage

### Excluded from Coverage

- Migration files (`alembic/versions/`)
- Test files (`tests/`)
- Virtual environments
- Third-party libraries

## Test Fixtures

### Available Fixtures (in `conftest.py`)

**Database Fixtures**:
- `db_session`: Fresh database session with automatic cleanup
- `override_get_db`: Overrides main app database dependency

**Client Fixtures**:
- `client`: Synchronous test client for HTTP requests
- `async_client`: Asynchronous test client for WebSocket

**Authentication Fixtures**:
- `test_user`: Pre-created test user with known credentials
- `auth_headers`: Valid JWT authorization headers

**Domain Fixtures**:
- `test_portfolio`: Pre-created portfolio for test user
- `test_signal`: Pre-created trading signal

### Using Fixtures

```python
def test_example(client: TestClient, auth_headers):
    """Example test using client and auth fixtures"""
    response = client.get("/api/users/me", headers=auth_headers)
    assert response.status_code == 200

async def test_async_example(async_client: AsyncClient, test_user):
    """Example async test using async client"""
    response = await async_client.get(f"/api/users/{test_user.id}")
    assert response.status_code == 200
```

## Writing New Tests

### Test Structure

Follow this pattern for new integration tests:

```python
"""Integration Tests for [Component Name]"""

import pytest
from fastapi.testclient import TestClient


class Test[ComponentName]Workflow:
    """Test complete [component] workflows"""

    def test_[specific_scenario](self, client: TestClient, auth_headers):
        """Test [specific scenario description]"""
        # Arrange: Set up test data
        test_data = {"key": "value"}

        # Act: Execute the operation
        response = client.post(
            "/api/endpoint",
            headers=auth_headers,
            json=test_data
        )

        # Assert: Verify results
        assert response.status_code == 201
        data = response.json()
        assert data["key"] == "value"
```

### Best Practices

1. **Test Isolation**: Each test should be independent
2. **Descriptive Names**: Use clear, descriptive test function names
3. **AAA Pattern**: Arrange, Act, Assert structure
4. **Fixtures**: Use fixtures for common setup
5. **Assertions**: Make specific, meaningful assertions
6. **Documentation**: Include docstrings explaining test purpose
7. **Error Cases**: Test both success and failure scenarios

### Example: Adding Authentication Test

```python
def test_login_with_special_characters(self, client: TestClient):
    """Test login with email containing special characters"""
    # Arrange
    client.post(
        "/api/auth/register",
        json={
            "email": "user+test@example.com",
            "password": "SecurePass123!",
            "name": "Special User"
        }
    )

    # Act
    response = client.post(
        "/api/auth/login",
        data={
            "username": "user+test@example.com",
            "password": "SecurePass123!"
        }
    )

    # Assert
    assert response.status_code == 200
    assert "access_token" in response.json()
```

## Troubleshooting

### Common Issues

#### Issue: Database Connection Fails

**Error**: `sqlalchemy.exc.OperationalError: could not connect to server`

**Solution**:
1. Verify PostgreSQL is running: `pg_isready`
2. Check test database exists: `psql -l | grep ai_atp_test`
3. Verify TEST_DATABASE_URL environment variable
4. Ensure database credentials are correct

```bash
# Create test database if missing
createdb ai_atp_test_db

# Verify connection
psql -d ai_atp_test_db -c "SELECT 1"
```

#### Issue: Import Errors

**Error**: `ModuleNotFoundError: No module named 'xyz'`

**Solution**:
```bash
# Reinstall dependencies
pip install -r requirements.txt

# Install test dependencies
pip install pytest pytest-asyncio pytest-cov httpx
```

#### Issue: Tests Fail Due to Existing Data

**Error**: Tests fail with "already exists" or unique constraint violations

**Solution**: Tests should auto-cleanup, but if issues persist:

```bash
# Drop and recreate test database
dropdb ai_atp_test_db
createdb ai_atp_test_db

# Run migrations
alembic upgrade head
```

#### Issue: WebSocket Tests Timeout

**Error**: WebSocket connection tests hang or timeout

**Solution**:
1. Ensure FastAPI app is using test database
2. Check WebSocket endpoint is registered
3. Verify JWT token is valid
4. Increase timeout in test client

```python
# Increase timeout
with client.websocket_connect(url, timeout=10.0) as websocket:
    # test code
```

#### Issue: Async Tests Not Running

**Error**: `ScopeMismatch: You tried to access the function scoped fixture event_loop`

**Solution**: Ensure `pytest-asyncio` is installed and configured:

```bash
pip install pytest-asyncio
```

In `pytest.ini`:
```ini
[pytest]
asyncio_mode = auto
```

### Performance Issues

If tests are running slowly:

1. **Use Parallel Execution**:
```bash
pip install pytest-xdist
pytest tests/ -n auto
```

2. **Skip Slow Tests During Development**:
```bash
# Mark slow tests
@pytest.mark.slow
def test_expensive_operation():
    pass

# Skip during development
pytest tests/ -m "not slow"
```

3. **Use Database Transactions**: Fixtures already use transactions for cleanup

## Continuous Integration

### GitHub Actions Example

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_DB: ai_atp_test_db
          POSTGRES_USER: ai_atp
          POSTGRES_PASSWORD: changeme
        ports:
          - 5432:5432

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-asyncio pytest-cov httpx

      - name: Run tests
        env:
          TEST_DATABASE_URL: postgresql+asyncpg://ai_atp:changeme@localhost:5432/ai_atp_test_db
        run: pytest tests/ -v --cov=. --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

## Summary

**Quick Start**:
```bash
# 1. Create test database
createdb ai_atp_test_db

# 2. Install test dependencies
pip install pytest pytest-asyncio pytest-cov httpx

# 3. Run tests
pytest tests/ -v

# 4. View coverage
pytest tests/ --cov=. --cov-report=html
open htmlcov/index.html
```

**Test Categories**:
- ✅ Authentication (`test_auth_integration.py`) - 13 tests
- ✅ Signal Generation (`test_signals_integration.py`) - 15 tests
- ✅ Trading (`test_trading_integration.py`) - 16 tests
- ✅ WebSocket (`test_websocket_integration.py`) - 20 tests

**Total**: ~64 comprehensive integration tests covering all major workflows

For questions or issues, refer to this guide or check test output for detailed error messages.

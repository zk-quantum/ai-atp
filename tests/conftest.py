"""Pytest Configuration and Shared Fixtures for Integration Tests"""

import os
import asyncio
from typing import AsyncGenerator, Generator
import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool

from presentation.api.main import app
from infrastructure.persistence.postgresql.database import Database, Base, get_db
from core.domain.entities import User


# Test database URL (separate from production)
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://ai_atp:changeme@localhost:5432/ai_atp_test_db"
)

# Create test engine
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    poolclass=NullPool  # Don't pool connections in tests
)

# Create test session maker
TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Create a fresh database session for each test.

    This fixture:
    1. Creates all tables before the test
    2. Provides a session for the test
    3. Rolls back all changes after the test
    4. Drops all tables after the test

    This ensures complete isolation between tests.
    """
    # Create all tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create session
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()

    # Drop all tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture(scope="function")
def override_get_db(db_session: AsyncSession):
    """Override the get_db dependency to use test database"""
    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def client(override_get_db) -> TestClient:
    """
    Create test client for synchronous HTTP requests.

    Uses the test database via dependency override.
    """
    return TestClient(app)


@pytest.fixture(scope="function")
async def async_client(override_get_db) -> AsyncGenerator[AsyncClient, None]:
    """
    Create async test client for asynchronous HTTP requests.

    Useful for testing WebSocket connections and async endpoints.
    """
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture(scope="function")
async def test_user(db_session: AsyncSession) -> User:
    """
    Create a test user for authentication tests.

    Returns:
        User entity with known credentials for testing
    """
    from infrastructure.persistence.postgresql.user_repository import PostgresUserRepository
    from infrastructure.security.authentication.password_hasher import PasswordHasher

    user_repo = PostgresUserRepository(db_session)
    password_hasher = PasswordHasher()

    user = User(
        email="test@example.com",
        name="Test User",
        role="portfolio_manager",
        risk_tolerance=0.7,
        max_position_size=100000.0
    )

    # Hash password
    user.password_hash = password_hasher.hash_password("TestPassword123!")

    # Save user
    saved_user = await user_repo.save(user)

    return saved_user


@pytest.fixture(scope="function")
def auth_headers(client: TestClient, test_user: User) -> dict:
    """
    Get authentication headers with valid JWT token.

    Args:
        client: Test client
        test_user: Test user fixture

    Returns:
        Dictionary with Authorization header
    """
    # Login to get token
    response = client.post(
        "/api/auth/login",
        data={
            "username": "test@example.com",
            "password": "TestPassword123!"
        }
    )

    assert response.status_code == 200
    token_data = response.json()
    access_token = token_data["access_token"]

    return {
        "Authorization": f"Bearer {access_token}"
    }


@pytest.fixture(scope="function")
async def test_portfolio(db_session: AsyncSession, test_user: User):
    """
    Create a test portfolio for the test user.

    Returns:
        Portfolio entity
    """
    from infrastructure.persistence.postgresql.portfolio_repository import PostgresPortfolioRepository
    from core.domain.entities import Portfolio
    from decimal import Decimal
    from datetime import datetime

    portfolio_repo = PostgresPortfolioRepository(db_session)

    portfolio = Portfolio(
        user_id=test_user.id,
        name="Test Portfolio",
        cash_balance=Decimal("100000.00"),
        total_value=Decimal("100000.00"),
        daily_pnl=Decimal("0"),
        total_pnl=Decimal("0"),
        created_at=datetime.utcnow(),
        last_updated=datetime.utcnow()
    )

    saved_portfolio = await portfolio_repo.save(portfolio)

    return saved_portfolio


@pytest.fixture(scope="function")
async def test_signal(db_session: AsyncSession):
    """
    Create a test trading signal.

    Returns:
        Signal entity
    """
    from infrastructure.persistence.postgresql.signal_repository import PostgresSignalRepository
    from core.domain.entities import Signal, SignalStrength
    from decimal import Decimal
    from datetime import datetime, timedelta

    signal_repo = PostgresSignalRepository(db_session)

    signal = Signal(
        symbol="AAPL",
        direction="buy",
        strength=SignalStrength.STRONG,
        confidence=0.85,
        target_entry=Decimal("150.00"),
        target_exit=Decimal("155.00"),
        stop_loss=Decimal("147.00"),
        model_name="SMA_Crossover",
        model_version="1.0.0",
        features_used=["sma_10", "sma_30", "price_momentum", "volume_trend"],
        feature_importance={
            "sma_10": 0.42,
            "sma_30": 0.38,
            "price_momentum": 0.15,
            "volume_trend": 0.05
        },
        explanation="BULLISH: Fast SMA crossed above Slow SMA",
        generated_at=datetime.utcnow(),
        expires_at=datetime.utcnow() + timedelta(hours=24),
        metadata={"fast_period": 10, "slow_period": 30}
    )

    saved_signal = await signal_repo.save(signal)

    return saved_signal

# AI-ATP API Documentation

Complete API documentation for the AI-Driven Algorithmic Trading Platform.

## API Overview

- **Base URL**: `http://localhost:8000`
- **API Prefix**: `/api`
- **Documentation**: `/api/docs` (Swagger UI)
- **ReDoc**: `/api/redoc`
- **OpenAPI Spec**: `/api/openapi.json`

## Authentication

All authenticated endpoints require a Bearer token in the Authorization header:

```
Authorization: Bearer <access_token>
```

### Token Endpoints

#### Register New User
```http
POST /api/auth/register
Content-Type: application/json

{
  "email": "trader@example.com",
  "password": "SecurePassword123!",
  "name": "John Trader",
  "role": "portfolio_manager",
  "risk_tolerance": 0.7,
  "max_position_size": 50000.0
}
```

**Response** (201 Created):
```json
{
  "id": "uuid-string",
  "email": "trader@example.com",
  "name": "John Trader",
  "role": "portfolio_manager",
  "risk_tolerance": 0.7,
  "max_position_size": 50000.0,
  "is_active": true,
  "created_at": "2025-01-22T12:00:00Z"
}
```

#### Login
```http
POST /api/auth/login
Content-Type: application/x-www-form-urlencoded

username=trader@example.com&password=SecurePassword123!
```

**Response** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

#### Refresh Token
```http
POST /api/auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

#### Get Current User
```http
GET /api/auth/me
Authorization: Bearer <access_token>
```

**Response** (200 OK):
```json
{
  "id": "uuid-string",
  "email": "trader@example.com",
  "name": "John Trader",
  "role": "portfolio_manager",
  "risk_tolerance": 0.7,
  "max_position_size": 50000.0,
  "is_active": true,
  "created_at": "2025-01-22T12:00:00Z"
}
```

## User Management

### Get Current User Profile
```http
GET /api/users/me
Authorization: Bearer <access_token>
```

### Update Current User Profile
```http
PATCH /api/users/me
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "John Trader Updated",
  "risk_tolerance": 0.8,
  "max_position_size": 75000.0,
  "enabled_strategies": ["momentum", "mean_reversion"]
}
```

### List All Users (Admin Only)
```http
GET /api/users?skip=0&limit=100&role=portfolio_manager
Authorization: Bearer <admin_access_token>
```

### Get User by ID (Admin Only)
```http
GET /api/users/{user_id}
Authorization: Bearer <admin_access_token>
```

### Activate/Deactivate User (Admin Only)
```http
PATCH /api/users/{user_id}/activate
Authorization: Bearer <admin_access_token>
```

```http
PATCH /api/users/{user_id}/deactivate
Authorization: Bearer <admin_access_token>
```

### Delete User (Admin Only)
```http
DELETE /api/users/{user_id}
Authorization: Bearer <admin_access_token>
```

## Trading Endpoints

### Create Trade
```http
POST /api/trading/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "symbol": "AAPL",
  "direction": "buy",
  "quantity": 100,
  "entry_price": 150.50,
  "stop_loss": 145.00,
  "take_profit": 160.00,
  "signal_id": "signal-uuid-optional",
  "strategy_name": "momentum_breakout",
  "confidence_score": 0.85
}
```

**Response** (201 Created):
```json
{
  "id": "trade-uuid",
  "user_id": "user-uuid",
  "symbol": "AAPL",
  "direction": "buy",
  "quantity": 100,
  "entry_price": 150.50,
  "exit_price": null,
  "stop_loss": 145.00,
  "take_profit": 160.00,
  "status": "pending",
  "filled_quantity": 0,
  "average_fill_price": null,
  "signal_id": "signal-uuid-optional",
  "strategy_name": "momentum_breakout",
  "confidence_score": 0.85,
  "created_at": "2025-01-22T12:00:00Z",
  "submitted_at": null,
  "filled_at": null,
  "risk_score": 0.15,
  "max_loss": 550.00,
  "execution_venue": null,
  "order_id": null
}
```

### Get User Trades
```http
GET /api/trading/?skip=0&limit=100&status=pending&symbol=AAPL
Authorization: Bearer <access_token>
```

### Get Trade by ID
```http
GET /api/trading/{trade_id}
Authorization: Bearer <access_token>
```

### Update Trade Status
```http
PATCH /api/trading/{trade_id}/status
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "status": "filled",
  "filled_quantity": 100,
  "average_fill_price": 150.75,
  "order_id": "alpaca-order-123",
  "execution_venue": "Alpaca"
}
```

### Delete Trade
```http
DELETE /api/trading/{trade_id}
Authorization: Bearer <access_token>
```
*Note: Only pending or cancelled trades can be deleted*

### Get Pending Trades
```http
GET /api/trading/pending/all
Authorization: Bearer <access_token>
```

## Portfolio Endpoints

### Create Portfolio
```http
POST /api/portfolio/
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "name": "My Trading Portfolio",
  "initial_cash": 100000.00
}
```

**Response** (201 Created):
```json
{
  "id": "portfolio-uuid",
  "user_id": "user-uuid",
  "name": "My Trading Portfolio",
  "cash_balance": 100000.00,
  "positions": {},
  "total_value": 100000.00,
  "daily_pnl": 0.00,
  "total_pnl": 0.00,
  "var_95": null,
  "sharpe_ratio": null,
  "max_drawdown": null,
  "created_at": "2025-01-22T12:00:00Z",
  "last_updated": "2025-01-22T12:00:00Z"
}
```

### Get User Portfolios (Summary)
```http
GET /api/portfolio/
Authorization: Bearer <access_token>
```

**Response** (200 OK):
```json
[
  {
    "id": "portfolio-uuid",
    "name": "My Trading Portfolio",
    "total_value": 105500.00,
    "daily_pnl": 1200.00,
    "total_pnl": 5500.00,
    "position_count": 5,
    "sharpe_ratio": 2.3
  }
]
```

### Get Portfolio Details
```http
GET /api/portfolio/{portfolio_id}
Authorization: Bearer <access_token>
```

**Response** (200 OK):
```json
{
  "id": "portfolio-uuid",
  "user_id": "user-uuid",
  "name": "My Trading Portfolio",
  "cash_balance": 50000.00,
  "positions": {
    "AAPL": {
      "symbol": "AAPL",
      "quantity": 100,
      "average_cost": 150.50,
      "current_price": 155.00,
      "unrealized_pnl": 450.00
    },
    "TSLA": {
      "symbol": "TSLA",
      "quantity": 50,
      "average_cost": 200.00,
      "current_price": 210.00,
      "unrealized_pnl": 500.00
    }
  },
  "total_value": 105500.00,
  "daily_pnl": 1200.00,
  "total_pnl": 5500.00,
  "var_95": 2500.00,
  "sharpe_ratio": 2.3,
  "max_drawdown": 0.05,
  "created_at": "2025-01-22T12:00:00Z",
  "last_updated": "2025-01-22T14:30:00Z"
}
```

### Get Portfolio Positions
```http
GET /api/portfolio/{portfolio_id}/positions
Authorization: Bearer <access_token>
```

### Get Specific Position
```http
GET /api/portfolio/{portfolio_id}/positions/{symbol}
Authorization: Bearer <access_token>
```

### Refresh Portfolio Prices
```http
POST /api/portfolio/{portfolio_id}/refresh-prices
Authorization: Bearer <access_token>
```

### Delete Portfolio
```http
DELETE /api/portfolio/{portfolio_id}
Authorization: Bearer <access_token>
```
*Note: Only portfolios with no active positions can be deleted*

## Error Responses

All endpoints return standard HTTP status codes and error details:

### 400 Bad Request
```json
{
  "detail": "Trade size exceeds maximum position size of 50000.0"
}
```

### 401 Unauthorized
```json
{
  "detail": "Could not validate credentials"
}
```

### 403 Forbidden
```json
{
  "detail": "Not authorized to access this resource"
}
```

### 404 Not Found
```json
{
  "detail": "Trade not found"
}
```

### 422 Validation Error
```json
{
  "detail": [
    {
      "loc": ["body", "quantity"],
      "msg": "value must be greater than 0",
      "type": "value_error"
    }
  ]
}
```

## Data Models

### User Roles
- `portfolio_manager`: Standard trading user
- `quant_developer`: AI model developer
- `compliance_officer`: Risk and compliance oversight
- `admin`: System administrator

### Trade Directions
- `buy`: Long position
- `sell`: Short position

### Trade Statuses
- `pending`: Created but not yet submitted
- `submitted`: Sent to execution venue
- `filled`: Completely filled
- `partially_filled`: Partially executed
- `cancelled`: Cancelled by user
- `rejected`: Rejected by venue
- `failed`: Execution failed

## Rate Limiting

Current implementation does not enforce rate limits. Production deployment should add:
- Per-user rate limiting
- Per-endpoint rate limiting
- DDoS protection via reverse proxy (nginx/Cloudflare)

## WebSocket Endpoints (Planned)

Real-time updates for:
- Live trade execution updates
- Real-time portfolio value changes
- AI signal notifications
- Market data streams

*WebSocket implementation pending in Phase 3*

## Next Steps

See `GETTING_STARTED.md` for:
1. Running the API locally
2. Database migration setup
3. Testing with Swagger UI
4. Integration with trading adapters (Alpaca/CCXT)
5. AI model integration

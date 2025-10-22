"""FastAPI Application Entry Point for AI-ATP"""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from infrastructure.persistence.postgresql.database import Database

# Initialize database instance
db = Database()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Handles startup and shutdown events for the application.
    """
    # Startup: Initialize database connection
    print("🚀 Starting AI-ATP API...")
    print(f"📊 Database: {os.getenv('DATABASE_URL', 'Not configured')[:50]}...")

    yield

    # Shutdown: Cleanup resources
    print("👋 Shutting down AI-ATP API...")
    await db.close()


# Create FastAPI application
app = FastAPI(
    title="AI-Driven Algorithmic Trading Platform",
    description="Wall Street-caliber automated trading system with AI-powered signal generation",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trusted host middleware (security)
if os.getenv("ENVIRONMENT") == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=os.getenv("ALLOWED_HOSTS", "localhost").split(",")
    )


# Health check endpoint
@app.get("/health", tags=["health"])
async def health_check():
    """System health check"""
    return {
        "status": "healthy",
        "service": "ai-atp-api",
        "version": "0.1.0"
    }


# Root endpoint
@app.get("/", tags=["root"])
async def root():
    """API root endpoint"""
    return {
        "message": "AI-Driven Algorithmic Trading Platform API",
        "version": "0.1.0",
        "docs": "/api/docs"
    }


# Import and include routers
from presentation.api.routes import auth, users, trading, portfolio, signals
from presentation.websocket import endpoints as ws_endpoints

app.include_router(auth.router, prefix="/api/auth", tags=["authentication"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(trading.router, prefix="/api/trading", tags=["trading"])
app.include_router(portfolio.router, prefix="/api/portfolio", tags=["portfolio"])
app.include_router(signals.router, prefix="/api/signals", tags=["signals"])
app.include_router(ws_endpoints.router, prefix="/api", tags=["websocket"])

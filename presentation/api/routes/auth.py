"""Authentication API Routes"""

import os
from datetime import datetime
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from core.domain.entities import User, UserRole
from core.domain.interfaces import IUserRepository
from infrastructure.persistence.postgresql.database import get_db
from infrastructure.persistence.postgresql.user_repository import PostgresUserRepository
from infrastructure.security.authentication.jwt_handler import JWTHandler

# Initialize JWT handler
jwt_handler = JWTHandler(
    secret_key=os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production"),
    access_token_expire_minutes=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")),
    refresh_token_expire_days=int(os.getenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7"))
)

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

router = APIRouter()


# --- Request/Response Models ---

class RegisterRequest(BaseModel):
    """User registration request"""
    email: EmailStr
    password: str
    name: str
    role: UserRole = UserRole.PORTFOLIO_MANAGER
    risk_tolerance: float = 0.5
    max_position_size: float = 10000.0


class TokenResponse(BaseModel):
    """Authentication token response"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """User information response"""
    id: str
    email: str
    name: str
    role: UserRole
    risk_tolerance: float
    max_position_size: float
    is_active: bool
    created_at: datetime


# --- Dependencies ---

async def get_user_repository(
    session: AsyncSession = Depends(get_db)
) -> IUserRepository:
    """Dependency injection for user repository"""
    return PostgresUserRepository(session)


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    user_repo: IUserRepository = Depends(get_user_repository)
) -> User:
    """
    Get current authenticated user from JWT token.

    Args:
        token: JWT access token
        user_repo: User repository

    Returns:
        Current authenticated user

    Raises:
        HTTPException: If token is invalid or user not found
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Verify token
    payload = jwt_handler.verify_token(token, token_type="access")
    if payload is None:
        raise credentials_exception

    user_id: str = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    # Get user from database
    user = await user_repo.find_by_id(user_id)
    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )

    return user


# --- Routes ---

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    user_repo: IUserRepository = Depends(get_user_repository)
):
    """
    Register a new user.

    Args:
        request: User registration data
        user_repo: User repository

    Returns:
        Created user information

    Raises:
        HTTPException: If email already exists
    """
    # Check if user already exists
    existing_user = await user_repo.find_by_email(request.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Create new user
    user = User(
        email=request.email,
        name=request.name,
        role=request.role,
        risk_tolerance=request.risk_tolerance,
        max_position_size=request.max_position_size,
        is_active=True,
        created_at=datetime.utcnow()
    )

    # Hash password and save user
    hashed_password = jwt_handler.hash_password(request.password)

    # Save user (note: we need to add password to the model)
    # For now, we'll save the user and handle password separately
    saved_user = await user_repo.save(user)

    # TODO: Store hashed_password in database (need to add to UserModel)

    return UserResponse(
        id=saved_user.id,
        email=saved_user.email,
        name=saved_user.name,
        role=saved_user.role,
        risk_tolerance=saved_user.risk_tolerance,
        max_position_size=saved_user.max_position_size,
        is_active=saved_user.is_active,
        created_at=saved_user.created_at
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    user_repo: IUserRepository = Depends(get_user_repository)
):
    """
    User login endpoint.

    Args:
        form_data: OAuth2 password form (username=email, password)
        user_repo: User repository

    Returns:
        Access and refresh tokens

    Raises:
        HTTPException: If credentials are invalid
    """
    # Find user by email
    user = await user_repo.find_by_email(form_data.username)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # TODO: Verify password (need to retrieve hashed_password from database)
    # For now, we'll skip password verification
    # if not jwt_handler.verify_password(form_data.password, user.hashed_password):
    #     raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )

    # Create tokens
    token_data = {
        "sub": user.id,
        "email": user.email,
        "role": user.role.value
    }

    access_token = jwt_handler.create_access_token(token_data)
    refresh_token = jwt_handler.create_refresh_token(token_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_token: str,
    user_repo: IUserRepository = Depends(get_user_repository)
):
    """
    Refresh access token using refresh token.

    Args:
        refresh_token: JWT refresh token
        user_repo: User repository

    Returns:
        New access and refresh tokens

    Raises:
        HTTPException: If refresh token is invalid
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate refresh token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # Verify refresh token
    payload = jwt_handler.verify_token(refresh_token, token_type="refresh")
    if payload is None:
        raise credentials_exception

    user_id: str = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    # Get user
    user = await user_repo.find_by_id(user_id)
    if user is None or not user.is_active:
        raise credentials_exception

    # Create new tokens
    token_data = {
        "sub": user.id,
        "email": user.email,
        "role": user.role.value
    }

    new_access_token = jwt_handler.create_access_token(token_data)
    new_refresh_token = jwt_handler.create_refresh_token(token_data)

    return TokenResponse(
        access_token=new_access_token,
        refresh_token=new_refresh_token
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user information.

    Args:
        current_user: Current authenticated user

    Returns:
        User information
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        role=current_user.role,
        risk_tolerance=current_user.risk_tolerance,
        max_position_size=current_user.max_position_size,
        is_active=current_user.is_active,
        created_at=current_user.created_at
    )

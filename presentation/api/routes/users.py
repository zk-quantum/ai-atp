"""User Management API Routes"""

from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from core.domain.entities import User, UserRole
from core.domain.interfaces import IUserRepository
from infrastructure.persistence.postgresql.database import get_db
from infrastructure.persistence.postgresql.user_repository import PostgresUserRepository
from presentation.api.routes.auth import get_current_user

router = APIRouter()


# --- Request/Response Models ---

class UserResponse(BaseModel):
    """User information response"""
    id: str
    email: str
    name: str
    role: UserRole
    risk_tolerance: float
    max_position_size: float
    enabled_strategies: List[str]
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime]


class UpdateUserRequest(BaseModel):
    """Request to update user information"""
    name: Optional[str] = None
    risk_tolerance: Optional[float] = None
    max_position_size: Optional[float] = None
    enabled_strategies: Optional[List[str]] = None


class UserListResponse(BaseModel):
    """User list item (limited information)"""
    id: str
    email: str
    name: str
    role: UserRole
    is_active: bool
    created_at: datetime


# --- Dependencies ---

async def get_user_repository(
    session: AsyncSession = Depends(get_db)
) -> IUserRepository:
    """Dependency injection for user repository"""
    return PostgresUserRepository(session)


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    Require admin role for endpoint access.

    Args:
        current_user: Current authenticated user

    Returns:
        Current user if admin

    Raises:
        HTTPException: If user is not admin
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user


# --- Routes ---

@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's profile.

    Args:
        current_user: Current authenticated user

    Returns:
        User profile information
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        role=current_user.role,
        risk_tolerance=current_user.risk_tolerance,
        max_position_size=current_user.max_position_size,
        enabled_strategies=current_user.enabled_strategies,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        last_login=current_user.last_login
    )


@router.patch("/me", response_model=UserResponse)
async def update_current_user_profile(
    request: UpdateUserRequest,
    current_user: User = Depends(get_current_user),
    user_repo: IUserRepository = Depends(get_user_repository)
):
    """
    Update current user's profile.

    Args:
        request: Update data
        current_user: Current authenticated user
        user_repo: User repository

    Returns:
        Updated user profile

    Raises:
        HTTPException: If validation fails
    """
    # Validate risk tolerance
    if request.risk_tolerance is not None:
        if not (0.0 <= request.risk_tolerance <= 1.0):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Risk tolerance must be between 0.0 and 1.0"
            )

    # Validate max position size
    if request.max_position_size is not None:
        if request.max_position_size <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Max position size must be positive"
            )

    # Update user fields
    if request.name is not None:
        current_user.name = request.name

    if request.risk_tolerance is not None:
        current_user.risk_tolerance = request.risk_tolerance

    if request.max_position_size is not None:
        current_user.max_position_size = request.max_position_size

    if request.enabled_strategies is not None:
        current_user.enabled_strategies = request.enabled_strategies

    # Save updated user
    updated_user = await user_repo.save(current_user)

    return UserResponse(
        id=updated_user.id,
        email=updated_user.email,
        name=updated_user.name,
        role=updated_user.role,
        risk_tolerance=updated_user.risk_tolerance,
        max_position_size=updated_user.max_position_size,
        enabled_strategies=updated_user.enabled_strategies,
        is_active=updated_user.is_active,
        created_at=updated_user.created_at,
        last_login=updated_user.last_login
    )


@router.get("/", response_model=List[UserListResponse])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    role: Optional[UserRole] = None,
    admin_user: User = Depends(require_admin),
    user_repo: IUserRepository = Depends(get_user_repository)
):
    """
    List all users (admin only).

    Args:
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        role: Filter by user role (optional)
        admin_user: Current admin user
        user_repo: User repository

    Returns:
        List of users
    """
    if role:
        users = await user_repo.find_by_role(role)
    else:
        users = await user_repo.list_all(skip=skip, limit=limit)

    return [
        UserListResponse(
            id=u.id,
            email=u.email,
            name=u.name,
            role=u.role,
            is_active=u.is_active,
            created_at=u.created_at
        )
        for u in users
    ]


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    admin_user: User = Depends(require_admin),
    user_repo: IUserRepository = Depends(get_user_repository)
):
    """
    Get specific user by ID (admin only).

    Args:
        user_id: User ID
        admin_user: Current admin user
        user_repo: User repository

    Returns:
        User information

    Raises:
        HTTPException: If user not found
    """
    user = await user_repo.find_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        role=user.role,
        risk_tolerance=user.risk_tolerance,
        max_position_size=user.max_position_size,
        enabled_strategies=user.enabled_strategies,
        is_active=user.is_active,
        created_at=user.created_at,
        last_login=user.last_login
    )


@router.patch("/{user_id}/activate", response_model=UserResponse)
async def activate_user(
    user_id: str,
    admin_user: User = Depends(require_admin),
    user_repo: IUserRepository = Depends(get_user_repository)
):
    """
    Activate a user account (admin only).

    Args:
        user_id: User ID
        admin_user: Current admin user
        user_repo: User repository

    Returns:
        Updated user information

    Raises:
        HTTPException: If user not found
    """
    user = await user_repo.find_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    user.is_active = True
    updated_user = await user_repo.save(user)

    return UserResponse(
        id=updated_user.id,
        email=updated_user.email,
        name=updated_user.name,
        role=updated_user.role,
        risk_tolerance=updated_user.risk_tolerance,
        max_position_size=updated_user.max_position_size,
        enabled_strategies=updated_user.enabled_strategies,
        is_active=updated_user.is_active,
        created_at=updated_user.created_at,
        last_login=updated_user.last_login
    )


@router.patch("/{user_id}/deactivate", response_model=UserResponse)
async def deactivate_user(
    user_id: str,
    admin_user: User = Depends(require_admin),
    user_repo: IUserRepository = Depends(get_user_repository)
):
    """
    Deactivate a user account (admin only).

    Args:
        user_id: User ID
        admin_user: Current admin user
        user_repo: User repository

    Returns:
        Updated user information

    Raises:
        HTTPException: If user not found or trying to deactivate self
    """
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account"
        )

    user = await user_repo.find_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    user.is_active = False
    updated_user = await user_repo.save(user)

    return UserResponse(
        id=updated_user.id,
        email=updated_user.email,
        name=updated_user.name,
        role=updated_user.role,
        risk_tolerance=updated_user.risk_tolerance,
        max_position_size=updated_user.max_position_size,
        enabled_strategies=updated_user.enabled_strategies,
        is_active=updated_user.is_active,
        created_at=updated_user.created_at,
        last_login=updated_user.last_login
    )


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: str,
    admin_user: User = Depends(require_admin),
    user_repo: IUserRepository = Depends(get_user_repository)
):
    """
    Delete a user account (admin only).

    Args:
        user_id: User ID
        admin_user: Current admin user
        user_repo: User repository

    Raises:
        HTTPException: If user not found or trying to delete self
    """
    if user_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account"
        )

    success = await user_repo.delete(user_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return None

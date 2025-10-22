"""Integration Tests for Authentication"""

import pytest
from fastapi.testclient import TestClient


class TestAuthenticationFlow:
    """Test complete authentication workflows"""

    def test_user_registration_success(self, client: TestClient):
        """Test successful user registration"""
        response = client.post(
            "/api/auth/register",
            json={
                "email": "newuser@example.com",
                "password": "SecurePassword123!",
                "name": "New User",
                "role": "portfolio_manager",
                "risk_tolerance": 0.7,
                "max_position_size": 50000
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["name"] == "New User"
        assert data["role"] == "portfolio_manager"
        assert "id" in data
        assert "password" not in data
        assert "password_hash" not in data

    def test_user_registration_duplicate_email(self, client: TestClient, test_user):
        """Test registration with duplicate email fails"""
        response = client.post(
            "/api/auth/register",
            json={
                "email": "test@example.com",  # Already exists
                "password": "AnotherPassword123!",
                "name": "Another User",
                "role": "trader"
            }
        )

        assert response.status_code == 400
        assert "already registered" in response.json()["detail"].lower()

    def test_user_registration_weak_password(self, client: TestClient):
        """Test registration with weak password fails"""
        response = client.post(
            "/api/auth/register",
            json={
                "email": "weakpass@example.com",
                "password": "weak",  # Too weak
                "name": "Weak Password User",
                "role": "trader"
            }
        )

        assert response.status_code == 400
        assert "password" in response.json()["detail"].lower()

    def test_login_success(self, client: TestClient, test_user):
        """Test successful login returns access and refresh tokens"""
        response = client.post(
            "/api/auth/login",
            data={
                "username": "test@example.com",
                "password": "TestPassword123!"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    def test_login_invalid_email(self, client: TestClient):
        """Test login with non-existent email fails"""
        response = client.post(
            "/api/auth/login",
            data={
                "username": "nonexistent@example.com",
                "password": "AnyPassword123!"
            }
        )

        assert response.status_code == 401
        assert "incorrect" in response.json()["detail"].lower()

    def test_login_invalid_password(self, client: TestClient, test_user):
        """Test login with wrong password fails"""
        response = client.post(
            "/api/auth/login",
            data={
                "username": "test@example.com",
                "password": "WrongPassword123!"
            }
        )

        assert response.status_code == 401
        assert "incorrect" in response.json()["detail"].lower()

    def test_get_current_user(self, client: TestClient, test_user, auth_headers):
        """Test getting current user information with valid token"""
        response = client.get(
            "/api/auth/me",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@example.com"
        assert data["name"] == "Test User"
        assert data["role"] == "portfolio_manager"
        assert "password" not in data

    def test_get_current_user_no_token(self, client: TestClient):
        """Test getting current user without token fails"""
        response = client.get("/api/auth/me")

        assert response.status_code == 401
        assert "not authenticated" in response.json()["detail"].lower()

    def test_get_current_user_invalid_token(self, client: TestClient):
        """Test getting current user with invalid token fails"""
        response = client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer invalid_token_here"}
        )

        assert response.status_code == 401

    def test_refresh_token_success(self, client: TestClient, test_user):
        """Test token refresh with valid refresh token"""
        # First login to get tokens
        login_response = client.post(
            "/api/auth/login",
            data={
                "username": "test@example.com",
                "password": "TestPassword123!"
            }
        )

        refresh_token = login_response.json()["refresh_token"]

        # Use refresh token to get new access token
        response = client.post(
            "/api/auth/refresh",
            json={"refresh_token": refresh_token}
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_refresh_token_invalid(self, client: TestClient):
        """Test token refresh with invalid refresh token fails"""
        response = client.post(
            "/api/auth/refresh",
            json={"refresh_token": "invalid_refresh_token"}
        )

        assert response.status_code == 401

    def test_protected_endpoint_requires_auth(self, client: TestClient):
        """Test that protected endpoints require authentication"""
        # Try to access portfolio endpoint without auth
        response = client.get("/api/portfolio/")

        assert response.status_code == 401

    def test_complete_auth_flow(self, client: TestClient):
        """Test complete authentication flow from registration to protected access"""
        # 1. Register
        register_response = client.post(
            "/api/auth/register",
            json={
                "email": "flowtest@example.com",
                "password": "FlowTest123!",
                "name": "Flow Test User",
                "role": "trader",
                "risk_tolerance": 0.5,
                "max_position_size": 25000
            }
        )

        assert register_response.status_code == 201

        # 2. Login
        login_response = client.post(
            "/api/auth/login",
            data={
                "username": "flowtest@example.com",
                "password": "FlowTest123!"
            }
        )

        assert login_response.status_code == 200
        access_token = login_response.json()["access_token"]

        # 3. Access protected endpoint
        me_response = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {access_token}"}
        )

        assert me_response.status_code == 200
        assert me_response.json()["email"] == "flowtest@example.com"

        # 4. Access another protected endpoint
        portfolio_response = client.get(
            "/api/portfolio/",
            headers={"Authorization": f"Bearer {access_token}"}
        )

        assert portfolio_response.status_code == 200
        assert isinstance(portfolio_response.json(), list)

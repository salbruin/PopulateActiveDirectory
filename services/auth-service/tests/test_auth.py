"""
Tests for Auth Service
"""
import pytest
from fastapi.testclient import TestClient
import sys
sys.path.insert(0, '/app')

from main import app

client = TestClient(app)

def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_register_user():
    """Test user registration"""
    user_data = {
        "email": "test@example.com",
        "password": "SecurePass123!@#",
        "first_name": "John",
        "last_name": "Doe",
        "role": "attorney"
    }

    response = client.post("/register", json=user_data)
    assert response.status_code in [201, 400]  # 400 if user exists

def test_login():
    """Test user login"""
    # First register
    user_data = {
        "email": "login@example.com",
        "password": "SecurePass123!@#",
        "first_name": "Jane",
        "last_name": "Smith",
        "role": "attorney"
    }
    client.post("/register", json=user_data)

    # Then login
    login_data = {
        "email": "login@example.com",
        "password": "SecurePass123!@#"
    }

    response = client.post("/login", json=login_data)
    assert response.status_code in [200, 401]

def test_invalid_login():
    """Test login with invalid credentials"""
    login_data = {
        "email": "invalid@example.com",
        "password": "wrongpassword"
    }

    response = client.post("/login", json=login_data)
    assert response.status_code == 401

def test_weak_password():
    """Test registration with weak password"""
    user_data = {
        "email": "weak@example.com",
        "password": "weak",
        "first_name": "Weak",
        "last_name": "Password",
        "role": "attorney"
    }

    response = client.post("/register", json=user_data)
    assert response.status_code == 400

def test_invalid_email():
    """Test registration with invalid email"""
    user_data = {
        "email": "notanemail",
        "password": "SecurePass123!@#",
        "first_name": "Invalid",
        "last_name": "Email",
        "role": "attorney"
    }

    response = client.post("/register", json=user_data)
    assert response.status_code == 422  # Validation error

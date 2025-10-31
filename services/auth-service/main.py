"""
Authentication Service
Handles user authentication, authorization, and session management
"""
import sys
sys.path.insert(0, '/app')

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import timedelta
from typing import Optional
import uvicorn

from shared.config import AuthServiceSettings
from shared.database import init_database, get_db
from shared.cache import init_cache
from shared.logging import configure_logging, get_logger
from shared.middleware import setup_middleware
from shared.security import JWTHandler, PasswordHasher
from shared.validators import EmailValidator

from models import User, Session
from schemas import (
    UserCreate, UserLogin, UserResponse, TokenResponse,
    PasswordChange, UserUpdate
)
from crud import UserCRUD, SessionCRUD

# Initialize settings
settings = AuthServiceSettings()

# Configure logging
configure_logging(settings.log_level, settings.log_format)
logger = get_logger(__name__)

# Initialize app
app = FastAPI(
    title="PI Law Platform - Auth Service",
    description="Authentication and authorization service",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Setup middleware
setup_middleware(app, settings)

# Initialize components
jwt_handler = JWTHandler(settings.jwt_secret_key, settings.jwt_algorithm)
password_hasher = PasswordHasher()
security = HTTPBearer()


@app.on_event("startup")
async def startup():
    """Initialize connections on startup"""
    logger.info("Starting Auth Service...")

    # Initialize database
    db = init_database(settings)
    await db.connect()

    # Initialize cache
    cache = init_cache(settings.redis_url, settings.redis_cache_ttl)
    await cache.connect()

    logger.info("Auth Service started successfully")


@app.on_event("shutdown")
async def shutdown():
    """Clean up on shutdown"""
    logger.info("Shutting down Auth Service...")

    from shared.database import get_database
    from shared.cache import get_cache

    db = get_database()
    await db.disconnect()

    cache = get_cache()
    await cache.disconnect()

    logger.info("Auth Service stopped")


# Health check endpoints
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "auth-service"}


@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint"""
    return {"status": "ready", "service": "auth-service"}


# Authentication endpoints
@app.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, db = Depends(get_db)):
    """Register a new user"""
    try:
        # Validate email
        is_valid_email, normalized_email = EmailValidator.validate(user_data.email)
        if not is_valid_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid email address"
            )

        # Validate password strength
        is_strong, message = password_hasher.validate_password_strength(user_data.password)
        if not is_strong:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message
            )

        # Check if user already exists
        existing_user = await UserCRUD.get_by_email(db, normalized_email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )

        # Hash password
        password_hash = password_hasher.hash_password(user_data.password)

        # Create user
        user = await UserCRUD.create(
            db,
            email=normalized_email,
            password_hash=password_hash,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            phone=user_data.phone,
            role=user_data.role or "attorney",
        )

        logger.info(f"User registered successfully: {user.id}")

        return UserResponse.from_orm(user)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )


@app.post("/login", response_model=TokenResponse)
async def login(
    credentials: UserLogin,
    db = Depends(get_db)
):
    """Login user and return JWT tokens"""
    try:
        # Get user by email
        user = await UserCRUD.get_by_email(db, credentials.email)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )

        # Check if account is active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is disabled"
            )

        # Verify password
        if not password_hasher.verify_password(credentials.password, user.password_hash):
            # Increment failed login attempts
            await UserCRUD.increment_failed_login(db, user.id)

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )

        # Reset failed login attempts
        await UserCRUD.reset_failed_login(db, user.id)

        # Create access token
        access_token = jwt_handler.create_access_token(
            data={"user_id": str(user.id), "email": user.email, "role": user.role},
            expires_delta=timedelta(minutes=settings.jwt_access_token_expire_minutes)
        )

        # Create refresh token
        refresh_token = jwt_handler.create_refresh_token(
            data={"user_id": str(user.id)},
            expires_delta=timedelta(days=settings.jwt_refresh_token_expire_days)
        )

        # Create session
        await SessionCRUD.create(
            db,
            user_id=user.id,
            token_hash=access_token[:64],  # Store partial hash
            refresh_token_hash=refresh_token[:64],
            ip_address=credentials.ip_address,
            user_agent=credentials.user_agent,
        )

        # Update last login
        await UserCRUD.update_last_login(db, user.id)

        logger.info(f"User logged in successfully: {user.id}")

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.jwt_access_token_expire_minutes * 60,
            user=UserResponse.from_orm(user)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )


@app.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    refresh_token: str,
    db = Depends(get_db)
):
    """Refresh access token using refresh token"""
    try:
        # Verify refresh token
        payload = jwt_handler.verify_token(refresh_token)

        if not payload or payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )

        user_id = payload.get("user_id")

        # Get user
        user = await UserCRUD.get_by_id(db, user_id)

        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )

        # Create new access token
        access_token = jwt_handler.create_access_token(
            data={"user_id": str(user.id), "email": user.email, "role": user.role},
            expires_delta=timedelta(minutes=settings.jwt_access_token_expire_minutes)
        )

        logger.info(f"Token refreshed for user: {user.id}")

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.jwt_access_token_expire_minutes * 60,
            user=UserResponse.from_orm(user)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token refresh failed"
        )


@app.post("/logout")
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db = Depends(get_db)
):
    """Logout user and revoke session"""
    try:
        token = credentials.credentials

        # Verify token
        payload = jwt_handler.verify_token(token)

        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )

        user_id = payload.get("user_id")

        # Revoke session
        await SessionCRUD.revoke_by_token(db, token[:64])

        logger.info(f"User logged out: {user_id}")

        return {"message": "Logged out successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Logout error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Logout failed"
        )


@app.get("/verify")
async def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db = Depends(get_db)
):
    """Verify JWT token and return user info"""
    try:
        token = credentials.credentials

        # Verify token
        payload = jwt_handler.verify_token(token)

        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )

        user_id = payload.get("user_id")

        # Get user
        user = await UserCRUD.get_by_id(db, user_id)

        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )

        return {
            "valid": True,
            "user": UserResponse.from_orm(user)
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token verification error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token verification failed"
        )


@app.get("/me", response_model=UserResponse)
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db = Depends(get_db)
):
    """Get current user information"""
    try:
        token = credentials.credentials

        # Verify token
        payload = jwt_handler.verify_token(token)

        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )

        user_id = payload.get("user_id")

        # Get user
        user = await UserCRUD.get_by_id(db, user_id)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        return UserResponse.from_orm(user)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get current user error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user information"
        )


@app.put("/me", response_model=UserResponse)
async def update_current_user(
    user_update: UserUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db = Depends(get_db)
):
    """Update current user information"""
    try:
        token = credentials.credentials

        # Verify token
        payload = jwt_handler.verify_token(token)

        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )

        user_id = payload.get("user_id")

        # Update user
        user = await UserCRUD.update(db, user_id, user_update.dict(exclude_unset=True))

        logger.info(f"User updated: {user_id}")

        return UserResponse.from_orm(user)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update user error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update user"
        )


@app.post("/change-password")
async def change_password(
    password_change: PasswordChange,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db = Depends(get_db)
):
    """Change user password"""
    try:
        token = credentials.credentials

        # Verify token
        payload = jwt_handler.verify_token(token)

        if not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )

        user_id = payload.get("user_id")

        # Get user
        user = await UserCRUD.get_by_id(db, user_id)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # Verify current password
        if not password_hasher.verify_password(password_change.current_password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect"
            )

        # Validate new password
        is_strong, message = password_hasher.validate_password_strength(password_change.new_password)
        if not is_strong:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message
            )

        # Update password
        new_password_hash = password_hasher.hash_password(password_change.new_password)
        await UserCRUD.update_password(db, user_id, new_password_hash)

        logger.info(f"Password changed for user: {user_id}")

        return {"message": "Password changed successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Change password error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to change password"
        )


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.app_host,
        port=8001,
        reload=settings.app_debug,
        log_level=settings.log_level.lower(),
    )

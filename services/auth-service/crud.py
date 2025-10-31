"""
CRUD operations for auth service
"""
import sys
sys.path.insert(0, '/app')

from typing import Optional, List
from datetime import datetime, timedelta
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
import uuid

from models import User, Session
from shared.logging import get_logger

logger = get_logger(__name__)


class UserCRUD:
    """User CRUD operations"""

    @staticmethod
    async def create(
        db: AsyncSession,
        email: str,
        password_hash: str,
        first_name: str,
        last_name: str,
        phone: Optional[str] = None,
        role: str = "attorney",
    ) -> User:
        """Create a new user"""
        user = User(
            email=email,
            password_hash=password_hash,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role=role,
        )

        db.add(user)
        await db.commit()
        await db.refresh(user)

        return user

    @staticmethod
    async def get_by_id(db: AsyncSession, user_id: str | uuid.UUID) -> Optional[User]:
        """Get user by ID"""
        if isinstance(user_id, str):
            user_id = uuid.UUID(user_id)

        result = await db.execute(
            select(User).where(User.id == user_id, User.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_email(db: AsyncSession, email: str) -> Optional[User]:
        """Get user by email"""
        result = await db.execute(
            select(User).where(User.email == email, User.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def update(db: AsyncSession, user_id: str | uuid.UUID, data: dict) -> User:
        """Update user"""
        if isinstance(user_id, str):
            user_id = uuid.UUID(user_id)

        await db.execute(
            update(User)
            .where(User.id == user_id)
            .values(**data, updated_at=datetime.utcnow())
        )
        await db.commit()

        return await UserCRUD.get_by_id(db, user_id)

    @staticmethod
    async def update_password(db: AsyncSession, user_id: str | uuid.UUID, password_hash: str) -> User:
        """Update user password"""
        if isinstance(user_id, str):
            user_id = uuid.UUID(user_id)

        await db.execute(
            update(User)
            .where(User.id == user_id)
            .values(
                password_hash=password_hash,
                password_changed_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
        )
        await db.commit()

        return await UserCRUD.get_by_id(db, user_id)

    @staticmethod
    async def update_last_login(db: AsyncSession, user_id: str | uuid.UUID):
        """Update last login timestamp"""
        if isinstance(user_id, str):
            user_id = uuid.UUID(user_id)

        await db.execute(
            update(User)
            .where(User.id == user_id)
            .values(last_login=datetime.utcnow())
        )
        await db.commit()

    @staticmethod
    async def increment_failed_login(db: AsyncSession, user_id: str | uuid.UUID):
        """Increment failed login attempts"""
        if isinstance(user_id, str):
            user_id = uuid.UUID(user_id)

        await db.execute(
            update(User)
            .where(User.id == user_id)
            .values(failed_login_attempts=User.failed_login_attempts + 1)
        )
        await db.commit()

    @staticmethod
    async def reset_failed_login(db: AsyncSession, user_id: str | uuid.UUID):
        """Reset failed login attempts"""
        if isinstance(user_id, str):
            user_id = uuid.UUID(user_id)

        await db.execute(
            update(User)
            .where(User.id == user_id)
            .values(failed_login_attempts=0)
        )
        await db.commit()

    @staticmethod
    async def deactivate(db: AsyncSession, user_id: str | uuid.UUID):
        """Deactivate user"""
        if isinstance(user_id, str):
            user_id = uuid.UUID(user_id)

        await db.execute(
            update(User)
            .where(User.id == user_id)
            .values(is_active=False, updated_at=datetime.utcnow())
        )
        await db.commit()

    @staticmethod
    async def soft_delete(db: AsyncSession, user_id: str | uuid.UUID):
        """Soft delete user"""
        if isinstance(user_id, str):
            user_id = uuid.UUID(user_id)

        await db.execute(
            update(User)
            .where(User.id == user_id)
            .values(deleted_at=datetime.utcnow())
        )
        await db.commit()


class SessionCRUD:
    """Session CRUD operations"""

    @staticmethod
    async def create(
        db: AsyncSession,
        user_id: uuid.UUID,
        token_hash: str,
        refresh_token_hash: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        expires_delta: timedelta = timedelta(hours=1),
    ) -> Session:
        """Create a new session"""
        session = Session(
            user_id=user_id,
            token_hash=token_hash,
            refresh_token_hash=refresh_token_hash,
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=datetime.utcnow() + expires_delta,
        )

        db.add(session)
        await db.commit()
        await db.refresh(session)

        return session

    @staticmethod
    async def get_by_token(db: AsyncSession, token_hash: str) -> Optional[Session]:
        """Get session by token hash"""
        result = await db.execute(
            select(Session).where(
                Session.token_hash == token_hash,
                Session.revoked_at.is_(None),
                Session.expires_at > datetime.utcnow()
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_user_sessions(db: AsyncSession, user_id: uuid.UUID) -> List[Session]:
        """Get all active sessions for a user"""
        result = await db.execute(
            select(Session).where(
                Session.user_id == user_id,
                Session.revoked_at.is_(None),
                Session.expires_at > datetime.utcnow()
            )
        )
        return result.scalars().all()

    @staticmethod
    async def revoke_by_token(db: AsyncSession, token_hash: str):
        """Revoke session by token"""
        await db.execute(
            update(Session)
            .where(Session.token_hash == token_hash)
            .values(revoked_at=datetime.utcnow())
        )
        await db.commit()

    @staticmethod
    async def revoke_user_sessions(db: AsyncSession, user_id: uuid.UUID):
        """Revoke all sessions for a user"""
        await db.execute(
            update(Session)
            .where(Session.user_id == user_id, Session.revoked_at.is_(None))
            .values(revoked_at=datetime.utcnow())
        )
        await db.commit()

    @staticmethod
    async def cleanup_expired(db: AsyncSession):
        """Delete expired sessions"""
        await db.execute(
            update(Session)
            .where(Session.expires_at < datetime.utcnow(), Session.revoked_at.is_(None))
            .values(revoked_at=datetime.utcnow())
        )
        await db.commit()

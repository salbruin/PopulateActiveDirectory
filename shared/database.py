"""
Database connection and session management
"""
from typing import AsyncGenerator
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool
from .config import Settings
from .logging import get_logger

logger = get_logger(__name__)

Base = declarative_base()


class Database:
    """Database connection manager"""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.engine = None
        self.session_factory = None

    async def connect(self):
        """Initialize database connection"""
        try:
            self.engine = create_async_engine(
                self.settings.database_url,
                pool_size=self.settings.database_pool_size,
                max_overflow=self.settings.database_max_overflow,
                pool_pre_ping=True,
                echo=self.settings.app_debug,
            )

            self.session_factory = async_sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False,
            )

            logger.info("Database connection established")

        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise

    async def disconnect(self):
        """Close database connection"""
        if self.engine:
            await self.engine.dispose()
            logger.info("Database connection closed")

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get database session context manager"""
        if self.session_factory is None:
            raise RuntimeError("Database not initialized. Call connect() first.")

        async with self.session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    async def get_session(self) -> AsyncSession:
        """Get database session for dependency injection"""
        if self.session_factory is None:
            raise RuntimeError("Database not initialized. Call connect() first.")

        async with self.session_factory() as session:
            try:
                yield session
            finally:
                await session.close()


# Global database instance
_database: Database | None = None


def init_database(settings: Settings) -> Database:
    """Initialize global database instance"""
    global _database
    _database = Database(settings)
    return _database


def get_database() -> Database:
    """Get global database instance"""
    if _database is None:
        raise RuntimeError("Database not initialized")
    return _database


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database sessions"""
    db = get_database()
    async for session in db.get_session():
        yield session

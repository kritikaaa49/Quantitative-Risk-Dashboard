# Core database connection setup. 
# Supports PostgreSQL for production/docker orchestration but includes a dynamic SQLite
# fallback so developers can run standalone locally without needing docker services up.

import logging
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.core.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("quant_risk.database")

Base = declarative_base()

# Initialize the db engine based on configs. If pg is specified, try that first.
DATABASE_URL = settings.DATABASE_URL
engine = None

if "postgresql" in DATABASE_URL:
    try:
        # standard async pg engine setup
        engine = create_async_engine(
            DATABASE_URL, 
            echo=False, 
            future=True,
            pool_pre_ping=True
        )
    except Exception as e:
        # Fallback instantly if pg server isn't reachable
        logger.warning(f"Failed to connect to PostgreSQL: {e}. Falling back to SQLite.")
        engine = create_async_engine(settings.SQLITE_FALLBACK_URL, echo=False, future=True)
else:
    engine = create_async_engine(settings.SQLITE_FALLBACK_URL, echo=False, future=True)

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def get_db():
    """Dependency for getting database sessions in FastAPI routes."""
    async with async_session() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"Database session error, rolled back: {e}")
            raise
        finally:
            await session.close()

async def init_db():
    # Set up database schemas - creates tables if they don't exist yet
    global engine
    
    if "postgresql" in str(engine.url):
        try:
            logger.info("Attempting to connect and initialize PostgreSQL database...")
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            logger.info("PostgreSQL database schemas initialized successfully.")
            return
        except Exception as e:
            logger.warning(
                f"Failed to connect to PostgreSQL on startup: {e}. "
                "Switching engine to SQLite fallback."
            )
            # Reconfigure sessionmaker to bind to the SQLite engine instead
            engine = create_async_engine(settings.SQLITE_FALLBACK_URL, echo=False, future=True)
            async_session.configure(bind=engine)

    # SQLite table setup
    async with engine.begin() as conn:
        if "sqlite" in str(engine.url):
            # enforce foreign key constraints in sqlite
            await conn.run_sync(lambda connection: connection.execute(text("PRAGMA foreign_keys=ON")))
        await conn.run_sync(Base.metadata.create_all)
    logger.info("SQLite fallback database schemas initialized successfully.")


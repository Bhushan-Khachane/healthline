import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings
from app.database import engine, AsyncSessionLocal


@pytest_asyncio.fixture(scope="session", autouse=True)
async def test_engine():
    """Create a test engine with NullPool so each test gets a fresh connection."""
    await engine.dispose()
    test_engine = create_async_engine(
        settings.database_url,
        poolclass=NullPool,
        echo=False,
    )
    # Monkeypatch the module-level AsyncSessionLocal to use test engine
    original_bind = AsyncSessionLocal.kw.get("bind") if hasattr(AsyncSessionLocal, "kw") else None
    if hasattr(AsyncSessionLocal, "class_"):
        # SQLAlchemy 2.x async_sessionmaker
        AsyncSessionLocal.configure(bind=test_engine)
    yield test_engine
    await test_engine.dispose()
    # Restore original engine
    AsyncSessionLocal.configure(bind=engine)

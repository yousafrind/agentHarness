from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings


class Base(DeclarativeBase):
    pass


_engine = None
async_session_factory: async_sessionmaker[AsyncSession] = None  # type: ignore


async def init_db() -> None:
    global _engine, async_session_factory
    settings = get_settings()
    _engine = create_async_engine(
        settings.database_url,
        echo=not settings.is_production,
        pool_size=10,
        max_overflow=20,
    )
    async_session_factory = async_sessionmaker(
        _engine, class_=AsyncSession, expire_on_commit=False
    )

    # Create tables (in dev; use Alembic in prod)
    if not settings.is_production:
        async with _engine.begin() as conn:
            from app.models import all_models  # noqa: F401 — import all models so metadata is populated
            await conn.run_sync(Base.metadata.create_all)


async def get_session():
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise

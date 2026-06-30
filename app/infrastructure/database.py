import os
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.data.models import Base

engine = None
async_session_maker = None


async def init_db(database_url: str):
    global engine, async_session_maker

    if database_url.startswith("sqlite"):
        # Extract file path: "sqlite+aiosqlite:///./path/to/db.sqlite"
        db_url = database_url.replace("sqlite+aiosqlite:///", "", 1)
        if db_url and db_url != ":memory:":
            db_path = Path(db_url)
            db_dir = db_path.parent
            if not db_dir.exists():
                db_dir.mkdir(parents=True, exist_ok=True)
            if not os.access(str(db_dir), os.W_OK):
                raise RuntimeError(
                    f"Database directory '{db_dir}' is not writable. "
                    f"Ensure the container has write permission — "
                    f"mount a writable volume or use a different DATABASE_URL."
                )

    engine = create_async_engine(database_url, echo=False)
    async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    if async_session_maker is None:
        raise RuntimeError("Database not initialized")
    async with async_session_maker() as session:
        yield session


async def close_db():
    global engine
    if engine:
        await engine.dispose()

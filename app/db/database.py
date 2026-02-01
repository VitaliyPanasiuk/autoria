"""Настройка асинхронного подключения к PostgreSQL через SQLAlchemy"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.db.config import db_config

# Базовый класс для моделей
Base = declarative_base()

# Асинхронный движок SQLAlchemy
engine = create_async_engine(
    db_config.database_url,
    echo=False,
)

# Фабрика сессий для асинхронной работы
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Алиас для обратной совместимости
AsyncSessionLocal = async_session_maker


async def get_session():
    """
    Генератор для получения асинхронной сессии БД.
    Использование:
        async for session in get_session():
            result = await session.execute(select(Car))
            break  # сессия автоматически закроется после выхода из цикла
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def create_session() -> AsyncSession:
    """
    Создает новую асинхронную сессию БД.
    Использование:
        session = await create_session()
        try:
            result = await session.execute(select(Car))
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
    """
    return async_session_maker()


async def init_db():
    """Инициализация базы данных - создание всех таблиц"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """Закрытие соединений с базой данных"""
    await engine.dispose()

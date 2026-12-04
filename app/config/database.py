import os

from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config.settings import get_settings


settings = get_settings() 

DATABASE_URL = settings.DATABASE_URL.get_secret_value()


engine = create_engine(
    DATABASE_URL,
echo=False,
pool_pre_ping=True,
pool_recycle=1800,
    pool_size=20,
    max_overflow=0
)


SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)

Base = declarative_base()

def get_session() -> Generator:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
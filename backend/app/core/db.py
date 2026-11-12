from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import settings

Base = declarative_base()
engine_options = {"connect_args": {"check_same_thread": False}} if settings.DATABASE_URL.startswith("sqlite") else {}
if settings.DATABASE_URL.startswith("sqlite") and settings.DATABASE_URL != "sqlite:///:memory:":
    Path(settings.DATABASE_URL.removeprefix("sqlite:///" )).parent.mkdir(parents=True, exist_ok=True)
engine = create_engine(settings.DATABASE_URL, echo=False, future=True, **engine_options)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def ensure_schema(bind=engine) -> None:
    Base.metadata.create_all(bind=bind)
    if bind.dialect.name == "sqlite":
        columns = {column["name"] for column in inspect(bind).get_columns("data_quality_log")}
        if "invalid_timestamp_rows" not in columns:
            with bind.begin() as connection:
                connection.execute(text("ALTER TABLE data_quality_log ADD COLUMN invalid_timestamp_rows INTEGER DEFAULT 0"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

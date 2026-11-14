"""Модуль подключения и инициализации базы данных SQLite."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "reminders.db"
SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"


def get_db_connection(
    db_path: Optional[Path | str] = None,
) -> sqlite3.Connection:
    """Создаёт SQLite-подключение с доступом к строкам по именам."""
    target_path = Path(db_path) if db_path else DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def get_db(
    db_path: Optional[Path | str] = None,
) -> Generator[sqlite3.Connection, None, None]:
    """Управляет транзакцией и закрывает SQLite-подключение."""
    conn = get_db_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(
    db_path: Optional[Path | str] = None,
    schema_path: Optional[Path | str] = None,
) -> None:
    """Создаёт таблицы и индексы из schema.sql."""
    schema_file = Path(schema_path) if schema_path else SCHEMA_PATH
    if not schema_file.exists():
        raise FileNotFoundError(f"Файл схемы не найден: {schema_file}")
    with get_db(db_path) as conn:
        conn.executescript(schema_file.read_text(encoding="utf-8"))

# src/database/manager_database.py
import os
from typing import Optional
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.engine import Engine

from src.constants import DATABASE_URL
from src.database.schema import CREATE_TABLE_SQL, CREATE_INDEX_SQL
from src.utils.logger import get_logger


class DatabaseManager:
    """
    High-level manager responsible for initializing the SQLAlchemy engine
    (supporting both PostgreSQL and SQLite) and ensuring schema/migrations are applied.
    """

    def __init__(self, database_url: Optional[str] = None):
        self.logger = get_logger(self.__class__.__name__)
        self.database_url = (database_url or DATABASE_URL).strip()
        self.is_sqlite = self.database_url.startswith("sqlite")

        if self.is_sqlite:
            db_file = self.database_url.replace("sqlite:///", "", 1)
            if db_file and db_file != ":memory:":
                parent_dir = os.path.dirname(os.path.abspath(db_file))
                if parent_dir:
                    os.makedirs(parent_dir, exist_ok=True)
            self.engine: Engine = create_engine(
                self.database_url,
                connect_args={"check_same_thread": False},
                future=True,
            )

            @event.listens_for(self.engine, "connect")
            def _set_sqlite_pragma(dbapi_connection, _connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA journal_mode=WAL;")
                cursor.execute("PRAGMA synchronous=NORMAL;")
                cursor.close()
        else:
            self.engine: Engine = create_engine(
                self.database_url,
                pool_pre_ping=True,
                pool_size=5,
                max_overflow=10,
                future=True,
            )

        self._init_tables()

    def _init_tables(self):
        """
        Executes table creation scripts, applies backward-compatible column migrations,
        and ensures performance indexes exist.
        """
        with self.engine.begin() as conn:
            for sql in CREATE_TABLE_SQL.strip().split(";"):
                stmt = sql.strip()
                if stmt:
                    conn.execute(text(stmt))

            inspector = inspect(conn)
            existing_cols = {col["name"] for col in inspector.get_columns("articles")}

            migrations = {
                "connected": "ALTER TABLE articles ADD COLUMN connected INTEGER DEFAULT 0",
                "lead_score": "ALTER TABLE articles ADD COLUMN lead_score INTEGER DEFAULT 50",
                "filter_tags": "ALTER TABLE articles ADD COLUMN filter_tags TEXT DEFAULT ''",
                "content_hash": "ALTER TABLE articles ADD COLUMN content_hash TEXT DEFAULT ''",
            }
            for col_name, alter_sql in migrations.items():
                if existing_cols and col_name not in existing_cols:
                    self.logger.info(f"Upgrading database: adding '{col_name}' column to 'articles' table.")
                    conn.execute(text(alter_sql))

            for idx_sql in CREATE_INDEX_SQL.strip().split(";"):
                stmt = idx_sql.strip()
                if stmt:
                    conn.execute(text(stmt))

        backend = "SQLite" if self.is_sqlite else "PostgreSQL"
        self.logger.info(f"Database initialized successfully ({backend}).")

    def get_engine(self) -> Engine:
        """Returns the active SQLAlchemy Engine."""
        return self.engine

    def get_db(self) -> Engine:
        """Alias kept for backward compatibility."""
        return self.engine

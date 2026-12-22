# src/database/manager_database.py
from PySide6.QtSql import QSqlDatabase, QSqlQuery
from src.database.qt_database import QtDatabase
from src.utils.logger import get_logger
from src.database.schema import CREATE_TABLE_SQL


class DatabaseManager:
    """
    High-level manager responsible for initializing the database connection 
    and ensuring the required schema is applied.
    """
    def __init__(self):
        """
        Initializes the database instance and runs table creation scripts.
        
        Raises:
            ConnectionError: If the underlying QtDatabase fails to establish a connection.
        """
        self.db_instance = QtDatabase()
        if not self.db_instance.connect():
            raise ConnectionError("Could not connect to the database.")

        self.db = self.db_instance.get_db()
        self.logger = get_logger(self.__class__.__name__)
        self._init_tables()

    def _init_tables(self):
        """
        Parses the schema definition and executes table creation queries sequentially.
        """
        query = QSqlQuery(self.db)
        for sql in CREATE_TABLE_SQL.strip().split(";"):
            sql = sql.strip()
            if not sql:
                continue
            if not query.exec(sql):
                self.logger.error(f"Error creating tables: {query.lastError().text()}.")
        else:
            self.logger.info("All tables have been created or already exist.")

        # Check if 'connected' column exists in articles table, add it if not present
        if query.exec("PRAGMA table_info(articles)"):
            columns = []
            while query.next():
                columns.append(query.value("name"))
            if columns and "connected" not in columns:
                self.logger.info("Upgrading database: adding 'connected' column to 'articles' table.")
                if not query.exec("ALTER TABLE articles ADD COLUMN connected INTEGER DEFAULT 0"):
                    self.logger.error(f"Failed to add 'connected' column: {query.lastError().text()}")
                else:
                    self.logger.info("Successfully added 'connected' column to 'articles'.")

    def get_db(self) -> QSqlDatabase:
        """
        Returns the active QSqlDatabase connection object.
        """
        return self.db_instance.get_db()
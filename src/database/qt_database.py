# src/database/qt_database.py

from PySide6.QtSql import QSqlDatabase, QSqlQuery
from src.utils.logger import get_logger
from src.constants import DB_PATH

class QtDatabase:
    """
    Singleton class managing the low-level QSqlDatabase connection lifecycle.
    """
    _instance = None
    _db = None
    db_path = DB_PATH

    def __new__(cls):
        """
        Ensures a single instance of QtDatabase is created and configures the SQLite driver.
        """
        if cls._instance is None:
            cls._instance = super(QtDatabase, cls).__new__(cls)
            cls._instance.logger = get_logger(cls.__name__)
            cls._instance._db = QSqlDatabase.addDatabase("QSQLITE")
            cls._instance._db.setDatabaseName(cls.db_path)

        return cls._instance

    def connect(self) -> bool:
        """
        Attempts to open the database file.
        
        Returns:
            bool: True if connection is successful or already open, False otherwise.
        """
        if not self._db.isOpen():
            if self._db.open():
                self.logger.info("Database connection succeeded.")
                # Set journal mode to WAL for concurrency and resiliency against corruption
                query = QSqlQuery(self._db)
                if query.exec("PRAGMA journal_mode=WAL;"):
                    self.logger.info("Database journal mode set to WAL.")
                else:
                    self.logger.warning(
                        f"Failed to set WAL journal mode: {query.lastError().text()}"
                    )
                return True
            else:
                self.logger.error(
                    f"Database connection failed: {self._db.lastError().text()}."
                )
                return False
        return True

    def get_db(self) -> QSqlDatabase:
        """
        Retrieves the current database connection.

        Raises:
            ConnectionError: If the database connection is unavailable or not open.
        """
        if self._db and self._db.isOpen():
            return self._db
        self.logger.error("Database connection is not available.")
        raise ConnectionError("Database connection is not open.")

    def close_connection(self):
        """
        Closes the active database connection.
        """
        if self._db and self._db.isOpen():
            self._db.close()
            self.logger.info("Database connection has been closed.")

    def is_connected(self) -> bool:
        """
        Checks the current connectivity status.
        """
        return self._db and self._db.isOpen()

    def get_error(self):
        """
        Retrieves the last error reported by the database driver.
        """
        if self._db:
            return self._db.lastError()
        return None

    def __del__(self):
        """
        Ensures the connection is closed when the object is destroyed.
        """
        self.close_connection()
# src/repositories/base_repository.py

from PySide6.QtSql import QSqlDatabase
from src.database.manager_database import DatabaseManager
from src.utils.logger import get_logger

class BaseRepository:
    """
    Base repository class providing database access and logging utilities.
    """
    def __init__(self, db_manager: DatabaseManager):
        self.db: QSqlDatabase = db_manager.get_db()
        self.logger = get_logger(self.__class__.__name__)
        
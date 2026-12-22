# src/repositories/base_repository.py
from sqlalchemy.engine import Engine
from src.database.manager_database import DatabaseManager
from src.utils.logger import get_logger


class BaseRepository:
    """
    Base repository class providing SQLAlchemy engine access and logging utilities.
    """

    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.engine: Engine = db_manager.get_engine()
        self.logger = get_logger(self.__class__.__name__)

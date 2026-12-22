# src/controllers/manager_controllers.py
from src.services.manager_services import ServiceManager

from src.robot.robot_manager import RobotManager
from src.drivers.redis_driver import RedisDriver
from src.controllers.article_controller import ArticleController
from src.controllers.blacklist_controller import BlacklistController
class ControllerManager:
    """
    Centralized manager for all application controllers.
    Acts as the primary bridge between the PySide6 UI views and the backend services.
    """

    def __init__(self, service_manager: ServiceManager, redis_driver: RedisDriver):
        """
        Initializes the ControllerManager with injected services.
        """
        self.service_manager = service_manager
        self.redis_driver = redis_driver
        self.articles = ArticleController(self.service_manager, self.redis_driver)
        self.blacklists = BlacklistController(self.service_manager, self.redis_driver)
        self.robot_manager = RobotManager(self.redis_driver, self.service_manager)
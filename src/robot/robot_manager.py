from PySide6.QtCore import QObject, Signal
from src.utils.logger import get_logger
from src.robot.camoufox_controller import CamoufoxWorker
from src.drivers.redis_driver import RedisDriver
from src.services.manager_services import ServiceManager

class RobotManager(QObject):
    """
    Manages the lifecycle of multiple crawler worker threads.
    """
    log_signal = Signal(str)
    finished_signal = Signal()

    def __init__(self, redis_driver: RedisDriver, service_manager: ServiceManager):
        """
        Initializes the RobotManager with shared drivers and services.

        Args:
            redis_driver (RedisDriver): Shared Redis driver instance.
            service_manager (ServiceManager): Shared service manager instance.
        """
        super().__init__()
        self.logger = get_logger(self.__class__.__name__)
        self.redis = redis_driver
        self.services = service_manager
        self.workers = []

    def start_crawling(self, config_data: dict):
        """
        Spawns worker threads based on the provided configuration.

        Args:
            config_data (dict): Dictionary containing profile paths and search parameters.
        """
        self._emit_log("🚀 Starting Crawler system initialization...")
        
        # Warm up the cache once on the Main Thread safely
        self.redis.warm_up_cache(self.services.repo_manager)
        
        udds = config_data.get("user_data_dirs", [])
        self._emit_log(f"⚙️ Preparing to launch {len(udds)} worker threads...")

        self.workers.clear()
        
        for idx, udd_path in enumerate(udds):
            worker = CamoufoxWorker(
                worker_id=idx+1, 
                udd_path=udd_path, 
                config=config_data, 
                redis_driver=self.redis, 
                service_manager=self.services
            )
            worker.log_signal.connect(self._emit_log)
            worker.finished.connect(self._check_all_finished)
            worker.data_extracted_signal.connect(self._save_to_database)
            self.workers.append(worker)

        for worker in self.workers:
            worker.start()

    def _emit_log(self, message: str):
        """
        Forwards logs from workers to the UI layer.

        Args:
            message (str): Log message to emit.
        """
        self.log_signal.emit(message)

    def _check_all_finished(self):
        """
        Verifies if all active workers have completed their execution.
        """
        if all(not worker.isRunning() for worker in self.workers):
            self._emit_log("🎉 ALL THREADS HAVE COMPLETED THEIR TASKS!")
            self.finished_signal.emit()

    def _save_to_database(self, data: dict):
        """This function runs on the Main Thread, ensuring thread safety for SQLite."""
        success = self.services.articles.create_article(
            status = data.get("status", 0),
            author_name=data.get('author_name', ''),
            author_id=data.get('author_id', ''),
            article_url=data.get('url', ''),
            article_content=data.get('content', ''),
            phone_number=data.get('phone_number', '')
        )
        if success:
            self._emit_log(f"✅ Successfully saved article from {data.get('author_id')} to the database.")
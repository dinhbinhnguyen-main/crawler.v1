from PySide6.QtCore import QObject, Signal
from src.utils.logger import get_logger
from src.robot.camoufox_controller import CamoufoxWorker
from src.robot.extractor import Extractor
from src.drivers.redis_driver import RedisDriver
from src.services.manager_services import ServiceManager
from src.constants import BLOCKED_AUTHOR_NAMES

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
        self._pending_workers = []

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
        self._pending_workers.clear()

        just_open = config_data.get("just_open_browser", False)
        max_concurrent = len(udds) if just_open else max(1, int(config_data.get("runtime", {}).get("max_workers", 2)))
        
        for idx, udd_path in enumerate(udds):
            worker = CamoufoxWorker(
                worker_id=idx+1, 
                udd_path=udd_path, 
                config=config_data, 
                redis_driver=self.redis, 
                service_manager=self.services
            )
            worker.log_signal.connect(self._emit_log)
            worker.finished.connect(self._on_worker_finished)
            worker.data_extracted_signal.connect(self._save_to_database)
            self.workers.append(worker)
            self._pending_workers.append(worker)

        self._emit_log(f"⚡ Concurrency limit: max {max_concurrent} browser worker(s) at a time.")
        for _ in range(min(max_concurrent, len(self._pending_workers))):
            next_worker = self._pending_workers.pop(0)
            next_worker.start()

    def _emit_log(self, message: str):
        """
        Forwards logs from workers to the UI layer.

        Args:
            message (str): Log message to emit.
        """
        self.log_signal.emit(message)

    def _on_worker_finished(self):
        """
        Starts the next queued worker if any, or emits finished_signal when all complete.
        """
        if self._pending_workers:
            next_worker = self._pending_workers.pop(0)
            next_worker.start()
            return

        if all(not worker.isRunning() for worker in self.workers):
            self._emit_log("🎉 ALL THREADS HAVE COMPLETED THEIR TASKS!")
            self.finished_signal.emit()

    def _save_to_database(self, data: dict):
        """This function runs on the Main Thread, ensuring thread safety."""
        author_name = data.get('author_name', '').strip()
        if author_name.lower() in BLOCKED_AUTHOR_NAMES:
            self._emit_log(f"🛑 Ignored article: Author '{author_name}' is blocked.")
            return

        author_id = data.get('author_id', '')
        content = data.get('content', '')
        phone_str = data.get('phone_number', '')
        phones = data.get('phones') or [p.strip() for p in phone_str.split(',') if p.strip()]

        author_count, phone_count = self.services.articles.count_distinct_posts_by_author_or_phones(
            author_id, phones
        )
        lead_score, filter_tags = Extractor.score_article(
            content=content,
            author_id=author_id,
            phones=phones,
            author_post_count=author_count,
            phone_post_count=phone_count,
        )

        success = self.services.articles.create_article(
            status=data.get("status", 0),
            author_name=author_name,
            author_id=author_id,
            article_url=data.get('url', ''),
            article_content=content,
            phone_number=phone_str,
            lead_score=lead_score,
            filter_tags=filter_tags,
            content_hash=data.get('content_hash', ''),
        )
        if success:
            tag_info = f" [{filter_tags}]" if filter_tags else ""
            self._emit_log(
                f"✅ Saved article from {author_id} (Score: {lead_score}{tag_info})."
            )
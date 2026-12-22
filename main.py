# main.py
import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
os.environ["XDG_CACHE_HOME"] = os.path.join(current_dir, "bin")

from PySide6.QtWidgets import QApplication

from src.repositories.manager_repositories import RepositoryManager
from src.services.manager_services import ServiceManager
from src.controllers.manager_controllers import ControllerManager
from src.views.main_window import MainWindow
from src.drivers.redis_driver import RedisDriver
from src.constants import REDIS_HOST, REDIS_PORT

def main():
    """
    Main entry point for the Facebook Crawler and Database Manager application.
    Initializes the application, sets up dependency injection across all layers, 
    and starts the UI event loop.
    """
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    try:
        repo_manager = RepositoryManager()

        service_manager = ServiceManager(repo_manager)

        redis_driver = RedisDriver()

        controller_manager = ControllerManager(service_manager, redis_driver)

        window = MainWindow(controller_manager)
        window.show()

        if not redis_driver.ping():
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(
                window,
                "Redis Connection Warning",
                f"Cannot connect to the Redis server (expected on {REDIS_HOST}:{REDIS_PORT}).\n\n"
                "Please ensure the Redis service is running, otherwise the crawler will fail to run and match the blacklist."
            )

        def on_app_exit():
            print("Committing pending deletions to database...")
            controller_manager.articles.commit_deletions()

        app.aboutToQuit.connect(on_app_exit)

        sys.exit(app.exec())

    except Exception as e:
        print(f"Critical System Error during initialization: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
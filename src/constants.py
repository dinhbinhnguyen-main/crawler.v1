import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

DB_PATH = os.path.join(BASE_DIR, "bin", "database", "database.db")
DATABASE_URL = os.getenv("DATABASE_URL", "").strip() or f"sqlite:///{DB_PATH}"

REDIS_HOST = os.getenv("REDIS_HOST", "localhost").strip() or "localhost"
REDIS_PORT = int(os.getenv("REDIS_PORT", "6380"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "").strip() or None
REDIS_DB = int(os.getenv("REDIS_DB", "0"))

BLOCKED_AUTHOR_NAMES = {
    "anonymous participant",
    "người tham gia ẩn danh",
    "thành viên ẩn danh",
}

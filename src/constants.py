import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "bin", "database", "database.db")

BLOCKED_AUTHOR_NAMES = {
    "anonymous participant",
    "người tham gia ẩn danh",
    "thành viên ẩn danh",
}

import os
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.controllers.blacklist_controller import BlacklistController
from src.database.manager_database import DatabaseManager
from src.entities import Articles
from src.repositories.manager_repositories import RepositoryManager
from src.services.manager_services import ServiceManager


class FakeRedis:
    def __init__(self):
        self.phones = set()
        self.authors = set()

    def add_phone(self, p):
        self.phones.add(p)

    def remove_phone(self, p):
        self.phones.discard(p)

    def add_author(self, a):
        self.authors.add(a)

    def remove_author(self, a):
        self.authors.discard(a)


class TestRepositoryAndBlacklistSync(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "test.db")
        self.db_manager = DatabaseManager(database_url=f"sqlite:///{self.db_path}")
        self.repo_manager = RepositoryManager(db_manager=self.db_manager)
        self.service_manager = ServiceManager(self.repo_manager)
        self.fake_redis = FakeRedis()
        self.bl_controller = BlacklistController(self.service_manager, self.fake_redis)

    def tearDown(self):
        self.db_manager.get_engine().dispose()
        self.tmp_dir.cleanup()

    def test_pagination_ordered_by_score_and_dedup_url(self):
        a1 = Articles(
            author_name="Low Score",
            author_id="u1",
            phone_number="",
            article_url="https://fb.com/1",
            article_content="No phone",
            lead_score=25,
            filter_tags="NO_PHONE",
            content_hash="h1",
        )
        a1.mark_created()
        a2 = Articles(
            author_name="High Score",
            author_id="u2",
            phone_number="0901234567",
            article_url="https://fb.com/2",
            article_content="Chính chủ miễn môi giới",
            lead_score=95,
            filter_tags="NO_BROKER_CLAIM, OWNER_SIGNAL",
            content_hash="h2",
        )
        a2.mark_created()

        self.assertTrue(self.repo_manager.articles.insert(a1))
        self.assertTrue(self.repo_manager.articles.insert(a2))
        self.assertFalse(self.repo_manager.articles.insert(a2))

        page = self.repo_manager.articles.get_articles_paginated(limit=10, offset=0)
        self.assertEqual([a.author_name for a in page], ["High Score", "Low Score"])

        author_cnt, phone_cnt = self.repo_manager.articles.count_distinct_posts_by_author_or_phones(
            "u2", ["0901234567"]
        )
        self.assertEqual(author_cnt, 1)
        self.assertEqual(phone_cnt, 1)

    def test_blacklist_controller_syncs_redis(self):
        ok, _ = self.bl_controller.add_phone("0901.234.567")
        self.assertTrue(ok)
        self.assertIn("0901234567", self.fake_redis.phones)

        ok, _ = self.bl_controller.remove_phone("0901234567")
        self.assertTrue(ok)
        self.assertNotIn("0901234567", self.fake_redis.phones)

        ok, _ = self.bl_controller.add_author("1000999888")
        self.assertTrue(ok)
        self.assertIn("1000999888", self.fake_redis.authors)


if __name__ == "__main__":
    unittest.main(verbosity=2)

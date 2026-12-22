from typing import Optional
import redis
from src.constants import REDIS_HOST, REDIS_PORT, REDIS_PASSWORD, REDIS_DB
from src.repositories.manager_repositories import RepositoryManager


class RedisDriver:
    """
    Manages Redis connections to provide fast O(1) lookups for caching.
    Handles blacklisted entities, processed posts, and content-hash deduplication.
    """

    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        db: Optional[int] = None,
        password: Optional[str] = None,
    ):
        """
        Initializes the Redis connection pool and defines set keys.
        """
        self.pool = redis.ConnectionPool(
            host=host or REDIS_HOST,
            port=port if port is not None else REDIS_PORT,
            db=db if db is not None else REDIS_DB,
            password=password if password is not None else REDIS_PASSWORD,
            decode_responses=True,
            socket_connect_timeout=3,
            socket_timeout=3,
        )
        self.client = redis.Redis(connection_pool=self.pool)

        # Redis Sets
        self.SET_UIDS = "blacklist:uids"
        self.SET_PHONES = "blacklist:phones"
        self.SET_POSTS = "processed:posts"
        self.SET_CONTENT_HASHES = "processed:content_hashes"

    def ping(self) -> bool:
        """
        Checks if the Redis server is reachable.
        """
        try:
            return bool(self.client.ping())
        except redis.RedisError:
            return False

    def warm_up_cache(self, repo_manager: RepositoryManager) -> None:
        """
        Loads articles, content hashes, and blacklists from the database into Redis sets.
        Provides O(1) checking during crawling and real-time sync across devices.
        """
        print("⏳ Warming up Redis cache from Database...")

        try:
            articles = repo_manager.articles.get_all()
            blacklisted_phones = repo_manager.blacklist_phones.get_all()
            blacklisted_authors = repo_manager.blacklist_authors.get_all()

            pipeline = self.client.pipeline()
            pipeline.delete(self.SET_PHONES, self.SET_UIDS, self.SET_POSTS, self.SET_CONTENT_HASHES)

            hash_count = 0
            for article in articles:
                if article.article_url:
                    pipeline.sadd(self.SET_POSTS, article.article_url)
                if getattr(article, "content_hash", ""):
                    pipeline.sadd(self.SET_CONTENT_HASHES, article.content_hash)
                    hash_count += 1

            for p in blacklisted_phones:
                if p.phone_number:
                    pipeline.sadd(self.SET_PHONES, p.phone_number)

            for a in blacklisted_authors:
                if a.author_id:
                    pipeline.sadd(self.SET_UIDS, a.author_id)

            pipeline.execute()
            print(
                f"✅ Redis Cache warmed up! Loaded {len(articles)} posts, "
                f"{hash_count} content hashes, {len(blacklisted_phones)} phones, "
                f"{len(blacklisted_authors)} author UIDs."
            )
        except Exception as e:
            print(f"❌ Failed to warm up Redis cache: {str(e)}")

    # --- BLACKLIST METHODS ---

    def is_phone_blacklisted(self, phone_number: str) -> bool:
        if not phone_number:
            return False
        try:
            return bool(self.client.sismember(self.SET_PHONES, phone_number))
        except redis.RedisError:
            return False

    def add_phone(self, phone_number: str) -> None:
        if not phone_number:
            return
        try:
            self.client.sadd(self.SET_PHONES, phone_number)
        except redis.RedisError:
            pass

    def remove_phone(self, phone_number: str) -> None:
        if not phone_number:
            return
        try:
            self.client.srem(self.SET_PHONES, phone_number)
        except redis.RedisError:
            pass

    def is_author_blacklisted(self, author_id: str) -> bool:
        if not author_id:
            return False
        try:
            return bool(self.client.sismember(self.SET_UIDS, author_id))
        except redis.RedisError:
            return False

    def add_author(self, author_id: str) -> None:
        if not author_id:
            return
        try:
            self.client.sadd(self.SET_UIDS, author_id)
        except redis.RedisError:
            pass

    def remove_author(self, author_id: str) -> None:
        if not author_id:
            return
        try:
            self.client.srem(self.SET_UIDS, author_id)
        except redis.RedisError:
            pass

    # --- PROCESSED POSTS & CONTENT DEDUP METHODS ---

    def is_post_processed(self, article_url: str) -> bool:
        if not article_url:
            return False
        try:
            return bool(self.client.sismember(self.SET_POSTS, article_url))
        except redis.RedisError:
            return False

    def mark_post_processed(self, article_url: str) -> None:
        if not article_url:
            return
        try:
            self.client.sadd(self.SET_POSTS, article_url)
        except redis.RedisError:
            pass

    def is_content_processed(self, content_hash: str) -> bool:
        if not content_hash:
            return False
        try:
            return bool(self.client.sismember(self.SET_CONTENT_HASHES, content_hash))
        except redis.RedisError:
            return False

    def mark_content_processed(self, content_hash: str) -> None:
        if not content_hash:
            return
        try:
            self.client.sadd(self.SET_CONTENT_HASHES, content_hash)
        except redis.RedisError:
            pass

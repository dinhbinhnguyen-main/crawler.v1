import redis
from src.repositories.manager_repositories import RepositoryManager

class RedisDriver:
    """
    Manages Redis connections to provide fast O(1) lookups for caching.
    Handles blacklisted entities and processed posts synchronization.
    """
    def __init__(self, host: str = 'localhost', port: int = 6380, db: int = 0):
        """
        Initializes the Redis connection pool and defines set keys.
        """
        self.pool = redis.ConnectionPool(
            host=host, 
            port=port, 
            db=db, 
            decode_responses=True
        )
        self.client = redis.Redis(connection_pool=self.pool)
        
        # Redis Sets
        self.SET_UIDS = "blacklist:uids"
        self.SET_PHONES = "blacklist:phones"
        self.SET_POSTS = "processed:posts"

    def ping(self) -> bool:
        """
        Checks if the Redis server is reachable.
        """
        try:
            return self.client.ping()
        except redis.ConnectionError:
            return False

    def warm_up_cache(self, repo_manager: RepositoryManager) -> None:
        """
        Loads data from the SQLite Database into Redis sets on system startup.
        This provides in-memory O(1) checking during the crawling process.

        Args:
            repo_manager: The centralized repository manager to fetch SQL data.
        """
        print("⏳ Warming up Redis cache from SQLite Database...")
        
        try:
            # Fetch data from Repositories (Only articles/posts)
            articles = repo_manager.articles.get_all()
            
            # Use Redis Pipeline for bulk insertion (faster performance)
            pipeline = self.client.pipeline()
            
            # Clear existing sets to avoid stale data
            pipeline.delete(self.SET_PHONES, self.SET_UIDS, self.SET_POSTS)
                
            # Load Processed Posts (Using article_url as the unique identifier)
            for article in articles:
                pipeline.sadd(self.SET_POSTS, article.article_url)
            
            pipeline.execute()
            print(f"✅ Redis Cache warmed up! Loaded {len(articles)} Posts.")
            
        except Exception as e:
            print(f"❌ Failed to warm up Redis cache: {str(e)}")

    # --- BLACKLIST METHODS ---

    def is_phone_blacklisted(self, phone_number: str) -> bool:
        if not phone_number: return False
        return self.client.sismember(self.SET_PHONES, phone_number)

    def add_phone(self, phone_number: str) -> None:
        self.client.sadd(self.SET_PHONES, phone_number)

    def remove_phone(self, phone_number: str) -> None:
        self.client.srem(self.SET_PHONES, phone_number)

    def is_author_blacklisted(self, author_id: str) -> bool:
        if not author_id: return False
        return self.client.sismember(self.SET_UIDS, author_id)

    def add_author(self, author_id: str) -> None:
        self.client.sadd(self.SET_UIDS, author_id)

    def remove_author(self, author_id: str) -> None:
        self.client.srem(self.SET_UIDS, author_id)

    # --- PROCESSED POSTS METHODS ---

    def is_post_processed(self, article_url: str) -> bool:
        """
        Checks if an article URL has already been processed and saved.
        """
        if not article_url: return False
        return self.client.sismember(self.SET_POSTS, article_url)

    def mark_post_processed(self, article_url: str) -> None:
        """
        Marks an article URL as processed in Redis.
        """
        self.client.sadd(self.SET_POSTS, article_url)
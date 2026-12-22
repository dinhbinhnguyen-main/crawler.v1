import os
import re
import time
import sqlite3
import traceback
import urllib.parse
from typing import List, Dict, Any
from PySide6.QtCore import QThread, Signal
from camoufox.sync_api import Camoufox
from playwright.sync_api import Page, Locator, TimeoutError

from src.robot.extractor import Extractor
from src.utils.logger import get_logger
from src.drivers.redis_driver import RedisDriver
from src.services.manager_services import ServiceManager
from src.constants import DB_PATH, BLOCKED_AUTHOR_NAMES

class CssSelector:
    """
    Holds CSS selectors used for extracting data from Facebook's DOM.
    """
    article = 'div[data-virtualized="false"]:has(div[data-virtualized="false"])'
    article_info = 'span[dir="ltr"]'
    message = 'div[data-ad-comet-preview="message"][data-ad-preview="message"], [data-ad-rendering-role="story_message"]'
    readmore_btn = 'div[role="button"]'

class UILogger:
    """
    A Proxy Logger that automatically forwards logs to the UI via Signals,
    while keeping standard terminal logging intact. Ignores 'debug' for UI.
    """
    def __init__(self, base_logger, signal: Signal):
        self.base_logger = base_logger
        self.signal = signal

    def debug(self, msg, *args, **kwargs):
        self.base_logger.debug(msg, *args, **kwargs)

    def info(self, msg, *args, **kwargs):
        self.base_logger.info(msg, *args, **kwargs)
        self.signal.emit(str(msg))

    def warning(self, msg, *args, **kwargs):
        self.base_logger.warning(msg, *args, **kwargs)
        self.signal.emit(f"⚠️ {msg}")

    def error(self, msg, *args, **kwargs):
        self.base_logger.error(msg, *args, **kwargs)
        self.signal.emit(f"❌ {msg}")

    def exception(self, msg, *args, **kwargs):
        self.base_logger.exception(msg, *args, **kwargs)
        self.signal.emit(f"💥 {msg}")

class CamoufoxWorker(QThread):
    """
    Worker thread responsible for running the Camoufox browser instance
    and performing the crawling logic for Facebook groups.
    """
    log_signal = Signal(str)
    data_extracted_signal = Signal(dict)
    BLOCKED_RESOURCE_TYPES = {"image", "media", "font"}

    def __init__(self, worker_id: int, udd_path: str, config: dict, redis_driver: RedisDriver, service_manager: ServiceManager):
        super().__init__()
        self.worker_id = worker_id
        self.udd_path = udd_path
        self.config = config
        
        self.redis = redis_driver
        self.services = service_manager
        
        # BỌC LOGGER: Từ nay mọi lệnh self.logger.info/error sẽ tự động đẩy lên UI
        base_logger = get_logger(self.__class__.__name__)
        self.logger = UILogger(base_logger, self.log_signal)
        
        self.extractor = Extractor(self.config['keywords'])
        self.target_groups = self.config['runtime'].get('groups', 1)
        self.posts_per_group = self.config['runtime'].get('posts', 200)
        self._blacklisted_authors: set[str] | None = None
        self._blacklisted_phones: set[str] | None = None

    def run(self):
        try:
            just_open = self.config.get('just_open_browser', False)
            show_window = True if just_open else self.config.get('runtime', {}).get('show_window', False)

            # Clean up stale lock files and version marker from previous runs to prevent launch crash
            if self.udd_path and os.path.exists(self.udd_path):
                for lock_name in [".parentlock", "parent.lock", "lock", "compatibility.ini"]:
                    lock_file = os.path.join(self.udd_path, lock_name)
                    if os.path.exists(lock_file):
                        try:
                            os.remove(lock_file)
                            self.logger.info(f"[Worker {self.worker_id}] Cleaned up stale lock file: {lock_name}")
                        except Exception as delete_err:
                            self.logger.warning(f"[Worker {self.worker_id}] Could not delete stale lock file {lock_name}: {delete_err}")

            with Camoufox(
                headless=not show_window,  
                persistent_context=True,
                user_data_dir=self.udd_path
            ) as context:
                if len(context.pages) > 0:
                    page = context.pages[0]
                else:
                    page = context.new_page()
                
                if just_open:
                    self.logger.info(f"[Worker {self.worker_id}] Manual browser session started. Waiting for you to close the browser...")
                    self._safe_goto(page, "https://www.facebook.com/")
                    try:
                        page.wait_for_event(event="close", timeout=0)
                    except Exception as e:
                        self.logger.debug(f"[Worker {self.worker_id}] Page close wait exception: {e}")
                    self.logger.info(f"[Worker {self.worker_id}] Browser closed manually.")
                    return True

                self._setup_resource_blocking(page)
                self._load_blacklists_cache()
                self.logger.info(f"[Worker {self.worker_id}] Navigating to Facebook...")
                groups_data = self._get_groups(page=page, inner_group_names=["bất động sản", "nhà", "đất", "thuê", "sang nhượng"])
                            
                if not groups_data:
                    self.logger.info(f"[Worker {self.worker_id}] No matching groups found. Terminating.")
                    return

                groups_to_scan = groups_data[:self.target_groups]
                self.logger.info(f"[Worker {self.worker_id}] Starting scan for {len(groups_to_scan)} groups...")

                for group_idx, group in enumerate(groups_to_scan):
                    group_name = group['name']
                    self.logger.info(f"[Worker {self.worker_id}] >>> Entering Group {group_idx + 1}/{len(groups_to_scan)}: {group_name} ({group['url']})")
                    
                    for kw_idx, keyword in enumerate(self.extractor.positive_kws):
                        self.logger.info(f"[Worker {self.worker_id}] --- Searching keyword {kw_idx + 1}/{len(self.extractor.positive_kws)}: '{keyword}' ---")
                        self._search_keyword_in_group(page, group['url'], keyword)
                    
                    self.logger.info(f"[Worker {self.worker_id}] Finished all keywords for group: {group_name}")
                
                self.logger.info(f"[Worker {self.worker_id}] All groups processed. Worker {self.worker_id} completed its tasks.")

            return True
        except Exception as e:
            self.logger.exception(f"[Worker {self.worker_id}] Runtime Error: {str(e)}")
            return False
        finally:
            self.logger.info(f"[Worker {self.worker_id}] Thread execution completed.")

    def _get_groups(self, page: Page, inner_group_names: List[str]) -> List[Dict[str, str]]:
        if not self._safe_goto(page, "https://www.facebook.com/groups/feed/"):
            self.logger.warning(f"[Worker {self.worker_id}] Failed to navigate to groups feed. Skipping group collection.")
            return []
        
        navigation_selector = 'div[aria-label="List of groups"][role="navigation"]'
        groups_data = []
        self.logger.info(f"[Worker {self.worker_id}] Loading groups list...")

        try:
            self.logger.info(f"[Worker {self.worker_id}] Waiting for groups list to load...")
            page.wait_for_selector(navigation_selector, timeout=60_000)
            nav_locator = page.locator(navigation_selector).first
            previous_count = 0
            retries = 0
            max_retries = 3

            while retries < max_retries:
                group_links = nav_locator.locator('a[role="link"]')
                current_count = group_links.count()
                if current_count > 0:
                    try:
                        last_element = group_links.nth(current_count - 1)
                        last_element.scroll_into_view_if_needed()
                    except:
                        pass
                
                page.wait_for_timeout(1000) 
                new_count = group_links.count()
                
                if new_count == previous_count:
                    retries += 1
                else:
                    retries = 0
                    previous_count = new_count

            self.logger.info(f"[Worker {self.worker_id}] Successfully retrieved {previous_count} groups.")
            for link in group_links.all():
                name = link.inner_text()
                url = link.get_attribute("href")
                groups_data.append({
                    "name": name,
                    "url": url
                })
        except Exception as e:
            self.logger.error(f"[Worker {self.worker_id}] Error while fetching groups: {e}")

        target_url = '/groups/joins/?nav_source=tab'
        start_index = next((i for i, item in enumerate(groups_data) if item["url"] == target_url), None)
        
        if start_index is not None:
            raw_result = groups_data[start_index + 1:] 
        else:
            raw_result = groups_data
        filtered_result = []

        lower_keywords = [kw.lower() for kw in inner_group_names]

        for group in raw_result:
            group_name_clean = group["name"].replace('\n', ' ').strip().lower()
            if any(keyword in group_name_clean for keyword in lower_keywords):
                filtered_result.append(group)
        
        self.logger.info(f"[Worker {self.worker_id}] Found {len(filtered_result)} groups matching your keywords.")
        return filtered_result

    def _search_keyword_in_group(self, page: Page, group_url: str, keyword: str):
        base_url = group_url if group_url.endswith('/') else f"{group_url}/"
        encoded_kw = urllib.parse.quote(keyword)
        recent_filter = "eyJyZWNlbnRfcG9zdHM6MCI6IntcIm5hbWVcIjpcInJlY2VudF9wb3N0c1wiLFwiYXJnc1wiOlwiXCJ9In0%3D"
        search_url = f"{base_url}search/?q={encoded_kw}&filters={recent_filter}"

        if not self._safe_goto(page, search_url):
            self.logger.warning(f"[Worker {self.worker_id}] Failed to navigate to search results for '{keyword}'. Skipping.")
            return
        self.logger.info(f"[Worker {self.worker_id}] Search results loaded for '{keyword}'. Analyzing...")

        posts_crawled = 0
        empty_retries = 0

        while posts_crawled < self.posts_per_group:
            try:
                page.wait_for_selector(CssSelector.article, timeout=5_000)
                first_article = page.locator(CssSelector.article).first
                extracted_data = self._analyze_article(page, first_article)
                
                if extracted_data:
                    self.process_extracted_data(extracted_data)

                posts_crawled += 1
                empty_retries = 0
                page.wait_for_timeout(150)
            except TimeoutError:
                empty_retries += 1
                if empty_retries >= 5:
                    self.logger.info(f"[Worker {self.worker_id}] No more posts found after multiple scrolls.")
                    break
                self.logger.info(f"[Worker {self.worker_id}] Scrolling down to load more posts...")
                page.mouse.wheel(0, 800)
                page.wait_for_timeout(2000)
            except Exception as e:
                self.logger.error(f"[Worker {self.worker_id}] UNEXPECTED CRASH: {str(e)}")
                # self.logger.debug(traceback.format_exc())
                
                empty_retries += 1
                if empty_retries >= 5: break
                page.mouse.wheel(0, 800)
                page.wait_for_timeout(2000)

    def _setup_resource_blocking(self, page: Page) -> None:
        """Aborts heavy non-essential resources (images, media, fonts) to save RAM/CPU."""
        def _handle_route(route):
            if route.request.resource_type in self.BLOCKED_RESOURCE_TYPES:
                route.abort()
            else:
                route.continue_()

        page.route("**/*", _handle_route)

    def _load_blacklists_cache(self) -> None:
        """Loads author and phone blacklists into memory once to avoid per-post SQLite queries."""
        authors: set[str] = set()
        phones: set[str] = set()
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("SELECT author_id FROM blacklist_author_ids")
            authors = {row[0] for row in cursor.fetchall() if row[0]}
            cursor.execute("SELECT phone_number FROM blacklist_phones")
            phones = {row[0] for row in cursor.fetchall() if row[0]}
            conn.close()
        except Exception as e:
            self.logger.error(f"[Worker {self.worker_id}] Error loading blacklists cache: {e}")
        self._blacklisted_authors = authors
        self._blacklisted_phones = phones

    def _is_author_blacklisted_db(self, author_id: str) -> bool:
        if not author_id:
            return False
        if self._blacklisted_authors is not None:
            return author_id in self._blacklisted_authors
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM blacklist_author_ids WHERE author_id = ?", (author_id,))
            res = cursor.fetchone()
            conn.close()
            return res is not None
        except Exception as e:
            self.logger.error(f"[Worker {self.worker_id}] Error checking blacklisted author in DB: {e}")
            return False

    def _is_phone_blacklisted_db(self, phone_number: str) -> bool:
        if not phone_number:
            return False
        if self._blacklisted_phones is not None:
            return phone_number in self._blacklisted_phones
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM blacklist_phones WHERE phone_number = ?", (phone_number,))
            res = cursor.fetchone()
            conn.close()
            return res is not None
        except Exception as e:
            self.logger.error(f"[Worker {self.worker_id}] Error checking blacklisted phone in DB: {e}")
            return False

    def process_extracted_data(self, data: Dict[str, Any]):
        url = data.get('url')
        author_id = data.get('author_id')
        author_name = data.get('author_name', '')
        content = data.get('content')
        if not url: 
            self.logger.debug(f"[Worker {self.worker_id}] ❌ Error retrieving URL. Skipping.")
            return

        if self.redis.is_post_processed(url):
            self.logger.debug(f"[Worker {self.worker_id}] 🛑 Blocked by Redis: Post already processed.")
            return

        if author_name and author_name.strip().lower() in BLOCKED_AUTHOR_NAMES:
            self.redis.mark_post_processed(url)
            self.logger.debug(f"[Worker {self.worker_id}] 🛑 Blocked by Author Name: '{author_name}' is blocked/anonymous.")
            return

        if author_id and author_id != "unknown_uid" and self._is_author_blacklisted_db(author_id):
            self.redis.mark_post_processed(url)
            self.logger.debug(f"[Worker {self.worker_id}] 🛑 Blocked by Blacklist: Author {author_id} is blacklisted.")
            return

        phones = self.extractor.extract_phones(content)
        phone_number = phones[0] if phones else ""
        if phone_number and self._is_phone_blacklisted_db(phone_number):
            self.redis.mark_post_processed(url)
            self.logger.debug(f"[Worker {self.worker_id}] 🛑 Blocked by Blacklist: Phone {phone_number} is blacklisted.")
            return

        if self.extractor.has_negative_keywords(content):
            self.redis.mark_post_processed(url)
            self.logger.debug(f"[Worker {self.worker_id}] 🛑 Blocked by Negative Keyword: Post contains forbidden keywords.")
            return

        data['phone_number'] = phone_number
        self.redis.mark_post_processed(url)
        self.data_extracted_signal.emit(data)

    def _analyze_article(self, page: Page, article_locator: Locator) -> Dict[str, Any]:
        author_name = ""
        author_url = ""
        author_id = ""
        post_url = ""
        content = ""
        try:
            try:
                article_locator.locator(CssSelector.article_info).first.wait_for(state="attached", timeout=3000)
            except Exception:
                pass

            # Extract author name and profile URL safely
            try:
                article_info_locator = article_locator.locator(CssSelector.article_info)
                if article_info_locator.count() > 0:
                    author_info_locator = article_info_locator.nth(0)
                    author_name = author_info_locator.inner_text()
                    a_elements = author_info_locator.locator('a')
                    target_a = None
                    if a_elements.count() > 0:
                        target_a = a_elements.first
                    else:
                        ancestor_a = author_info_locator.locator('xpath=ancestor::a')
                        if ancestor_a.count() > 0:
                            target_a = ancestor_a.first

                    if target_a is not None:
                        start_time = time.time()
                        while time.time() - start_time < 2.0:
                            author_url = target_a.get_attribute('href') or ""
                            if author_url and not author_url.endswith('#'):
                                break
                            try:
                                target_a.scroll_into_view_if_needed(timeout=500)
                                target_a.focus()
                                target_a.hover(timeout=500)
                            except Exception:
                                pass
                            page.wait_for_timeout(300)
                        author_id = self.extractor.extract_uid(author_url)

                    # Fallback 1: check avatar/named link or explicit user/profile link inside article
                    if (not author_id or author_id == "unknown_uid") and author_name:
                        clean_name = author_name.strip().split("\n")[0].replace('"', '\\"')
                        avatar_a = article_locator.locator(f'a[aria-label="{clean_name}"]').first
                        if avatar_a.count() > 0:
                            av_url = avatar_a.get_attribute('href') or ""
                            av_uid = self.extractor.extract_uid(av_url)
                            if av_uid != "unknown_uid":
                                author_url = av_url
                                author_id = av_uid

                    # Fallback 2: if nth(0) was not the author link (e.g. pinned/group label), look for user/profile link
                    if not author_id or author_id == "unknown_uid":
                        fallback_a = article_locator.locator('a[href*="/user/"], a[href*="profile.php?id="]').first
                        if fallback_a.count() > 0:
                            fb_url = fallback_a.get_attribute('href') or ""
                            fb_uid = self.extractor.extract_uid(fb_url)
                            if fb_uid != "unknown_uid":
                                author_url = fb_url
                                author_id = fb_uid

                    if not author_id or author_id == "unknown_uid":
                        self.logger.warning(
                            f"[Worker {self.worker_id}] ⚠️ unknown_uid | author_name={author_name!r} | raw_author_url={author_url!r}"
                        )

                    if "?" in author_url and "profile.php" not in author_url:
                        author_url = author_url.split("?")[0]
            except Exception as e:
                self.logger.debug(f"Error extracting author info: {e}")

            # Extract post URL safely (requires hover sequence if target is _blank)
            try:
                article_info_locator = article_locator.locator(CssSelector.article_info)
                if article_info_locator.count() > 1:
                    post_info_locator = article_info_locator.nth(1)
                    post_info_url_locator = post_info_locator.locator('a').first
                    if post_info_url_locator.count() > 0:
                        start_time = time.time()
                        while time.time() - start_time < 3: # max 3 seconds wait
                            target_attr = post_info_url_locator.get_attribute('target')
                            if target_attr != '_blank':
                                break
                            post_info_url_locator.hover()
                            page.wait_for_timeout(300)
                        post_url = post_info_url_locator.get_attribute('href') or ""
                        if "?" in post_url:
                            post_url = post_url.split("?")[0]
            except Exception as e:
                self.logger.debug(f"Error extracting post url: {e}")

            # Early exit before expanding "read more" and extracting full content
            if not post_url or self.redis.is_post_processed(post_url):
                return None

            if author_name and author_name.strip().lower() in BLOCKED_AUTHOR_NAMES:
                self.redis.mark_post_processed(post_url)
                return None

            if author_id and author_id != "unknown_uid" and self._is_author_blacklisted_db(author_id):
                self.redis.mark_post_processed(post_url)
                return None

            # Extract message content safely (clicking "read more" if visible)
            try:
                message_locator = article_locator.locator(CssSelector.message).first
                if message_locator.count() > 0:
                    read_more = message_locator.locator(CssSelector.readmore_btn).first
                    if read_more.count() > 0:
                        try:
                            read_more.click(timeout=1000)
                            page.wait_for_timeout(500)
                        except Exception:
                            pass
                    content = message_locator.inner_text()
            except Exception as e:
                self.logger.debug(f"Error extracting post content: {e}")

            return {
                "author_name": author_name,
                "author_url": author_url,
                "author_id": author_id,
                "url": post_url,
                "content": content,
            }
        except Exception as e:
            self.logger.error(f"General parsing exception: {e}")
            return {
                "author_name": author_name,
                "author_url": author_url,
                "author_id": author_id,
                "url": post_url,
                "content": content,
            }
        finally:
            try:
                article_locator.evaluate("el => el.remove()")
            except Exception:
                pass
      
    def _safe_goto(self, page: Page, url: str) -> bool:
        try:
            self.logger.info(f"[Worker {self.worker_id}] Navigating to: {url}")
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(1000)
            return True
        except Exception as e:
            self.logger.error(f"[Worker {self.worker_id}] Failed to navigate to {url}: {str(e)}")
            return False
        
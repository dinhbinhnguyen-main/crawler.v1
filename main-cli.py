# main-cli.py
import sys
import os
import signal
import argparse
from typing import List, Dict, Any

# Set cache directory
current_dir = os.path.dirname(os.path.abspath(__file__))
os.environ["XDG_CACHE_HOME"] = os.path.join(current_dir, "bin")

from PySide6.QtCore import QCoreApplication, QTimer
from src.repositories.manager_repositories import RepositoryManager
from src.services.manager_services import ServiceManager
from src.controllers.manager_controllers import ControllerManager
from src.drivers.redis_driver import RedisDriver
from src.constants import REDIS_HOST, REDIS_PORT


PROFILES_DIR = os.path.join(current_dir, "bin", "profiles")


def parse_keywords(kw_string: str = None, kw_file: str = None) -> List[str]:
    """
    Parses keywords from string (comma or newline separated) and/or text file.
    """
    keywords = []
    if kw_string:
        raw = kw_string.replace(",", "\n")
        keywords.extend([k.strip().lower() for k in raw.split("\n") if k.strip()])

    if kw_file and os.path.exists(kw_file):
        try:
            with open(kw_file, "r", encoding="utf-8") as f:
                for line in f:
                    k = line.strip().lower()
                    if k and not k.startswith("#"):
                        keywords.append(k)
        except Exception as e:
            print(f"⚠️ Warning: Could not read keyword file '{kw_file}': {e}")

    # Remove duplicates while preserving order
    return list(dict.fromkeys(keywords))


def resolve_profiles(specified_profiles: List[str] = None, all_profiles: bool = False) -> List[str]:
    """
    Resolves user-specified profiles into absolute directory paths.
    """
    resolved = []

    if all_profiles:
        if os.path.exists(PROFILES_DIR):
            for item in sorted(os.listdir(PROFILES_DIR)):
                full_path = os.path.join(PROFILES_DIR, item)
                if os.path.isdir(full_path) and not item.startswith("."):
                    resolved.append(full_path)
        else:
            print(f"⚠️ Warning: Profiles directory does not exist: {PROFILES_DIR}")
        return resolved

    if not specified_profiles:
        return []

    for profile in specified_profiles:
        profile = profile.strip()
        if not profile:
            continue

        # 1. Check if it is already a valid path
        if os.path.isdir(profile):
            resolved.append(os.path.abspath(profile))
            continue

        # 2. Check if it is inside ./bin/profiles/
        in_bin_path = os.path.join(PROFILES_DIR, profile)
        if os.path.isdir(in_bin_path):
            resolved.append(os.path.abspath(in_bin_path))
            continue

        print(f"❌ Error: Profile folder not found: '{profile}' (searched in '{profile}' and '{in_bin_path}')")

    return list(dict.fromkeys(resolved))


def run_crawler_cli(args: argparse.Namespace):
    """
    Executes the crawler in headless/terminal mode using QCoreApplication.
    """
    profiles = resolve_profiles(args.profiles, args.all_profiles)
    if not profiles:
        print("❌ Error: No valid profiles found. Please specify --profiles <path_or_name> or --all-profiles.")
        sys.exit(1)

    pos_kws = parse_keywords(args.positive_kw, args.positive_file)
    if not pos_kws and not args.positive_file:
        pos_kws = ["chính chủ"]

    neg_kws = parse_keywords(args.negative_kw, args.negative_file)

    config = {
        "user_data_dirs": profiles,
        "keywords": {
            "positive": pos_kws,
            "negative": neg_kws,
        },
        "runtime": {
            "groups": args.groups,
            "posts": args.posts,
            "show_window": args.show_browser,
        },
        "just_open_browser": getattr(args, "just_open_browser", False),
    }

    print("=" * 60)
    print("🤖 FACEBOOK CRAWLER - CLI MODE")
    print("=" * 60)
    print(f"📂 Active Profiles ({len(profiles)}):")
    for p in profiles:
        print(f"   • {os.path.basename(p)} ({p})")
    print(f"🎯 Positive Keywords ({len(pos_kws)}): {', '.join(pos_kws) if pos_kws else '(None)'}")
    print(f"🚫 Negative Keywords ({len(neg_kws)}): {', '.join(neg_kws) if neg_kws else '(None)'}")
    print(f"⚙️ Runtime Settings: {args.groups} groups/thread, {args.posts} posts/group, browser_visible={args.show_browser}")
    print("=" * 60)

    # Get or initialize non-GUI Qt Core Application for event loop & thread synchronization
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication(sys.argv)

    try:
        repo_manager = RepositoryManager()
        service_manager = ServiceManager(repo_manager)
        redis_driver = RedisDriver()

        if not redis_driver.ping():
            print(f"⚠️ Redis Warning: Cannot connect to Redis (expected on {REDIS_HOST}:{REDIS_PORT}).")
            print("   Blacklist matching and cache may be unavailable.")

        controller_manager = ControllerManager(service_manager, redis_driver)

        # Allow Python to catch Ctrl+C inside Qt event loop
        timer = QTimer()
        timer.timeout.connect(lambda: None)
        timer.start(500)

        def signal_handler(sig, frame):
            print("\n🛑 Interrupted by user (Ctrl+C). Terminating workers and committing deletions...")
            controller_manager.articles.commit_deletions()
            app.quit()
            sys.exit(0)

        signal.signal(signal.SIGINT, signal_handler)

        def on_log(msg: str):
            print(f"{msg}")

        def on_finished():
            print("\n🎉 [FINISHED] All crawler threads have finished their tasks.")
            controller_manager.articles.commit_deletions()
            app.quit()

        controller_manager.robot_manager.log_signal.connect(on_log)
        controller_manager.robot_manager.finished_signal.connect(on_finished)

        # Start crawling
        controller_manager.robot_manager.start_crawling(config)

        # Start Qt event loop
        sys.exit(app.exec())

    except Exception as e:
        print(f"❌ Critical System Error: {e}")
        sys.exit(1)


def run_open_browser_cli(args: argparse.Namespace):
    """
    Opens browser with selected profiles for login or manual review.
    """
    args.positive_kw = ""
    args.negative_kw = ""
    args.positive_file = None
    args.negative_file = None
    args.groups = 0
    args.posts = 0
    args.show_browser = True
    args.just_open_browser = True
    run_crawler_cli(args)


def run_stats_cli(args: argparse.Namespace):
    """
    Displays database and blacklist statistics.
    """
    repo_manager = RepositoryManager()
    service_manager = ServiceManager(repo_manager)
    redis_driver = RedisDriver()
    controller_manager = ControllerManager(service_manager, redis_driver)

    total_articles = controller_manager.articles.get_total_articles_count()
    all_articles = controller_manager.articles.fetch_all_articles()
    
    checked_count = sum(1 for a in all_articles if getattr(a, 'status', 0) == 1)
    unchecked_count = total_articles - checked_count
    connected_count = sum(1 for a in all_articles if getattr(a, 'connected', 0) == 1)
    high_score_count = sum(1 for a in all_articles if getattr(a, 'lead_score', 50) >= 70)
    no_phone_count = sum(1 for a in all_articles if 'NO_PHONE' in getattr(a, 'filter_tags', ''))
    suspect_broker_count = sum(1 for a in all_articles if 'SUSPECT_BROKER' in getattr(a, 'filter_tags', ''))

    blacklisted_phones = controller_manager.blacklists.fetch_all_phones()
    blacklisted_authors = controller_manager.blacklists.fetch_all_authors()

    print("=" * 50)
    print("📊 SYSTEM STATISTICS & DATABASE SUMMARY")
    print("=" * 50)
    print(f"📰 Total Scraped Articles : {total_articles}")
    print(f"   • Unchecked (Status 0)  : {unchecked_count}")
    print(f"   • Checked (Status 1)    : {checked_count}")
    print(f"   • Connected             : {connected_count}")
    print(f"   • High Score (>= 70)    : {high_score_count}")
    print(f"   • No Phone (NO_PHONE)   : {no_phone_count}")
    print(f"   • Suspect Broker        : {suspect_broker_count}")
    print("-" * 50)
    print(f"🚫 Blacklisted Phones      : {len(blacklisted_phones)}")
    print(f"🚫 Blacklisted Author UIDs : {len(blacklisted_authors)}")
    print(f"⚡ Redis Connection Status : {'Connected' if redis_driver.ping() else 'Disconnected'}")
    print("=" * 50)


def run_blacklist_cli(args: argparse.Namespace):
    """
    Handles blacklist commands: list, add, remove.
    """
    repo_manager = RepositoryManager()
    service_manager = ServiceManager(repo_manager)
    redis_driver = RedisDriver()
    controller_manager = ControllerManager(service_manager, redis_driver)

    action = args.bl_action

    if action == "list":
        phones = controller_manager.blacklists.fetch_all_phones()
        authors = controller_manager.blacklists.fetch_all_authors()
        
        print("=" * 50)
        print(f"🚫 BLACKLISTED PHONES ({len(phones)}):")
        for idx, p in enumerate(phones, 1):
            phone_val = getattr(p, 'phone_number', str(p))
            created_at = getattr(p, 'created_at', '')
            print(f"  {idx:3d}. {phone_val:<15} (Created: {created_at})")

        print("-" * 50)
        print(f"🚫 BLACKLISTED AUTHOR UIDs ({len(authors)}):")
        for idx, a in enumerate(authors, 1):
            author_val = getattr(a, 'author_id', str(a))
            created_at = getattr(a, 'created_at', '')
            print(f"  {idx:3d}. {author_val:<25} (Created: {created_at})")
        print("=" * 50)

    elif action == "add-phone":
        for phone in args.values:
            success, msg = controller_manager.blacklists.add_phone(phone)
            status = "✅ Added" if success else "⚠️ Failed"
            print(f"{status}: {phone} - {msg}")

    elif action == "remove-phone":
        for phone in args.values:
            controller_manager.blacklists.remove_phone(phone)
            print(f"🗑️ Removed phone: {phone}")

    elif action == "add-author":
        for author in args.values:
            success, msg = controller_manager.blacklists.add_author(author)
            status = "✅ Added" if success else "⚠️ Failed"
            print(f"{status}: {author} - {msg}")

    elif action == "remove-author":
        for author in args.values:
            controller_manager.blacklists.remove_author(author)
            print(f"🗑️ Removed author: {author}")


def run_articles_cli(args: argparse.Namespace):
    """
    Lists or queries scraped articles.
    """
    repo_manager = RepositoryManager()
    service_manager = ServiceManager(repo_manager)
    redis_driver = RedisDriver()
    controller_manager = ControllerManager(service_manager, redis_driver)

    articles = controller_manager.articles.fetch_articles_paginated(limit=args.limit, offset=args.offset)
    total = controller_manager.articles.get_total_articles_count()

    print("=" * 80)
    print(f"📰 ARTICLES LIST (Showing {len(articles)} of {total} records, offset {args.offset})")
    print("=" * 80)
    for a in articles:
        status_icon = "✅" if getattr(a, 'status', 0) == 1 else "⏳"
        conn_icon = "🔗" if getattr(a, 'connected', 0) == 1 else "  "
        score = getattr(a, 'lead_score', 50)
        tags = getattr(a, 'filter_tags', '')
        tag_str = f" | Tags: {tags}" if tags else ""
        print(f"[{a.id}] {status_icon} {conn_icon} Score: {score}{tag_str}")
        print(f"     Author: {a.author_name} (UID: {a.author_id}) | Phone: {a.phone_number}")
        print(f"     URL: {a.article_url}")
        content_preview = (a.article_content[:100] + '...') if a.article_content and len(a.article_content) > 100 else a.article_content
        print(f"     Content: {content_preview}\n")
    print("=" * 80)


def run_profiles_cli(args: argparse.Namespace):
    """
    Lists all available user data profiles located in ./bin/profiles/.
    """
    if not os.path.exists(PROFILES_DIR):
        print(f"⚠️ Warning: Profiles directory does not exist: {PROFILES_DIR}")
        return

    items = sorted(os.listdir(PROFILES_DIR))
    profile_dirs = []
    for item in items:
        full_path = os.path.join(PROFILES_DIR, item)
        if os.path.isdir(full_path) and not item.startswith("."):
            profile_dirs.append((item, full_path))

    if not profile_dirs:
        print(f"📂 No profiles found in {PROFILES_DIR}")
        return

    if getattr(args, "names_only", False):
        for name, _ in profile_dirs:
            print(name)
        return

    print("=" * 80)
    print(f"📂 AVAILABLE PROFILES ({len(profile_dirs)} found in bin/profiles/):")
    print("=" * 80)
    print(f" {'#':<3} | {'Profile Name / Folder':<35} | {'Status':<10} | {'Path'}")
    print("-" * 80)

    for idx, (name, full_path) in enumerate(profile_dirs, 1):
        # Check if browser is currently holding lock
        has_lock = any(
            os.path.exists(os.path.join(full_path, lock_name))
            for lock_name in [".parentlock", "parent.lock", "lock"]
        )
        status_str = "🔒 Active/Locked" if has_lock else "🟢 Ready"
        print(f" {idx:<3d} | {name:<35} | {status_str:<15} | {full_path}")

    print("=" * 80)
    print("💡 Tip: Use the profile name directly when crawling, for example:")
    if profile_dirs:
        example_name = profile_dirs[0][0]
        print(f"   python main-cli.py crawl -p {example_name}")
        print(f"   python main-cli.py open-browser -p {example_name}")
    print("=" * 80)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python main-cli.py",
        description="Headless Command-Line Interface (CLI) for Facebook Crawler & Database Manager.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Usage Examples:
  # 1. List all profiles available in bin/profiles/
  python main-cli.py profiles

  # 2. Run crawler with a specific profile (headless mode)
  python main-cli.py crawl -p 100065098422625 --groups 3 --posts 15

  # 3. Run crawler for all profiles in bin/profiles/ with custom keywords
  python main-cli.py crawl --all-profiles --pos "chính chủ, cho thuê" --neg "môi giới, hoa hồng"

  # 4. Run crawler with visible browser window (easy to observe)
  python main-cli.py crawl -p 100065098422625 --show-browser

  # 5. Open browser only for manual login / review
  python main-cli.py open-browser -p 100065098422625

  # 6. View database records and system statistics
  python main-cli.py stats

  # 7. Manage Blacklist
  python main-cli.py blacklist list
  python main-cli.py blacklist add-phone 0912345678 0987654321
  python main-cli.py blacklist add-author 1000123456789

  # 8. View scraped articles
  python main-cli.py articles --limit 20
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Command: PROFILES
    p_prof = subparsers.add_parser("profiles", help="List all available profiles in ./bin/profiles/")
    p_prof.add_argument("-n", "--names-only", action="store_true", help="Print only profile folder names (useful for scripting)")

    # Command: CRAWL
    p_crawl = subparsers.add_parser("crawl", help="Start scraping Facebook groups with configured profiles")
    p_crawl.add_argument("-p", "--profiles", nargs="+", help="One or more profile names or directory paths")
    p_crawl.add_argument("--all-profiles", action="store_true", help="Automatically use all profiles found in ./bin/profiles/")
    p_crawl.add_argument("--pos", "--positive", "--positive-kw", "--targets", dest="positive_kw", type=str, default="chính chủ",
                         help="Target positive keywords (comma-separated). Default: 'chính chủ'")
    p_crawl.add_argument("--neg", "--negative", "--negative-kw", "--blacklist-kw", dest="negative_kw", type=str, default="",
                         help="Blacklist negative keywords (comma-separated).")
    p_crawl.add_argument("--pos-file", "--positive-file", dest="positive_file", type=str, default=None,
                         help="Path to text file containing positive keywords (one per line)")
    p_crawl.add_argument("--neg-file", "--negative-file", dest="negative_file", type=str, default=None,
                         help="Path to text file containing negative keywords (one per line)")
    p_crawl.add_argument("-g", "--groups", type=int, default=5,
                         help="Number of groups to scrape per thread. Default: 5")
    p_crawl.add_argument("--posts", type=int, default=20,
                         help="Number of posts to scan per group. Default: 20")
    p_crawl.add_argument("--show-browser", action="store_true",
                         help="Run browser with visible UI (default is headless/invisible)")

    # Command: OPEN-BROWSER
    p_open = subparsers.add_parser("open-browser", help="Open browser with specified profiles for manual login/review")
    p_open.add_argument("-p", "--profiles", nargs="+", help="One or more profile names or directory paths")
    p_open.add_argument("--all-profiles", action="store_true", help="Open all profiles in ./bin/profiles/")

    # Command: STATS
    subparsers.add_parser("stats", help="Display database records and blacklist summary")

    # Command: BLACKLIST
    p_bl = subparsers.add_parser("blacklist", help="Manage phone numbers and author UIDs in blacklist")
    p_bl.add_argument("bl_action", choices=["list", "add-phone", "remove-phone", "add-author", "remove-author"],
                      help="Blacklist action")
    p_bl.add_argument("values", nargs="*", help="Values (phone numbers or author UIDs) for add/remove actions")

    # Command: ARTICLES
    p_art = subparsers.add_parser("articles", help="View recent articles saved in database")
    p_art.add_argument("--limit", type=int, default=10, help="Number of records to show. Default: 10")
    p_art.add_argument("--offset", type=int, default=0, help="Pagination offset. Default: 0")

    return parser


def main():
    # Initialize QCoreApplication for headless execution and QSqlDatabase support
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication(sys.argv)

    parser = build_parser()
    
    # If no arguments provided, display help
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(0)

    args = parser.parse_args()

    if args.command == "profiles":
        run_profiles_cli(args)
    elif args.command == "crawl":
        run_crawler_cli(args)
    elif args.command == "open-browser":
        run_open_browser_cli(args)
    elif args.command == "stats":
        run_stats_cli(args)
    elif args.command == "blacklist":
        run_blacklist_cli(args)
    elif args.command == "articles":
        run_articles_cli(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

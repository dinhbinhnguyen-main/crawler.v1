"""
Script chẩn đoán logic crawl author_id hiện tại.
Chạy kiểm tra offline (URL logic + thống kê DB):
    python3 test/check_author_id_logic.py

Chạy kiểm tra trực tiếp trên DOM Facebook với Camoufox (không ghi DB/Redis):
    python3 test/check_author_id_logic.py --live --url "https://www.facebook.com/groups/<group_id>/search/?q=nha" --udd "<path_to_udd>" --limit 5
"""

import argparse
import os
import sqlite3
import sys
from typing import List, Tuple

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.constants import DB_PATH
from src.robot.extractor import Extractor


TEST_URL_CASES: List[Tuple[str, str, str]] = [
    (
        "Profile dạng ?id= đầy đủ",
        "https://www.facebook.com/profile.php?id=1000123456789&__cft__[0]=AZX...",
        "1000123456789",
    ),
    (
        "Profile dạng ?id= (relative URL)",
        "/profile.php?id=1000123456789&__tn__=-UC%2CP-R",
        "1000123456789",
    ),
    (
        "Group user URL (relative)",
        "/groups/123456789/user/1000123456789/?__cft__[0]=AZX...",
        "1000123456789",
    ),
    (
        "Group user URL (full)",
        "https://www.facebook.com/groups/123456789/user/1000123456789/",
        "1000123456789",
    ),
    (
        "Username URL (full)",
        "https://www.facebook.com/nguyen.vana.123?__cft__[0]=AZX...",
        "nguyen.vana.123",
    ),
    (
        "Username URL (relative)",
        "/nguyen.vana.123?__cft__[0]=AZX...",
        "nguyen.vana.123",
    ),
    (
        "People URL có slug + ID",
        "https://www.facebook.com/people/Nguyen-Van-A/1000123456789/?mibextid=...",
        "1000123456789",
    ),
    (
        "Marketplace profile URL (relative)",
        "/marketplace/profile/100046550064331/?product_id=1753590205693645&__cft__[0]=AZX...",
        "100046550064331",
    ),
    (
        "URL rỗng hoặc '#'",
        "#",
        "unknown_uid",
    ),
]


def check_url_extraction_logic() -> int:
    print("=" * 72)
    print("[1] KIỂM TRA LOGIC EXTRACT AUTHOR_ID HIỆN TẠI")
    print("    (Gọi Extractor.extract_uid trực tiếp trên raw_url như CamoufoxWorker._analyze_article)")
    print("=" * 72)

    extractor = Extractor({"positive": [], "negative": []})
    failures = 0

    for label, raw_url, expected_uid in TEST_URL_CASES:
        actual_uid = extractor.extract_uid(raw_url)

        ok = actual_uid == expected_uid
        if not ok:
            failures += 1

        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {label}")
        print(f"       raw_url              : {raw_url}")
        print(f"       expected             : {expected_uid}")
        print(f"       current logic result : {actual_uid}")
        print("-" * 72)

    print(f"Tổng kết URL check: {len(TEST_URL_CASES) - failures}/{len(TEST_URL_CASES)} PASS, {failures} FAIL\n")
    return failures


def check_database_author_ids(db_path: str) -> None:
    print("=" * 72)
    print(f"[2] KIỂM TRA DỮ LIỆU AUTHOR_ID TRONG DATABASE (READ-ONLY)")
    print(f"    DB: {db_path}")
    print("=" * 72)

    if not os.path.exists(db_path):
        print(f"Không tìm thấy database tại: {db_path}\n")
        return

    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM articles")
        total = cursor.fetchone()[0]

        cursor.execute(
            """
            SELECT
                SUM(CASE WHEN author_id IS NULL OR TRIM(author_id) = '' THEN 1 ELSE 0 END) AS empty_count,
                SUM(CASE WHEN author_id = 'unknown_uid' THEN 1 ELSE 0 END) AS unknown_count,
                SUM(CASE WHEN author_id = 'profile.php' THEN 1 ELSE 0 END) AS profile_php_count
            FROM articles
            """
        )
        empty_count, unknown_count, profile_php_count = cursor.fetchone()
        empty_count = empty_count or 0
        unknown_count = unknown_count or 0
        profile_php_count = profile_php_count or 0
        lost_total = empty_count + unknown_count + profile_php_count

        print(f"Tổng số bài viết       : {total}")
        print(f"author_id rỗng / NULL  : {empty_count}")
        print(f"author_id = unknown_uid: {unknown_count}")
        print(f"author_id = profile.php: {profile_php_count}")
        if total > 0:
            pct = (lost_total / total) * 100
            print(f"Tổng bị mất/lỗi        : {lost_total} ({pct:.2f}%)")

        if lost_total > 0:
            print("\nMột số mẫu mới nhất bị mất/lỗi author_id:")
            cursor.execute(
                """
                SELECT created_at, author_name, author_id, article_url
                FROM articles
                WHERE author_id IS NULL
                   OR TRIM(author_id) = ''
                   OR author_id IN ('unknown_uid', 'profile.php')
                ORDER BY created_at DESC
                LIMIT 10
                """
            )
            for row in cursor.fetchall():
                created_at, author_name, author_id, article_url = row
                print(f"  - [{created_at}] name={author_name!r} | author_id={author_id!r} | url={article_url}")

        conn.close()
    except Exception as e:
        print(f"Lỗi khi đọc database: {e}")
    print()


def check_live_dom(url: str, udd_path: str, limit: int, headless: bool) -> None:
    print("=" * 72)
    print("[3] KIỂM TRA LIVE DOM TRÊN CAMOUFOX (READ-ONLY)")
    print(f"    URL: {url}")
    print(f"    UDD: {udd_path}")
    print("=" * 72)

    from camoufox.sync_api import Camoufox
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from src.robot.camoufox_controller import CssSelector

    if udd_path and os.path.exists(udd_path):
        for lock_name in [".parentlock", "parent.lock", "lock"]:
            lock_file = os.path.join(udd_path, lock_name)
            if os.path.exists(lock_file):
                try:
                    os.remove(lock_file)
                except Exception:
                    pass

    extractor = Extractor({"positive": [], "negative": []})

    stats = {
        "total": 0,
        "ok": 0,
        "empty_uid": 0,
        "unknown_uid": 0,
        "profile_php": 0,
        "no_article_info": 0,
        "ancestor_a_only": 0,
        "no_href": 0,
    }
    failures_detail = []

    with Camoufox(
        headless=headless,
        persistent_context=True,
        user_data_dir=udd_path,
    ) as context:
        page = context.pages[0] if len(context.pages) > 0 else context.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(3000)

        empty_retries = 0
        while stats["total"] < limit:
            try:
                page.wait_for_selector(CssSelector.article, timeout=5000)
            except PlaywrightTimeoutError:
                empty_retries += 1
                if empty_retries >= 5:
                    print(f"\n[INFO] Dừng scroll sau {empty_retries} lần không có thêm bài mới.")
                    break
                print(f"[SCROLL] Đang cuộn xuống để tải thêm bài... ({stats['total']}/{limit})")
                page.mouse.wheel(0, 1200)
                page.wait_for_timeout(2000)
                continue

            empty_retries = 0
            article = page.locator(CssSelector.article).first
            stats["total"] += 1
            idx = stats["total"]

            try:
                info_loc = article.locator(CssSelector.article_info)
                info_count = info_loc.count()

                if info_count == 0:
                    stats["no_article_info"] += 1
                    stats["empty_uid"] += 1
                    failures_detail.append({
                        "idx": idx,
                        "reason": "no_article_info (0 span[dir='ltr'])",
                        "nth0_text": "",
                        "raw_href": "",
                        "uid_current": "",
                        "uid_raw": "",
                        "top_links": [],
                    })
                    print(f"[{idx}/{limit}] FAIL - Không có span[dir='ltr']")
                    continue

                nth0 = info_loc.nth(0)
                nth0_text = nth0.inner_text().replace("\n", " | ")
                inner_a = nth0.locator("a")
                ancestor_a = nth0.locator("xpath=ancestor::a")

                raw_href = ""
                a_location = "none"
                if inner_a.count() > 0:
                    raw_href = inner_a.first.get_attribute("href") or ""
                    a_location = "inner"
                elif ancestor_a.count() > 0:
                    raw_href = ancestor_a.first.get_attribute("href") or ""
                    a_location = "ancestor"
                    stats["ancestor_a_only"] += 1

                if not raw_href:
                    stats["no_href"] += 1

                uid_current = extractor.extract_uid(raw_href) if (a_location == "inner" and raw_href) else ""
                uid_raw = extractor.extract_uid(raw_href) if raw_href else ""

                is_lost = uid_current in ("", "unknown_uid", "profile.php")
                if uid_current == "":
                    stats["empty_uid"] += 1
                elif uid_current == "unknown_uid":
                    stats["unknown_uid"] += 1
                elif uid_current == "profile.php":
                    stats["profile_php"] += 1
                else:
                    stats["ok"] += 1

                if is_lost:
                    all_links = article.locator("a[href]")
                    sample_links = []
                    for li in range(min(all_links.count(), 5)):
                        href_val = all_links.nth(li).get_attribute("href") or ""
                        text_val = all_links.nth(li).inner_text().strip().replace("\n", " ")
                        sample_links.append(f"({text_val!r} -> {href_val})")

                    reason = f"a_location={a_location}, uid_current={uid_current!r}, uid_raw={uid_raw!r}"
                    failures_detail.append({
                        "idx": idx,
                        "reason": reason,
                        "nth0_text": nth0_text,
                        "raw_href": raw_href,
                        "uid_current": uid_current,
                        "uid_raw": uid_raw,
                        "top_links": sample_links,
                    })
                    print(f"[{idx}/{limit}] FAIL - {nth0_text!r} | {reason}")
                else:
                    if idx % 10 == 0 or idx <= 5:
                        print(f"[{idx}/{limit}] OK   - {nth0_text!r} -> {uid_current}")
            finally:
                try:
                    article.evaluate("el => el.remove()")
                except Exception:
                    pass
                page.wait_for_timeout(300)

    print("\n" + "=" * 72)
    print(f"KẾT QUẢ LIVE CHECK ({stats['total']} bài đã quét)")
    print("=" * 72)
    print(f"  OK (lấy được author_id hợp lệ) : {stats['ok']}")
    print(f"  Mất - rỗng ('')                : {stats['empty_uid']}")
    print(f"  Mất - 'unknown_uid'            : {stats['unknown_uid']}")
    print(f"  Lỗi - 'profile.php'            : {stats['profile_php']}")
    print(f"  Nguyên nhân: không có span[dir='ltr'] : {stats['no_article_info']}")
    print(f"  Nguyên nhân: <a> bọc ngoài span       : {stats['ancestor_a_only']}")
    print(f"  Nguyên nhân: không lấy được href      : {stats['no_href']}")

    if failures_detail:
        print("\n--- CHI TIẾT CÁC BÀI BỊ MẤT / LỖI AUTHOR_ID (tối đa 25 mẫu đầu) ---")
        for item in failures_detail[:25]:
            print(f"  Bài #{item['idx']}: {item['reason']}")
            print(f"    nth(0) text : {item['nth0_text']!r}")
            print(f"    raw_href    : {item['raw_href']!r}")
            print(f"    top <a>     : {item['top_links']}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Kiểm tra logic crawl author_id hiện tại.")
    parser.add_argument("--live", action="store_true", help="Mở Camoufox kiểm tra trực tiếp DOM.")
    parser.add_argument("--url", type=str, default="", help="URL group/search Facebook để test khi bật --live.")
    parser.add_argument("--udd", type=str, default="", help="Đường dẫn user_data_dir cho Camoufox khi bật --live.")
    parser.add_argument("--limit", type=int, default=5, help="Số bài viết kiểm tra ở chế độ --live.")
    parser.add_argument("--headless", action="store_true", help="Chạy Camoufox ở chế độ headless.")
    args = parser.parse_args()

    check_url_extraction_logic()
    check_database_author_ids(DB_PATH)

    if args.live:
        if not args.url or not args.udd:
            print("Lỗi: Chế độ --live yêu cầu truyền đủ --url và --udd.")
            sys.exit(1)
        check_live_dom(args.url, args.udd, args.limit, args.headless)


if __name__ == "__main__":
    main()

# src/robot/extractor.py
import hashlib
import re
import unicodedata
from typing import List, Optional, Tuple


class Extractor:
    """
    Utility class for extracting specific data patterns (phones, UIDs),
    validating content against keyword filters, deduplicating cross-group posts,
    and scoring lead quality.
    """
    VALID_MOBILE_PREFIXES = ('03', '05', '07', '08', '09')

    EXEMPTION_PHRASES = (
        "miễn môi giới",
        "không tiếp môi giới",
        "không qua môi giới",
        "miễn trung gian",
        "không tiếp trung gian",
        "không qua trung gian",
        "miễn mg",
        "không tiếp mg",
        "miễn quảng cáo",
        "miễn qc",
    )

    OWNER_SIGNAL_PHRASES = (
        "chính chủ bán",
        "chính chủ cho thuê",
        "chính chủ gửi",
        "sổ đỏ chính chủ",
        "sổ hồng chính chủ",
        "nhà mình",
        "nhà của mình",
        "đất nhà mình",
    )

    BROKER_STYLE_PHRASES = (
        "hoa hồng",
        "hh 1%",
        "hh 2%",
        "phí mg",
        "nhận ký gửi",
        "ký gửi nhà đất",
        "giỏ hàng",
        "chuyên nhận",
        "cam kết giá",
        "hỗ trợ vay",
        "inbox để nhận bảng giá",
    )

    def __init__(self, keywords_config: dict):
        """
        Initializes the Extractor with keyword configurations.

        Args:
            keywords_config (dict): Dictionary containing 'positive' and 'negative' keyword lists.
        """
        self.positive_kws = keywords_config.get('positive', [])
        self.negative_kws = [kw.lower() for kw in keywords_config.get('negative', []) if kw]
        self.phone_pattern = re.compile(
            r'(?<!\d)(?:\(?(?:\+84|84|0)\)?[\s.\-_/]*)(?:\d[\s.\-_/()]*){8,10}\d(?!\d)'
        )

    @staticmethod
    def normalize_phone(phone: str) -> str:
        """
        Normalizes a phone number to standard format (starting with '0', digits only).
        """
        if not phone:
            return ""
        cleaned = re.sub(r'\D', '', phone)
        if cleaned.startswith('84') and len(cleaned) in (11, 12):
            cleaned = '0' + cleaned[2:]
        return cleaned

    @classmethod
    def is_valid_vn_phone(cls, phone: str) -> bool:
        """
        Validates whether a normalized phone number matches Vietnamese mobile (10 digits)
        or landline (11 digits, prefix 02) rules.
        """
        if not phone or not phone.isdigit():
            return False
        if len(set(phone)) == 1:
            return False
        if len(phone) == 10 and phone.startswith(cls.VALID_MOBILE_PREFIXES):
            return True
        if len(phone) == 11 and phone.startswith('02'):
            return True
        return False

    def extract_phones(self, text: str) -> List[str]:
        """
        Scans text for Vietnamese phone numbers and returns a cleaned, ordered unique list.
        """
        if not text:
            return []
        normalized_text = unicodedata.normalize('NFKC', text)
        # Handle obfuscated 'o'/'O' between digits (e.g. 09o1.234.567 -> 0901.234.567)
        normalized_text = re.sub(r'(?<=\d)[oO](?=\d)', '0', normalized_text)

        raw_phones = self.phone_pattern.findall(normalized_text)
        valid_phones = []
        for raw in raw_phones:
            cleaned = self.normalize_phone(raw)
            if self.is_valid_vn_phone(cleaned):
                valid_phones.append(cleaned)
        return list(dict.fromkeys(valid_phones))

    def extract_uid(self, url: str) -> str:
        """
        Parses a Facebook URL to extract the user's unique ID or username.
        """
        if not url:
            return "unknown_uid"

        url = url.strip()
        if not url or url == "#":
            return "unknown_uid"

        if url.startswith('/'):
            url = f"https://www.facebook.com{url}"

        match_id = re.search(r'[?&]id=(\d+)', url)
        if match_id:
            return match_id.group(1)

        match_user = re.search(r'/user/([^/?]+)', url)
        if match_user:
            return match_user.group(1)

        match_mp = re.search(r'/marketplace/profile/([^/?]+)', url)
        if match_mp:
            return match_mp.group(1)

        match_p2 = re.search(r'/people/([^/]+)/([^/?]+)', url)
        if match_p2:
            return match_p2.group(2)

        match_p1 = re.search(r'/people/([^/?]+)', url)
        if match_p1:
            return match_p1.group(1)

        match_username = re.search(r'facebook\.com/([^/?]+)', url)
        if match_username:
            username = match_username.group(1)
            if username not in [
                'groups', 'watch', 'marketplace', 'story.php', 'photo.php',
                'posts', 'profile.php', 'permalink.php', 'pages', 'events',
                'share', 'reel', 'hashtag'
            ]:
                return username

        return "unknown_uid"

    @classmethod
    def _strip_exemption_phrases(cls, text_lower: str) -> str:
        """
        Removes valid owner exemption phrases (e.g. 'miễn môi giới') before negative keyword matching.
        """
        cleaned = text_lower
        for phrase in cls.EXEMPTION_PHRASES:
            cleaned = cleaned.replace(phrase, " ")
        return cleaned

    def has_negative_keywords(self, text: str) -> bool:
        """
        Checks if the text contains any defined negative (blacklisted) keywords,
        while ignoring valid owner exemption phrases like 'miễn môi giới'.
        """
        if not text or not self.negative_kws:
            return False
        sanitized = self._strip_exemption_phrases(text.lower())
        return any(kw in sanitized for kw in self.negative_kws)

    @staticmethod
    def compute_content_hash(
        content: str,
        author_id: str = "",
        phones: Optional[List[str]] = None,
    ) -> str:
        """
        Generates a deterministic hash for cross-group repost deduplication.
        """
        normalized_content = unicodedata.normalize("NFKC", content or "").lower()
        alnum_only = re.sub(r'[^\w]', '', normalized_content)[:200]
        if not alnum_only and not phones:
            return ""
        phone_part = ",".join(sorted(set(phones or [])))
        author_part = author_id if (author_id and author_id != "unknown_uid") else ""
        raw_key = f"{author_part}|{phone_part}|{alnum_only}"
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:32]

    @classmethod
    def score_article(
        cls,
        content: str,
        author_id: str,
        phones: List[str],
        author_post_count: int = 0,
        phone_post_count: int = 0,
    ) -> Tuple[int, str]:
        """
        Scores a crawled article from 0 to 100 and returns (lead_score, comma_separated_tags).
        Articles without a phone number are kept but penalized (-35, NO_PHONE).
        """
        score = 60
        tags: List[str] = []
        text = content or ""
        text_lower = unicodedata.normalize("NFKC", text).lower()

        if not phones:
            score -= 35
            tags.append("NO_PHONE")
        elif len(phones) >= 3:
            score -= 25
            tags.append("MULTI_PHONE")

        if any(phrase in text_lower for phrase in cls.EXEMPTION_PHRASES):
            score += 20
            tags.append("NO_BROKER_CLAIM")

        if any(phrase in text_lower for phrase in cls.OWNER_SIGNAL_PHRASES):
            score += 15
            tags.append("OWNER_SIGNAL")

        # Count decorative/spam emojis (common in broker posts)
        emoji_count = len(re.findall(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', text))
        if any(phrase in text_lower for phrase in cls.BROKER_STYLE_PHRASES) or emoji_count >= 8:
            score -= 25
            tags.append("BROKER_STYLE")

        repeat_count = max(author_post_count, phone_post_count)
        if repeat_count >= 3:
            score -= 35
            tags.append(f"SUSPECT_BROKER({repeat_count})")
        elif repeat_count == 2:
            score -= 15
            tags.append("REPEAT_POST(2)")

        if (not author_id or author_id == "unknown_uid") or len(text.strip()) < 40:
            score -= 10
            tags.append("LOW_INFO")

        clamped_score = max(0, min(100, score))
        return clamped_score, ", ".join(tags)

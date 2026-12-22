# src/robot/extractor.py
import re
import unicodedata
from typing import List

class Extractor:
    """
    Utility class for extracting specific data patterns (phones, UIDs) 
    and validating content against keyword filters.
    """
    VALID_MOBILE_PREFIXES = ('03', '05', '07', '08', '09')

    def __init__(self, keywords_config: dict):
        """
        Initializes the Extractor with keyword configurations.

        Args:
            keywords_config (dict): Dictionary containing 'positive' and 'negative' keyword lists.
        """
        self.positive_kws = keywords_config.get('positive', [])
        self.negative_kws = keywords_config.get('negative', [])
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

        Args:
            text (str): The raw text to analyze.

        Returns:
            List[str]: Ordered unique list of valid normalized Vietnamese phone numbers.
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

        Args:
            url (str): The Facebook profile or post URL.

        Returns:
            str: The extracted ID/Username or 'unknown_uid' if not found.
        """
        if not url:
            return "unknown_uid"

        url = url.strip()
        if not url or url == "#":
            return "unknown_uid"

        # Normalize relative Facebook URLs (e.g. '/profile.php?id=...' or '/username?...')
        if url.startswith('/'):
            url = f"https://www.facebook.com{url}"

        # 1. Match id=...
        match_id = re.search(r'[?&]id=(\d+)', url)
        if match_id:
            return match_id.group(1)

        # 2. Match group user URLs: /groups/.../user/12345/
        match_user = re.search(r'/user/([^/?]+)', url)
        if match_user:
            return match_user.group(1)

        # 2b. Match marketplace profile URLs: /marketplace/profile/12345/
        match_mp = re.search(r'/marketplace/profile/([^/?]+)', url)
        if match_mp:
            return match_mp.group(1)

        # 3. Match people URLs with slug and ID: /people/slug/12345/
        match_p2 = re.search(r'/people/([^/]+)/([^/?]+)', url)
        if match_p2:
            return match_p2.group(2)

        # 4. Match people URLs: /people/username/
        match_p1 = re.search(r'/people/([^/?]+)', url)
        if match_p1:
            return match_p1.group(1)

        # 5. Match standard facebook.com/username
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

    def has_negative_keywords(self, text: str) -> bool:
        """
        Checks if the text contains any defined negative (blacklisted) keywords.

        Args:
            text (str): The text content to validate.

        Returns:
            bool: True if a negative keyword is found, False otherwise.
        """
        text_lower = text.lower()
        return any(kw in text_lower for kw in self.negative_kws)
    
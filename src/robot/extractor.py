# src/robot/extractor.py
import re
from typing import List

class Extractor:
    """
    Utility class for extracting specific data patterns (phones, UIDs) 
    and validating content against keyword filters.
    """
    def __init__(self, keywords_config: dict):
        """
        Initializes the Extractor with keyword configurations.

        Args:
            keywords_config (dict): Dictionary containing 'positive' and 'negative' keyword lists.
        """
        self.positive_kws = keywords_config.get('positive', [])
        self.negative_kws = keywords_config.get('negative', [])
        self.phone_pattern = re.compile(
            r'(?:(?:\+84|0|84)(?:\s|\.|\-)?(?:\d{2,3})(?:\s|\.|\-)?(?:\d{3,4})(?:\s|\.|\-)?(?:\d{3,4}))'
        )

    @staticmethod
    def normalize_phone(phone: str) -> str:
        """
        Normalizes a phone number to standard format (starting with '0', no spaces/separators).
        """
        if not phone:
            return ""
        # Remove separators like spaces, dots, dashes, plus sign
        cleaned = re.sub(r'[\s\.\-\+]', '', phone)
        # If starts with 84, replace with 0
        if cleaned.startswith('84') and len(cleaned) > 9:
            cleaned = '0' + cleaned[2:]
        return cleaned

    def extract_phones(self, text: str) -> List[str]:
        """
        Scans text for Vietnamese phone numbers and returns a cleaned unique list.

        Args:
            text (str): The raw text to analyze.

        Returns:
            List[str]: A list of cleaned phone numbers (digits only).
        """
        if not text: return []
        raw_phones = self.phone_pattern.findall(text)
        cleaned_phones = [self.normalize_phone(phone) for phone in raw_phones]
        return list(set(filter(None, cleaned_phones)))

    def extract_uid(self, url: str) -> str:
        """
        Parses a Facebook URL to extract the user's unique ID or username.

        Args:
            url (str): The Facebook profile or post URL.

        Returns:
            str: The extracted ID/Username or 'unknown_uid' if not found.
        """
        if not url: return "unknown_uid"
        
        # 1. Match id=...
        match_id = re.search(r'id=(\d+)', url)
        if match_id:
            return match_id.group(1)
            
        # 2. Match group user URLs: /groups/.../user/12345/
        match_user = re.search(r'/user/([^/?]+)', url)
        if match_user:
            return match_user.group(1)
            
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
            if username not in ['groups', 'watch', 'marketplace', 'story.php', 'photo.php', 'posts']:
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
    
import os
import sys
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.robot.extractor import Extractor


class TestExtractor(unittest.TestCase):
    def setUp(self):
        self.extractor = Extractor({"positive": [], "negative": []})

    def test_standard_and_formatted_vn_phones(self):
        text = (
            "Liên hệ 0901234567 hoặc 0912.345.678, "
            "Zalo: +84 987-654-321, máy bàn (028) 3822 1234, "
            "ngoặc (+84) 345/678_901."
        )
        self.assertEqual(
            self.extractor.extract_phones(text),
            ["0901234567", "0912345678", "0987654321", "02838221234", "0345678901"],
        )

    def test_obfuscated_unicode_and_o_digits(self):
        text = "Chính chủ: 𝟬𝟵𝟬𝟭 𝟮𝟯𝟰 𝟱𝟲𝟳, gọi ngay 09o8.765.432"
        self.assertEqual(
            self.extractor.extract_phones(text),
            ["0901234567", "0908765432"],
        )

    def test_rejects_prices_and_invalid_sequences(self):
        text = (
            "Giá 840000000 đồng, diện tích 0987654321000m2, "
            "số giả 0000000000, dãy 0123456789, mã tin 1234567890."
        )
        self.assertEqual(self.extractor.extract_phones(text), [])

    def test_preserves_order_and_deduplicates(self):
        text = "Số 1: 0981112223, số 2: 0912223334, nhắc lại 0981.112.223"
        self.assertEqual(
            self.extractor.extract_phones(text),
            ["0981112223", "0912223334"],
        )

    def test_extract_uid_variants(self):
        self.assertEqual(
            self.extractor.extract_uid("https://www.facebook.com/profile.php?id=1000123456789&__cft__[0]=abc"),
            "1000123456789",
        )
        self.assertEqual(
            self.extractor.extract_uid("/profile.php?id=1000123456789"),
            "1000123456789",
        )
        self.assertEqual(
            self.extractor.extract_uid("/nguyen.vana.123?__cft__[0]=abc"),
            "nguyen.vana.123",
        )
        self.assertEqual(
            self.extractor.extract_uid("/marketplace/profile/100046550064331/?product_id=1753590205693645"),
            "100046550064331",
        )
        self.assertEqual(
            self.extractor.extract_uid("https://www.facebook.com/profile.php"),
            "unknown_uid",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)

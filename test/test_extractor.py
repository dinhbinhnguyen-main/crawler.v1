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

    def test_negative_keywords_respect_exemption_phrases(self):
        ext = Extractor({"positive": ["chính chủ"], "negative": ["môi giới", "trung gian"]})
        self.assertFalse(ext.has_negative_keywords("Chính chủ bán nhà Quận 7, miễn môi giới và không tiếp trung gian."))
        self.assertTrue(ext.has_negative_keywords("Nhận ký gửi nhà đất, môi giới hoa hồng 1%."))

    def test_content_hash_deduplication(self):
        h1 = Extractor.compute_content_hash("Bán nhà chính chủ 5 tỷ! LH 0901.234.567", "10001", ["0901234567"])
        h2 = Extractor.compute_content_hash("Bán nhà chính chủ 5 tỷ LH 0901234567", "10001", ["0901234567"])
        h3 = Extractor.compute_content_hash("Cho thuê căn hộ 2PN 12tr", "10001", ["0901234567"])
        self.assertEqual(h1, h2)
        self.assertNotEqual(h1, h3)

    def test_score_article_rules(self):
        # Owner with phone and exemption phrase -> high score
        score_owner, tags_owner = Extractor.score_article(
            "Chính chủ bán nhà 3 tầng đường rộng 6m, sổ đỏ chính chủ, miễn môi giới. LH 0901234567",
            "1000123456",
            ["0901234567"],
        )
        self.assertGreaterEqual(score_owner, 80)
        self.assertIn("NO_BROKER_CLAIM", tags_owner)
        self.assertIn("OWNER_SIGNAL", tags_owner)

        # Missing phone -> kept but penalized with NO_PHONE
        score_nophone, tags_nophone = Extractor.score_article(
            "Bán nhà mặt tiền trung tâm quận 1 diện tích 50m2 giá tốt cho người mua ở",
            "1000123456",
            [],
        )
        self.assertLess(score_nophone, 40)
        self.assertIn("NO_PHONE", tags_nophone)

        # Repeat poster (>= 3 posts) -> flagged SUSPECT_BROKER
        score_broker, tags_broker = Extractor.score_article(
            "Bán gấp lô đất đẹp giá rẻ hoa hồng cao liên hệ ngay 0901234567",
            "1000123456",
            ["0901234567"],
            author_post_count=4,
            phone_post_count=4,
        )
        self.assertLess(score_broker, 20)
        self.assertIn("SUSPECT_BROKER(4)", tags_broker)


if __name__ == "__main__":
    unittest.main(verbosity=2)

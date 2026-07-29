import os
import sys
import random
from pathlib import Path
root_dir = Path(__file__).resolve().parent.parent
sys.path.append(str(root_dir))

from PySide6.QtCore import QCoreApplication

from src.repositories.manager_repositories import RepositoryManager
from src.entities import Articles, BlacklistPhones, BlacklistAuthorIds

AUTHORS = ["John Doe", "Jane Smith", "Robert Brown", "Alice Wilson", "Charlie Davis", "Eve White"]
CONTENTS = [
    "House for sale, 3 floors, car alley, negotiable price. Contact immediately.",
    "Studio room for rent, high security, near the University.",
    "Urgent sale of 2-bedroom apartment, lake view, basic furniture.",
    "Transferring cafe business premises with high customer traffic.",
    "Looking for a roommate, 25m2 room, spacious balcony.",
]

def generate_random_phone():
    """
    Generates a mock Vietnamese phone number.
    """
    return f"0{random.choice(['9', '8', '3', '7'])}{random.randint(10000000, 99999999)}"

def generate_random_uid():
    """
    Generates a mock Facebook user ID.
    """
    return str(random.randint(100000000000000, 999999999999999))

def run_seeder(num_articles=20, num_blacklisted_phones=5, num_blacklisted_authors=5):
    """
    Generates mock data and inserts it into the database via RepositoryManager.

    Args:
        num_articles (int): Number of article records to generate.
        num_blacklisted_phones (int): Number of blacklisted phone records.
        num_blacklisted_authors (int): Number of blacklisted author records.
    """
    print("🚀 Starting mock data generation...")
    
    _app = QCoreApplication(sys.argv)

    repo = RepositoryManager()

    print(f"Creating {num_articles} articles...")
    for i in range(num_articles):
        uid = generate_random_uid()
        article = Articles(
            author_name=random.choice(AUTHORS),
            author_id=uid,
            phone_number=generate_random_phone() if random.random() > 0.3 else "",
            article_url=f"https://www.facebook.com/{uid}/posts/{random.randint(10000, 99999)}",
            article_content=random.choice(CONTENTS) + f" (Post Code: {i})"
        )
        article.mark_created()
        repo.articles.insert(article)

    print(f"Creating {num_blacklisted_phones} blacklisted phone numbers...")
    for _ in range(num_blacklisted_phones):
        phone = BlacklistPhones(phone_number=generate_random_phone())
        phone.mark_created()
        try:
            repo.blacklist_phones.insert(phone)
        except Exception:
            pass

    print(f"Creating {num_blacklisted_authors} blacklisted UIDs...")
    for _ in range(num_blacklisted_authors):
        author = BlacklistAuthorIds(author_id=generate_random_uid())
        author.mark_created()
        try:
            repo.blacklist_authors.insert(author)
        except Exception:
            pass

    print("✅ Mock data generation completed!")

if __name__ == "__main__":
    run_seeder(num_articles=50, num_blacklisted_phones=10, num_blacklisted_authors=8)
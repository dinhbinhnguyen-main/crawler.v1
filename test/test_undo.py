# test/test_undo.py
import sys
from pathlib import Path
root_dir = Path(__file__).resolve().parent.parent
sys.path.append(str(root_dir))

from PySide6.QtCore import QCoreApplication
from src.repositories.manager_repositories import RepositoryManager
from src.entities import Articles

def test_undo_and_deferred_delete():
    # Initialize Qt Core Application context
    app = QCoreApplication(sys.argv)
    
    repo_manager = RepositoryManager()
    articles_repo = repo_manager.articles
    
    # 1. Clean up database by committing any prior pending deletions
    articles_repo.commit_deletions()
    
    # 2. Get initial count
    initial_count = articles_repo.count()
    print(f"Initial DB count: {initial_count}")
    
    # Insert a test article
    test_article = Articles(
        author_name="Test Undo Author",
        author_id="999999999",
        phone_number="0999999999",
        article_url="https://test.com/post/1",
        article_content="Test Content for Undo"
    )
    test_article.mark_created()
    
    assert articles_repo.insert(test_article), "Failed to insert test article"
    
    after_insert_count = articles_repo.count()
    assert after_insert_count == initial_count + 1, "Count did not increment after insertion"
    print(f"Count after insertion: {after_insert_count}")
    
    # Retrieve the inserted article to get its correct ID
    all_articles = articles_repo.get_all()
    inserted_entity = [a for a in all_articles if a.author_id == "999999999"][0]
    entity_id = inserted_entity.id
    
    # 3. Soft-delete the article
    print(f"Soft-deleting article ID: {entity_id}")
    assert articles_repo.delete(entity_id), "Failed to delete"
    
    # Verify count is decremented in memory representation
    assert articles_repo.count() == initial_count, f"Count did not decrement in-memory: got {articles_repo.count()}"
    assert articles_repo.get_by_id(entity_id) is None, "Soft-deleted article still retrievable via get_by_id"
    
    # 4. Restore the article (Undo)
    print("Restoring soft-deleted article...")
    articles_repo.restore_deleted_article(entity_id)
    
    # Verify it is fully restored
    assert articles_repo.count() == after_insert_count, "Count did not restore after undo"
    restored_entity = articles_repo.get_by_id(entity_id)
    assert restored_entity is not None, "Failed to retrieve restored article via get_by_id"
    assert restored_entity.author_name == "Test Undo Author"
    print("Restore verification passed!")
    
    # 5. Delete again and commit
    print("Deleting again and committing to database...")
    articles_repo.delete(entity_id)
    articles_repo.commit_deletions()
    
    # Verify it is permanently deleted from DB
    assert articles_repo.count() == initial_count, "Count after DB commit is incorrect"
    assert articles_repo.get_by_id(entity_id) is None, "Article still exists in DB after commit"
    print("All assertions passed successfully!")

if __name__ == "__main__":
    test_undo_and_deferred_delete()

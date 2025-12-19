"""
Migration script to update is_public status for existing causes.
Sets is_public = True for causes with status 'approved' or 'in_progress'.
Sets is_public = False for causes with status 'rejected' or 'pending_review'.
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy import text
from pomana_backend.core.database import SessionLocal


def update_public_status():
    """Update is_public status based on cause status."""
    db = SessionLocal()
    try:
        print("Starting update of is_public status...")
        
        # Update approved and in_progress causes to be public
        result = db.execute(text("""
            UPDATE causes 
            SET is_public = TRUE 
            WHERE status IN ('approved', 'in_progress')
            AND (is_public IS NULL OR is_public = FALSE)
        """))
        approved_count = result.rowcount
        print(f"  ✓ Set is_public = TRUE for {approved_count} causes with status 'approved' or 'in_progress'")
        
        # Update rejected and pending_review causes to be not public
        result = db.execute(text("""
            UPDATE causes 
            SET is_public = FALSE 
            WHERE status IN ('rejected', 'pending_review')
            AND (is_public IS NULL OR is_public = TRUE)
        """))
        rejected_count = result.rowcount
        print(f"  ✓ Set is_public = FALSE for {rejected_count} causes with status 'rejected' or 'pending_review'")
        
        db.commit()
        print(f"\n✅ Migration completed successfully!")
        print(f"   - {approved_count} causes set to public")
        print(f"   - {rejected_count} causes set to not public")
        
    except Exception as e:
        db.rollback()
        print(f"\n❌ Error during migration: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    update_public_status()


"""
Migration script to update causes table with new schema.
This script:
- Renames created_by_user_id to owner_user_id
- Changes status from enum to string
- Adds phase, is_public, review_notes, rejected_at
- Renames approved_by_admin_id to approved_by_user_id

Run this script to update the database schema.
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy import text
from pomana_backend.core.database import SessionLocal

def migrate_causes_table_v2():
    """Migrate causes table to new schema."""
    db = SessionLocal()
    try:
        print("Starting migration to new causes schema...")
        
        # Check if owner_user_id column exists
        result = db.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='causes' AND column_name='owner_user_id'
        """))
        
        if result.fetchone() is not None:
            print("✅ Migration already applied. Columns exist.")
            return
        
        print("Step 1: Renaming created_by_user_id to owner_user_id...")
        # Check if created_by_user_id exists
        result = db.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='causes' AND column_name='created_by_user_id'
        """))
        
        if result.fetchone():
            # Rename column
            db.execute(text("""
                ALTER TABLE causes 
                RENAME COLUMN created_by_user_id TO owner_user_id
            """))
            print("  ✓ Column renamed")
        else:
            # Add new column if old one doesn't exist
            db.execute(text("""
                ALTER TABLE causes 
                ADD COLUMN owner_user_id INTEGER NOT NULL DEFAULT 1
            """))
            db.execute(text("""
                ALTER TABLE causes 
                ADD CONSTRAINT fk_causes_owner_user 
                FOREIGN KEY (owner_user_id) REFERENCES users(id)
            """))
            print("  ✓ Column added")
        
        print("Step 2: Updating status column to string type...")
        # Check current status column type
        result = db.execute(text("""
            SELECT data_type 
            FROM information_schema.columns 
            WHERE table_name='causes' AND column_name='status'
        """))
        status_type = result.fetchone()
        
        if status_type and status_type[0] == 'USER-DEFINED':  # Enum type
            # Convert enum to string
            db.execute(text("""
                ALTER TABLE causes 
                ALTER COLUMN status TYPE VARCHAR(50) 
                USING status::text
            """))
            db.execute(text("""
                ALTER TABLE causes 
                ALTER COLUMN status SET DEFAULT 'pending_review'
            """))
            print("  ✓ Status column converted to string")
        elif not status_type:
            # Add status column if it doesn't exist
            db.execute(text("""
                ALTER TABLE causes 
                ADD COLUMN status VARCHAR(50) DEFAULT 'pending_review' NOT NULL
            """))
            print("  ✓ Status column added")
        else:
            print("  ✓ Status column already is string type")
        
        print("Step 3: Adding new columns...")
        
        # Add phase column
        result = db.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='causes' AND column_name='phase'
        """))
        if not result.fetchone():
            db.execute(text("""
                ALTER TABLE causes 
                ADD COLUMN phase VARCHAR(50)
            """))
            print("  ✓ phase column added")
        
        # Add is_public column
        result = db.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='causes' AND column_name='is_public'
        """))
        if not result.fetchone():
            db.execute(text("""
                ALTER TABLE causes 
                ADD COLUMN is_public BOOLEAN DEFAULT FALSE NOT NULL
            """))
            print("  ✓ is_public column added")
        
        # Add review_notes column
        result = db.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='causes' AND column_name='review_notes'
        """))
        if not result.fetchone():
            db.execute(text("""
                ALTER TABLE causes 
                ADD COLUMN review_notes TEXT
            """))
            print("  ✓ review_notes column added")
        
        # Add rejected_at column
        result = db.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='causes' AND column_name='rejected_at'
        """))
        if not result.fetchone():
            db.execute(text("""
                ALTER TABLE causes 
                ADD COLUMN rejected_at TIMESTAMP WITH TIME ZONE
            """))
            print("  ✓ rejected_at column added")
        
        print("Step 4: Renaming approved_by_admin_id to approved_by_user_id...")
        result = db.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='causes' AND column_name='approved_by_admin_id'
        """))
        
        if result.fetchone():
            # Drop old foreign key constraint if exists
            db.execute(text("""
                ALTER TABLE causes 
                DROP CONSTRAINT IF EXISTS fk_causes_approved_by_admin
            """))
            
            # Rename column
            db.execute(text("""
                ALTER TABLE causes 
                RENAME COLUMN approved_by_admin_id TO approved_by_user_id
            """))
            
            # Add new foreign key constraint
            db.execute(text("""
                ALTER TABLE causes 
                ADD CONSTRAINT fk_causes_approved_by_user 
                FOREIGN KEY (approved_by_user_id) REFERENCES users(id)
            """))
            print("  ✓ Column renamed")
        else:
            # Add new column if old one doesn't exist
            result = db.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='causes' AND column_name='approved_by_user_id'
            """))
            if not result.fetchone():
                db.execute(text("""
                    ALTER TABLE causes 
                    ADD COLUMN approved_by_user_id INTEGER
                """))
                db.execute(text("""
                    ALTER TABLE causes 
                    ADD CONSTRAINT fk_causes_approved_by_user 
                    FOREIGN KEY (approved_by_user_id) REFERENCES users(id)
                """))
                print("  ✓ Column added")
        
        print("Step 5: Updating existing data...")
        # Set is_public = False for all existing causes
        db.execute(text("""
            UPDATE causes 
            SET is_public = FALSE 
            WHERE is_public IS NULL
        """))
        
        # Update status to lowercase if needed
        db.execute(text("""
            UPDATE causes 
            SET status = LOWER(status)
            WHERE status != LOWER(status)
        """))
        
        db.commit()
        print("\n✅ Migration completed successfully!")
        
    except Exception as e:
        db.rollback()
        print(f"\n❌ Error during migration: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    migrate_causes_table_v2()


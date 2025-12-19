"""
Migration script to add new columns to causes table.
Run this script to update the database schema.
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy import text
from pomana_backend.core.database import engine, SessionLocal

def migrate_causes_table():
    """Add new columns to causes table if they don't exist."""
    db = SessionLocal()
    try:
        # Check if status column exists
        result = db.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='causes' AND column_name='status'
        """))
        
        if result.fetchone() is None:
            print("Adding new columns to causes table...")
            
            # Add status column
            db.execute(text("""
                ALTER TABLE causes 
                ADD COLUMN status VARCHAR(50) DEFAULT 'PENDING_REVIEW' NOT NULL
            """))
            
            # Add created_by_user_id column
            db.execute(text("""
                ALTER TABLE causes 
                ADD COLUMN created_by_user_id INTEGER NOT NULL DEFAULT 1
            """))
            db.execute(text("""
                ALTER TABLE causes 
                ADD CONSTRAINT fk_causes_created_by_user 
                FOREIGN KEY (created_by_user_id) REFERENCES users(id)
            """))
            
            # Add approved_by_admin_id column (nullable)
            db.execute(text("""
                ALTER TABLE causes 
                ADD COLUMN approved_by_admin_id INTEGER
            """))
            db.execute(text("""
                ALTER TABLE causes 
                ADD CONSTRAINT fk_causes_approved_by_admin 
                FOREIGN KEY (approved_by_admin_id) REFERENCES users(id)
            """))
            
            # Add approved_at column (nullable)
            db.execute(text("""
                ALTER TABLE causes 
                ADD COLUMN approved_at TIMESTAMP WITH TIME ZONE
            """))
            
            # Update existing causes to have a default status
            db.execute(text("""
                UPDATE causes 
                SET status = 'IN_PROGRESS' 
                WHERE status = 'PENDING_REVIEW'
            """))
            
            db.commit()
            print("✅ Migration completed successfully!")
        else:
            print("✅ Columns already exist. Migration not needed.")
            
    except Exception as e:
        db.rollback()
        print(f"❌ Error during migration: {e}")
        raise
    finally:
        db.close()

def create_timeline_table():
    """Create cause_timeline_events table if it doesn't exist."""
    db = SessionLocal()
    try:
        # Check if table exists
        result = db.execute(text("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_name='cause_timeline_events'
        """))
        
        if result.fetchone() is None:
            print("Creating cause_timeline_events table...")
            
            db.execute(text("""
                CREATE TABLE cause_timeline_events (
                    id SERIAL PRIMARY KEY,
                    cause_id INTEGER NOT NULL,
                    event_type VARCHAR(50) NOT NULL,
                    message TEXT NOT NULL,
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
                    created_by_user_id INTEGER,
                    CONSTRAINT fk_timeline_cause 
                        FOREIGN KEY (cause_id) REFERENCES causes(id) ON DELETE CASCADE,
                    CONSTRAINT fk_timeline_user 
                        FOREIGN KEY (created_by_user_id) REFERENCES users(id)
                )
            """))
            
            db.execute(text("""
                CREATE INDEX idx_timeline_cause_id ON cause_timeline_events(cause_id)
            """))
            
            db.commit()
            print("✅ Timeline table created successfully!")
        else:
            print("✅ Timeline table already exists.")
            
    except Exception as e:
        db.rollback()
        print(f"❌ Error creating timeline table: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    print("Starting database migration...")
    migrate_causes_table()
    create_timeline_table()
    print("Migration complete!")


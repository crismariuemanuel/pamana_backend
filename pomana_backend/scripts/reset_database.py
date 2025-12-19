"""
Script to drop and recreate all tables.
WARNING: This will delete all data!
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy import text
from pomana_backend.core.database import Base, engine, SessionLocal
from pomana_backend.models.cause import Cause
from pomana_backend.models.cause_timeline import CauseTimelineEvent
from pomana_backend.models.user import User

def reset_database():
    """Drop all tables and recreate them."""
    print("⚠️  WARNING: This will delete all data!")
    response = input("Are you sure you want to continue? (yes/no): ")
    
    if response.lower() != 'yes':
        print("Cancelled.")
        return
    
    db = SessionLocal()
    try:
        print("Dropping all tables...")
        # Drop tables in correct order (respecting foreign keys)
        db.execute(text("DROP TABLE IF EXISTS cause_timeline_events CASCADE"))
        db.execute(text("DROP TABLE IF EXISTS causes CASCADE"))
        db.execute(text("DROP TABLE IF EXISTS users CASCADE"))
        db.commit()
        
        print("Creating all tables...")
        Base.metadata.create_all(bind=engine)
        
        print("✅ Database reset complete!")
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    reset_database()


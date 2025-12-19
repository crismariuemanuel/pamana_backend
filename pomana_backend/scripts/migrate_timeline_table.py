"""
Migration script to update cause_timeline_events table:
- Change event_type from enum to VARCHAR
- Add metadata_json column
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy import text, inspect
from pomana_backend.core.database import SessionLocal


def column_exists(connection, table_name, column_name):
    inspector = inspect(connection)
    columns = inspector.get_columns(table_name)
    return any(c['name'] == column_name for c in columns)


def table_exists(connection, table_name):
    inspector = inspect(connection)
    return table_name in inspector.get_table_names()


def migrate_timeline_table():
    """Update cause_timeline_events table to add metadata_json and change event_type to VARCHAR."""
    with SessionLocal() as db:
        connection = db.connection()
        try:
            print("Starting timeline table migration...")
            
            # Check if table exists
            if not table_exists(connection, 'cause_timeline_events'):
                print("⚠️  Table 'cause_timeline_events' does not exist. Creating it...")
                connection.execute(text("""
                    CREATE TABLE cause_timeline_events (
                        id SERIAL PRIMARY KEY,
                        cause_id INTEGER NOT NULL,
                        event_type VARCHAR(50) NOT NULL,
                        message TEXT NOT NULL,
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
                        created_by_user_id INTEGER,
                        metadata_json JSONB,
                        CONSTRAINT fk_timeline_cause
                            FOREIGN KEY (cause_id) REFERENCES causes(id) ON DELETE CASCADE,
                        CONSTRAINT fk_timeline_user
                            FOREIGN KEY (created_by_user_id) REFERENCES users(id)
                    )
                """))
                connection.execute(text("""
                    CREATE INDEX idx_timeline_cause_id ON cause_timeline_events(cause_id)
                """))
                print("✅ Timeline table created successfully!")
                db.commit()
                return
            
            # 1. Change event_type from enum to VARCHAR if needed
            print("Step 1: Checking event_type column type...")
            result = connection.execute(text("""
                SELECT data_type 
                FROM information_schema.columns 
                WHERE table_name='cause_timeline_events' AND column_name='event_type'
            """))
            row = result.fetchone()
            
            if row:
                current_type = row[0]
                if current_type != 'character varying' and current_type != 'varchar':
                    print(f"  Converting event_type from {current_type} to VARCHAR(50)...")
                    # Drop any enum type constraints if they exist
                    try:
                        connection.execute(text("""
                            ALTER TABLE cause_timeline_events 
                            ALTER COLUMN event_type TYPE VARCHAR(50) USING event_type::VARCHAR
                        """))
                        print("  ✅ event_type converted to VARCHAR(50)")
                    except Exception as e:
                        print(f"  ⚠️  Could not convert event_type: {e}")
                else:
                    print("  ℹ️  event_type is already VARCHAR")
            else:
                print("  ⚠️  event_type column not found")
            
            # 2. Add metadata_json column if it doesn't exist
            print("Step 2: Adding metadata_json column...")
            if not column_exists(connection, 'cause_timeline_events', 'metadata_json'):
                print("  Adding metadata_json column...")
                connection.execute(text("""
                    ALTER TABLE cause_timeline_events 
                    ADD COLUMN metadata_json JSONB
                """))
                print("  ✅ metadata_json column added")
            else:
                print("  ℹ️  metadata_json column already exists")
            
            db.commit()
            print("\n✅ Timeline table migration completed successfully!")
            
        except Exception as e:
            db.rollback()
            print(f"\n❌ Error during timeline migration: {e}")
            raise
        finally:
            connection.close()


if __name__ == "__main__":
    migrate_timeline_table()


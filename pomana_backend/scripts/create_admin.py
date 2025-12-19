"""
Script to create an admin user.
Run with: python -m pomana_backend.scripts.create_admin
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from pomana_backend.core.database import SessionLocal
from pomana_backend.core.security import get_password_hash
from pomana_backend.models.user import User
from pomana_backend.services.user_service import get_user_by_email


def create_admin_user():
    """Create admin user if it doesn't exist."""
    db = SessionLocal()
    try:
        admin_email = "admin@admin.com"
        admin_password = "admin1234"
        
        # Check if admin already exists
        existing_admin = get_user_by_email(db, admin_email)
        if existing_admin:
            print(f"✅ Admin user already exists: {admin_email}")
            if existing_admin.role != "admin":
                existing_admin.role = "admin"
                db.commit()
                print(f"✅ Updated user role to admin")
            return
        
        # Create admin user
        hashed_password = get_password_hash(admin_password)
        admin_user = User(
            email=admin_email,
            full_name="Admin User",
            hashed_password=hashed_password,
            role="admin",
            is_active=True,
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        
        print(f"✅ Admin user created successfully!")
        print(f"   Email: {admin_email}")
        print(f"   Password: {admin_password}")
        print(f"   Role: admin")
        
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    create_admin_user()




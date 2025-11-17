#!/usr/bin/env python3
"""
Create admin user script
"""
import sys
sys.path.insert(0, '/app')

from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.user import User, UserRole

def create_admin(username: str, password: str, email: str, full_name: str = None):
    """Create admin user"""
    db = SessionLocal()

    try:
        # Check if user exists
        existing = db.query(User).filter(
            (User.username == username) | (User.email == email)
        ).first()

        if existing:
            print(f"Error: User with username '{username}' or email '{email}' already exists")
            return False

        # Create admin user
        admin = User(
            email=email,
            username=username,
            hashed_password=get_password_hash(password),
            full_name=full_name or "System Administrator",
            role=UserRole.ADMIN,
            is_active=True,
            is_verified=True
        )

        db.add(admin)
        db.commit()

        print(f"Admin user created successfully!")
        print(f"Username: {username}")
        print(f"Email: {email}")
        print(f"Password: {password}")
        print("\nPlease change the password after first login.")

        return True

    except Exception as e:
        print(f"Error creating admin user: {e}")
        db.rollback()
        return False
    finally:
        db.close()

if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Create admin user')
    parser.add_argument('--username', type=str, required=True, help='Username')
    parser.add_argument('--password', type=str, required=True, help='Password')
    parser.add_argument('--email', type=str, required=True, help='Email')
    parser.add_argument('--fullname', type=str, help='Full name')

    args = parser.parse_args()

    create_admin(args.username, args.password, args.email, args.fullname)

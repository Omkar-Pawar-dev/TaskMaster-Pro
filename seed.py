import os
from app import db
from app.models import User

def seed_database(app):
    with app.app_context():
        # Get credentials from environment variables
        admin_user = os.getenv('SUPERADMIN_USER')
        admin_pass = os.getenv('SUPERADMIN_PASS')

        if not admin_user or not admin_pass:
            print("Seed Error: SUPERADMIN_USER or SUPERADMIN_PASS environment variables are not set.")
            return

        # Check if the user already exists
        existing_user = User.query.filter_by(username=admin_user).first()
        
        if not existing_user:
            print(f"Seeding: Creating Superadmin user '{admin_user}'...")
            # Level 3 is Superadmin
            new_admin = User(username=admin_user, role_level=3)
            new_admin.set_password(admin_pass)
            
            try:
                db.session.add(new_admin)
                db.session.commit()
                print("Seeding: Superadmin created successfully.")
            except Exception as e:
                db.session.rollback()
                print(f"Seeding Error: {e}")
        else:
            print(f"Seeding: User '{admin_user}' already exists. Skipping.")
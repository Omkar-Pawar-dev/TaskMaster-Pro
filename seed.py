# seed.py
import os
from app import db  # This is the module 'app'
from app.models import User

def seed_database(flask_app): # Rename the parameter to flask_app
    with flask_app.app_context(): # Use the renamed parameter here
        admin_user = os.getenv('SUPERADMIN_USER')
        admin_pass = os.getenv('SUPERADMIN_PASS')

        if not admin_user or not admin_pass:
            print("Seed skipped: Missing credentials")
            return

        existing_admin = User.query.filter_by(role_level=3).first()
        if not existing_admin:
            print(f"Creating Superadmin: {admin_user}")
            new_admin = User(username=admin_user, role_level=3)
            new_admin.set_password(admin_pass)
            db.session.add(new_admin)
            db.session.commit()
            print("Seed successful!")
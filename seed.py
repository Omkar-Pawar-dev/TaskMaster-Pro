# seed.py
import os
from app import db  # This is the module 'app'
from app.models import User

def seed_database(flask_app):
    with flask_app.app_context():
        admin_user = os.getenv('SUPERADMIN_USER')
        admin_pass = os.getenv('SUPERADMIN_PASS')

        if not admin_user or not admin_pass:
            return

        user = User.query.filter_by(role_level=3).first()
        
        if not user:
            print(f"Creating new Admin: {admin_user}")
            user = User(username=admin_user, role_level=3)
        else:
            print(f"Updating existing Admin: {admin_user}")
            user.username = admin_user # Sync username just in case
            
        user.set_password(admin_pass) # This ensures password matches .env/Render
        db.session.add(user)
        db.session.commit()
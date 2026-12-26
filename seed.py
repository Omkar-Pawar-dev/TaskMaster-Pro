import os

from app import db
from app.models import User


def seed_database(app):
    with app.app_context():
        admin_user = os.getenv('SUPERADMIN_USER')
        admin_pass = os.getenv('SUPERADMIN_PASS')

        if not admin_user or not admin_pass:
            raise RuntimeError("SUPERADMIN_USER and SUPERADMIN_PASS must be configured.")

        existing_user = User.query.filter_by(username=admin_user).first()
        if existing_user:
            app.logger.info("Initial superadmin account is already present.")
            return

        new_admin = User(username=admin_user, role_level=3)
        new_admin.set_password(admin_pass)
        db.session.add(new_admin)
        db.session.commit()
        app.logger.info("Initial superadmin account created.")
import os
from app import create_app, db
from app.models import User
from dotenv import load_dotenv

# Load local .env file (for local development)
load_dotenv()

def seed_database():
    """
    Seeds the database with the Superadmin user using environment variables.
    This function is safe to call multiple times (idempotent).
    """
    # 1. Access the app context
    app = create_app()
    with app.app_context():
        # Ensure tables are created (especially important for fresh Postgres instances)
        db.create_all()

        # 2. Get credentials from Environment Variables (set these in Render or .env)
        admin_user = os.getenv('SUPERADMIN_USER')
        admin_pass = os.getenv('SUPERADMIN_PASS')

        if not admin_user or not admin_pass:
            print("CRITICAL: SUPERADMIN_USER or SUPERADMIN_PASS not found in environment!")
            return

        # 3. Check if Superadmin already exists to avoid duplicates
        existing_admin = User.query.filter_by(role_level=3).first()
        
        if not existing_admin:
            print(f"Creating Superadmin: {admin_user}...")
            try:
                new_admin = User(username=admin_user, role_level=3)
                new_admin.set_password(admin_pass)
                db.session.add(new_admin)
                db.session.commit()
                print("Database seeded successfully!")
            except Exception as e:
                db.session.rollback()
                print(f"Error seeding database: {e}")
        else:
            print(f"Superadmin '{existing_admin.username}' already exists. Skipping seed.")

if __name__ == "__main__":
    seed_database()
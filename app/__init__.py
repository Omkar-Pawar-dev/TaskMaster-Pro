from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import os

db = SQLAlchemy()

def create_app():
    # 1. Initialize the Flask instance
    flask_app = Flask(__name__)

    # 2. Configs
    database_url = os.getenv('DATABASE_URL')
    # Fix for legacy Postgres URLs provided by hosting services like Render
    if database_url and database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    
    flask_app.config['SQLALCHEMY_DATABASE_URI'] = database_url or 'sqlite:///../todo.db'
    flask_app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-key')

    db.init_app(flask_app)

    with flask_app.app_context():
        from app.models import User, Todo 
        
        # 1. Force table creation
        db.create_all()
        
        # 2. Check for Admin (Seeding Logic)
        admin_username = os.getenv('SUPERADMIN_USER')
        
        print(f"--- RENDER STARTUP: Checking for admin '{admin_username}' ---")
        
        if admin_username:
            existing_admin = User.query.filter_by(username=admin_username).first()
            if not existing_admin:
                print("--- RENDER STARTUP: Admin not found. Creating now... ---")
                from seed import seed_database
                seed_database(flask_app)
                print("--- RENDER STARTUP: Seeding complete. ---")
            else:
                print("--- RENDER STARTUP: Admin already exists in DB. ---")
        else:
            print("--- RENDER STARTUP ERROR: SUPERADMIN_USER env var is MISSING! ---")

    # 3. Register the new Blueprints (Replacing the old main_bp)
    from app.routes.auth import auth_bp
    from app.routes.tasks import tasks_bp
    from app.routes.admin import admin_bp

    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(tasks_bp)
    flask_app.register_blueprint(admin_bp)

    return flask_app
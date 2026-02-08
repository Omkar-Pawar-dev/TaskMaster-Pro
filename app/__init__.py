import os
from flask import Flask, app
from flask_sqlalchemy import SQLAlchemy

# Initialize the DB object once here
db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    database_url = os.getenv('DATABASE_URL')
    if database_url and database_url.startswith("postgres://"):
        # Fix for SQLAlchemy 1.4+ (Postgres URLs must start with postgresql://)
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url or 'sqlite:///../todo.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-key')
    
    db.init_app(app)
    
    # In app/__init__.py
    with app.app_context():
        db.create_all()
        from app.models import User
        from seed import seed_database
    
        admin_check = User.query.filter_by(role_level=3).first()
        if not admin_check:
            print("--- RENDER LOG: No Superadmin found. Seeding now... ---")
            seed_database()
        else:
            print(f"--- RENDER LOG: Superadmin already exists: {admin_check.username} ---")
    # Import and register Blueprints to avoid circular imports
    from .routes import main_bp
    app.register_blueprint(main_bp)
    
    return app
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import os

db = SQLAlchemy()

def create_app():
    # 1. Initialize the Flask instance
    # IMPORTANT: Do not name this variable 'app' if it conflicts, 
    # but 'flask_app' is safe here.
    flask_app = Flask(__name__)

    # 2. Configs
    database_url = os.getenv('DATABASE_URL')
    if database_url and database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    
    flask_app.config['SQLALCHEMY_DATABASE_URI'] = database_url or 'sqlite:///../todo.db'
    flask_app.config['SECRET_KEY'] = 'dev-key'

    db.init_app(flask_app)

    with flask_app.app_context():
        # Import models here to avoid circular imports
        from . import models 
        db.create_all()

        # Register Blueprints
        from .routes import main_bp
        flask_app.register_blueprint(main_bp)

    # 3. CRITICAL: Return the instance, not the module!
    return flask_app
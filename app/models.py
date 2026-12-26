from app import db
from sqlalchemy import CheckConstraint
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash


def utc_now_naive():
    """Return current UTC time as a naive datetime for consistent DB storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    # 1 (User), 2 (Manager), 3 (Superadmin)
    role_level = db.Column(db.Integer, CheckConstraint('role_level >= 1 AND role_level <= 3'), nullable=False)
    tasks = db.relationship('Todo', backref='creator', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Todo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    task = db.Column(db.String(2000), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date_created = db.Column(db.DateTime, default=utc_now_naive, index=True)
    due_at = db.Column(db.DateTime, nullable=True, index=True)

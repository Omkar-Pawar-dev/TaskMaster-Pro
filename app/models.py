from app import db
from sqlalchemy import CheckConstraint
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash


FLARE_COLORS = ("indigo", "emerald", "amber", "rose", "sky", "slate")
MAX_FLARES_PER_TASK = 3


def utc_now_naive():
    """Return current UTC time as a naive datetime for consistent DB storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


todo_flare = db.Table(
    'todo_flare',
    db.Column('todo_id', db.Integer, db.ForeignKey('todo.id', ondelete='CASCADE'), primary_key=True),
    db.Column('flare_id', db.Integer, db.ForeignKey('message_flare.id', ondelete='CASCADE'), primary_key=True),
)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    # 1 (User), 2 (Manager), 3 (Superadmin)
    role_level = db.Column(db.Integer, CheckConstraint('role_level >= 1 AND role_level <= 3'), nullable=False)
    # Single active user role flare (hidden publicly until approved by L2+)
    flare_label = db.Column(db.String(32), nullable=True)
    flare_color = db.Column(db.String(16), nullable=True)
    flare_status = db.Column(db.String(16), nullable=False, default='none', server_default='none')
    flare_reviewed_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    flare_reviewed_at = db.Column(db.DateTime, nullable=True)
    flare_review_note = db.Column(db.String(200), nullable=True)
    tasks = db.relationship('Todo', backref='creator', lazy=True)

    @property
    def has_approved_flare(self):
        return bool(self.flare_label and self.flare_status == 'approved')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class MessageFlare(db.Model):
    __tablename__ = 'message_flare'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(32), unique=True, nullable=False)
    color = db.Column(db.String(16), nullable=False, default='indigo')
    created_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now_naive)


class Todo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    task = db.Column(db.String(2000), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date_created = db.Column(db.DateTime, default=utc_now_naive, index=True)
    due_at = db.Column(db.DateTime, nullable=True, index=True)
    flares = db.relationship(
        'MessageFlare',
        secondary=todo_flare,
        lazy='subquery',
        backref=db.backref('tasks', lazy=True),
        order_by='MessageFlare.name.asc()',
    )

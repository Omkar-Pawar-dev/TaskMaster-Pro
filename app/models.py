from app import db
from sqlalchemy import CheckConstraint
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash


FLARE_COLORS = ("indigo", "emerald", "amber", "rose", "sky", "slate")
MAX_FLARES_PER_TASK = 3
MAX_ACTIVE_TASKS_PER_USER = 3
WORKER_LIMIT_CHOICES = (1, 2, 3, 5)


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
    google_sub = db.Column(db.String(64), unique=True, nullable=True)
    email = db.Column(db.String(254), nullable=True)
    # 1 (User), 2 (Manager), 3 (Superadmin)
    role_level = db.Column(db.Integer, CheckConstraint('role_level >= 1 AND role_level <= 3'), nullable=False)
    # Single active user role flare (hidden publicly until approved by L2+)
    flare_label = db.Column(db.String(32), nullable=True)
    flare_color = db.Column(db.String(16), nullable=True)
    flare_status = db.Column(db.String(16), nullable=False, default='none', server_default='none')
    flare_reviewed_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    flare_reviewed_at = db.Column(db.DateTime, nullable=True)
    flare_review_note = db.Column(db.String(200), nullable=True)
    tasks = db.relationship('Todo', foreign_keys='Todo.user_id', backref='creator', lazy=True)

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


class Group(db.Model):
    __tablename__ = 'group'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    about = db.Column(db.String(500), nullable=False, default='')
    created_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now_naive)

    creator = db.relationship('User', foreign_keys=[created_by_id], lazy=True)
    memberships = db.relationship(
        'GroupMember',
        backref='group',
        lazy=True,
        cascade='all, delete-orphan',
    )
    tasks = db.relationship('Todo', backref='group', lazy=True)


class GroupMember(db.Model):
    __tablename__ = 'group_member'
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    added_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    joined_at = db.Column(db.DateTime, default=utc_now_naive)

    user = db.relationship('User', foreign_keys=[user_id], lazy=True)
    added_by = db.relationship('User', foreign_keys=[added_by_id], lazy=True)

    __table_args__ = (
        db.UniqueConstraint('group_id', 'user_id', name='uq_group_member_group_user'),
    )


class Todo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    task = db.Column(db.String(2000), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date_created = db.Column(db.DateTime, default=utc_now_naive, index=True)
    due_at = db.Column(db.DateTime, nullable=True, index=True)
    group_id = db.Column(db.Integer, db.ForeignKey('group.id'), nullable=True, index=True)
    is_public = db.Column(db.Boolean, nullable=False, default=True, server_default='1')
    # active | pending_approval | completed
    status = db.Column(db.String(20), nullable=False, default='active', server_default='active', index=True)
    completion_requested_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    completion_requested_at = db.Column(db.DateTime, nullable=True)
    completed_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    review_note = db.Column(db.String(300), nullable=True)
    # None means unlimited ("All"); default is 1 worker per task
    max_workers = db.Column(db.Integer, nullable=True, default=1, server_default='1')

    completion_requester = db.relationship('User', foreign_keys=[completion_requested_by_id], lazy=True)
    completed_by_user = db.relationship('User', foreign_keys=[completed_by_id], lazy=True)
    flares = db.relationship(
        'MessageFlare',
        secondary=todo_flare,
        lazy='subquery',
        backref=db.backref('tasks', lazy=True),
        order_by='MessageFlare.name.asc()',
    )
    workers = db.relationship(
        'TaskWorker',
        backref='todo',
        lazy='subquery',
        cascade='all, delete-orphan',
        order_by='TaskWorker.started_at.asc(), TaskWorker.id.asc()',
    )


class TaskWorker(db.Model):
    __tablename__ = 'task_worker'
    id = db.Column(db.Integer, primary_key=True)
    todo_id = db.Column(db.Integer, db.ForeignKey('todo.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    started_at = db.Column(db.DateTime, default=utc_now_naive)

    user = db.relationship('User', foreign_keys=[user_id], lazy='joined')

    __table_args__ = (
        db.UniqueConstraint('todo_id', 'user_id', name='uq_task_worker_todo_user'),
    )

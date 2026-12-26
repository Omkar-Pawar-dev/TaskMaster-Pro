from datetime import datetime, timezone
from sqlalchemy import CheckConstraint
from werkzeug.security import generate_password_hash, check_password_hash

from app import db


def _utc_now_naive():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    # 1 (User), 2 (Manager), 3 (Superadmin)
    role_level = db.Column(
        db.Integer, CheckConstraint('role_level >= 1 AND role_level <= 3'), nullable=False
    )
    tasks = db.relationship('Todo', backref='creator', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Todo(db.Model):
    """Legacy task model retained untouched for non-destructive DB compatibility."""

    id = db.Column(db.Integer, primary_key=True)
    task = db.Column(db.String(2000), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date_created = db.Column(db.DateTime, default=_utc_now_naive, index=True)


class Message(db.Model):
    """Chat message model supporting #general (recipient_id=None) and 1:1 DMs."""

    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.String(2000), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=_utc_now_naive, index=True, nullable=False)
    updated_at = db.Column(db.DateTime, nullable=True)

    sender = db.relationship('User', foreign_keys=[sender_id], lazy=True)
    recipient = db.relationship('User', foreign_keys=[recipient_id], lazy=True)

    def room_name(self):
        if self.recipient_id is None:
            return "general"
        low, high = sorted((self.sender_id, self.recipient_id))
        return f"dm:{low}-{high}"

    def to_dict(self):
        return {
            "id": self.id,
            "body": self.body,
            "sender_id": self.sender_id,
            "sender_username": self.sender.username if self.sender else "Unknown",
            "sender_role_level": self.sender.role_level if self.sender else 1,
            "recipient_id": self.recipient_id,
            "room": self.room_name(),
            "created_at": self.created_at.strftime("%H:%M"),
            "created_date": self.created_at.strftime("%d %b %Y"),
            "edited": self.updated_at is not None,
        }


class ContactRequest(db.Model):
    """Username-based connection request required before starting a 1:1 DM."""

    __table_args__ = (
        db.UniqueConstraint('requester_id', 'recipient_id', name='uq_contact_request_pair'),
    )

    id = db.Column(db.Integer, primary_key=True)
    requester_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default='pending', index=True)
    created_at = db.Column(db.DateTime, default=_utc_now_naive, nullable=False)
    responded_at = db.Column(db.DateTime, nullable=True)

    requester = db.relationship('User', foreign_keys=[requester_id], lazy=True)
    recipient = db.relationship('User', foreign_keys=[recipient_id], lazy=True)

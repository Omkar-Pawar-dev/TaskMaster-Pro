from flask import Blueprint, request, session, redirect, url_for, flash
from app.models import User
from app import db
from app.decorators import requires_level

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/create_user', methods=['POST'])
@requires_level(2)
def create_user():
    creator_level = int(session.get('role_level', 0))
    target_level_raw = request.form.get('target_level')
    try:
        target_level = int(target_level_raw)
    except (TypeError, ValueError):
        flash("Please select a valid role level.", "error")
        return redirect(url_for('tasks.index'))

    if target_level not in (1, 2):
        flash("Invalid role level selected.", "error")
        return redirect(url_for('tasks.index'))

    if creator_level == 2 and target_level >= 2:
        flash("Managers can only create Level 1 users.", "error")
        return redirect(url_for('tasks.index'))

    new_username = (request.form.get('username') or '').replace('\x00', '').strip()
    new_password = (request.form.get('password') or '').replace('\x00', '')
    if not new_username or not new_password.strip():
        flash("Username and password are required.", "error")
        return redirect(url_for('tasks.index'))
    if len(new_username) > 80 or len(new_password) > 256:
        flash("Username or password exceeds the allowed length.", "error")
        return redirect(url_for('tasks.index'))

    if User.query.filter_by(username=new_username).first():
        flash(f"Username '{new_username}' already exists.", "error")
        return redirect(url_for('tasks.index'))

    new_user = User(username=new_username, role_level=target_level)
    new_user.set_password(new_password)
    db.session.add(new_user)
    db.session.commit()
    flash(f"User '{new_username}' created successfully.", "success")
    return redirect(url_for('tasks.index'))


@admin_bp.route('/reset_password/<int:user_id>', methods=['POST'])
@requires_level(3)
def reset_password(user_id):
    target_user = db.get_or_404(User, user_id)
    new_pass = request.form.get('new_password') or ''

    if new_pass.strip():
        target_user.set_password(new_pass)
        db.session.commit()
        flash(f"Password updated for '{target_user.username}'.", "success")
    else:
        flash("Password update failed: please provide a non-empty password.", "error")

    return redirect(url_for('tasks.index'))


@admin_bp.route('/delete_user/<int:user_id>', methods=['POST'])
@requires_level(2)
def delete_user(user_id):
    admin_level = int(session.get('role_level', 0))
    target_user = db.get_or_404(User, user_id)

    if admin_level <= target_user.role_level:
        flash("Unauthorized: you cannot remove a user of equal or higher level.", "error")
        return redirect(url_for('tasks.index'))

    db.session.delete(target_user)
    db.session.commit()
    flash(f"User '{target_user.username}' removed.", "success")
    return redirect(url_for('tasks.index'))

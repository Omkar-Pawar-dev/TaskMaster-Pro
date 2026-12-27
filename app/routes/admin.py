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


@admin_bp.route('/users/<int:user_id>/role', methods=['POST'])
@requires_level(1)
def change_user_role(user_id):
    actor_id = session.get('user_id')
    actor_level = int(session.get('role_level', 0))

    raw_level = (request.form.get('new_level') or '').strip()
    try:
        new_level = int(raw_level)
    except (TypeError, ValueError):
        flash("Please select a valid role level.", "error")
        return redirect(url_for('tasks.index'))

    # Strictly disallow L0 (no L1 -> L0 downgrade) and L3 (only 1 Superadmin allowed).
    if new_level == 0:
        flash("Accounts cannot be downgraded to Guest (Level 0).", "error")
        return redirect(url_for('tasks.index'))
    if new_level >= 3:
        flash("Upgrading an account to Superadmin (Level 3) is blocked; only one Superadmin is allowed.", "error")
        return redirect(url_for('tasks.index'))
    if new_level not in (1, 2):
        flash("Invalid role level selected.", "error")
        return redirect(url_for('tasks.index'))

    target_user = db.session.get(User, user_id)
    if not target_user or (target_user.role_level >= 3 and target_user.id != actor_id):
        flash("User not found.", "info")
        return redirect(url_for('tasks.index'))

    if target_user.id == actor_id:
        # Self changes are downgrade-only.
        if new_level >= actor_level:
            flash("You cannot upgrade your own role level.", "error")
            return redirect(url_for('tasks.index'))
        if actor_level >= 3 and User.query.filter_by(role_level=3).count() <= 1:
            flash("Cannot downgrade the only Superadmin account.", "error")
            return redirect(url_for('tasks.index'))
        target_user.role_level = new_level
        db.session.commit()
        session['role_level'] = new_level
        flash(f"Your account has been downgraded to Level {new_level}.", "info")
        return redirect(url_for('tasks.index'))

    # Modifying another user requires strictly higher privilege.
    if actor_level <= target_user.role_level:
        flash("Unauthorized: you can only change the role of lower-level users.", "error")
        return redirect(url_for('tasks.index'))

    if target_user.role_level == new_level:
        flash(f"'{target_user.username}' is already Level {new_level}.", "info")
        return redirect(url_for('tasks.index'))

    action_label = "upgraded" if new_level > target_user.role_level else "downgraded"
    target_user.role_level = new_level
    db.session.commit()
    flash(f"User '{target_user.username}' {action_label} to Level {new_level}.", "success")
    return redirect(url_for('tasks.index'))


@admin_bp.route('/reset_password/<int:user_id>', methods=['POST'])
@requires_level(3)
def reset_password(user_id):
    target_user = db.session.get(User, user_id)
    if not target_user:
        flash("User not found.", "info")
        return redirect(url_for('tasks.index'))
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
    target_user = db.session.get(User, user_id)

    if not target_user or (target_user.role_level >= 3 and admin_level < 3):
        flash("User not found.", "info")
        return redirect(url_for('tasks.index'))

    if admin_level <= target_user.role_level:
        flash("Unauthorized: you cannot remove a user of equal or higher level.", "error")
        return redirect(url_for('tasks.index'))

    db.session.delete(target_user)
    db.session.commit()
    flash(f"User '{target_user.username}' removed.", "success")
    return redirect(url_for('tasks.index'))

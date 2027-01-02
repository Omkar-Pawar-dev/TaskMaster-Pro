from flask import Blueprint, request, session, redirect, url_for, flash
from app.models import Group, GroupMember, MessageFlare, TaskWorker, Todo, User
from app import db
from app.decorators import requires_level

admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/users/<int:user_id>/role', methods=['POST'])
@requires_level(1)
def change_user_role(user_id):
    actor_id = session.get('user_id')
    actor = db.session.get(User, actor_id) if actor_id else None
    actor_level = int(actor.role_level) if actor else 0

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

    if target_user.role_level == 1 and new_level == 2 and actor_level != 3:
        flash("Only Superadmins can upgrade users to Manager.", "error")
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

    owned_task_count = Todo.query.filter_by(user_id=target_user.id).count()
    owned_group_count = Group.query.filter_by(created_by_id=target_user.id).count()
    if owned_task_count or owned_group_count:
        flash(
            f"Cannot remove '{target_user.username}': the account owns "
            f"{owned_task_count} task(s) and {owned_group_count} group(s). "
            "Resolve these owned records before deleting the account.",
            "error",
        )
        return redirect(url_for('tasks.index'))

    GroupMember.query.filter_by(user_id=target_user.id).delete(
        synchronize_session=False
    )
    TaskWorker.query.filter_by(user_id=target_user.id).delete(
        synchronize_session=False
    )
    GroupMember.query.filter_by(added_by_id=target_user.id).update(
        {"added_by_id": None}, synchronize_session=False
    )
    MessageFlare.query.filter_by(created_by_id=target_user.id).update(
        {"created_by_id": None}, synchronize_session=False
    )
    Todo.query.filter_by(completion_requested_by_id=target_user.id).update(
        {"completion_requested_by_id": None}, synchronize_session=False
    )
    Todo.query.filter_by(completed_by_id=target_user.id).update(
        {"completed_by_id": None}, synchronize_session=False
    )
    User.query.filter_by(flare_reviewed_by_id=target_user.id).update(
        {"flare_reviewed_by_id": None}, synchronize_session=False
    )
    db.session.delete(target_user)
    db.session.commit()
    flash(f"User '{target_user.username}' removed.", "success")
    return redirect(url_for('tasks.index'))

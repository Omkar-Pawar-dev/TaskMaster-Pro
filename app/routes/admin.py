from flask import Blueprint, request, session, redirect, url_for, flash
from app.models import User
from app import db
from app.decorators import requires_level

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/create_user', methods=['POST'])
@requires_level(2)
def create_user():
    creator_level = int(session.get('role_level', 0))
    target_level = int(request.form.get('target_level'))

    if creator_level == 2 and target_level >= 2:
        flash("Managers can only create Level 1 users.")
        return redirect(url_for('tasks.index'))

    new_username = request.form.get('username').strip()
    if User.query.filter_by(username=new_username).first():
        flash("Username already exists.")
        return redirect(url_for('tasks.index'))

    new_user = User(username=new_username, role_level=target_level)
    new_user.set_password(request.form.get('password'))
    db.session.add(new_user)
    db.session.commit()
    flash(f"User {new_username} created successfully!")
    return redirect(url_for('tasks.index'))

@admin_bp.route('/reset_password/<int:user_id>', methods=['POST'])
@requires_level(3) # Strictly Level 3
def reset_password(user_id):
    target_user = User.query.get_or_404(user_id)
    new_pass = request.form.get('new_password')
    
    if new_pass:
        target_user.set_password(new_pass)
        db.session.commit()
        flash(f"Successfully updated password for {target_user.username}")
    else:
        flash("Password update failed: No password provided.")
    
    return redirect(url_for('tasks.index'))

@admin_bp.route('/delete_user/<int:user_id>', methods=['POST'])
@requires_level(2)
def delete_user(user_id):
    admin_level = int(session.get('role_level', 0))
    target_user = User.query.get_or_404(user_id)

    if admin_level <= target_user.role_level:
        flash("Unauthorized: You cannot remove a user of equal or higher level.")
        return redirect(url_for('tasks.index'))

    db.session.delete(target_user)
    db.session.commit()
    flash(f"User {target_user.username} removed.")
    return redirect(url_for('tasks.index'))
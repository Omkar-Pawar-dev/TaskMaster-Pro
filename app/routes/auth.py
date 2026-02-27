from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from app.models import User
from app import db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        role_raw = request.form.get('role')
        if role_raw is None:
            flash("Please select a role.")
            return render_template('login.html')
            
        role = int(role_raw)
        if role == 0:
            session.clear()
            session['role_level'] = 0
            session['username'] = 'Guest'
            return redirect(url_for('tasks.index'))
            
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password) and user.role_level == role:
            session.clear()
            session['user_id'] = user.id
            session['role_level'] = user.role_level
            session['username'] = user.username
            return redirect(url_for('tasks.index'))
        
        flash('Invalid credentials or role selection')
    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))

@auth_bp.route('/change_password', methods=['POST'])
def change_password():
    user_id = session.get('user_id')
    if not user_id:
        flash("You must be logged in.")
        return redirect(url_for('auth.login'))

    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')

    if not new_password or new_password != confirm_password:
        flash("Passwords do not match!")
        return redirect(url_for('tasks.index'))

    user = User.query.get(user_id)
    if user:
        user.set_password(new_password)
        db.session.commit()
        flash("Password updated successfully!")
    return redirect(url_for('tasks.index'))
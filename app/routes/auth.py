from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from werkzeug.security import check_password_hash, generate_password_hash
from app.models import User
from app import db

auth_bp = Blueprint('auth', __name__)
MAX_USERNAME_LENGTH = 80
MAX_PASSWORD_LENGTH = 256
# Constant dummy hash for timing-safe verification when a username does not exist.
_DUMMY_PASSWORD_HASH = generate_password_hash("dummy-timing-equalization-password")


def _clean_text(value):
    return (value or '').replace('\x00', '').strip()


def _parse_role(role_raw):
    if role_raw is None or str(role_raw).strip() == "":
        return None
    try:
        return int(role_raw)
    except (TypeError, ValueError):
        return "invalid"


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        if 'role_level' in session:
            return redirect(url_for('chat.general'))
        return render_template('login.html')

    role = _parse_role(request.form.get('role'))
    if role == "invalid":
        flash("Invalid role selection. Please try again.", "error")
        return render_template('login.html'), 400

    # Dedicated Guest sign-in (role=0)
    if role == 0:
        session.clear()
        session['role_level'] = 0
        session['username'] = 'Guest'
        return redirect(url_for('chat.general'))

    # Standard credential sign-in: resolve role automatically from the database
    # (while honoring an optional explicit role field if supplied by legacy clients).
    username = _clean_text(request.form.get('username'))
    password = (request.form.get('password') or '').replace('\x00', '')

    if not username or not password:
        flash("Please enter both your username and password.", "error")
        return render_template('login.html', last_username=username), 400

    if len(username) > MAX_USERNAME_LENGTH or len(password) > MAX_PASSWORD_LENGTH:
        flash("Invalid username or password. Please check your credentials and try again.", "error")
        return render_template('login.html', last_username=username[:MAX_USERNAME_LENGTH]), 401

    user = User.query.filter_by(username=username).first()
    password_ok = check_password_hash(user.password_hash, password) if user else check_password_hash(_DUMMY_PASSWORD_HASH, password)
    if user and password_ok and (role is None or user.role_level == role):
        session.clear()
        session.permanent = True
        session['user_id'] = user.id
        session['role_level'] = user.role_level
        session['username'] = user.username
        return redirect(url_for('chat.general'))

    flash("Invalid username or password. Please check your credentials and try again.", "error")
    return render_template('login.html', last_username=username), 401


@auth_bp.route('/register', methods=['POST'])
def register():
    username = _clean_text(request.form.get('username'))
    password = (request.form.get('password') or '').replace('\x00', '')
    confirm_password = (request.form.get('confirm_password') or '').replace('\x00', '')

    if not username or not password.strip():
        flash("Username and password are required to create an account.", "error")
        return render_template('login.html', auth_mode='register', register_username=username), 400

    if len(username) > MAX_USERNAME_LENGTH:
        flash(f"Username must be {MAX_USERNAME_LENGTH} characters or fewer.", "error")
        return render_template('login.html', auth_mode='register', register_username=username[:MAX_USERNAME_LENGTH]), 400

    if len(password) > MAX_PASSWORD_LENGTH:
        flash(f"Password must be {MAX_PASSWORD_LENGTH} characters or fewer.", "error")
        return render_template('login.html', auth_mode='register', register_username=username), 400

    if password != confirm_password:
        flash("Passwords do not match. Please try again.", "error")
        return render_template('login.html', auth_mode='register', register_username=username), 400

    if User.query.filter_by(username=username).first():
        flash(f"Username '{username}' is already taken. Please choose another.", "error")
        return render_template('login.html', auth_mode='register', register_username=username), 409

    # Self-service accounts are strictly Level 1 (Standard User).
    new_user = User(username=username, role_level=1)
    new_user.set_password(password)
    db.session.add(new_user)
    db.session.commit()

    session.clear()
    session.permanent = True
    session['user_id'] = new_user.id
    session['role_level'] = 1
    session['username'] = new_user.username
    flash(f"Welcome, {new_user.username}! Your Level 1 account is ready.", "success")
    return redirect(url_for('chat.general'))


@auth_bp.route('/logout')
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for('auth.login'))


@auth_bp.route('/change_password', methods=['POST'])
def change_password():
    user_id = session.get('user_id')
    if not user_id:
        flash("You must be signed in to change your password.", "error")
        return redirect(url_for('auth.login'))

    new_password = request.form.get('new_password') or ''
    confirm_password = request.form.get('confirm_password') or ''

    if not new_password.strip():
        flash("New password cannot be empty.", "error")
        return redirect(request.referrer or url_for('chat.general'))

    if new_password != confirm_password:
        flash("Passwords do not match. Please try again.", "error")
        return redirect(request.referrer or url_for('chat.general'))

    user = db.session.get(User, user_id)
    if user:
        user.set_password(new_password)
        db.session.commit()
        flash("Password updated successfully.", "success")
    return redirect(request.referrer or url_for('chat.general'))


@auth_bp.route('/account/username', methods=['POST'])
def update_username():
    user_id = session.get('user_id')
    if not user_id:
        flash("You must be signed in to update your username.", "error")
        return redirect(url_for('auth.login'))

    new_username = _clean_text(request.form.get('username')).lstrip('@')
    if not new_username or len(new_username) < 3 or len(new_username) > MAX_USERNAME_LENGTH:
        flash(f"Username must be between 3 and {MAX_USERNAME_LENGTH} characters.", "error")
        return redirect(request.referrer or url_for('chat.general'))

    existing = User.query.filter_by(username=new_username).first()
    if existing and existing.id != user_id:
        flash(f"Username '@{new_username}' is already taken.", "error")
        return redirect(request.referrer or url_for('chat.general'))

    user = db.session.get(User, user_id)
    if user:
        user.username = new_username
        db.session.commit()
        session['username'] = new_username
        flash(f"Your username is now @{new_username}.", "success")
    return redirect(request.referrer or url_for('chat.general'))

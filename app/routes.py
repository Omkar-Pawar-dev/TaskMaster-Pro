from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from app.models import User, Todo
from app import db

main_bp = Blueprint('main', __name__)

from datetime import datetime, timedelta

@main_bp.route('/')
def index():
    if 'role_level' not in session:
        return redirect(url_for('main.login'))
    
    # --- AUTO-DELETE LOGIC ---
    expiration_date = datetime.utcnow() - timedelta(days=2)
    
    # Use filter to handle the date comparison correctly in Postgres
    expired_tasks = Todo.query.filter(Todo.date_created < expiration_date).all()
    for task in expired_tasks:
        db.session.delete(task)
    
    if expired_tasks:
        db.session.commit()
    # -------------------------

    tasks = Todo.query.order_by(Todo.date_created.desc()).all()
    all_users = User.query.all()
    return render_template('index.html', tasks=tasks, all_users=all_users)

@main_bp.route('/login', methods=['GET', 'POST']) # Only one decorator here!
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
            return redirect(url_for('main.index'))
            
        username = request.form.get('username')
        password = request.form.get('password')
        
        # This is now safe from UnboundLocalError
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password) and user.role_level == role:
            session.clear()
            session['user_id'] = user.id
            session['role_level'] = user.role_level
            session['username'] = user.username
            return redirect(url_for('main.index'))
        
        flash('Invalid credentials or role selection')
    
    return render_template('login.html')

@main_bp.route('/add', methods=['POST'])
def add_task():
    # SECURITY: Only Levels 1, 2, and 3 can add
    user_level = session.get('role_level', 0)
    if user_level < 1:
        flash("Guests cannot add tasks!")
        return redirect(url_for('main.index'))

    task_content = request.form.get('new_task')
    if task_content:
        # We link the task to the logged-in user's ID
        new_task = Todo(task=task_content, user_id=session.get('user_id'))
        db.session.add(new_task)
        db.session.commit()
    
    return redirect(url_for('main.index'))

@main_bp.route('/delete/<int:task_id>', methods=['POST'])
def delete_task(task_id):
    user_level = int(session.get('role_level', 0))
    
    if user_level < 2:
        flash("You do not have permission to delete tasks!")
        return redirect(url_for('main.index'))

    task_to_delete = Todo.query.get_or_404(task_id)
    db.session.delete(task_to_delete)
    db.session.commit()
    return redirect(url_for('main.index'))

@main_bp.route('/logout')
def logout():
    session.clear() # Wipes all user data (id, username, role_level)
    return redirect(url_for('main.login'))

@main_bp.route('/edit/<int:task_id>', methods=['POST'])
def edit_task(task_id):
    # Only Level  2, and 3 can edit
    user_level = int(session.get('role_level', 0))
    if user_level <= 1:
        flash("Guests cannot edit tasks!")
        return redirect(url_for('main.index'))

    task_to_edit = Todo.query.get_or_404(task_id)
    new_content = request.form.get('updated_task')

    if new_content:
        task_to_edit.task = new_content
        db.session.commit()
        flash("Task updated!")
    
    return redirect(url_for('main.index'))

@main_bp.route('/create_user', methods=['POST'])
def create_user():
    # Security Check: Only Level 2 and 3 can access this
    creator_level = int(session.get('role_level', 0))
    if creator_level < 2:
        flash("Unauthorized: You cannot create users.")
        return redirect(url_for('main.index'))

    new_username = request.form.get('username')
    new_password = request.form.get('password')
    target_level = int(request.form.get('target_level'))

    # Hardening: A Manager (2) cannot create another Manager or Admin
    if creator_level == 2 and target_level >= 2:
        flash("Managers can only create Level 1 users.")
        return redirect(url_for('main.index'))

    # Check if username exists
    if User.query.filter_by(username=new_username).first():
        flash("Username already exists.")
        return redirect(url_for('main.index'))

    try:
        new_user = User(username=new_username, role_level=target_level)
        new_user.set_password(new_password)
        db.session.add(new_user)
        db.session.commit()
        flash(f"User {new_username} created successfully!")
    except Exception as e:
        db.session.rollback()
        flash("Error creating user.")

    return redirect(url_for('main.index'))

@main_bp.route('/delete_user/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    # 1. Identity Check: Who is trying to delete?
    admin_level = int(session.get('role_level', 0))
    admin_id = session.get('user_id')

    # 2. Target Check: Who are we trying to delete?
    target_user = User.query.get_or_404(user_id)

    # 3. Hierarchy Logic: Admin level must be GREATER than Target level
    if admin_level <= target_user.role_level:
        flash(f"Unauthorized: You cannot remove a Level {target_user.role_level} user.")
        return redirect(url_for('main.index'))

    # 4. Safety Check: Don't let someone delete themselves (just in case)
    if admin_id == target_user.id:
        flash("You cannot delete your own account!")
        return redirect(url_for('main.index'))

    try:
        db.session.delete(target_user)
        db.session.commit()
        flash(f"User {target_user.username} has been removed.")
    except Exception as e:
        db.session.rollback()
        flash("Error removing user.")

    return redirect(url_for('main.index'))

@main_bp.route('/change_password', methods=['POST'])
def change_password():
    # Verify user is logged in (Level 1-3)
    user_id = session.get('user_id')
    if not user_id:
        flash("You must be logged in to change your password.")
        return redirect(url_for('main.login'))

    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')

    if not new_password or new_password != confirm_password:
        flash("Passwords do not match!")
        return redirect(url_for('main.index'))

    user = User.query.get(user_id)
    if user:
        user.set_password(new_password)
        db.session.commit()
        flash("Password updated successfully!")
    
    return redirect(url_for('main.index'))




@main_bp.route('/debug_users')
def debug_users():
    users = User.query.all()
    user_list = []
    for u in users:
        user_list.append(f"User: {u.username}, Level: {u.role_level}, ID: {u.id}")
    return "<br>".join(user_list) if user_list else "Database is EMPTY"
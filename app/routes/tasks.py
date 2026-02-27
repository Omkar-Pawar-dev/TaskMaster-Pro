from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from app.models import User, Todo
from app import db
from app.decorators import requires_level
from datetime import datetime, timedelta

tasks_bp = Blueprint('tasks', __name__)

@tasks_bp.route('/')
def index():
    if 'role_level' not in session:
        return redirect(url_for('auth.login'))
    
    # Auto-delete tasks older than 2 days
    expiration_date = datetime.utcnow() - timedelta(days=2)
    expired_tasks = Todo.query.filter(Todo.date_created < expiration_date).all()
    for task in expired_tasks:
        db.session.delete(task)
    if expired_tasks:
        db.session.commit()

    tasks = Todo.query.order_by(Todo.date_created.desc()).all()
    all_users = User.query.all()
    return render_template('index.html', tasks=tasks, all_users=all_users)

@tasks_bp.route('/add', methods=['POST'])
@requires_level(1)
def add_task():
    task_content = request.form.get('new_task')
    if task_content:
        new_task = Todo(task=task_content, user_id=session.get('user_id'))
        db.session.add(new_task)
        db.session.commit()
    return redirect(url_for('tasks.index'))

@tasks_bp.route('/edit/<int:task_id>', methods=['POST'])
@requires_level(2)
def edit_task(task_id):
    task_to_edit = Todo.query.get_or_404(task_id)
    new_content = request.form.get('updated_task')
    if new_content:
        task_to_edit.task = new_content
        db.session.commit()
        flash("Task updated!")
    return redirect(url_for('tasks.index'))

@tasks_bp.route('/delete/<int:task_id>', methods=['POST'])
@requires_level(2)
def delete_task(task_id):
    task_to_delete = Todo.query.get_or_404(task_id)
    db.session.delete(task_to_delete)
    db.session.commit()
    return redirect(url_for('tasks.index'))
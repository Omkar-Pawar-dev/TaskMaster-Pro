from datetime import datetime, timedelta, timezone
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from app.models import User, Todo
from app import db
from app.decorators import requires_level

tasks_bp = Blueprint('tasks', __name__)
TASK_TTL_HOURS = 48


def _now_utc_naive():
    return datetime.now(timezone.utc).replace(tzinfo=None)


@tasks_bp.route('/tasks')
def index():
    if 'role_level' not in session:
        return redirect(url_for('auth.login'))

    now = _now_utc_naive()
    # Auto-delete tasks older than 48 hours
    expiration_date = now - timedelta(hours=TASK_TTL_HOURS)
    expired_tasks = Todo.query.filter(Todo.date_created < expiration_date).all()
    for task in expired_tasks:
        db.session.delete(task)
    if expired_tasks:
        db.session.commit()

    tasks = Todo.query.order_by(Todo.date_created.desc()).all()
    task_items = []
    for task in tasks:
        age = max(timedelta(0), now - task.date_created)
        remaining = max(timedelta(0), timedelta(hours=TASK_TTL_HOURS) - age)
        hours_left = int(remaining.total_seconds() // 3600)
        minutes_left = int((remaining.total_seconds() % 3600) // 60)
        if hours_left >= 1:
            expiry_label = f"{hours_left}h left"
        else:
            expiry_label = f"{max(1, minutes_left)}m left"
        task_items.append({
            "task": task,
            "expiry_label": expiry_label,
            "expiring_soon": hours_left < 6,
        })

    all_users = User.query.order_by(User.role_level.desc(), User.username.asc()).all()
    return render_template(
        'index.html',
        tasks=tasks,
        task_items=task_items,
        all_users=all_users,
    )


@tasks_bp.route('/add', methods=['POST'])
@requires_level(1)
def add_task():
    task_content = (request.form.get('new_task') or '').replace('\x00', '').strip()
    if not task_content:
        flash("Please enter a task description.", "error")
        return redirect(url_for('tasks.index'))
    if len(task_content) > 2000:
        flash("Task description must be 2000 characters or fewer.", "error")
        return redirect(url_for('tasks.index'))
    new_task = Todo(task=task_content, user_id=session.get('user_id'))
    db.session.add(new_task)
    db.session.commit()
    flash("Task added.", "success")
    return redirect(url_for('tasks.index'))


def _can_manage_task(task):
    role_level = int(session.get('role_level', 0))
    if role_level >= 2:
        return True
    return role_level == 1 and task.user_id == session.get('user_id')


@tasks_bp.route('/edit/<int:task_id>', methods=['POST'])
@requires_level(1)
def edit_task(task_id):
    task_to_edit = db.get_or_404(Todo, task_id)
    if not _can_manage_task(task_to_edit):
        flash("Unauthorized: you can only edit your own tasks.", "error")
        return redirect(url_for('tasks.index'))

    new_content = (request.form.get('updated_task') or '').replace('\x00', '').strip()
    if not new_content:
        flash("Task description cannot be empty.", "error")
        return redirect(url_for('tasks.index'))
    if len(new_content) > 2000:
        flash("Task description must be 2000 characters or fewer.", "error")
        return redirect(url_for('tasks.index'))
    task_to_edit.task = new_content
    db.session.commit()
    flash("Task updated.", "success")
    return redirect(url_for('tasks.index'))


@tasks_bp.route('/delete/<int:task_id>', methods=['POST'])
@requires_level(1)
def delete_task(task_id):
    task_to_delete = db.get_or_404(Todo, task_id)
    if not _can_manage_task(task_to_delete):
        flash("Unauthorized: you can only delete your own tasks.", "error")
        return redirect(url_for('tasks.index'))

    db.session.delete(task_to_delete)
    db.session.commit()
    flash("Task deleted.", "info")
    return redirect(url_for('tasks.index'))

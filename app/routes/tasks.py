from datetime import datetime, timedelta, timezone
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from app.models import FLARE_COLORS, MAX_FLARES_PER_TASK, Group, MessageFlare, User, Todo, utc_now_naive
from app.routes.groups import can_view_group, get_visible_groups
from app import db
from app.decorators import requires_level

tasks_bp = Blueprint('tasks', __name__)

DEADLINE_PRESETS_HOURS = {
    "1h": 1,
    "6h": 6,
    "24h": 24,
    "3d": 72,
    "7d": 168,
}
MAX_CUSTOM_HOURS = 8760  # 1 year


def _format_duration(total_seconds):
    seconds = max(0, int(total_seconds))
    if seconds < 3600:
        mins = max(1, seconds // 60)
        return f"{mins}m"
    if seconds < 86400:
        hours = seconds // 3600
        mins = (seconds % 3600) // 60
        return f"{hours}h {mins}m" if mins and hours < 6 else f"{hours}h"
    days = seconds // 86400
    hours = (seconds % 86400) // 3600
    return f"{days}d {hours}h" if hours and days < 7 else f"{days}d"


def _compute_deadline_meta(due_at, now):
    if due_at is None:
        return {
            "label": "No deadline",
            "tier": "neutral",
            "icon": "bi-calendar2",
            "is_overdue": False,
        }

    delta_seconds = (due_at - now).total_seconds()
    if delta_seconds < 0:
        overdue_seconds = abs(delta_seconds)
        if overdue_seconds > 86400:
            return {
                "label": f"Overdue {_format_duration(overdue_seconds)}",
                "tier": "long-overdue",
                "icon": "bi-exclamation-octagon-fill",
                "is_overdue": True,
            }
        return {
            "label": f"Overdue {_format_duration(overdue_seconds)}",
            "tier": "due",
            "icon": "bi-exclamation-triangle-fill",
            "is_overdue": True,
        }

    if delta_seconds <= 3600:
        return {
            "label": f"Due in {_format_duration(delta_seconds)}",
            "tier": "due",
            "icon": "bi-alarm-fill",
            "is_overdue": False,
        }
    if delta_seconds <= 86400:
        return {
            "label": f"Due in {_format_duration(delta_seconds)}",
            "tier": "soon",
            "icon": "bi-hourglass-split",
            "is_overdue": False,
        }
    if delta_seconds <= 259200:
        return {
            "label": f"Due in {_format_duration(delta_seconds)}",
            "tier": "upcoming",
            "icon": "bi-clock",
            "is_overdue": False,
        }
    return {
        "label": f"Due in {_format_duration(delta_seconds)}",
        "tier": "neutral",
        "icon": "bi-calendar-event",
        "is_overdue": False,
    }


def _parse_deadline_from_form(form, now, existing_due_at=None):
    """Parse optional deadline fields from form.

    Returns (due_at_value, error_message).
    """
    mode = (form.get("deadline_mode") or "none").strip().lower()
    if mode in ("", "none"):
        return None, None
    if mode == "keep":
        return existing_due_at, None

    if mode == "preset":
        preset = (form.get("deadline_preset") or "").strip().lower()
        if preset in DEADLINE_PRESETS_HOURS:
            return now + timedelta(hours=DEADLINE_PRESETS_HOURS[preset]), None
        if preset == "custom":
            raw_hours = (form.get("deadline_custom_hours") or "").strip()
            try:
                hours = float(raw_hours)
            except ValueError:
                return None, "Please enter a valid number of hours for the custom countdown."
            if hours <= 0 or hours > MAX_CUSTOM_HOURS:
                return None, f"Custom countdown must be between 0 and {MAX_CUSTOM_HOURS} hours."
            return now + timedelta(hours=hours), None
        return None, "Please select a valid countdown preset."

    if mode == "exact":
        raw_dt = (form.get("deadline_exact") or "").strip()
        if not raw_dt:
            return None, "Please choose a specific date and time for the deadline."
        for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M"):
            try:
                parsed = datetime.strptime(raw_dt, fmt)
                return parsed, None
            except ValueError:
                continue
        try:
            parsed = datetime.fromisoformat(raw_dt.replace("Z", "+00:00"))
            if parsed.tzinfo is not None:
                parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
            return parsed, None
        except ValueError:
            return None, "Invalid date/time format for deadline."

    return None, "Invalid deadline option selected."


def _resolve_selected_flares(form):
    """Parse up to MAX_FLARES_PER_TASK distinct MessageFlare IDs from form."""
    raw_ids = form.getlist("flare_ids")
    unique_ids = []
    for raw in raw_ids:
        try:
            fid = int(raw)
        except (TypeError, ValueError):
            return None, "Invalid message flare selection."
        if fid not in unique_ids:
            unique_ids.append(fid)
    if len(unique_ids) > MAX_FLARES_PER_TASK:
        return None, f"You can attach at most {MAX_FLARES_PER_TASK} flares to a task."
    if not unique_ids:
        return [], None
    flares = MessageFlare.query.filter(MessageFlare.id.in_(unique_ids)).order_by(MessageFlare.name.asc()).all()
    if len(flares) != len(unique_ids):
        return None, "One or more selected message flares no longer exist."
    return flares, None


MAX_REVIEW_NOTE_LEN = 300


def _can_approve_completion(task, user_id, role_level):
    """L3 approves anything; L2+ approves public tasks; group creator L2 (or L3) approves group tasks."""
    level = int(role_level or 0)
    if level >= 3:
        return True
    if task.group_id is None:
        return level >= 2
    return level == 2 and task.group is not None and task.group.created_by_id == user_id


def build_task_items(tasks, now, sort_mode="published", user_id=None, role_level=0):
    """Attach deadline urgency metadata and approval flags, and sort tasks."""
    overdue_count = 0
    task_items = []
    for task in tasks:
        meta = _compute_deadline_meta(task.due_at, now)
        if meta["is_overdue"]:
            overdue_count += 1
        task_items.append({
            "task": task,
            "deadline_label": meta["label"],
            "deadline_tier": meta["tier"],
            "deadline_icon": meta["icon"],
            "is_overdue": meta["is_overdue"],
            "due_input_value": task.due_at.strftime("%Y-%m-%dT%H:%M") if task.due_at else "",
            "can_approve": _can_approve_completion(task, user_id, role_level),
        })

    if sort_mode == "deadline":
        task_items.sort(
            key=lambda item: (
                item["task"].due_at is None,
                item["task"].due_at or datetime.max,
                -item["task"].id,
            )
        )
    return task_items, overdue_count


def _is_ajax():
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in (request.accept_mimetypes or [])
    )


def _respond(message, ok=True, redirect_url=None, html=None, category=None):
    """Flash + redirect normally, or return JSON for AJAX callers."""
    if redirect_url is None:
        redirect_url = url_for("tasks.index")
    if _is_ajax():
        payload = {"ok": ok, "message": message, "redirect": redirect_url}
        if html is not None:
            payload["html"] = html
        status = 200 if ok else 400
        return jsonify(payload), status
    cat = category or ("success" if ok else "error")
    flash(message, cat)
    return redirect(redirect_url)


def _render_task_panel():
    """Re-render the tasks panel fragment for AJAX swaps."""
    now = utc_now_naive()
    user_id = session.get("user_id")
    role_level = int(session.get("role_level", 0))
    sort_mode = (request.args.get("sort") or "published").strip().lower()
    if sort_mode not in ("published", "deadline"):
        sort_mode = "published"

    tasks = (
        Todo.query.filter(
            Todo.status != "completed",
            (Todo.group_id.is_(None))
            | ((Todo.group_id.isnot(None)) & (Todo.is_public.is_(True))),
        )
        .order_by(Todo.date_created.desc())
        .all()
    )
    task_items, overdue_count = build_task_items(
        tasks, now, sort_mode, user_id=user_id, role_level=role_level
    )

    pending_completion_count = sum(
        1 for item in task_items if item["task"].status == "pending_approval"
    )

    message_flares = MessageFlare.query.order_by(MessageFlare.name.asc()).all()

    return render_template(
        "_task_panel.html",
        task_items=task_items,
        sort_mode=sort_mode,
        overdue_count=overdue_count,
        pending_completion_count=pending_completion_count,
        role_level=role_level,
        user_id=user_id,
        message_flares=message_flares,
        max_flares_per_task=MAX_FLARES_PER_TASK,
    )


@tasks_bp.route('/')
def index():
    if 'role_level' not in session:
        return redirect(url_for('auth.login'))

    now = utc_now_naive()
    user_id = session.get("user_id")
    role_level = int(session.get("role_level", 0))
    sort_mode = (request.args.get("sort") or "published").strip().lower()
    if sort_mode not in ("published", "deadline"):
        sort_mode = "published"

    tasks = (
        Todo.query.filter(
            Todo.status != "completed",
            (Todo.group_id.is_(None))
            | ((Todo.group_id.isnot(None)) & (Todo.is_public.is_(True))),
        )
        .order_by(Todo.date_created.desc())
        .all()
    )
    task_items, overdue_count = build_task_items(
        tasks, now, sort_mode, user_id=user_id, role_level=role_level
    )

    all_users = User.query.order_by(User.role_level.desc(), User.username.asc()).all()
    message_flares = MessageFlare.query.order_by(MessageFlare.name.asc()).all()
    pending_flare_users = [
        u for u in all_users if u.flare_label and u.flare_status == "pending"
    ]
    current_user_obj = db.session.get(User, user_id) if user_id else None
    visible_groups = get_visible_groups(user_id, role_level)
    visible_group_ids = [g.id for g in visible_groups]

    # Completed task stashes kept strictly separated: Public vs. Group
    public_history = (
        Todo.query.filter(Todo.status == "completed", Todo.group_id.is_(None))
        .order_by(Todo.completed_at.desc(), Todo.id.desc())
        .all()
    )
    if visible_group_ids:
        group_history = (
            Todo.query.filter(
                Todo.status == "completed", Todo.group_id.in_(visible_group_ids)
            )
            .order_by(Todo.completed_at.desc(), Todo.id.desc())
            .all()
        )
    else:
        group_history = []

    pending_completion_count = sum(
        1 for item in task_items if item["task"].status == "pending_approval"
    )

    return render_template(
        'index.html',
        tasks=tasks,
        task_items=task_items,
        all_users=all_users,
        sort_mode=sort_mode,
        overdue_count=overdue_count,
        message_flares=message_flares,
        flare_colors=FLARE_COLORS,
        pending_flare_users=pending_flare_users,
        current_user_obj=current_user_obj,
        max_flares_per_task=MAX_FLARES_PER_TASK,
        visible_groups=visible_groups,
        public_history=public_history,
        group_history=group_history,
        pending_completion_count=pending_completion_count,
    )


def _redirect_after_task_action(group_id=None):
    if group_id and request.form.get("return_to") == "group":
        return redirect(url_for("groups.view_group", group_id=group_id))
    return redirect(url_for("tasks.index"))


@tasks_bp.route('/add', methods=['POST'])
@requires_level(1)
def add_task():
    raw_group_id = (request.form.get("group_id") or "").strip()
    target_group = None
    if raw_group_id:
        try:
            gid = int(raw_group_id)
        except (TypeError, ValueError):
            return _respond("Invalid group selection.", ok=False)
        target_group = db.session.get(Group, gid)
        if not target_group or not can_view_group(
            target_group, session.get("user_id"), session.get("role_level", 0)
        ):
            return _respond("Unauthorized: you do not have access to this group.", ok=False)

    task_content = (request.form.get('new_task') or '').replace('\x00', '').strip()
    if not task_content:
        return _respond("Please enter a task description.", ok=False)
    if len(task_content) > 2000:
        return _respond("Task description must be 2000 characters or fewer.", ok=False)

    due_at, err = _parse_deadline_from_form(request.form, utc_now_naive())
    if err:
        return _respond(err, ok=False)

    selected_flares, flare_err = _resolve_selected_flares(request.form)
    if flare_err:
        return _respond(flare_err, ok=False)

    is_public = True if target_group is None else (request.form.get("is_public") == "1")
    new_task = Todo(
        task=task_content,
        user_id=session.get('user_id'),
        due_at=due_at,
        group_id=target_group.id if target_group else None,
        is_public=is_public,
    )
    new_task.flares = selected_flares
    db.session.add(new_task)
    db.session.commit()
    if request.form.get("return_to") == "group":
        return _respond(
            "Task added.",
            ok=True,
            redirect_url=url_for(
                "groups.view_group", group_id=target_group.id if target_group else None
            )
            if target_group
            else url_for("tasks.index"),
        )
    return _respond("Task added.", ok=True, html=_render_task_panel())


def _can_manage_task(task):
    role_level = int(session.get('role_level', 0))
    user_id = session.get('user_id')
    if role_level >= 3:
        return True
    if task.group_id is not None and task.group is not None:
        if not can_view_group(task.group, user_id, role_level):
            return False
    if role_level >= 2:
        return True
    return role_level == 1 and task.user_id == user_id


@tasks_bp.route('/edit/<int:task_id>', methods=['POST'])
@requires_level(1)
def edit_task(task_id):
    task_to_edit = db.get_or_404(Todo, task_id)
    if not _can_manage_task(task_to_edit):
        return _respond("Unauthorized: you can only edit your own tasks.", ok=False)

    new_content = (request.form.get('updated_task') or '').replace('\x00', '').strip()
    if not new_content:
        return _respond("Task description cannot be empty.", ok=False)
    if len(new_content) > 2000:
        return _respond("Task description must be 2000 characters or fewer.", ok=False)

    if "deadline_mode" in request.form:
        due_at, err = _parse_deadline_from_form(
            request.form, utc_now_naive(), existing_due_at=task_to_edit.due_at
        )
        if err:
            return _respond(err, ok=False)
        task_to_edit.due_at = due_at

    if request.form.get("flares_present") == "1":
        selected_flares, flare_err = _resolve_selected_flares(request.form)
        if flare_err:
            return _respond(flare_err, ok=False)
        task_to_edit.flares = selected_flares

    if task_to_edit.group_id is not None and request.form.get("is_public_present") == "1":
        task_to_edit.is_public = request.form.get("is_public") == "1"

    task_to_edit.task = new_content
    db.session.commit()
    if request.form.get("return_to") == "group" and task_to_edit.group_id:
        return _respond(
            "Task updated.",
            ok=True,
            redirect_url=url_for("groups.view_group", group_id=task_to_edit.group_id),
        )
    return _respond("Task updated.", ok=True, html=_render_task_panel())


@tasks_bp.route('/delete/<int:task_id>', methods=['POST'])
@requires_level(1)
def delete_task(task_id):
    task_to_delete = db.get_or_404(Todo, task_id)
    if not _can_manage_task(task_to_delete):
        return _respond("Unauthorized: you can only delete your own tasks.", ok=False)

    gid = task_to_delete.group_id
    db.session.delete(task_to_delete)
    db.session.commit()
    if request.form.get("return_to") == "group" and gid:
        return _respond(
            "Task deleted.",
            ok=True,
            redirect_url=url_for("groups.view_group", group_id=gid),
        )
    return _respond("Task deleted.", ok=True, html=_render_task_panel())


@tasks_bp.route('/tasks/<int:task_id>/complete-request', methods=['POST'])
@requires_level(1)
def request_complete(task_id):
    user_id = session.get('user_id')
    role_level = int(session.get('role_level', 0))
    task = db.get_or_404(Todo, task_id)

    if task.group_id is not None and task.group is not None:
        if not can_view_group(task.group, user_id, role_level):
            return _respond("Unauthorized: you do not have access to this group task.", ok=False)

    if task.status == "completed":
        return _respond("This task is already completed.", ok=False)
    if task.status == "pending_approval":
        return _respond("This task is already awaiting completion confirmation.", ok=False)

    task.status = "pending_approval"
    task.completion_requested_by_id = user_id
    task.completion_requested_at = utc_now_naive()
    task.review_note = None
    db.session.commit()
    if request.form.get("return_to") == "group" and task.group_id:
        return _respond(
            "Completion requested — awaiting confirmation.",
            ok=True,
            redirect_url=url_for("groups.view_group", group_id=task.group_id),
        )
    return _respond("Completion requested — awaiting confirmation.", ok=True, html=_render_task_panel())


@tasks_bp.route('/tasks/<int:task_id>/complete-approve', methods=['POST'])
@requires_level(2)
def approve_complete(task_id):
    user_id = session.get('user_id')
    role_level = int(session.get('role_level', 0))
    task = db.get_or_404(Todo, task_id)

    if not _can_approve_completion(task, user_id, role_level):
        return _respond("Unauthorized: only L2+ (or the group creator L2) can confirm completion.", ok=False)

    if task.status != "pending_approval":
        return _respond("Only tasks awaiting approval can be confirmed complete.", ok=False)

    note = (request.form.get("review_note") or "").replace("\x00", "").strip()[:MAX_REVIEW_NOTE_LEN]
    task.status = "completed"
    task.completed_by_id = user_id
    task.completed_at = utc_now_naive()
    task.review_note = note or None
    db.session.commit()
    if request.form.get("return_to") == "group" and task.group_id:
        return _respond(
            "Task confirmed complete and archived to History.",
            ok=True,
            redirect_url=url_for("groups.view_group", group_id=task.group_id),
        )
    return _respond("Task confirmed complete and archived to History.", ok=True, html=_render_task_panel())


@tasks_bp.route('/tasks/<int:task_id>/complete-reject', methods=['POST'])
@requires_level(2)
def reject_complete(task_id):
    user_id = session.get('user_id')
    role_level = int(session.get('role_level', 0))
    task = db.get_or_404(Todo, task_id)

    if not _can_approve_completion(task, user_id, role_level):
        return _respond("Unauthorized: only L2+ (or the group creator L2) can reject completion.", ok=False)

    if task.status != "pending_approval":
        return _respond("Only tasks awaiting approval can be returned to active.", ok=False)

    note = (request.form.get("review_note") or "").replace("\x00", "").strip()[:MAX_REVIEW_NOTE_LEN]
    task.status = "active"
    task.completed_by_id = None
    task.completed_at = None
    task.review_note = note or None
    db.session.commit()
    if request.form.get("return_to") == "group" and task.group_id:
        return _respond(
            "Completion rejected — task returned to active.",
            ok=True,
            redirect_url=url_for("groups.view_group", group_id=task.group_id),
        )
    return _respond("Completion rejected — task returned to active.", ok=True, html=_render_task_panel())


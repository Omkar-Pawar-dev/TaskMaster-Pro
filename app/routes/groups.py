from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for

from app import db
from app.decorators import requires_level
from app.models import (
    FLARE_COLORS,
    MAX_FLARES_PER_TASK,
    Group,
    GroupMember,
    MessageFlare,
    Todo,
    User,
    utc_now_naive,
)

groups_bp = Blueprint("groups", __name__)

MAX_GROUP_NAME_LEN = 80
MAX_GROUP_ABOUT_LEN = 500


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


def _clean_text(value):
    return (value or "").replace("\x00", "").strip()


def get_visible_groups(user_id, role_level):
    """Return groups visible to the given user per role rules.

    - L0 (Guest): none (groups are completely hidden from guests)
    - L1 (User): only groups they belong to
    - L2 (Manager): groups they created or belong to
    - L3 (Superadmin): all groups
    """
    level = int(role_level or 0)
    if level <= 0 or not user_id:
        return []
    if level >= 3:
        return Group.query.order_by(Group.name.asc(), Group.id.asc()).all()

    member_group_ids = [
        m.group_id for m in GroupMember.query.filter_by(user_id=user_id).all()
    ]
    if level == 2:
        return (
            Group.query.filter(
                (Group.created_by_id == user_id) | (Group.id.in_(member_group_ids))
            )
            .order_by(Group.name.asc(), Group.id.asc())
            .all()
        )
    if not member_group_ids:
        return []
    return (
        Group.query.filter(Group.id.in_(member_group_ids))
        .order_by(Group.name.asc(), Group.id.asc())
        .all()
    )


def can_manage_group(group, user_id, role_level):
    level = int(role_level or 0)
    if level >= 3:
        return True
    return level == 2 and group.created_by_id == user_id


def can_view_group(group, user_id, role_level):
    level = int(role_level or 0)
    if level <= 0 or not user_id:
        return False
    if level >= 3:
        return True
    if level == 2 and group.created_by_id == user_id:
        return True
    return (
        GroupMember.query.filter_by(group_id=group.id, user_id=user_id).first()
        is not None
    )


@groups_bp.route("/groups", methods=["POST"])
@requires_level(2)
def create_group():
    user_id = session.get("user_id")
    name = _clean_text(request.form.get("name"))
    about = _clean_text(request.form.get("about"))

    if not name:
        return _respond("Please enter a group name.", ok=False)
    if len(name) > MAX_GROUP_NAME_LEN:
        return _respond(f"Group name must be {MAX_GROUP_NAME_LEN} characters or fewer.", ok=False)
    if len(about) > MAX_GROUP_ABOUT_LEN:
        return _respond(f"About section must be {MAX_GROUP_ABOUT_LEN} characters or fewer.", ok=False)

    group = Group(name=name, about=about, created_by_id=user_id)
    db.session.add(group)
    db.session.flush()
    db.session.add(
        GroupMember(group_id=group.id, user_id=user_id, added_by_id=user_id)
    )
    db.session.commit()
    return _respond(
        f"Group '{name}' created.",
        ok=True,
        redirect_url=url_for("groups.view_group", group_id=group.id),
    )


@groups_bp.route("/groups/<int:group_id>")
@requires_level(1)
def view_group(group_id):
    user_id = session.get("user_id")
    role_level = int(session.get("role_level", 0))
    group = db.session.get(Group, group_id)
    if group is None:
        flash("That group no longer exists or was already deleted.", "error")
        return redirect(url_for("tasks.index"))

    if not can_view_group(group, user_id, role_level):
        flash("Unauthorized: you do not have access to this group.", "error")
        return redirect(url_for("tasks.index"))

    from app.routes.tasks import build_task_items

    sort_mode = (request.args.get("sort") or "published").strip().lower()
    if sort_mode not in ("published", "deadline"):
        sort_mode = "published"

    now = utc_now_naive()
    tasks = (
        Todo.query.filter(Todo.group_id == group.id, Todo.status != "completed")
        .order_by(Todo.date_created.desc())
        .all()
    )
    task_items, overdue_count = build_task_items(
        tasks, now, sort_mode, user_id=user_id, role_level=role_level
    )

    memberships = (
        GroupMember.query.filter_by(group_id=group.id)
        .join(User, GroupMember.user_id == User.id)
        .order_by(User.role_level.desc(), User.username.asc())
        .all()
    )
    member_ids = {m.user_id for m in memberships}
    available_users = [
        u
        for u in User.query.order_by(User.role_level.desc(), User.username.asc()).all()
        if u.id not in member_ids
    ]
    message_flares = MessageFlare.query.order_by(MessageFlare.name.asc()).all()

    pending_count = len(tasks)
    completed_count = Todo.query.filter(
        Todo.group_id == group.id, Todo.status == "completed"
    ).count()
    creator_member_group_ids = [
        m.group_id
        for m in GroupMember.query.filter_by(user_id=group.created_by_id).all()
        if m.group_id != group.id
    ]
    move_target_groups = (
        Group.query.filter(
            Group.id != group.id,
            (Group.created_by_id == group.created_by_id)
            | (Group.id.in_(creator_member_group_ids)),
        )
        .order_by(Group.name.asc(), Group.id.asc())
        .all()
    )

    return render_template(
        "group.html",
        group=group,
        task_items=task_items,
        overdue_count=overdue_count,
        sort_mode=sort_mode,
        memberships=memberships,
        available_users=available_users,
        can_manage=can_manage_group(group, user_id, role_level),
        message_flares=message_flares,
        flare_colors=FLARE_COLORS,
        max_flares_per_task=MAX_FLARES_PER_TASK,
        pending_count=pending_count,
        completed_count=completed_count,
        move_target_groups=move_target_groups,
    )


@groups_bp.route("/groups/<int:group_id>/edit", methods=["POST"])
@requires_level(2)
def edit_group(group_id):
    user_id = session.get("user_id")
    role_level = int(session.get("role_level", 0))
    group = db.session.get(Group, group_id)
    if group is None:
        return _respond("That group no longer exists or was already deleted.", ok=False)

    if not can_manage_group(group, user_id, role_level):
        return _respond(
            "Unauthorized: only the group creator (L2) or a Superadmin can edit this group.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group_id),
        )

    name = _clean_text(request.form.get("name"))
    about = _clean_text(request.form.get("about"))
    if not name or len(name) > MAX_GROUP_NAME_LEN:
        return _respond(
            f"Group name must be 1–{MAX_GROUP_NAME_LEN} characters.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group_id),
        )
    if len(about) > MAX_GROUP_ABOUT_LEN:
        return _respond(
            f"About section must be {MAX_GROUP_ABOUT_LEN} characters or fewer.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group_id),
        )

    group.name = name
    group.about = about
    db.session.commit()
    return _respond(
        "Group details updated.",
        ok=True,
        redirect_url=url_for("groups.view_group", group_id=group_id),
    )


@groups_bp.route("/groups/<int:group_id>/members/add", methods=["POST"])
@requires_level(2)
def add_member(group_id):
    user_id = session.get("user_id")
    role_level = int(session.get("role_level", 0))
    group = db.session.get(Group, group_id)
    if group is None:
        return _respond("That group no longer exists or was already deleted.", ok=False)

    if not can_manage_group(group, user_id, role_level):
        return _respond(
            "Unauthorized: only the group creator (L2) or a Superadmin can manage members.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group_id),
        )

    raw_target = request.form.get("user_id")
    try:
        target_id = int(raw_target)
    except (TypeError, ValueError):
        return _respond(
            "Please select a valid user.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group_id),
        )

    target_user = db.session.get(User, target_id)
    if not target_user:
        return _respond(
            "Selected user not found.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group_id),
        )

    if GroupMember.query.filter_by(group_id=group.id, user_id=target_user.id).first():
        return _respond(
            f"{target_user.username} is already a member of this group.",
            ok=False,
            category="info",
            redirect_url=url_for("groups.view_group", group_id=group_id),
        )

    db.session.add(
        GroupMember(group_id=group.id, user_id=target_user.id, added_by_id=user_id)
    )
    db.session.commit()
    return _respond(
        f"Added {target_user.username} to '{group.name}'.",
        ok=True,
        redirect_url=url_for("groups.view_group", group_id=group_id),
    )


@groups_bp.route("/groups/<int:group_id>/members/remove/<int:member_user_id>", methods=["POST"])
@requires_level(2)
def remove_member(group_id, member_user_id):
    user_id = session.get("user_id")
    role_level = int(session.get("role_level", 0))
    group = db.session.get(Group, group_id)
    if group is None:
        return _respond("That group no longer exists or was already deleted.", ok=False)

    if not can_manage_group(group, user_id, role_level):
        return _respond(
            "Unauthorized: only the group creator (L2) or a Superadmin can manage members.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group_id),
        )

    if member_user_id == group.created_by_id:
        return _respond(
            "The group creator cannot be removed from their own group.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group_id),
        )

    membership = GroupMember.query.filter_by(
        group_id=group.id, user_id=member_user_id
    ).first()
    if not membership:
        return _respond(
            "User is not a member of this group.",
            ok=False,
            category="info",
            redirect_url=url_for("groups.view_group", group_id=group_id),
        )

    removed_name = membership.user.username
    db.session.delete(membership)
    db.session.commit()
    return _respond(
        f"Removed {removed_name} from '{group.name}'.",
        ok=True,
        category="info",
        redirect_url=url_for("groups.view_group", group_id=group_id),
    )


@groups_bp.route("/groups/<int:group_id>/delete", methods=["POST"])
@requires_level(2)
def delete_group(group_id):
    user_id = session.get("user_id")
    role_level = int(session.get("role_level", 0))
    group = db.session.get(Group, group_id)
    if group is None:
        return _respond("That group no longer exists or was already deleted.", ok=False)

    if not can_manage_group(group, user_id, role_level):
        return _respond(
            "Unauthorized: only the group creator (L2) or a Superadmin can delete this group.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group.id),
        )

    confirm_name = (request.form.get("confirm_group_name") or "").replace("\x00", "").strip()
    if confirm_name != group.name:
        return _respond(
            f"Deletion cancelled: please type the exact group name '{group.name}' to confirm.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group.id),
        )

    pending_action = (request.form.get("pending_action") or "").strip().lower()
    completed_action = (request.form.get("completed_action") or "").strip().lower()
    if pending_action not in ("public", "delete", "move"):
        return _respond(
            "Please choose what to do with pending tasks.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group.id),
        )
    if completed_action not in ("public_history", "delete"):
        return _respond(
            "Please choose what to do with completed tasks.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group.id),
        )

    target_group = None
    if pending_action == "move":
        raw_target = (request.form.get("target_group_id") or "").strip()
        try:
            target_id = int(raw_target)
        except (TypeError, ValueError):
            return _respond(
                "Please select a valid destination group for pending tasks.",
                ok=False,
                redirect_url=url_for("groups.view_group", group_id=group.id),
            )
        if target_id == group.id:
            return _respond(
                "Cannot move tasks into the group being deleted.",
                ok=False,
                redirect_url=url_for("groups.view_group", group_id=group.id),
            )
        target_group = db.session.get(Group, target_id)
        if not target_group:
            return _respond(
                "Destination group not found.",
                ok=False,
                redirect_url=url_for("groups.view_group", group_id=group.id),
            )
        creator_is_in_target = (
            target_group.created_by_id == group.created_by_id
            or GroupMember.query.filter_by(
                group_id=target_group.id, user_id=group.created_by_id
            ).first()
            is not None
        )
        if not creator_is_in_target:
            return _respond(
                "You can only move pending tasks to groups where the group creator is a member.",
                ok=False,
                redirect_url=url_for("groups.view_group", group_id=group.id),
            )

    group_name = group.name
    try:
        pending_tasks = Todo.query.filter(
            Todo.group_id == group.id, Todo.status != "completed"
        ).all()
        for task in pending_tasks:
            if pending_action == "public":
                task.group_id = None
                task.is_public = True
            elif pending_action == "move":
                task.group_id = target_group.id
                # Reset public-share flag off when moving tasks to another group
                task.is_public = False
            else:
                db.session.delete(task)

        completed_tasks = Todo.query.filter(
            Todo.group_id == group.id, Todo.status == "completed"
        ).all()
        for task in completed_tasks:
            if completed_action == "public_history":
                task.group_id = None
                task.is_public = True
            else:
                db.session.delete(task)

        db.session.flush()
        db.session.delete(group)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return _respond(
            "Could not delete group due to a database error. No changes were saved.",
            ok=False,
            redirect_url=url_for("groups.view_group", group_id=group.id),
        )

    return _respond(
        f"Group '{group_name}' has been permanently deleted.",
        ok=True,
        category="info",
        redirect_url=url_for("tasks.index"),
    )

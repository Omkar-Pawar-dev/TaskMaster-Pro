from flask import Blueprint, flash, redirect, request, session, url_for

from app import db
from app.decorators import requires_level
from app.models import FLARE_COLORS, MessageFlare, User, utc_now_naive

flares_bp = Blueprint("flares", __name__)

MAX_FLARE_NAME_LEN = 32
MAX_REVIEW_NOTE_LEN = 200


def _clean_text(value):
    return (value or "").replace("\x00", "").strip()


def _valid_color(raw):
    color = (raw or "indigo").strip().lower()
    return color if color in FLARE_COLORS else None


@flares_bp.route("/flares/message", methods=["POST"])
@requires_level(2)
def create_message_flare():
    name = _clean_text(request.form.get("name"))
    color = _valid_color(request.form.get("color"))
    if not name:
        flash("Please enter a flare name.", "error")
        return redirect(url_for("tasks.index"))
    if len(name) > MAX_FLARE_NAME_LEN:
        flash(f"Flare name must be {MAX_FLARE_NAME_LEN} characters or fewer.", "error")
        return redirect(url_for("tasks.index"))
    if not color:
        flash("Please choose a valid flare color.", "error")
        return redirect(url_for("tasks.index"))
    if MessageFlare.query.filter_by(name=name).first():
        flash(f"Message flare '{name}' already exists.", "error")
        return redirect(url_for("tasks.index"))

    flare = MessageFlare(name=name, color=color, created_by_id=session.get("user_id"))
    db.session.add(flare)
    db.session.commit()
    flash(f"Message flare '{name}' created.", "success")
    return redirect(url_for("tasks.index"))


@flares_bp.route("/flares/message/<int:flare_id>/edit", methods=["POST"])
@requires_level(2)
def edit_message_flare(flare_id):
    flare = db.get_or_404(MessageFlare, flare_id)
    name = _clean_text(request.form.get("name"))
    color = _valid_color(request.form.get("color"))
    if not name or len(name) > MAX_FLARE_NAME_LEN:
        flash(f"Flare name must be 1–{MAX_FLARE_NAME_LEN} characters.", "error")
        return redirect(url_for("tasks.index"))
    if not color:
        flash("Please choose a valid flare color.", "error")
        return redirect(url_for("tasks.index"))

    duplicate = MessageFlare.query.filter(MessageFlare.name == name, MessageFlare.id != flare.id).first()
    if duplicate:
        flash(f"Another flare named '{name}' already exists.", "error")
        return redirect(url_for("tasks.index"))

    flare.name = name
    flare.color = color
    db.session.commit()
    flash(f"Message flare '{name}' updated.", "success")
    return redirect(url_for("tasks.index"))


@flares_bp.route("/flares/message/<int:flare_id>/delete", methods=["POST"])
@requires_level(2)
def delete_message_flare(flare_id):
    flare = db.get_or_404(MessageFlare, flare_id)
    flare_name = flare.name
    db.session.delete(flare)
    db.session.commit()
    flash(f"Message flare '{flare_name}' deleted.", "info")
    return redirect(url_for("tasks.index"))


@flares_bp.route("/flares/user/request", methods=["POST"])
@requires_level(1)
def request_user_flare():
    user = db.session.get(User, session.get("user_id"))
    if not user:
        flash("Please sign in to request a role flare.", "error")
        return redirect(url_for("auth.login"))

    label = _clean_text(request.form.get("flare_label"))
    color = _valid_color(request.form.get("flare_color"))
    if not label:
        # Clearing the flare removes it cleanly
        user.flare_label = None
        user.flare_color = None
        user.flare_status = "none"
        user.flare_reviewed_by_id = None
        user.flare_reviewed_at = None
        user.flare_review_note = None
        db.session.commit()
        flash("Your role flare has been cleared.", "info")
        return redirect(url_for("tasks.index"))

    if len(label) > MAX_FLARE_NAME_LEN:
        flash(f"Role flare must be {MAX_FLARE_NAME_LEN} characters or fewer.", "error")
        return redirect(url_for("tasks.index"))
    if not color:
        flash("Please choose a valid flare color.", "error")
        return redirect(url_for("tasks.index"))

    # Any creation or edit resets status to pending and hides the badge publicly until L2+ re-approves.
    user.flare_label = label
    user.flare_color = color
    user.flare_status = "pending"
    user.flare_reviewed_by_id = None
    user.flare_reviewed_at = None
    user.flare_review_note = None
    db.session.commit()
    flash("Your role flare was submitted for Manager/Admin approval.", "success")
    return redirect(url_for("tasks.index"))


@flares_bp.route("/flares/user/<int:user_id>/approve", methods=["POST"])
@requires_level(2)
def approve_user_flare(user_id):
    actor_level = int(session.get("role_level", 0))
    target_user = db.session.get(User, user_id)
    if not target_user or (target_user.role_level >= 3 and actor_level < 3):
        flash("User not found.", "info")
        return redirect(url_for("tasks.index"))
    if not target_user.flare_label:
        flash("This user has no flare pending approval.", "info")
        return redirect(url_for("tasks.index"))

    note = _clean_text(request.form.get("review_note"))[:MAX_REVIEW_NOTE_LEN]
    target_user.flare_status = "approved"
    target_user.flare_reviewed_by_id = session.get("user_id")
    target_user.flare_reviewed_at = utc_now_naive()
    target_user.flare_review_note = note or None
    db.session.commit()
    flash(f"Approved flare '{target_user.flare_label}' for {target_user.username}.", "success")
    return redirect(url_for("tasks.index"))


@flares_bp.route("/flares/user/<int:user_id>/reject", methods=["POST"])
@requires_level(2)
def reject_user_flare(user_id):
    actor_level = int(session.get("role_level", 0))
    target_user = db.session.get(User, user_id)
    if not target_user or (target_user.role_level >= 3 and actor_level < 3):
        flash("User not found.", "info")
        return redirect(url_for("tasks.index"))
    if not target_user.flare_label:
        flash("This user has no flare pending review.", "info")
        return redirect(url_for("tasks.index"))

    note = _clean_text(request.form.get("review_note"))[:MAX_REVIEW_NOTE_LEN]
    target_user.flare_status = "rejected"
    target_user.flare_reviewed_by_id = session.get("user_id")
    target_user.flare_reviewed_at = utc_now_naive()
    target_user.flare_review_note = note or None
    db.session.commit()
    flash(f"Rejected flare request for {target_user.username}.", "info")
    return redirect(url_for("tasks.index"))


@flares_bp.route("/flares/user/<int:user_id>/edit", methods=["POST"])
@requires_level(2)
def edit_user_flare(user_id):
    actor = db.session.get(User, session.get("user_id"))
    actor_level = actor.role_level if actor else int(session.get("role_level", 0))
    target_user = db.session.get(User, user_id)
    if not target_user or (target_user.role_level >= 3 and actor_level < 3):
        flash("User not found.", "info")
        return redirect(url_for("tasks.index"))
    if actor_level <= target_user.role_level:
        flash("Unauthorized: you can only edit flares for users at a lower level.", "error")
        return redirect(url_for("tasks.index"))

    label = _clean_text(request.form.get("flare_label"))
    color = _valid_color(request.form.get("flare_color"))
    note = _clean_text(request.form.get("review_note"))[:MAX_REVIEW_NOTE_LEN]
    if not label:
        target_user.flare_label = None
        target_user.flare_color = None
        target_user.flare_status = "none"
        target_user.flare_reviewed_by_id = None
        target_user.flare_reviewed_at = None
        target_user.flare_review_note = None
        db.session.commit()
        flash(f"Removed role flare from {target_user.username}.", "info")
        return redirect(url_for("tasks.index"))

    if len(label) > MAX_FLARE_NAME_LEN:
        flash(f"Role flare must be {MAX_FLARE_NAME_LEN} characters or fewer.", "error")
        return redirect(url_for("tasks.index"))
    if not color:
        flash("Please choose a valid flare color.", "error")
        return redirect(url_for("tasks.index"))

    target_user.flare_label = label
    target_user.flare_color = color
    target_user.flare_status = "approved"
    target_user.flare_reviewed_by_id = session.get("user_id")
    target_user.flare_reviewed_at = utc_now_naive()
    target_user.flare_review_note = note or None
    db.session.commit()
    flash(f"Updated role flare for {target_user.username} to '{label}'.", "success")
    return redirect(url_for("tasks.index"))


@flares_bp.route("/flares/user/<int:user_id>/remove", methods=["POST"])
@requires_level(2)
def remove_user_flare(user_id):
    actor = db.session.get(User, session.get("user_id"))
    actor_level = actor.role_level if actor else int(session.get("role_level", 0))
    target_user = db.session.get(User, user_id)
    if not target_user or (target_user.role_level >= 3 and actor_level < 3):
        flash("User not found.", "info")
        return redirect(url_for("tasks.index"))
    if actor_level <= target_user.role_level:
        flash("Unauthorized: you can only remove flares for users at a lower level.", "error")
        return redirect(url_for("tasks.index"))
    if not target_user.flare_label and target_user.flare_status == "none":
        flash("This user does not have a role flare.", "info")
        return redirect(url_for("tasks.index"))

    old_label = target_user.flare_label or ""
    target_user.flare_label = None
    target_user.flare_color = None
    target_user.flare_status = "none"
    target_user.flare_reviewed_by_id = None
    target_user.flare_reviewed_at = None
    target_user.flare_review_note = None
    db.session.commit()
    flash(f"Removed role flare '{old_label}' from {target_user.username}.", "info")
    return redirect(url_for("tasks.index"))

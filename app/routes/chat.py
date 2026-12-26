from datetime import datetime, timezone
from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy import and_, or_

from app import db, socketio
from app.decorators import requires_level
from app.models import ContactRequest, Message, User

chat_bp = Blueprint("chat", __name__)
MAX_MESSAGE_LENGTH = 2000


def _now_utc_naive():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _clean_text(raw):
    return (raw or "").replace("\x00", "").strip()


def _can_manage_message(message: Message) -> bool:
    role_level = int(session.get("role_level", 0))
    user_id = session.get("user_id")
    if role_level >= 2 and message.recipient_id is None:
        return True
    if role_level >= 1 and message.sender_id == user_id:
        return True
    return False


def _are_connected(user_a_id, user_b_id) -> bool:
    if not user_a_id or not user_b_id or user_a_id == user_b_id:
        return False
    accepted = ContactRequest.query.filter(
        ContactRequest.status == "accepted",
        or_(
            and_(ContactRequest.requester_id == user_a_id, ContactRequest.recipient_id == user_b_id),
            and_(ContactRequest.requester_id == user_b_id, ContactRequest.recipient_id == user_a_id),
        ),
    ).first()
    return accepted is not None


def _get_conversation_messages(current_user_id, peer_id=None):
    if peer_id is None:
        return (
            Message.query.filter(Message.recipient_id.is_(None))
            .order_by(Message.created_at.asc(), Message.id.asc())
            .all()
        )
    return (
        Message.query.filter(
            or_(
                and_(Message.sender_id == current_user_id, Message.recipient_id == peer_id),
                and_(Message.sender_id == peer_id, Message.recipient_id == current_user_id),
            )
        )
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )


def _build_sidebar_data(current_user_id):
    general_last = (
        Message.query.filter(Message.recipient_id.is_(None))
        .order_by(Message.created_at.desc(), Message.id.desc())
        .first()
    )
    all_users = User.query.order_by(User.role_level.desc(), User.username.asc()).all()
    dm_contacts = []
    incoming_requests = []
    outgoing_requests = []

    if current_user_id:
        accepted_rows = ContactRequest.query.filter(
            ContactRequest.status == "accepted",
            or_(
                ContactRequest.requester_id == current_user_id,
                ContactRequest.recipient_id == current_user_id,
            ),
        ).all()
        connected_ids = set()
        for row in accepted_rows:
            connected_ids.add(
                row.recipient_id if row.requester_id == current_user_id else row.requester_id
            )

        for user in all_users:
            if user.id not in connected_ids:
                continue
            last_msg = (
                Message.query.filter(
                    or_(
                        and_(Message.sender_id == current_user_id, Message.recipient_id == user.id),
                        and_(Message.sender_id == user.id, Message.recipient_id == current_user_id),
                    )
                )
                .order_by(Message.created_at.desc(), Message.id.desc())
                .first()
            )
            dm_contacts.append({"user": user, "last_message": last_msg})

        incoming_requests = (
            ContactRequest.query.filter_by(recipient_id=current_user_id, status="pending")
            .order_by(ContactRequest.created_at.desc())
            .all()
        )
        outgoing_requests = (
            ContactRequest.query.filter_by(requester_id=current_user_id, status="pending")
            .order_by(ContactRequest.created_at.desc())
            .all()
        )

    return general_last, all_users, dm_contacts, incoming_requests, outgoing_requests


@chat_bp.route("/chat")
def chat_redirect():
    return redirect(url_for("chat.general"))


@chat_bp.route("/")
def general():
    if "role_level" not in session:
        return redirect(url_for("auth.login"))

    current_user_id = session.get("user_id")
    messages = _get_conversation_messages(current_user_id, peer_id=None)
    general_last, all_users, dm_contacts, incoming_requests, outgoing_requests = _build_sidebar_data(
        current_user_id
    )

    return render_template(
        "chat.html",
        messages=messages,
        active_peer=None,
        active_room="general",
        general_last=general_last,
        dm_contacts=dm_contacts,
        incoming_requests=incoming_requests,
        outgoing_requests=outgoing_requests,
        all_users=all_users,
    )


@chat_bp.route("/chat/dm/<int:peer_id>")
def direct_message(peer_id):
    if "role_level" not in session:
        return redirect(url_for("auth.login"))

    current_user_id = session.get("user_id")
    role_level = int(session.get("role_level", 0))
    if not current_user_id or role_level < 1:
        flash("Sign in with an account to send direct messages.", "info")
        return redirect(url_for("chat.general"))

    if peer_id == current_user_id:
        return redirect(url_for("chat.general"))

    peer = db.get_or_404(User, peer_id)
    if not _are_connected(current_user_id, peer.id):
        flash(f"Send a connection request to @{peer.username} before starting a direct message.", "info")
        return redirect(url_for("chat.general"))

    messages = _get_conversation_messages(current_user_id, peer_id=peer.id)
    general_last, all_users, dm_contacts, incoming_requests, outgoing_requests = _build_sidebar_data(
        current_user_id
    )
    low, high = sorted((int(current_user_id), int(peer.id)))

    return render_template(
        "chat.html",
        messages=messages,
        active_peer=peer,
        active_room=f"dm:{low}-{high}",
        general_last=general_last,
        dm_contacts=dm_contacts,
        incoming_requests=incoming_requests,
        outgoing_requests=outgoing_requests,
        all_users=all_users,
    )


@chat_bp.route("/contacts/request", methods=["POST"])
@requires_level(1)
def send_contact_request():
    target_username = _clean_text(request.form.get("username")).lstrip("@")
    current_user_id = session.get("user_id")

    if not target_username or len(target_username) > 80:
        flash("Enter a valid username to connect.", "error")
        return redirect(request.referrer or url_for("chat.general"))

    target_user = User.query.filter_by(username=target_username).first()
    if not target_user:
        flash(f"No user found with username '@{target_username}'.", "error")
        return redirect(request.referrer or url_for("chat.general"))

    if target_user.id == current_user_id:
        flash("You cannot send a connection request to yourself.", "error")
        return redirect(request.referrer or url_for("chat.general"))

    if _are_connected(current_user_id, target_user.id):
        flash(f"You are already connected with @{target_user.username}.", "info")
        return redirect(url_for("chat.direct_message", peer_id=target_user.id))

    existing = ContactRequest.query.filter(
        or_(
            and_(ContactRequest.requester_id == current_user_id, ContactRequest.recipient_id == target_user.id),
            and_(ContactRequest.requester_id == target_user.id, ContactRequest.recipient_id == current_user_id),
        )
    ).first()

    if existing:
        if existing.status == "pending":
            if existing.recipient_id == current_user_id:
                existing.status = "accepted"
                existing.responded_at = _now_utc_naive()
                db.session.commit()
                flash(f"Accepted @{target_user.username}'s request — you can chat now!", "success")
                return redirect(url_for("chat.direct_message", peer_id=target_user.id))
            flash(f"Request to @{target_user.username} is already pending.", "info")
            return redirect(request.referrer or url_for("chat.general"))
        # Re-open a previously declined request
        existing.requester_id = current_user_id
        existing.recipient_id = target_user.id
        existing.status = "pending"
        existing.created_at = _now_utc_naive()
        existing.responded_at = None
        db.session.commit()
        flash(f"Connection request sent to @{target_user.username}.", "success")
        return redirect(request.referrer or url_for("chat.general"))

    req = ContactRequest(requester_id=current_user_id, recipient_id=target_user.id, status="pending")
    db.session.add(req)
    db.session.commit()
    flash(f"Connection request sent to @{target_user.username}.", "success")
    return redirect(request.referrer or url_for("chat.general"))


@chat_bp.route("/contacts/requests/<int:request_id>/respond", methods=["POST"])
@requires_level(1)
def respond_contact_request(request_id):
    req = db.get_or_404(ContactRequest, request_id)
    current_user_id = session.get("user_id")
    if req.recipient_id != current_user_id or req.status != "pending":
        flash("You cannot respond to this request.", "error")
        return redirect(url_for("chat.general"))

    action = _clean_text(request.form.get("action")).lower()
    if action == "accept":
        req.status = "accepted"
        req.responded_at = _now_utc_naive()
        db.session.commit()
        flash(f"You are now connected with @{req.requester.username}.", "success")
        return redirect(url_for("chat.direct_message", peer_id=req.requester_id))
    elif action == "decline":
        req.status = "declined"
        req.responded_at = _now_utc_naive()
        db.session.commit()
        flash(f"Declined request from @{req.requester.username}.", "info")
        return redirect(url_for("chat.general"))

    flash("Invalid request action.", "error")
    return redirect(url_for("chat.general"))


@chat_bp.route("/api/messages")
def api_messages():
    if "role_level" not in session:
        return jsonify({"error": "Authentication required"}), 401

    peer_id_raw = request.args.get("dm")
    current_user_id = session.get("user_id")
    role_level = int(session.get("role_level", 0))

    if peer_id_raw:
        if not current_user_id or role_level < 1:
            return jsonify({"error": "Direct messages require a signed-in account"}), 403
        try:
            peer_id = int(peer_id_raw)
        except (TypeError, ValueError):
            return jsonify({"error": "Invalid peer id"}), 400
        db.get_or_404(User, peer_id)
        if not _are_connected(current_user_id, peer_id):
            return jsonify({"error": "Not connected with this user"}), 403
        messages = _get_conversation_messages(current_user_id, peer_id=peer_id)
    else:
        messages = _get_conversation_messages(current_user_id, peer_id=None)

    return jsonify({"messages": [m.to_dict() for m in messages]}), 200


@chat_bp.route("/messages", methods=["POST"])
@requires_level(1)
def send_message():
    body = _clean_text(request.form.get("body"))
    recipient_raw = request.form.get("recipient_id")
    is_json = request.headers.get("Accept", "").startswith("application/json") or request.is_json

    if is_json and request.is_json:
        data = request.get_json(silent=True) or {}
        body = _clean_text(data.get("body"))
        recipient_raw = data.get("recipient_id")

    if not body:
        if is_json:
            return jsonify({"error": "Message cannot be empty."}), 400
        flash("Message cannot be empty.", "error")
        return redirect(request.referrer or url_for("chat.general"))

    if len(body) > MAX_MESSAGE_LENGTH:
        if is_json:
            return jsonify({"error": f"Message must be {MAX_MESSAGE_LENGTH} characters or fewer."}), 400
        flash(f"Message must be {MAX_MESSAGE_LENGTH} characters or fewer.", "error")
        return redirect(request.referrer or url_for("chat.general"))

    recipient_id = None
    if recipient_raw not in (None, "", "null"):
        try:
            recipient_id = int(recipient_raw)
        except (TypeError, ValueError):
            if is_json:
                return jsonify({"error": "Invalid recipient."}), 400
            flash("Invalid recipient.", "error")
            return redirect(url_for("chat.general"))
        if recipient_id == session.get("user_id"):
            if is_json:
                return jsonify({"error": "Cannot send a direct message to yourself."}), 400
            return redirect(url_for("chat.general"))
        db.get_or_404(User, recipient_id)
        if not _are_connected(session.get("user_id"), recipient_id):
            if is_json:
                return jsonify({"error": "Connection request must be accepted before messaging."}), 403
            flash("Send a connection request and wait for acceptance before messaging.", "error")
            return redirect(url_for("chat.general"))

    msg = Message(
        body=body,
        sender_id=session["user_id"],
        recipient_id=recipient_id,
    )
    db.session.add(msg)
    db.session.commit()

    payload = msg.to_dict()
    socketio.emit("message:new", payload, to=payload["room"])

    if is_json:
        return jsonify({"message": payload}), 201
    if recipient_id is not None:
        return redirect(url_for("chat.direct_message", peer_id=recipient_id))
    return redirect(url_for("chat.general"))


@chat_bp.route("/messages/<int:message_id>/edit", methods=["POST"])
@requires_level(1)
def edit_message(message_id):
    msg = db.get_or_404(Message, message_id)
    is_json = request.headers.get("Accept", "").startswith("application/json") or request.is_json

    if not _can_manage_message(msg):
        if is_json:
            return jsonify({"error": "Unauthorized: you can only edit your own messages."}), 403
        flash("Unauthorized: you can only edit your own messages.", "error")
        return redirect(url_for("chat.general"))

    raw_body = (
        (request.get_json(silent=True) or {}).get("body")
        if is_json and request.is_json
        else request.form.get("body")
    )
    body = _clean_text(raw_body)
    if not body or len(body) > MAX_MESSAGE_LENGTH:
        if is_json:
            return jsonify({"error": "Message must be between 1 and 2000 characters."}), 400
        flash("Message must be between 1 and 2000 characters.", "error")
        return redirect(request.referrer or url_for("chat.general"))

    msg.body = body
    msg.updated_at = _now_utc_naive()
    db.session.commit()

    payload = msg.to_dict()
    socketio.emit("message:updated", payload, to=payload["room"])

    if is_json:
        return jsonify({"message": payload}), 200
    if msg.recipient_id is not None:
        peer_id = msg.recipient_id if msg.sender_id == session.get("user_id") else msg.sender_id
        return redirect(url_for("chat.direct_message", peer_id=peer_id))
    return redirect(url_for("chat.general"))


@chat_bp.route("/messages/<int:message_id>/delete", methods=["POST"])
@requires_level(1)
def delete_message(message_id):
    msg = db.get_or_404(Message, message_id)
    is_json = request.headers.get("Accept", "").startswith("application/json") or request.is_json

    if not _can_manage_message(msg):
        if is_json:
            return jsonify({"error": "Unauthorized: you can only delete your own messages."}), 403
        flash("Unauthorized: you can only delete your own messages.", "error")
        return redirect(url_for("chat.general"))

    room = msg.room_name()
    msg_id = msg.id
    recipient_id = msg.recipient_id
    sender_id = msg.sender_id

    db.session.delete(msg)
    db.session.commit()

    socketio.emit("message:deleted", {"id": msg_id, "room": room}, to=room)

    if is_json:
        return jsonify({"deleted_id": msg_id}), 200
    if recipient_id is not None:
        peer_id = recipient_id if sender_id == session.get("user_id") else sender_id
        return redirect(url_for("chat.direct_message", peer_id=peer_id))
    return redirect(url_for("chat.general"))

from flask import session
from flask_socketio import emit, join_room, leave_room
from sqlalchemy import and_, or_

from app.models import ContactRequest


def dm_room_name(user_a_id: int, user_b_id: int) -> str:
    low, high = sorted((int(user_a_id), int(user_b_id)))
    return f"dm:{low}-{high}"


def _is_connected(user_a_id: int, user_b_id: int) -> bool:
    return (
        ContactRequest.query.filter(
            ContactRequest.status == "accepted",
            or_(
                and_(
                    ContactRequest.requester_id == user_a_id,
                    ContactRequest.recipient_id == user_b_id,
                ),
                and_(
                    ContactRequest.requester_id == user_b_id,
                    ContactRequest.recipient_id == user_a_id,
                ),
            ),
        ).first()
        is not None
    )


def register_realtime_handlers(socketio):
    @socketio.on("join_general")
    def handle_join_general():
        if "role_level" not in session:
            return
        join_room("general")
        emit("room_joined", {"room": "general"})

    @socketio.on("leave_general")
    def handle_leave_general():
        leave_room("general")

    @socketio.on("join_dm")
    def handle_join_dm(data):
        user_id = session.get("user_id")
        if not user_id or int(session.get("role_level", 0)) < 1:
            return
        try:
            peer_id = int((data or {}).get("peer_id"))
        except (TypeError, ValueError):
            return
        if peer_id == int(user_id) or not _is_connected(int(user_id), peer_id):
            return
        room = dm_room_name(user_id, peer_id)
        join_room(room)
        emit("room_joined", {"room": room})

    @socketio.on("typing")
    def handle_typing(data):
        if int(session.get("role_level", 0)) < 1:
            return
        username = session.get("username")
        user_id = session.get("user_id")
        if not username or not user_id:
            return
        payload = data or {}
        peer_id_raw = payload.get("peer_id")
        if peer_id_raw:
            try:
                peer_id = int(peer_id_raw)
            except (TypeError, ValueError):
                return
            if not _is_connected(int(user_id), peer_id):
                return
            room = dm_room_name(user_id, peer_id)
        else:
            room = "general"

        emit(
            "typing",
            {
                "room": room,
                "user_id": user_id,
                "username": username,
                "is_typing": bool(payload.get("is_typing")),
            },
            to=room,
            include_self=False,
        )

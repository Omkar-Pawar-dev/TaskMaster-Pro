import secrets

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from app.models import User
from app import db

auth_bp = Blueprint('auth', __name__)
MAX_USERNAME_LENGTH = 80
MAX_PASSWORD_LENGTH = 256
# Constant dummy hash for timing-safe verification when a username does not exist.
_DUMMY_PASSWORD_HASH = generate_password_hash("dummy-timing-equalization-password")
_GOOGLE_FLOWS_KEY = "_google_oauth_flows"
_GOOGLE_PENDING_IDENTITIES_KEY = "_google_pending_identities"
_MAX_GOOGLE_FLOWS = 5


def _google_client():
    return current_app.extensions["google_oauth"]


def _google_callback_uri():
    scheme = (
        request.scheme
        if current_app.testing
        else current_app.config.get("PREFERRED_URL_SCHEME", "https")
    )
    return url_for(
        "auth.google_callback", _external=True, _scheme=scheme
    )


def _authorize_google_redirect(state, code_verifier, *, linking=False):
    from requests import RequestException

    try:
        return _google_client().authorize_redirect(
            _google_callback_uri(),
            state=state,
            code_verifier=code_verifier,
        )
    except RequestException:
        _google_client().framework.clear_state_data(session, state)
        _clear_google_flow(state)
        flash("Google sign-in is temporarily unavailable. Please try again.", "error")
        destination = "tasks.index" if linking else "auth.login"
        return redirect(url_for(destination))


def _get_google_flows():
    flows = session.get(_GOOGLE_FLOWS_KEY)
    return flows if isinstance(flows, dict) else {}


def _store_google_flow(action, *, user_id=None):
    flows = _get_google_flows()
    if len(flows) >= _MAX_GOOGLE_FLOWS:
        stale_states = list(flows)[:-(_MAX_GOOGLE_FLOWS - 1)]
        for stale_state in stale_states:
            _google_client().framework.clear_state_data(session, stale_state)
        flows = dict(list(flows.items())[-(_MAX_GOOGLE_FLOWS - 1):])
        pending = session.get(_GOOGLE_PENDING_IDENTITIES_KEY)
        if isinstance(pending, dict):
            for stale_state in stale_states:
                pending.pop(stale_state, None)
            session[_GOOGLE_PENDING_IDENTITIES_KEY] = pending
    state = secrets.token_urlsafe(32)
    flow = {"action": action}
    if user_id is not None:
        flow["user_id"] = user_id
    flows[state] = flow
    session[_GOOGLE_FLOWS_KEY] = flows
    return state


def _clear_google_flow(state):
    flows = _get_google_flows()
    flows.pop(state, None)
    session[_GOOGLE_FLOWS_KEY] = flows
    pending = session.get(_GOOGLE_PENDING_IDENTITIES_KEY)
    if isinstance(pending, dict):
        pending.pop(state, None)
        session[_GOOGLE_PENDING_IDENTITIES_KEY] = pending


def _google_error(message, *, state=None, linking=False):
    if state:
        _clear_google_flow(state)
    flash(message, "error")
    if linking and session.get("user_id"):
        return redirect(url_for("tasks.index"))
    return redirect(url_for("auth.login"))


def _verified_google_identity(userinfo):
    if not isinstance(userinfo, dict) or userinfo.get("email_verified") is not True:
        return None
    google_sub = userinfo.get("sub")
    email = userinfo.get("email")
    if (
        not isinstance(google_sub, str)
        or not google_sub
        or len(google_sub) > 64
        or not isinstance(email, str)
        or not email.strip()
        or len(email.strip()) > 254
    ):
        return None
    return {"sub": google_sub, "email": email.strip()}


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
            return redirect(url_for('tasks.index'))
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
        return redirect(url_for('tasks.index'))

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
        return redirect(url_for('tasks.index'))

    flash("Invalid username or password. Please check your credentials and try again.", "error")
    return render_template('login.html', last_username=username), 401


@auth_bp.get("/login/google")
def google_login():
    if not current_app.config.get("GOOGLE_OAUTH_ENABLED"):
        return _google_error("Google sign-in is not configured.")
    state = _store_google_flow("login")
    code_verifier = secrets.token_urlsafe(64)
    return _authorize_google_redirect(state, code_verifier)


@auth_bp.post("/account/google/link")
def google_link():
    user_id = session.get("user_id")
    if not user_id or int(session.get("role_level", 0)) not in (1, 2):
        flash("Sign in to a Level 1 or Level 2 account to link Google.", "error")
        return redirect(url_for("auth.login"))
    if not current_app.config.get("GOOGLE_OAUTH_ENABLED"):
        flash("Google account linking is not configured.", "error")
        return redirect(url_for("tasks.index"))

    user = db.session.get(User, user_id)
    if not user or user.role_level not in (1, 2):
        flash("Only Level 1 and Level 2 accounts can link Google.", "error")
        return redirect(url_for("tasks.index"))
    if user.google_sub:
        flash("A Google account is already linked and cannot be replaced.", "error")
        return redirect(url_for("tasks.index"))

    state = _store_google_flow("link", user_id=user.id)
    code_verifier = secrets.token_urlsafe(64)
    return _authorize_google_redirect(state, code_verifier, linking=True)


@auth_bp.get("/auth/google/callback")
def google_callback():
    state = request.args.get("state", "")
    flow = _get_google_flows().get(state)
    action = flow.get("action") if isinstance(flow, dict) else None
    linking = action == "link"
    if not current_app.config.get("GOOGLE_OAUTH_ENABLED"):
        return _google_error(
            "Google sign-in is not configured.", state=state, linking=linking
        )
    if action not in ("login", "link"):
        return _google_error(
            "This Google sign-in request has expired.", state=state
        )

    if request.args.get("error"):
        _google_client().framework.clear_state_data(session, state)
        if request.args.get("error") == "access_denied":
            message = (
                "Google sign-in was denied. If this app is in testing, your email "
                "may not be on the test-user list. Contact the developer to request access."
            )
        else:
            message = "Google sign-in was not completed. Please try again."
        return _google_error(
            message,
            state=state,
            linking=linking,
        )

    from authlib.integrations.base_client.errors import OAuthError
    from requests import RequestException

    try:
        token = _google_client().authorize_access_token()
    except OAuthError:
        return _google_error(
            "Google could not verify this sign-in request. Please try again.",
            state=state,
            linking=linking,
        )
    except RequestException:
        return _google_error(
            "Google sign-in is temporarily unavailable. Please try again.",
            state=state,
            linking=linking,
        )

    if not isinstance(token, dict):
        return _google_error(
            "Google did not return a valid sign-in response. Please try again.",
            state=state,
            linking=linking,
        )
    identity = _verified_google_identity(token.get("userinfo"))
    if identity is None:
        return _google_error(
            "Google did not return a verified email address. Sign-in was not completed.",
            state=state,
            linking=linking,
        )
    _clear_google_flow(state)

    linked_user = User.query.filter_by(google_sub=identity["sub"]).first()
    if linking:
        target_id = flow.get("user_id")
        if not target_id or target_id != session.get("user_id"):
            return _google_error(
                "The account-linking request has expired.",
                state=state,
                linking=True,
            )
        user = db.session.get(User, target_id)
        if not user or user.role_level not in (1, 2):
            return _google_error(
                "Only Level 1 and Level 2 accounts can link Google.",
                state=state,
                linking=True,
            )
        if user.google_sub:
            if user.google_sub == identity["sub"]:
                flash("This Google account is already linked.", "info")
                return redirect(url_for("tasks.index"))
            return _google_error(
                "A linked Google identity cannot be replaced.",
                state=state,
                linking=True,
            )
        if linked_user and linked_user.id != user.id:
            return _google_error(
                "That Google account is already linked to another user.",
                state=state,
                linking=True,
            )

        try:
            changed = User.query.filter_by(
                id=user.id, google_sub=None
            ).update(
                {"google_sub": identity["sub"], "email": identity["email"]},
                synchronize_session=False,
            )
            if changed != 1:
                db.session.rollback()
                return _google_error(
                    "A Google identity was linked while this request was in progress. "
                    "Refresh Account and try again.",
                    linking=True,
                )
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return _google_error(
                "That Google account is already linked to another user.",
                state=state,
                linking=True,
            )
        flash("Google account linked successfully.", "success")
        return redirect(url_for("tasks.index"))

    if linked_user:
        if linked_user.role_level == 3:
            return _google_error(
                "Google sign-in is unavailable for this account. Use password sign-in.",
                state=state,
                linking=False,
            )
        if linked_user.role_level not in (1, 2):
            return _google_error(
                "This account cannot sign in with Google.", state=state
            )
        session.clear()
        session.permanent = True
        session["user_id"] = linked_user.id
        session["role_level"] = linked_user.role_level
        session["username"] = linked_user.username
        return redirect(url_for("tasks.index"))

    pending = session.get(_GOOGLE_PENDING_IDENTITIES_KEY)
    if not isinstance(pending, dict):
        pending = {}
    pending[state] = identity
    if len(pending) > _MAX_GOOGLE_FLOWS:
        pending = dict(list(pending.items())[-_MAX_GOOGLE_FLOWS:])
    session[_GOOGLE_PENDING_IDENTITIES_KEY] = pending
    return redirect(url_for("auth.google_choose_username", flow=state))


@auth_bp.route("/oauth/google/choose-username", methods=["GET", "POST"])
def google_choose_username():
    flow_state = (
        request.args.get("flow", "")
        if request.method == "GET"
        else request.form.get("flow", "")
    )
    pending = session.get(_GOOGLE_PENDING_IDENTITIES_KEY)
    identity = pending.get(flow_state) if isinstance(pending, dict) else None
    if not isinstance(identity, dict) or not identity.get("sub"):
        flash("Your Google sign-up request has expired. Please start again.", "error")
        return redirect(url_for("auth.login"))

    if request.method == "GET":
        return render_template(
            "login.html",
            auth_mode="google_username",
            pending_google_email=identity.get("email", ""),
            google_signup_flow=flow_state,
        )

    username = _clean_text(request.form.get("username"))
    if not username:
        flash("Please choose a username.", "error")
        return render_template(
            "login.html",
            auth_mode="google_username",
            pending_google_email=identity.get("email", ""),
            google_username=username,
            google_signup_flow=flow_state,
        ), 400
    if len(username) > MAX_USERNAME_LENGTH:
        flash(
            f"Username must be {MAX_USERNAME_LENGTH} characters or fewer.", "error"
        )
        return render_template(
            "login.html",
            auth_mode="google_username",
            pending_google_email=identity.get("email", ""),
            google_signup_flow=flow_state,
        ), 400
    if User.query.filter_by(username=username).first():
        flash("That username is already taken. Please choose another.", "error")
        return render_template(
            "login.html",
            auth_mode="google_username",
            pending_google_email=identity.get("email", ""),
            google_username=username,
            google_signup_flow=flow_state,
        ), 409
    if User.query.filter_by(google_sub=identity["sub"]).first():
        _clear_google_flow(flow_state)
        flash("This Google account is already in use. Please sign in.", "error")
        return redirect(url_for("auth.login"))

    user = User(
        username=username,
        role_level=1,
        google_sub=identity["sub"],
        email=identity["email"],
    )
    user.set_password(secrets.token_urlsafe(48))
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("That username or Google account is already in use.", "error")
        return render_template(
            "login.html",
            auth_mode="google_username",
            pending_google_email=identity.get("email", ""),
            google_username=username,
            google_signup_flow=flow_state,
        ), 409

    session.clear()
    session.permanent = True
    session["user_id"] = user.id
    session["role_level"] = 1
    session["username"] = user.username
    flash(f"Welcome, {user.username}! Your Level 1 account is ready.", "success")
    return redirect(url_for("tasks.index"))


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
    return redirect(url_for('tasks.index'))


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
        return redirect(url_for('tasks.index'))

    if new_password != confirm_password:
        flash("Passwords do not match. Please try again.", "error")
        return redirect(url_for('tasks.index'))

    user = db.session.get(User, user_id)
    if user:
        user.set_password(new_password)
        db.session.commit()
        flash("Password updated successfully.", "success")
    return redirect(url_for('tasks.index'))

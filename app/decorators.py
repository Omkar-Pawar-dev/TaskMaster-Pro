from functools import wraps
from flask import session, flash, redirect, url_for

def requires_level(min_level):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user_level = int(session.get('role_level', 0))
            if user_level < min_level:
                flash(f"Unauthorized: Level {min_level} access required.")
                return redirect(url_for('tasks.index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator
from functools import wraps

from flask import g, jsonify

UNIVERSITY_ROLES = ("super_admin", "university_admin", "exam_controller", "finance_officer")
COLLEGE_SCOPED_ROLES = ("college_admin", "college_staff")


class PermissionDenied(Exception):
    pass


def current_user():
    return getattr(g, "current_user", None)


def is_logged_in() -> bool:
    return current_user() is not None


def has_role(*roles) -> bool:
    user = current_user()
    return user is not None and user.role in roles


def can_access_college(user, college_id) -> bool:
    if user is None:
        return False
    if user.is_university_level():
        return True
    if user.is_college_scoped():
        return user.college_id == college_id
    return False


def require_login(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not is_logged_in():
            return jsonify(error="Authentication required."), 401
        return fn(*args, **kwargs)

    return wrapper


def require_roles(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = current_user()
            if user is None:
                return jsonify(error="Authentication required."), 401
            if user.role not in roles:
                return jsonify(error="You do not have permission to do this."), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def require_college_access(get_college_id):
    """Decorator factory: get_college_id maps view args to a college id."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = current_user()
            if user is None:
                return jsonify(error="Authentication required."), 401
            college_id = get_college_id(**kwargs)
            if not can_access_college(user, college_id):
                return jsonify(error="You can only access your own college's data."), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator

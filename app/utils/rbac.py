from functools import wraps
from flask import request, jsonify


class RBACError(Exception):
    pass


def get_request_role() -> str:
    return (request.headers.get("X-Role") or "").strip().lower()


def get_request_user_id() -> int | None:
    value = request.headers.get("X-User-Id")
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def role_required(*allowed_roles: str):
    normalized = {r.lower() for r in allowed_roles}

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            role = get_request_role()
            if role not in normalized:
                return (
                    jsonify({
                        "message": "forbidden",
                        "required_roles": sorted(list(normalized)),
                        "role": role or None,
                    }),
                    403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator

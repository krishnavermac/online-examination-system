from functools import wraps
from flask import abort
from flask_login import current_user, login_required


def require_role(role):
    def decorate(view):
        @wraps(view)
        @login_required
        def guard(*args, **kwargs):
            if current_user.role != role:
                abort(403)
            return view(*args, **kwargs)

        return guard

    return decorate


admin_required = require_role("admin")
student_required = require_role("student")

"""
routing.py  –  Role-based dashboard router for SDMAS.

After a successful login, App.show_dashboard() calls route(app) here.
Only the module matching the logged-in role is imported; the other two
dashboard modules are never loaded into RAM for that session.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass   # avoid circular import; App is passed at runtime


def route(app) -> None:
    """
    Inspect app.role and lazy-import + call the matching dashboard builder.
    app  – the live App (ctk.CTk) instance; carries .role, .user_id, etc.
    """
    role = (app.role or "").lower()

    if role == "super_admin":
        from super_admin_dashboard import build
    elif role == "admin":
        from admin_dashboard import build
    elif role == "teacher":
        from teacher_dashboard import build
    else:
        from student_dashboard import build

    build(app)

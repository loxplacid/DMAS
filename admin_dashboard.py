"""
admin_dashboard.py  –  Admin portal UI builder.

Imported lazily by routing.py only when role == 'admin'.
All heavy UI code lives here; teacher/student code is never loaded.
"""
from __future__ import annotations


def build(app) -> None:
    """Entry-point called by routing.route().  Delegates to App method."""
    app.show_main_admin_dashboard()

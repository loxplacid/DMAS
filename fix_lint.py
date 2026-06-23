import os

ROOT = os.path.dirname(os.path.abspath(__file__))

def patch(rel, replacements):
    path = os.path.join(ROOT, rel)
    src = open(path, encoding='utf-8').read()
    changed = False
    for old, new in replacements:
        if old in src:
            src = src.replace(old, new)
            changed = True
            print(f"  [OK]   {rel}: {repr(old[:70])}")
        else:
            print(f"  [MISS] {rel}: {repr(old[:70])}")
    if changed:
        open(path, 'w', encoding='utf-8').write(src)
        print(f"  Saved  {rel}")

# ── data_manager.py ───────────────────────────────────────────────────────────
patch('core/data_manager.py', [
    # bare f-string without placeholder (line 220)
    (
        'print(f"Authentication failed: Database connection error")',
        'print("Authentication failed: Database connection error")',
    ),
    # bare f-string without placeholder (line 1360)
    (
        'return True, f"Score recorded for student."',
        'return True, "Score recorded for student."',
    ),
    # dead local variable `student_id` inside insert_student
    (
        '        conn.commit()\n        student_id = cursor.lastrowid\n        return True, f"Student \'{name}\' added to class successfully."',
        '        conn.commit()\n        return True, f"Student \'{name}\' added to class successfully."',
    ),
    # dead local variable `submitted_at` inside upsert_submission_status
    (
        '        submitted_at = "NOW()" if status in ("under_review", "completed") else "NULL"\n        cur.execute(f"""',
        '        cur.execute(f"""',
    ),
    # duplicate fetch_subjects_for_class — remove the first (no error handling) definition
    (
        'def fetch_subjects_for_class(class_id):\n    """Fetch all subjects assigned to a class."""\n    conn = get_db_connection()\n    if not conn: return []\n    cursor = conn.cursor(dictionary=True)\n    try:\n        cursor.execute("""\n            SELECT DISTINCT s.id, s.name, s.code\n            FROM subjects s\n            INNER JOIN class_subjects cs ON s.id = cs.subject_id\n            WHERE cs.class_id = %s\n            ORDER BY s.name\n        """, (class_id,))\n        subjects = cursor.fetchall()\n        return subjects\n    finally:\n        if conn.is_connected():\n            cursor.close()\n            conn.close()\n\ndef add_home_teacher_to_class',
        'def add_home_teacher_to_class',
    ),
])

# ── cloud_storage.py ──────────────────────────────────────────────────────────
patch('services/cloud_storage.py', [
    # unused `ext` variable
    (
        '    ext  = os.path.splitext(filename)[1].lower()\n    ts   =',
        '    ts   =',
    ),
])

# ── mobile_api.py ─────────────────────────────────────────────────────────────
patch('services/mobile_api.py', [
    # unused get_jwt_identity import
    (
        'from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity',
        'from flask_jwt_extended import JWTManager, create_access_token, jwt_required',
    ),
])

# ── bootstrap.py ─────────────────────────────────────────────────────────────
patch('bootstrap.py', [
    # unused `import datetime as _dt`
    (
        '    import datetime as _dt\n\n    _handler = _install_logger',
        '    _handler = _install_logger',
    ),
])

# ── ui/modern_ui_config.py ────────────────────────────────────────────────────
patch('ui/modern_ui_config.py', [
    # duplicate Spacing class — remove first definition
    (
        'class Spacing:\n    """Consistent spacing scale matching design system."""\n    MICRO     = 4\n    TIGHT     = 8\n    STD       = 12\n    M         = 16  # sidebar margin-right, card gaps\n    L         = 20  # card padding\n    SECTION   = 24  # content sections, window padding\n    MAJOR     = 32\n    PAGE      = 48\n\nclass Spacing:',
        'class Spacing:',
    ),
])

print("\nDone.")

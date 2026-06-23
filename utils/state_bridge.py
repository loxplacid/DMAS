"""
state_bridge.py
===============
Named fetch functions that wrap data_manager calls.
Widgets call these via state.dispatch() — never import data_manager directly.

Key naming convention (namespaced):
    "student.{id}.attendance_heatmap"
    "student.{id}.radar"
    "student.{id}.assignments"
    "student.{id}.doubts"
    "student.{id}.attendance_counts"
    "student.{id}.avg_submission_speed"
    "student.{id}.subject_avgs"
    "student.{id}.focus_tasks"
    "db_status"

TTL policy (seconds):
    heatmap              300   (5 min)
    radar                300   (5 min)
    assignments           60   (1 min)
    doubts                60   (1 min)
    attendance_counts    120   (2 min)
    avg_submission_speed 600   (10 min)
    subject_avgs         300   (5 min)
    focus_tasks          120   (2 min — re-ranks on every assignment/attendance change)
    db_status             30   (30 s)
"""
from __future__ import annotations
import datetime


# ── Key builder ───────────────────────────────────────────────────────────────

def _sk(student_id: int, suffix: str) -> str:
    return f"student.{student_id}.{suffix}"


# ── TTL constants (seconds) ───────────────────────────────────────────────────

TTL_HEATMAP       = 300
TTL_RADAR         = 300
TTL_ASSIGNMENTS   = 60
TTL_DOUBTS        = 60
TTL_ATTENDANCE    = 120
TTL_AVG_SPEED     = 600
TTL_SUBJECT_AVGS  = 300
TTL_CLASS_AVGS    = 600   # class-wide subject avgs change rarely
TTL_FOCUS         = 120
TTL_DB_STATUS     = 30


# ── Attendance heatmap ────────────────────────────────────────────────────────

def fetch_heatmap(student_id: int) -> dict:
    """Return {date_str: status} for the last 365 days."""
    import data_manager as dm
    result = {}
    conn = dm.get_db_connection()
    if not conn:
        return result
    try:
        cur = conn.cursor()
        start = (datetime.date.today() - datetime.timedelta(days=364)).isoformat()
        cur.execute(
            "SELECT date, status FROM attendance "
            "WHERE student_id=%s AND date>=%s",
            (student_id, start)
        )
        for row in cur.fetchall():
            result[str(row[0])[:10]] = row[1]
        cur.close()
    except Exception:
        pass
    finally:
        try:
            conn.close()
        except Exception:
            pass
    return result


# ── Performance radar ─────────────────────────────────────────────────────────

def fetch_radar(student_id: int) -> list:
    """Return [(label, 0-1 value), ...] for the radar chart."""
    import data_manager as dm
    axes = []
    conn = dm.get_db_connection()
    if not conn:
        return _radar_fallback()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT sub.subject_name, AVG(sc.score) "
            "FROM scores sc JOIN subjects sub ON sc.subject_id=sub.subject_id "
            "WHERE sc.student_id=%s GROUP BY sc.subject_id "
            "ORDER BY sub.subject_name LIMIT 5",
            (student_id,)
        )
        for name, avg in cur.fetchall():
            axes.append((name[:8], min(1.0, float(avg or 0) / 100)))

        cur.execute(
            "SELECT COUNT(*) FROM attendance WHERE student_id=%s AND status='present'",
            (student_id,))
        present = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM attendance WHERE student_id=%s", (student_id,))
        total = cur.fetchone()[0]
        axes.append(("Attend.", present / total if total else 0.75))

        cur.execute("SELECT COUNT(*) FROM library_issues WHERE student_id=%s", (student_id,))
        lib = min(1.0, cur.fetchone()[0] / 10)
        axes.append(("Library", lib))
        cur.close()
    except Exception:
        axes = _radar_fallback()
    finally:
        try:
            conn.close()
        except Exception:
            pass
    return axes if axes else _radar_fallback()


def _radar_fallback():
    return [("Math", 0.85), ("Science", 0.72), ("English", 0.90),
            ("History", 0.65), ("Attend.", 0.78), ("Library", 0.60)]


# ── Assignments ───────────────────────────────────────────────────────────────

def fetch_assignments(student_id: int) -> list:
    import data_manager as dm
    dm.ensure_assignment_tables()
    return dm.get_assignments_for_student(student_id)


# ── Class-wide subject averages (difficulty proxy) ────────────────────────────

def fetch_class_subject_avgs(student_id: int) -> dict:
    """
    Return {subject_name: class_avg_score} — the average score across ALL
    students in the same class for each subject.  Used as a difficulty proxy:
    if a student scores below the class average in a subject, that subject is
    harder for them than for their peers.
    """
    import data_manager as dm
    result = {}
    conn = dm.get_db_connection()
    if not conn:
        return result
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT sub.name, AVG(sc.score)
            FROM scores sc
            JOIN subjects sub ON sc.subject_id = sub.id
            JOIN students st  ON sc.student_id  = st.id
            WHERE st.class_id = (
                SELECT class_id FROM students WHERE id = %s
            )
            GROUP BY sub.id
        """, (student_id,))
        for name, avg in cur.fetchall():
            result[name] = round(float(avg or 0), 1)
        cur.close()
    except Exception:
        pass
    finally:
        try:
            conn.close()
        except Exception:
            pass
    return result


# ── Subject averages ──────────────────────────────────────────────────────────

def fetch_subject_avgs(student_id: int) -> dict:
    """Return {subject_name: avg_score} for the student."""
    import data_manager as dm
    result = {}
    conn = dm.get_db_connection()
    if not conn:
        return result
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT sub.name, AVG(sc.score)
            FROM scores sc
            JOIN subjects sub ON sc.subject_id = sub.id
            WHERE sc.student_id = %s
            GROUP BY sub.id
        """, (student_id,))
        for name, avg in cur.fetchall():
            result[name] = round(float(avg or 0), 1)
        cur.close()
    except Exception:
        pass
    finally:
        try:
            conn.close()
        except Exception:
            pass
    return result


# ── Doubts ────────────────────────────────────────────────────────────────────

def fetch_doubts(student_id: int) -> list:
    import data_manager as dm
    dm.ensure_doubt_table()
    return dm.get_doubts_for_student(student_id)


# ── Attendance counts ─────────────────────────────────────────────────────────

def fetch_attendance_counts(student_id: int) -> tuple:
    """Return (attended, total) integers."""
    import data_manager as dm
    A, T = 0, 0
    conn = dm.get_db_connection()
    if not conn:
        return A, T
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM attendance "
            "WHERE student_id=%s AND status='present'",
            (student_id,))
        A = cur.fetchone()[0]
        cur.execute(
            "SELECT COUNT(*) FROM attendance WHERE student_id=%s",
            (student_id,))
        T = cur.fetchone()[0]
        cur.close()
    except Exception:
        pass
    finally:
        try:
            conn.close()
        except Exception:
            pass
    return A, T


# ── Avg submission speed ──────────────────────────────────────────────────────

def fetch_avg_submission_speed(student_id: int):
    import data_manager as dm
    return dm.get_avg_submission_speed(student_id)


# ── DB status ─────────────────────────────────────────────────────────────────

def fetch_db_status(mode: str = "student") -> dict:
    import data_manager as dm, time as _time
    data: dict = {}
    try:
        t0 = _time.perf_counter()
        conn = dm.get_db_connection()
        if conn:
            cur = conn.cursor()
            if mode == "admin":
                cur.execute("SELECT COUNT(*) FROM students")
                data["users"] = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM attendance WHERE date=CURDATE()")
                data["activity"] = cur.fetchone()[0]
            cur.close()
            conn.close()
            data["latency"] = round((_time.perf_counter() - t0) * 1000, 1)
            data["online"] = True
        else:
            data["online"] = False
    except Exception:
        data["online"] = False
    data["time"] = datetime.datetime.now().strftime("%H:%M")
    return data


# ══════════════════════════════════════════════════════════════════════════════
# Today's Focus Engine  — fetch_focus_tasks()
# ══════════════════════════════════════════════════════════════════════════════

def fetch_focus_tasks(student_id: int) -> list[dict]:
    """
    Compute a ranked list of today's focus tasks for the student.
    Runs off the UI thread (called via state.dispatch).
    Combines three signals:
        1. Assignments  — overdue / due <24h / due <72h not started
        2. Weak subject — lowest avg score → "Revise X"
        3. Attendance   — below 75% → "Attend class"

    Each task dict:
        priority  int        (lower = more urgent; shown first)
        icon      str
        label     str        (main action line, ≤50 chars)
        sublabel  str        (context / why)
        kind      str        "assignment" | "study" | "attendance" | "doubt"
        meta      dict       extra data the widget may use (e.g. assignment row)

    Always returns at least 1 task (time-of-day filler).
    """
    import data_manager as dm

    tasks: list[dict] = []
    now = datetime.datetime.now()

    # ── 1. Assignments ────────────────────────────────────────────────────────
    try:
        dm.ensure_assignment_tables()
        assignments = dm.get_assignments_for_student(student_id)
    except Exception:
        assignments = []

    for a in assignments:
        status = a.get("status", "not_started")
        if status in ("completed", "under_review"):
            continue
        due = a.get("due_date")
        if isinstance(due, str):
            try:
                due = datetime.datetime.fromisoformat(due)
            except Exception:
                continue
        if due is None:
            continue
        hours_left = (due - now).total_seconds() / 3600

        if hours_left < 0:
            tasks.append({
                "priority": 0,
                "icon": "🔒",
                "label": f"Submit overdue: {a['title'][:42]}",
                "sublabel": f"{a.get('subject_name','General')} — overdue, request extension or submit now",
                "kind": "assignment",
                "meta": a,
            })
        elif hours_left < 24:
            tasks.append({
                "priority": 1,
                "icon": "⚡",
                "label": f"Complete: {a['title'][:46]}",
                "sublabel": f"{a.get('subject_name','General')} — due in {int(hours_left)}h",
                "kind": "assignment",
                "meta": a,
            })
        elif hours_left < 72 and status == "not_started":
            tasks.append({
                "priority": 2,
                "icon": "📋",
                "label": f"Start: {a['title'][:48]}",
                "sublabel": f"{a.get('subject_name','General')} — due in {int(hours_left/24)}d, not started",
                "kind": "assignment",
                "meta": a,
            })

    # ── 2. Attendance ─────────────────────────────────────────────────────────
    try:
        A, T = fetch_attendance_counts(student_id)
        if T > 0 and (A / T) < 0.75:
            import math
            need = math.ceil((0.75 * T - A) / 0.25)
            pct = round(A / T * 100)
            tasks.append({
                "priority": 3,
                "icon": "📅",
                "label": f"Attend class — attendance at {pct}%",
                "sublabel": f"Need {need} more class{'es' if need != 1 else ''} to reach 75% eligibility",
                "kind": "attendance",
                "meta": {"attended": A, "total": T},
            })
    except Exception:
        pass

    # ── 3. Weak subject revision ──────────────────────────────────────────────
    try:
        subject_avgs = fetch_subject_avgs(student_id)
        if subject_avgs:
            weak_subj = min(subject_avgs, key=subject_avgs.get)
            weak_avg  = subject_avgs[weak_subj]
            # Only surface if genuinely weak (below 70)
            if weak_avg < 70:
                gap_to_pass = max(0, 50 - weak_avg)
                gap_to_good = max(0, 70 - weak_avg)
                if weak_avg < 50:
                    urgency = f"avg {weak_avg:.0f}% — at risk of failing"
                    priority = 4
                else:
                    urgency = f"avg {weak_avg:.0f}% — {gap_to_good:.0f}pts to grade B"
                    priority = 5
                tasks.append({
                    "priority": priority,
                    "icon": "📚",
                    "label": f"Revise {weak_subj}",
                    "sublabel": urgency,
                    "kind": "study",
                    "meta": {"subject": weak_subj, "avg": weak_avg},
                })
    except Exception:
        pass

    # ── 4. High-priority unresolved doubts ────────────────────────────────────
    try:
        dm.ensure_doubt_table()
        doubts = dm.get_doubts_for_student(student_id)
        high = [d for d in doubts if not d.get("resolved") and d.get("priority") == "High"]
        if high:
            d = high[0]
            tasks.append({
                "priority": 6,
                "icon": "❓",
                "label": f"Clear doubt: {d.get('question','')[:44]}",
                "sublabel": f"{d.get('subject','General')} — high priority, unresolved",
                "kind": "doubt",
                "meta": d,
            })
    except Exception:
        pass

    # ── 5. Time-of-day filler (always present) ────────────────────────────────
    tasks.append(_time_filler(now.hour, subject_avgs if 'subject_avgs' in dir() else {}))

    # Sort and return top 3
    tasks.sort(key=lambda t: t["priority"])
    return tasks[:3]


def _time_filler(hour: int, subject_avgs: dict) -> dict:
    """Return a time-appropriate study suggestion as a low-priority filler task."""
    # Pick weakest subject if available, else generic
    if subject_avgs:
        subj = min(subject_avgs, key=subject_avgs.get)
    else:
        subj = "your weakest subject"

    if 5 <= hour < 9:
        return {"priority": 10, "icon": "🌅",
                "label": f"Morning revision: {subj}",
                "sublabel": "Best time for active recall — 20 min session",
                "kind": "study", "meta": {}}
    if 9 <= hour < 13:
        return {"priority": 10, "icon": "📖",
                "label": f"Deep work: {subj}",
                "sublabel": "Peak focus window — tackle hard problems now",
                "kind": "study", "meta": {}}
    if 13 <= hour < 16:
        return {"priority": 10, "icon": "🔁",
                "label": "Post-lunch review: flashcards",
                "sublabel": "Light revision keeps retention high",
                "kind": "study", "meta": {}}
    if 16 <= hour < 20:
        return {"priority": 10, "icon": "✏️",
                "label": f"Evening practice: {subj}",
                "sublabel": "Work through problems while energy is still good",
                "kind": "study", "meta": {}}
    return {"priority": 10, "icon": "🌙",
            "label": "Night review: summarise today's learning",
            "sublabel": "Write 3 things you learned today",
            "kind": "study", "meta": {}}


# ── Mutation helpers ──────────────────────────────────────────────────────────

def resolve_doubt(doubt_id: int, student_id: int) -> bool:
    import data_manager as dm
    from state_manager import state
    ok = dm.resolve_doubt(doubt_id)
    if ok:
        state.invalidate(_sk(student_id, "doubts"))
        state.invalidate(_sk(student_id, "focus_tasks"))
    return ok


def delete_doubt(doubt_id: int, student_id: int) -> bool:
    import data_manager as dm
    from state_manager import state
    ok = dm.delete_doubt(doubt_id)
    if ok:
        state.invalidate(_sk(student_id, "doubts"))
        state.invalidate(_sk(student_id, "focus_tasks"))
    return ok


def add_doubt(student_id: int, subject: str, question: str,
              priority: str = "Medium") -> int:
    import data_manager as dm
    from state_manager import state
    row_id = dm.add_doubt(student_id, subject, question, priority)
    if row_id:
        state.invalidate(_sk(student_id, "doubts"))
        state.invalidate(_sk(student_id, "focus_tasks"))
    return row_id


def upsert_submission(assignment_id: int, student_id: int,
                      new_status: str) -> bool:
    import data_manager as dm
    from state_manager import state
    ok = dm.upsert_submission_status(assignment_id, student_id, new_status)
    if ok:
        state.invalidate(_sk(student_id, "assignments"))
        state.invalidate(_sk(student_id, "focus_tasks"))
    return ok


def fetch_new_assignments_since(student_id: int, since_ts: str) -> list:
    import data_manager as dm
    return dm.get_new_assignments_since(student_id, since_ts)


# ── Bulk invalidation ─────────────────────────────────────────────────────────

def invalidate_student(student_id: int):
    from state_manager import state
    state.invalidate_ns(f"student.{student_id}")


# ── Dispatch helpers ──────────────────────────────────────────────────────────

def dispatch_heatmap(student_id: int, tk_root):
    from state_manager import state
    key = _sk(student_id, "attendance_heatmap")
    state.dispatch(key, lambda: fetch_heatmap(student_id),
                   tk_root=tk_root, ttl=TTL_HEATMAP)
    return key


def dispatch_radar(student_id: int, tk_root):
    from state_manager import state
    key = _sk(student_id, "radar")
    state.dispatch(key, lambda: fetch_radar(student_id),
                   tk_root=tk_root, ttl=TTL_RADAR)
    return key


def dispatch_assignments(student_id: int, tk_root):
    from state_manager import state
    key = _sk(student_id, "assignments")
    state.dispatch(key, lambda: fetch_assignments(student_id),
                   tk_root=tk_root, ttl=TTL_ASSIGNMENTS)
    # Warm both per-student and class-wide subject avgs alongside assignments
    dispatch_subject_avgs(student_id, tk_root)
    dispatch_class_subject_avgs(student_id, tk_root)
    return key


def dispatch_subject_avgs(student_id: int, tk_root):
    from state_manager import state
    key = _sk(student_id, "subject_avgs")
    state.dispatch(key, lambda: fetch_subject_avgs(student_id),
                   tk_root=tk_root, ttl=TTL_SUBJECT_AVGS)
    return key


def dispatch_class_subject_avgs(student_id: int, tk_root):
    from state_manager import state
    key = _sk(student_id, "class_subject_avgs")
    state.dispatch(key, lambda: fetch_class_subject_avgs(student_id),
                   tk_root=tk_root, ttl=TTL_CLASS_AVGS)
    return key


def dispatch_doubts(student_id: int, tk_root):
    from state_manager import state
    key = _sk(student_id, "doubts")
    state.dispatch(key, lambda: fetch_doubts(student_id),
                   tk_root=tk_root, ttl=TTL_DOUBTS)
    return key


def dispatch_attendance_counts(student_id: int, tk_root):
    from state_manager import state
    key = _sk(student_id, "attendance_counts")
    state.dispatch(key, lambda: fetch_attendance_counts(student_id),
                   tk_root=tk_root, ttl=TTL_ATTENDANCE)
    return key


def dispatch_avg_speed(student_id: int, tk_root):
    from state_manager import state
    key = _sk(student_id, "avg_submission_speed")
    state.dispatch(key, lambda: fetch_avg_submission_speed(student_id),
                   tk_root=tk_root, ttl=TTL_AVG_SPEED)
    return key


def dispatch_focus_tasks(student_id: int, tk_root):
    """
    Dispatch the focus_tasks computation off-thread.
    Call once at login; the widget subscribes and re-renders automatically.
    Also called by invalidate mutations (upsert_submission, add_doubt, etc.)
    """
    from state_manager import state
    key = _sk(student_id, "focus_tasks")
    state.dispatch(key, lambda: fetch_focus_tasks(student_id),
                   tk_root=tk_root, ttl=TTL_FOCUS)
    return key

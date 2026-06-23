"""
omnibar.py
Spatial Omni-Bar — single search bar that handles:
  1. Math expressions:  "12 + 24"  →  "= 36"
  2. DB queries:        "class 10 average"  →  chart/stat
  3. Action execution:  "reset password for Alice"  →  runs action
  4. Student lookup:    "@Alice"  →  opens BladePanel
Returns structured result dicts consumed by OmniBarWidget in enhancements.py
"""
import re
import core.data_manager as dm


# ── Math evaluator ────────────────────────────────────────────────────────────
_SAFE_MATH = re.compile(r'^[\d\s\+\-\*\/\.\(\)\%\^]+$')

def _try_math(query: str) -> dict | None:
    q = query.strip().replace("^", "**")
    if not _SAFE_MATH.match(q):
        return None
    try:
        result = eval(q, {"__builtins__": {}})   # noqa: S307 — pattern-guarded
        return {"type": "math", "expression": query.strip(), "result": result}
    except Exception:
        return None


# ── Intent patterns ───────────────────────────────────────────────────────────
_PATTERNS = [
    # class average
    (re.compile(r'class\s+(\w[\w\s]*?)\s+average', re.I),  "class_average"),
    # student lookup  @Name
    (re.compile(r'@([\w\s]+)',                              re.I),  "student_lookup"),
    # reset password
    (re.compile(r'reset\s+password\s+(?:for\s+)?(.+)',     re.I),  "reset_password"),
    # top students
    (re.compile(r'top\s+(\d+)\s+students?(?:\s+in\s+(.+))?', re.I), "top_students"),
    # at-risk
    (re.compile(r'at[\s\-]?risk',                          re.I),  "at_risk"),
    # attendance for class
    (re.compile(r'attendance\s+(?:for\s+)?(.+)',           re.I),  "attendance"),
    # fee status
    (re.compile(r'fee\s+status\s+(?:for\s+)?(.+)',         re.I),  "fee_status"),
    # help
    (re.compile(r'^help$',                                 re.I),  "help"),
]


def _try_intent(query: str) -> dict | None:
    for pattern, intent in _PATTERNS:
        m = pattern.search(query.strip())
        if m:
            return {"type": "intent", "intent": intent,
                    "groups": list(m.groups()), "raw": query}
    return None


# ── DB resolvers ──────────────────────────────────────────────────────────────
def _resolve_class_average(groups: list) -> dict:
    class_name = (groups[0] or "").strip()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {"type": "error", "message": "No DB connection"}
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT AVG(sc.score) AS avg, COUNT(sc.id) AS n,
                   MIN(sc.score) AS lo, MAX(sc.score) AS hi
            FROM scores sc
            JOIN students s ON sc.student_id = s.id
            JOIN classes c  ON s.class_id = c.id
            WHERE c.name LIKE %s
        """, (f"%{class_name}%",))
        row = cur.fetchone()
        cur.close(); conn.close()
        if not row or row["n"] == 0:
            return {"type": "info", "message": f"No scores found for '{class_name}'"}
        return {
            "type": "stat",
            "title": f"{class_name} Average",
            "value": f"{row['avg']:.1f}",
            "detail": f"n={row['n']}  lo={row['lo']}  hi={row['hi']}",
        }
    except Exception as e:
        return {"type": "error", "message": str(e)}


def _resolve_student_lookup(groups: list) -> dict:
    name = (groups[0] or "").strip()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {"type": "error", "message": "No DB connection"}
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT s.id, s.name, s.roll_no, c.name AS class_name
            FROM students s LEFT JOIN classes c ON s.class_id = c.id
            WHERE s.name LIKE %s LIMIT 5
        """, (f"%{name}%",))
        rows = cur.fetchall()
        cur.close(); conn.close()
        if not rows:
            return {"type": "info", "message": f"No student matching '{name}'"}
        return {"type": "student_list", "students": rows, "query": name}
    except Exception as e:
        return {"type": "error", "message": str(e)}


def _resolve_top_students(groups: list) -> dict:
    n = int(groups[0] or 5)
    class_filter = (groups[1] or "").strip() if len(groups) > 1 else ""
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {"type": "error", "message": "No DB connection"}
        cur = conn.cursor(dictionary=True)
        where = "WHERE c.name LIKE %s" if class_filter else ""
        params = [f"%{class_filter}%", n] if class_filter else [n]
        cur.execute(f"""
            SELECT s.name, s.roll_no, c.name AS class_name,
                   AVG(sc.score) AS avg_score
            FROM students s
            JOIN classes c  ON s.class_id = c.id
            JOIN scores sc  ON sc.student_id = s.id
            {where}
            GROUP BY s.id, s.name, s.roll_no, c.name
            ORDER BY avg_score DESC LIMIT %s
        """, params)
        rows = cur.fetchall()
        cur.close(); conn.close()
        return {"type": "table", "title": f"Top {n} Students", "rows": rows,
                "columns": ["name", "roll_no", "class_name", "avg_score"]}
    except Exception as e:
        return {"type": "error", "message": str(e)}


def _resolve_at_risk(_groups: list) -> dict:
    try:
        from student_success import get_all_at_risk
        students = get_all_at_risk()
        return {"type": "at_risk_list", "students": students,
                "title": f"At-Risk Students ({len(students)})"}
    except Exception as e:
        return {"type": "error", "message": str(e)}


def _resolve_attendance(groups: list) -> dict:
    class_name = (groups[0] or "").strip()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {"type": "error", "message": "No DB connection"}
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN a.status='present' THEN 1 ELSE 0 END) AS present
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            JOIN classes c  ON s.class_id = c.id
            WHERE c.name LIKE %s
        """, (f"%{class_name}%",))
        row = cur.fetchone()
        cur.close(); conn.close()
        if not row or not row["total"]:
            return {"type": "info", "message": f"No attendance data for '{class_name}'"}
        pct = row["present"] / row["total"] * 100
        return {
            "type": "stat",
            "title": f"Attendance — {class_name}",
            "value": f"{pct:.1f}%",
            "detail": f"{row['present']} present / {row['total']} records",
        }
    except Exception as e:
        return {"type": "error", "message": str(e)}


def _resolve_help(_groups: list) -> dict:
    return {
        "type": "help",
        "commands": [
            ("12 + 24",                    "Math calculation"),
            ("class 10 average",           "Class score average"),
            ("@Alice",                     "Find student by name"),
            ("top 5 students in class 10", "Leaderboard"),
            ("at-risk",                    "Show at-risk students"),
            ("attendance for class 10",    "Attendance rate"),
            ("reset password for @Name",   "Trigger password reset"),
        ]
    }


_RESOLVERS = {
    "class_average":   _resolve_class_average,
    "student_lookup":  _resolve_student_lookup,
    "top_students":    _resolve_top_students,
    "at_risk":         _resolve_at_risk,
    "attendance":      _resolve_attendance,
    "help":            _resolve_help,
    "reset_password":  lambda g: {"type": "action", "action": "reset_password",
                                   "target": (g[0] or "").strip()},
    "fee_status":      lambda g: {"type": "action", "action": "fee_status",
                                   "target": (g[0] or "").strip()},
}


# ── Public API ────────────────────────────────────────────────────────────────
def resolve(query: str) -> dict:
    """
    Main entry point. Returns a result dict with at minimum {"type": str}.
    Types: math | stat | table | student_list | at_risk_list | action | info | error | help | unknown
    """
    if not query or not query.strip():
        return {"type": "unknown"}

    # 1. Math
    math_result = _try_math(query)
    if math_result:
        return math_result

    # 2. Intent
    intent_result = _try_intent(query)
    if intent_result:
        resolver = _RESOLVERS.get(intent_result["intent"])
        if resolver:
            return resolver(intent_result["groups"])

    # 3. Fallback: fuzzy student name search
    try:
        conn = dm.get_db_connection()
        if conn:
            cur = conn.cursor(dictionary=True)
            cur.execute("""
                SELECT s.id, s.name, s.roll_no, c.name AS class_name
                FROM students s LEFT JOIN classes c ON s.class_id = c.id
                WHERE s.name LIKE %s LIMIT 5
            """, (f"%{query.strip()}%",))
            rows = cur.fetchall()
            cur.close(); conn.close()
            if rows:
                return {"type": "student_list", "students": rows, "query": query}
    except Exception:
        pass

    return {"type": "unknown", "query": query}

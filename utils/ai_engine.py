"""
ai_engine.py
Intelligent AI layer:
  - Linear regression grade predictor (flags FAIL in amber)
  - Natural language query parser for global search
  - At-risk student detection with severity levels
"""
from __future__ import annotations
import re
import core.data_manager as dm

# ── Tiny linear regression (no sklearn needed) ────────────────────────────────
def _linear_regression(xs: list[float], ys: list[float]):
    """Returns (slope, intercept) via least-squares."""
    n = len(xs)
    if n < 2:
        return 0.0, (ys[0] if ys else 0.0)
    sx, sy = sum(xs), sum(ys)
    sxy = sum(x * y for x, y in zip(xs, ys))
    sxx = sum(x * x for x in xs)
    denom = n * sxx - sx * sx
    if denom == 0:
        return 0.0, sy / n
    slope = (n * sxy - sx * sy) / denom
    intercept = (sy - slope * sx) / n
    return slope, intercept


def predict_final_score(student_id: int) -> dict:
    """
    Predict a student's next exam score using linear regression on past scores.
    Returns:
        {
          "name": str,
          "scores": [float, ...],
          "predicted": float,
          "trend": "improving" | "declining" | "stable",
          "risk": "pass" | "amber" | "fail",
          "subjects": {subject: avg, ...}
        }
    """
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {"error": "No DB connection"}
        cur = conn.cursor(dictionary=True)

        # Student name
        cur.execute("SELECT name FROM students WHERE id=%s", (student_id,))
        row = cur.fetchone()
        name = row["name"] if row else f"Student {student_id}"

        # Scores ordered by exam id (proxy for time)
        cur.execute("""
            SELECT sc.score, sub.name AS subject
            FROM scores sc
            LEFT JOIN subjects sub ON sc.subject_id = sub.id
            WHERE sc.student_id = %s
            ORDER BY sc.id
        """, (student_id,))
        rows = cur.fetchall()
        cur.close(); conn.close()
    except Exception as e:
        return {"error": str(e)}

    if not rows:
        return {"error": "no_scores"}

    scores = [float(r["score"]) for r in rows]
    xs = list(range(len(scores)))
    slope, intercept = _linear_regression(xs, scores)
    predicted = slope * len(scores) + intercept
    predicted = max(0.0, min(100.0, predicted))

    avg = sum(scores) / len(scores)
    if slope > 1.5:
        trend = "improving"
    elif slope < -1.5:
        trend = "declining"
    else:
        trend = "stable"

    if predicted < 35:
        risk = "fail"
    elif predicted < 50:
        risk = "amber"
    else:
        risk = "pass"

    # Per-subject averages
    subj: dict[str, list] = {}
    for r in rows:
        s = r.get("subject") or "Unknown"
        subj.setdefault(s, []).append(float(r["score"]))
    subject_avgs = {s: round(sum(v) / len(v), 1) for s, v in subj.items()}

    return {
        "name": name,
        "scores": scores,
        "predicted": round(predicted, 1),
        "avg": round(avg, 1),
        "trend": trend,
        "risk": risk,
        "subjects": subject_avgs,
        "slope": round(slope, 3),
    }


def get_at_risk_students(class_id: int | None = None) -> list[dict]:
    """
    Return students flagged amber or fail.
    Each dict has: id, name, roll_no, predicted, risk, trend
    """
    try:
        conn = dm.get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        if class_id:
            cur.execute("SELECT id, name, roll_no FROM students WHERE class_id=%s", (class_id,))
        else:
            cur.execute("SELECT id, name, roll_no FROM students")
        students = cur.fetchall()
        cur.close(); conn.close()
    except Exception:
        return []

    at_risk = []
    for s in students:
        result = predict_final_score(s["id"])
        if "error" in result:
            continue
        if result["risk"] in ("amber", "fail"):
            at_risk.append({
                "id": s["id"],
                "name": s["name"],
                "roll_no": s["roll_no"],
                "predicted": result["predicted"],
                "risk": result["risk"],
                "trend": result["trend"],
            })
    return at_risk


# ── Natural Language Query Parser ─────────────────────────────────────────────
_NL_PATTERNS = [
    # "who has the highest marks in Math"
    (r"highest\s+(?:marks?|score|scores?)\s+in\s+(.+)", "top_subject"),
    # "who scored the lowest in Physics"
    (r"lowest\s+(?:marks?|score|scores?)\s+in\s+(.+)",  "bottom_subject"),
    # "who is failing" / "who is at risk"
    (r"(?:who\s+is\s+)?(?:failing|at.?risk|struggling)",  "at_risk"),
    # "top student in class 10"
    (r"top\s+student\s+in\s+(.+)",                        "top_class"),
    # "average score of class 10"
    (r"average\s+(?:score|marks?)\s+(?:of|in)\s+(.+)",   "class_avg"),
    # "show students in class 10"
    (r"(?:show|list|find)\s+students?\s+in\s+(.+)",       "list_class"),
]


def parse_nl_query(query: str) -> dict | None:
    """
    Parse a natural-language query and return a structured result dict, or None
    if the query doesn't match any known pattern (fall back to normal search).

    Result shapes:
      {"type": "top_subject",    "subject": str, "student": dict, "score": float}
      {"type": "bottom_subject", "subject": str, "student": dict, "score": float}
      {"type": "at_risk",        "students": [dict, ...]}
      {"type": "top_class",      "class": str,   "student": dict}
      {"type": "class_avg",      "class": str,   "avg": float}
      {"type": "list_class",     "class": str,   "students": [dict, ...]}
    """
    q = query.strip().lower()

    for pattern, intent in _NL_PATTERNS:
        m = re.search(pattern, q)
        if not m:
            continue

        try:
            if intent == "top_subject":
                return _query_top_in_subject(m.group(1).strip(), top=True)
            if intent == "bottom_subject":
                return _query_top_in_subject(m.group(1).strip(), top=False)
            if intent == "at_risk":
                return {"type": "at_risk", "students": get_at_risk_students()}
            if intent == "top_class":
                return _query_top_in_class(m.group(1).strip())
            if intent == "class_avg":
                return _query_class_avg(m.group(1).strip())
            if intent == "list_class":
                return _query_list_class(m.group(1).strip())
        except Exception:
            return None

    return None  # no NL match → caller falls back to normal search


# ── NL helper queries ─────────────────────────────────────────────────────────
def _query_top_in_subject(subject_fragment: str, top: bool) -> dict | None:
    conn = dm.get_db_connection()
    if not conn:
        return None
    cur = conn.cursor(dictionary=True)
    order = "DESC" if top else "ASC"
    cur.execute(f"""
        SELECT s.id, s.name, s.roll_no, AVG(sc.score) AS avg_score,
               sub.name AS subject
        FROM scores sc
        JOIN students s  ON sc.student_id = s.id
        JOIN subjects sub ON sc.subject_id = sub.id
        WHERE sub.name LIKE %s
        GROUP BY s.id, sub.id
        ORDER BY avg_score {order}
        LIMIT 1
    """, (f"%{subject_fragment}%",))
    row = cur.fetchone()
    cur.close(); conn.close()
    if not row:
        return None
    label = "top_subject" if top else "bottom_subject"
    return {
        "type": label,
        "subject": row["subject"],
        "student": {"id": row["id"], "name": row["name"], "roll_no": row["roll_no"]},
        "score": round(float(row["avg_score"]), 1),
    }


def _query_top_in_class(class_fragment: str) -> dict | None:
    conn = dm.get_db_connection()
    if not conn:
        return None
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT s.id, s.name, s.roll_no, AVG(sc.score) AS avg_score
        FROM scores sc
        JOIN students s ON sc.student_id = s.id
        JOIN classes  c ON s.class_id = c.id
        WHERE c.name LIKE %s
        GROUP BY s.id
        ORDER BY avg_score DESC
        LIMIT 1
    """, (f"%{class_fragment}%",))
    row = cur.fetchone()
    cur.close(); conn.close()
    if not row:
        return None
    return {
        "type": "top_class",
        "class": class_fragment,
        "student": {"id": row["id"], "name": row["name"], "roll_no": row["roll_no"]},
        "avg": round(float(row["avg_score"]), 1),
    }


def _query_class_avg(class_fragment: str) -> dict | None:
    conn = dm.get_db_connection()
    if not conn:
        return None
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT c.name AS class_name, AVG(sc.score) AS avg_score
        FROM scores sc
        JOIN students s ON sc.student_id = s.id
        JOIN classes  c ON s.class_id = c.id
        WHERE c.name LIKE %s
        GROUP BY c.id
        LIMIT 1
    """, (f"%{class_fragment}%",))
    row = cur.fetchone()
    cur.close(); conn.close()
    if not row:
        return None
    return {
        "type": "class_avg",
        "class": row["class_name"],
        "avg": round(float(row["avg_score"]), 1),
    }


def _query_list_class(class_fragment: str) -> dict | None:
    conn = dm.get_db_connection()
    if not conn:
        return None
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT s.id, s.name, s.roll_no
        FROM students s
        JOIN classes c ON s.class_id = c.id
        WHERE c.name LIKE %s
        LIMIT 20
    """, (f"%{class_fragment}%",))
    rows = cur.fetchall()
    cur.close(); conn.close()
    return {"type": "list_class", "class": class_fragment, "students": rows}


# ── Context-aware vault helpers ───────────────────────────────────────────────

def get_weak_subject(student_id: int) -> dict:
    """
    Identify the student's weakest subject from their score history.
    Returns:
        {
          "subject_name": str,
          "subject_id":   int | None,
          "avg_score":    float,
          "all_subjects": [(name, avg), ...]   # sorted worst→best
        }
    Returns {"error": reason} on failure.
    """
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {"error": "no_db"}
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT sub.subject_id, sub.subject_name,
                   AVG(sc.score) AS avg_score
            FROM scores sc
            JOIN subjects sub ON sc.subject_id = sub.subject_id
            WHERE sc.student_id = %s
            GROUP BY sub.subject_id
            ORDER BY avg_score ASC
        """, (student_id,))
        rows = cur.fetchall()
        cur.close(); conn.close()
    except Exception as e:
        return {"error": str(e)}

    if not rows:
        return {"error": "no_scores"}

    worst = rows[0]
    return {
        "subject_name": worst["subject_name"],
        "subject_id":   worst["subject_id"],
        "avg_score":    round(float(worst["avg_score"]), 1),
        "all_subjects": [
            (r["subject_name"], round(float(r["avg_score"]), 1))
            for r in rows
        ],
    }


def generate_learning_path(resources: list[dict], weak_subject: str,
                           student_avg: float = 0.0) -> str:
    """
    Produce a concise "Daily Learning Path" string from the top recommended
    resource titles.  Pure local logic — no external API needed.

    resources : list of vault resource dicts (title, resource_type, subject)
    weak_subject : name of the weakest subject
    student_avg  : student's average score in that subject (0-100)

    Returns a multi-line string like:
        📚 Daily Learning Path — Mathematics (avg 42%)
        Focus: Close the gap in Mathematics before your next exam.
        ① PDF  · "Chapter 3 — Algebra Basics"
        ② VID  · "Quadratic Equations Explained"
        ③ AI   · "Quick Summary: Trigonometry"
        💡 Tip: Start with the AI summary, then watch the lecture.
    """
    TYPE_LABEL = {"pdf": "PDF", "lecture": "VID", "summary": "AI ", "other": "DOC"}
    NUMBERS    = ["①", "②", "③", "④", "⑤"]

    if not resources:
        return (
            f"📚 Daily Learning Path — {weak_subject}\n"
            f"No vault resources found for {weak_subject} yet.\n"
            f"Ask your teacher to upload materials."
        )

    # Urgency line based on score
    if student_avg < 40:
        focus = f"⚠ Critical gap in {weak_subject} — prioritise these today."
    elif student_avg < 60:
        focus = f"Focus: Close the gap in {weak_subject} before your next exam."
    else:
        focus = f"Strengthen your {weak_subject} skills with these resources."

    lines = [
        f"📚 Daily Learning Path — {weak_subject}"
        + (f" (avg {student_avg:.0f}%)" if student_avg else ""),
        focus,
    ]

    for i, res in enumerate(resources[:5]):
        label = TYPE_LABEL.get(res.get("resource_type", "other"), "DOC")
        lines.append(f"{NUMBERS[i]} {label} · \"{res['title']}\"")

    # Smart tip: prefer AI summary first if present, else lecture, else PDF
    types_present = {r.get("resource_type") for r in resources}
    if "summary" in types_present:
        tip = "💡 Tip: Start with the AI summary for a quick overview."
    elif "lecture" in types_present:
        tip = "💡 Tip: Watch the lecture first, then read the PDF."
    else:
        tip = "💡 Tip: Read through the materials and take notes."
    lines.append(tip)

    return "\n".join(lines)


# ── Adaptive UI classifier ────────────────────────────────────────────────────

def classify_student(student_id: int) -> dict:
    """
    Classify into: "struggling" | "average" | "high_performer"

    Returns
    -------
    {
      "tier":           str,
      "avg_score":      float,
      "attendance":     float,   # 0-100
      "tip":            str,
      "grade_gap":      float,   # points to next grade boundary
      "next_grade":     str,
      "current_grade":  str,
    }
    """
    avg_score  = 0.0
    attendance = 75.0

    try:
        conn = dm.get_db_connection()
        if not conn:
            raise Exception("no_db")
        cur = conn.cursor()
        cur.execute("SELECT AVG(score) FROM scores WHERE student_id=%s",
                    (student_id,))
        row = cur.fetchone()
        if row and row[0] is not None:
            avg_score = float(row[0])
        cur.execute("SELECT COUNT(*) FROM attendance WHERE student_id=%s",
                    (student_id,))
        total = cur.fetchone()[0]
        if total:
            cur.execute(
                "SELECT COUNT(*) FROM attendance "
                "WHERE student_id=%s AND status='present'",
                (student_id,))
            present = cur.fetchone()[0]
            attendance = round(present / total * 100, 1)
        cur.close(); conn.close()
    except Exception:
        pass

    _GRADES = [(90,"A+"),(80,"A"),(70,"B"),(60,"C"),(50,"D"),(0,"F")]
    current_grade = "F"
    next_grade    = "F"
    grade_gap     = 0.0
    for i, (threshold, label) in enumerate(_GRADES):
        if avg_score >= threshold:
            current_grade = label
            if i > 0:
                next_grade = _GRADES[i - 1][1]
                grade_gap  = round(_GRADES[i - 1][0] - avg_score, 1)
            else:
                next_grade = label
                grade_gap  = 0.0
            break

    composite = avg_score * 0.7 + attendance * 0.3
    if composite < 50:
        tier = "struggling"
        tip  = (f"You're only {grade_gap:.0f}% away from grade {next_grade}! "
                f"Let's do a focused 10-minute session right now.")
    elif composite < 72:
        tier = "average"
        tip  = (f"Keep going! {grade_gap:.0f} more points gets you to grade {next_grade}.")
    else:
        tier = "high_performer"
        tip  = ("Outstanding! Check Peer Benchmarks and Competitive Prep "
                "resources to stay ahead.")

    return {
        "tier":           tier,
        "avg_score":      round(avg_score, 1),
        "attendance":     attendance,
        "tip":            tip,
        "grade_gap":      grade_gap,
        "next_grade":     next_grade,
        "current_grade":  current_grade,
    }

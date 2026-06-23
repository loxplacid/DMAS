"""
gamification.py
Skill Trees · Study Streaks · Achievement Badges · Avatar Evolution · Coin Economy
"""
import datetime
import core.data_manager as dm

# ── Constants ─────────────────────────────────────────────────────────────────
XP_PER_SCORE_POINT   = 2      # XP per academic score point
XP_ATTENDANCE_DAILY  = 10     # XP for each present day
XP_BOOK_RETURN       = 15     # XP for returning a library book on time
COIN_PER_100_XP      = 5      # coins awarded per 100 XP earned
STREAK_BONUS_XP      = 20     # bonus XP per streak day beyond 2

LEVELS = [
    (0,    "Novice",      "⚪"),
    (100,  "Apprentice",  "🟢"),
    (300,  "Scholar",     "🔵"),
    (600,  "Achiever",    "🟣"),
    (1000, "Expert",      "🟠"),
    (1500, "Master",      "🔴"),
    (2500, "Legend",      "⭐"),
]

BADGES = {
    "first_login":      {"label": "First Login",       "icon": "🚀", "xp": 20},
    "perfect_week":     {"label": "Perfect Week",      "icon": "📅", "xp": 50},
    "score_90":         {"label": "Score 90+",         "icon": "🎯", "xp": 40},
    "score_100":        {"label": "Century!",          "icon": "💯", "xp": 80},
    "streak_7":         {"label": "7-Day Streak",      "icon": "🔥", "xp": 60},
    "streak_30":        {"label": "30-Day Streak",     "icon": "🌟", "xp": 150},
    "bookworm":         {"label": "Bookworm",          "icon": "📚", "xp": 30},
    "top_class":        {"label": "Top of Class",      "icon": "🏆", "xp": 100},
    "all_subjects":     {"label": "All-Rounder",       "icon": "🎓", "xp": 70},
    "no_overdue":       {"label": "Responsible Reader","icon": "✅", "xp": 25},
}

SKILL_TREE = {
    "math":     {"label": "Mathematics",  "icon": "➕", "milestones": [60, 75, 90]},
    "science":  {"label": "Science",      "icon": "🔬", "milestones": [60, 75, 90]},
    "english":  {"label": "English",      "icon": "📝", "milestones": [60, 75, 90]},
    "history":  {"label": "History",      "icon": "📜", "milestones": [60, 75, 90]},
    "computer": {"label": "Computer",     "icon": "💻", "milestones": [60, 75, 90]},
}

AVATARS = [
    {"level": 0,    "name": "Seed",      "emoji": "🌱"},
    {"level": 100,  "name": "Sprout",    "emoji": "🌿"},
    {"level": 300,  "name": "Sapling",   "emoji": "🌳"},
    {"level": 600,  "name": "Scholar",   "emoji": "🎒"},
    {"level": 1000, "name": "Champion",  "emoji": "🏅"},
    {"level": 1500, "name": "Hero",      "emoji": "⚡"},
    {"level": 2500, "name": "Legend",    "emoji": "👑"},
]


# ── Table Setup ───────────────────────────────────────────────────────────────
def ensure_tables():
    conn = dm.get_db_connection()
    if not conn:
        return
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS student_gamification (
            student_id      INT PRIMARY KEY,
            xp              INT DEFAULT 0,
            coins           INT DEFAULT 0,
            streak_days     INT DEFAULT 0,
            last_active     DATE,
            badges          TEXT DEFAULT '',
            skill_progress  TEXT DEFAULT '{}',
            updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS gamification_log (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            student_id  INT NOT NULL,
            event_type  VARCHAR(50),
            detail      VARCHAR(200),
            xp_delta    INT DEFAULT 0,
            coin_delta  INT DEFAULT 0,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_sid (student_id)
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


# ── Internal helpers ──────────────────────────────────────────────────────────
def _get_or_create(student_id: int, cur) -> dict:
    cur.execute("SELECT * FROM student_gamification WHERE student_id=%s",
                (student_id,))
    row = cur.fetchone()
    if not row:
        cur.execute(
            "INSERT INTO student_gamification (student_id) VALUES (%s)",
            (student_id,)
        )
        return {"student_id": student_id, "xp": 0, "coins": 0,
                "streak_days": 0, "last_active": None,
                "badges": "", "skill_progress": "{}"}
    return row


def _log(cur, student_id, event_type, detail, xp_delta=0, coin_delta=0):
    cur.execute("""
        INSERT INTO gamification_log
          (student_id, event_type, detail, xp_delta, coin_delta)
        VALUES (%s,%s,%s,%s,%s)
    """, (student_id, event_type, detail, xp_delta, coin_delta))


def _award_xp(cur, row: dict, xp: int, coins: int,
               student_id: int, event: str, detail: str):
    new_xp    = row["xp"] + xp
    new_coins = row["coins"] + coins + (xp // 100) * COIN_PER_100_XP
    cur.execute("""
        UPDATE student_gamification
        SET xp=%s, coins=%s WHERE student_id=%s
    """, (new_xp, new_coins, student_id))
    _log(cur, student_id, event, detail, xp, coins)
    return new_xp, new_coins


def _parse_badges(badge_str: str) -> set:
    return set(b for b in badge_str.split(",") if b)


def _grant_badge(cur, row: dict, student_id: int, badge_key: str):
    badges = _parse_badges(row["badges"])
    if badge_key in badges:
        return False
    badges.add(badge_key)
    badge = BADGES[badge_key]
    cur.execute("UPDATE student_gamification SET badges=%s WHERE student_id=%s",
                ((",".join(badges)), student_id))
    _award_xp(cur, row, badge["xp"], 0, student_id, "badge", badge["label"])
    row["badges"] = ",".join(badges)
    row["xp"] += badge["xp"]
    return True


# ── Public API ────────────────────────────────────────────────────────────────
def get_profile(student_id: int) -> dict:
    """Return full gamification profile for a student."""
    ensure_tables()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {}
        cur = conn.cursor(dictionary=True)
        row = _get_or_create(student_id, cur)
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        return {"error": str(e)}

    xp = row["xp"]
    level_name, level_icon = LEVELS[0][1], LEVELS[0][2]
    next_xp = None
    for threshold, name, icon in LEVELS:
        if xp >= threshold:
            level_name, level_icon = name, icon
        else:
            next_xp = threshold
            break

    avatar = AVATARS[0]
    for av in AVATARS:
        if xp >= av["level"]:
            avatar = av

    import json
    try:
        skill_progress = json.loads(row["skill_progress"] or "{}")
    except Exception:
        skill_progress = {}

    return {
        "student_id":     student_id,
        "xp":             xp,
        "coins":          row["coins"],
        "streak_days":    row["streak_days"],
        "level_name":     level_name,
        "level_icon":     level_icon,
        "next_level_xp":  next_xp,
        "avatar":         avatar,
        "badges":         list(_parse_badges(row["badges"])),
        "skill_progress": skill_progress,
    }


def record_login(student_id: int) -> dict:
    """Call on every student login — updates streak, awards XP/badges."""
    ensure_tables()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {}
        cur = conn.cursor(dictionary=True)
        row = _get_or_create(student_id, cur)

        today = datetime.date.today()
        last  = row["last_active"]
        if isinstance(last, str):
            last = datetime.date.fromisoformat(last)

        if last is None:
            streak = 1
            _grant_badge(cur, row, student_id, "first_login")
        elif last == today:
            streak = row["streak_days"]
        elif last == today - datetime.timedelta(days=1):
            streak = row["streak_days"] + 1
        else:
            streak = 1

        bonus = STREAK_BONUS_XP * max(0, streak - 2)
        _award_xp(cur, row, 5 + bonus, 0, student_id, "login",
                  f"Daily login (streak {streak})")

        cur.execute("""
            UPDATE student_gamification
            SET streak_days=%s, last_active=%s WHERE student_id=%s
        """, (streak, today, student_id))

        if streak >= 7:
            _grant_badge(cur, row, student_id, "streak_7")
        if streak >= 30:
            _grant_badge(cur, row, student_id, "streak_30")

        conn.commit()
        cur.close()
        conn.close()
        return {"streak": streak, "bonus_xp": bonus}
    except Exception as e:
        return {"error": str(e)}


def sync_academic(student_id: int) -> dict:
    """Sync XP from scores table — call after score entry."""
    ensure_tables()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {}
        cur = conn.cursor(dictionary=True)
        row = _get_or_create(student_id, cur)

        cur.execute("""
            SELECT sub.name AS subject, AVG(sc.score) AS avg
            FROM scores sc
            JOIN subjects sub ON sc.subject_id = sub.id
            WHERE sc.student_id=%s
            GROUP BY sc.subject_id
        """, (student_id,))
        scores = cur.fetchall()

        import json
        try:
            skill_progress = json.loads(row["skill_progress"] or "{}")
        except Exception:
            skill_progress = {}

        total_xp = 0
        for s in scores:
            avg = float(s["avg"] or 0)
            key = s["subject"].lower().split()[0]
            skill_progress[key] = round(avg, 1)
            xp = int(avg * XP_PER_SCORE_POINT)
            total_xp += xp

        if total_xp:
            _award_xp(cur, row, total_xp, 0, student_id,
                      "academic_sync", f"Synced {len(scores)} subjects")

        cur.execute("""
            UPDATE student_gamification SET skill_progress=%s WHERE student_id=%s
        """, (json.dumps(skill_progress), student_id))

        # Badge checks
        cur.execute("SELECT MAX(score) AS mx FROM scores WHERE student_id=%s",
                    (student_id,))
        mx = (cur.fetchone() or {}).get("mx") or 0
        if mx >= 90:
            _grant_badge(cur, row, student_id, "score_90")
        if mx >= 100:
            _grant_badge(cur, row, student_id, "score_100")
        if len(scores) >= len(SKILL_TREE):
            _grant_badge(cur, row, student_id, "all_subjects")

        conn.commit()
        cur.close()
        conn.close()
        return {"xp_awarded": total_xp, "subjects": len(scores)}
    except Exception as e:
        return {"error": str(e)}


def sync_attendance(student_id: int) -> dict:
    """Sync XP from attendance — call after attendance update."""
    ensure_tables()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {}
        cur = conn.cursor(dictionary=True)
        row = _get_or_create(student_id, cur)

        cur.execute("""
            SELECT COUNT(*) AS present FROM attendance
            WHERE student_id=%s AND status='present'
        """, (student_id,))
        present = (cur.fetchone() or {}).get("present") or 0

        xp = present * XP_ATTENDANCE_DAILY
        _award_xp(cur, row, xp, 0, student_id,
                  "attendance_sync", f"{present} present days")

        # Perfect week badge: 7 consecutive present days
        cur.execute("""
            SELECT status FROM attendance
            WHERE student_id=%s ORDER BY date DESC LIMIT 7
        """, (student_id,))
        last7 = [r["status"] for r in cur.fetchall()]
        if len(last7) == 7 and all(s == "present" for s in last7):
            _grant_badge(cur, row, student_id, "perfect_week")

        conn.commit()
        cur.close()
        conn.close()
        return {"xp_awarded": xp, "present_days": present}
    except Exception as e:
        return {"error": str(e)}


def sync_library(student_id: int) -> dict:
    """Sync XP from library returns — call after book return."""
    ensure_tables()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {}
        cur = conn.cursor(dictionary=True)
        row = _get_or_create(student_id, cur)

        cur.execute("""
            SELECT COUNT(*) AS returned FROM library_issues
            WHERE student_id=%s AND return_date IS NOT NULL
              AND return_date <= due_date
        """, (student_id,))
        on_time = (cur.fetchone() or {}).get("returned") or 0

        xp = on_time * XP_BOOK_RETURN
        _award_xp(cur, row, xp, 0, student_id,
                  "library_sync", f"{on_time} on-time returns")

        if on_time >= 3:
            _grant_badge(cur, row, student_id, "bookworm")

        cur.execute("""
            SELECT COUNT(*) AS overdue FROM library_issues
            WHERE student_id=%s AND return_date IS NULL
              AND due_date < CURDATE()
        """, (student_id,))
        overdue = (cur.fetchone() or {}).get("overdue") or 0
        if overdue == 0 and on_time > 0:
            _grant_badge(cur, row, student_id, "no_overdue")

        conn.commit()
        cur.close()
        conn.close()
        return {"xp_awarded": xp, "on_time_returns": on_time}
    except Exception as e:
        return {"error": str(e)}


def get_leaderboard(class_id: int | None = None, limit: int = 10) -> list:
    """Return top students by XP, optionally filtered by class."""
    ensure_tables()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        if class_id:
            cur.execute("""
                SELECT g.student_id, g.xp, g.coins, g.streak_days, g.badges,
                       s.name, s.roll_no
                FROM student_gamification g
                JOIN students s ON g.student_id = s.id
                WHERE s.class_id=%s
                ORDER BY g.xp DESC LIMIT %s
            """, (class_id, limit))
        else:
            cur.execute("""
                SELECT g.student_id, g.xp, g.coins, g.streak_days, g.badges,
                       s.name, s.roll_no
                FROM student_gamification g
                JOIN students s ON g.student_id = s.id
                ORDER BY g.xp DESC LIMIT %s
            """, (limit,))
        rows = cur.fetchall()
        cur.close()
        conn.close()
        result = []
        for i, r in enumerate(rows, 1):
            avatar = AVATARS[0]
            for av in AVATARS:
                if r["xp"] >= av["level"]:
                    avatar = av
            result.append({
                "rank":        i,
                "student_id":  r["student_id"],
                "name":        r["name"],
                "roll_no":     r["roll_no"],
                "xp":          r["xp"],
                "coins":       r["coins"],
                "streak_days": r["streak_days"],
                "badge_count": len(_parse_badges(r["badges"])),
                "avatar":      avatar,
            })
        return result
    except Exception as e:
        return []


def get_activity_log(student_id: int, limit: int = 20) -> list:
    """Return recent gamification events for a student."""
    ensure_tables()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return []
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT event_type, detail, xp_delta, coin_delta, created_at
            FROM gamification_log
            WHERE student_id=%s ORDER BY created_at DESC LIMIT %s
        """, (student_id, limit))
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception:
        return []


def spend_coins(student_id: int, amount: int, reason: str) -> dict:
    """Deduct coins from a student's balance (coin shop)."""
    ensure_tables()
    try:
        conn = dm.get_db_connection()
        if not conn:
            return {"ok": False, "message": "No DB connection"}
        cur = conn.cursor(dictionary=True)
        row = _get_or_create(student_id, cur)
        if row["coins"] < amount:
            cur.close(); conn.close()
            return {"ok": False, "message": "Insufficient coins",
                    "balance": row["coins"]}
        new_coins = row["coins"] - amount
        cur.execute("UPDATE student_gamification SET coins=%s WHERE student_id=%s",
                    (new_coins, student_id))
        _log(cur, student_id, "spend_coins", reason, 0, -amount)
        conn.commit()
        cur.close()
        conn.close()
        return {"ok": True, "balance": new_coins}
    except Exception as e:
        return {"ok": False, "message": str(e)}

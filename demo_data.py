"""
demo_data.py  —  Inject / Remove comprehensive demo data for SDMAS.
Usage:
    python demo_data.py inject
    python demo_data.py remove
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "core"))

import data_manager as dm

# ── Tag prefix stamped on every demo username so removal is safe ──────────────
DEMO_TAG = "__demo__"

# ── Helpers ───────────────────────────────────────────────────────────────────
def _h(pw): return dm.hash_password(pw).decode()

def _exec(cur, sql, params=()):
    cur.execute(sql, params)

# ─────────────────────────────────────────────────────────────────────────────
# STEP 1 — Core entities: classes, subjects, teachers, students
# ─────────────────────────────────────────────────────────────────────────────
def _inject_core(cur):
    print("  [1/9] Core entities …")

    # ── Classes ───────────────────────────────────────────────────────────────
    class_names = ["Class 9", "Class 10", "Class 11", "Class 12"]
    class_ids = {}
    for name in class_names:
        cur.execute("SELECT id FROM classes WHERE name=%s", (name,))
        row = cur.fetchone()
        if row:
            class_ids[name] = row[0]
        else:
            cur.execute("INSERT INTO classes (name) VALUES (%s)", (name,))
            class_ids[name] = cur.lastrowid

    # ── Subjects ──────────────────────────────────────────────────────────────
    subjects_data = [
        ("Mathematics",      "MATH", "Core mathematics"),
        ("Physics",          "PHYS", "Physics fundamentals"),
        ("Chemistry",        "CHEM", "Chemical principles"),
        ("Computer Science", "CS",   "Programming & algorithms"),
        ("English",          "ENG",  "Language & literature"),
        ("Biology",          "BIO",  "Life sciences"),
        ("History",          "HIST", "World history"),
    ]
    subject_ids = {}
    for name, code, desc in subjects_data:
        cur.execute("SELECT id FROM subjects WHERE code=%s", (code,))
        row = cur.fetchone()
        if row:
            subject_ids[name] = row[0]
        else:
            cur.execute(
                "INSERT INTO subjects (name, code, description) VALUES (%s,%s,%s)",
                (name, code, desc)
            )
            subject_ids[name] = cur.lastrowid

    # ── Teachers (5 demo teachers) ────────────────────────────────────────────
    teachers_data = [
        ("Ms. Priya Sharma",   "pass_t002", "priya.sharma@school.edu"),
        ("Mr. Rajan Mehta",    "pass_t003", "rajan.mehta@school.edu"),
        ("Ms. Anita Verma",    "pass_t004", "anita.verma@school.edu"),
        ("Mr. Suresh Kumar",   "pass_t005", "suresh.kumar@school.edu"),
        ("Ms. Kavita Nair",    "pass_t006", "kavita.nair@school.edu"),
    ]
    teacher_ids = {}   # name → teachers.id
    for name, pw, email in teachers_data:
        uname = DEMO_TAG + name
        cur.execute("SELECT id FROM users WHERE username=%s", (uname,))
        if cur.fetchone():
            cur.execute(
                "SELECT t.id FROM teachers t JOIN users u ON t.user_id=u.id WHERE u.username=%s",
                (uname,)
            )
            teacher_ids[name] = cur.fetchone()[0]
            continue
        cur.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (%s,%s,'teacher')",
            (uname, _h(pw))
        )
        uid = cur.lastrowid
        cur.execute(
            "INSERT INTO teachers (user_id, name, email) VALUES (%s,%s,%s)",
            (uid, name, email)
        )
        teacher_ids[name] = cur.lastrowid

    # ── Students (12 demo students across 4 classes) ──────────────────────────
    students_raw = [
        # (name, roll, password, class_name)
        ("Aarav Singh",     "C9-D01",  "C9-D01",  "Class 9"),
        ("Diya Patel",      "C9-D02",  "C9-D02",  "Class 9"),
        ("Rohan Gupta",     "C9-D03",  "C9-D03",  "Class 9"),
        ("Sneha Reddy",     "C10-D01", "C10-D01", "Class 10"),
        ("Arjun Nair",      "C10-D02", "C10-D02", "Class 10"),
        ("Pooja Iyer",      "C10-D03", "C10-D03", "Class 10"),
        ("Karan Malhotra",  "C11-D01", "C11-D01", "Class 11"),
        ("Meera Joshi",     "C11-D02", "C11-D02", "Class 11"),
        ("Vikram Rao",      "C11-D03", "C11-D03", "Class 11"),
        ("Ananya Sharma",   "C12-D01", "C12-D01", "Class 12"),
        ("Rahul Verma",     "C12-D02", "C12-D02", "Class 12"),
        ("Priya Kapoor",    "C12-D03", "C12-D03", "Class 12"),
    ]
    student_ids = {}   # roll → students.id
    for name, roll, pw, cls in students_raw:
        uname = DEMO_TAG + name
        cur.execute("SELECT id FROM users WHERE username=%s", (uname,))
        if cur.fetchone():
            cur.execute("SELECT id FROM students WHERE roll_no=%s", (roll,))
            row = cur.fetchone()
            if row:
                student_ids[roll] = row[0]
            continue
        cur.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (%s,%s,'student')",
            (uname, _h(pw))
        )
        uid = cur.lastrowid
        cur.execute(
            "INSERT INTO students (user_id, name, roll_no, class_id) VALUES (%s,%s,%s,%s)",
            (uid, name, roll, class_ids[cls])
        )
        student_ids[roll] = cur.lastrowid

    # ── class_subjects links ──────────────────────────────────────────────────
    # Assign David Lee (teacher_id=1, the default login teacher) to ALL classes
    # for ALL subjects so his dashboard shows real data.
    # Demo teachers fill remaining slots.
    cur.execute("SELECT id FROM teachers WHERE name='Mr. David Lee' LIMIT 1")
    row = cur.fetchone()
    david_id = row[0] if row else None

    teacher_list = list(teacher_ids.values())
    for ci, cname in enumerate(class_names):
        cid = class_ids[cname]
        for si, sname in enumerate(subjects_data):
            sid = subject_ids[sname[0]]
            # David Lee gets every subject in every class
            tid = david_id if david_id else teacher_list[(ci + si) % len(teacher_list)]
            cur.execute(
                "INSERT INTO class_subjects (class_id, subject_id, teacher_id) "
                "VALUES (%s,%s,%s) "
                "ON DUPLICATE KEY UPDATE teacher_id=VALUES(teacher_id)",
                (cid, sid, tid)
            )

    print("     classes:", len(class_ids),
          " subjects:", len(subject_ids),
          " teachers:", len(teacher_ids),
          " students:", len(student_ids))
    return class_ids, subject_ids, teacher_ids, student_ids


# ─────────────────────────────────────────────────────────────────────────────
# STEP 2 — Exams, Scores, Attendance
# ─────────────────────────────────────────────────────────────────────────────
def _inject_academic(cur, class_ids, subject_ids, student_ids):
    print("  [2/9] Exams, scores, attendance …")
    import datetime, random
    random.seed(42)

    exam_types  = ["Unit Test 1", "Midterm", "Unit Test 2", "Final Exam"]
    base_date   = datetime.date(2025, 4, 1)
    exam_ids    = {}   # (class_name, subject_name, exam_name) → exam_id

    # ── Exams ─────────────────────────────────────────────────────────────────
    for ci, cname in enumerate(["Class 9","Class 10","Class 11","Class 12"]):
        cid = class_ids[cname]
        for si, sname in enumerate(subject_ids):
            sid = subject_ids[sname]
            for ei, ename in enumerate(exam_types):
                edate = base_date + datetime.timedelta(days=ci*7 + si + ei*30)
                cur.execute(
                    "INSERT INTO exams (class_id, subject_id, exam_name, exam_date) "
                    "VALUES (%s,%s,%s,%s)",
                    (cid, sid, ename, edate)
                )
                exam_ids[(cname, sname, ename)] = cur.lastrowid

    # ── Scores ────────────────────────────────────────────────────────────────
    # Fetch ALL students (includes pre-existing Alice, Placid, etc.)
    cur.execute("SELECT id, class_id FROM students")
    all_students = cur.fetchall()   # [(student_id, class_id), ...]

    cur.execute("SELECT id, name FROM classes")
    cid_to_name = {row[0]: row[1] for row in cur.fetchall()}

    score_count = 0
    for (stud_id, stud_class_id) in all_students:
        cname = cid_to_name.get(stud_class_id, "")
        for sname in subject_ids:
            for ename in exam_types:
                key = (cname, sname, ename)
                if key not in exam_ids:
                    continue
                eid   = exam_ids[key]
                score = round(random.uniform(45, 98), 1)
                cur.execute(
                    "INSERT IGNORE INTO scores (student_id, exam_id, score, max_score) "
                    "VALUES (%s,%s,%s,100)",
                    (stud_id, eid, score)
                )
                score_count += 1

    # ── Attendance (last 60 school days) ──────────────────────────────────────
    att_count = 0
    today = datetime.date.today()
    school_days = []
    d = today - datetime.timedelta(days=90)
    while d <= today:
        if d.weekday() < 5:
            school_days.append(d)
        d += datetime.timedelta(days=1)
    school_days = school_days[-60:]

    statuses = ["present"]*8 + ["absent"] + ["late"]
    for (stud_id, _) in all_students:
        for day in school_days:
            status = random.choice(statuses)
            cur.execute(
                "INSERT IGNORE INTO attendance (student_id, date, status) "
                "VALUES (%s,%s,%s)",
                (stud_id, day, status)
            )
            att_count += 1

    print(f"     exams: {len(exam_ids)}  scores: {score_count}  attendance rows: {att_count}")
    return exam_ids


def _remove_academic(cur, student_ids):
    print("  [2/9] Removing exams, scores, attendance …")
    # scores & attendance already deleted in _remove_core via student cascade
    # remove exams created for demo classes
    for cname in ["Class 9","Class 10","Class 11","Class 12"]:
        cur.execute(
            "DELETE e FROM exams e "
            "JOIN classes c ON e.class_id=c.id WHERE c.name=%s",
            (cname,)
        )


# ─────────────────────────────────────────────────────────────────────────────
# REMOVE helpers
# ─────────────────────────────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────
# STEP 3 — Fee structure, fee payments, library books & issues
# ─────────────────────────────────────────────────────────────────────────────
def _inject_fees_library(cur, class_ids, student_ids):
    print("  [3/9] Fees & library …")
    import datetime, random
    random.seed(7)

    # ── Fee structure (one term per class) ────────────────────────────────────
    terms = [("Term 1", 15000, "2025-06-30"),
             ("Term 2", 15000, "2025-11-30")]
    for cname, cid in class_ids.items():
        for term, amount, due in terms:
            cur.execute(
                "INSERT INTO fee_structure (class_id, amount, term, due_date) "
                "VALUES (%s,%s,%s,%s)",
                (cid, amount, term, due)
            )

    # ── Fee payments (most students paid Term 1; some pending) ───────────────
    # Fetch ALL students so Alice/Placid also get fee records
    cur.execute("SELECT id FROM students")
    all_sids = [r[0] for r in cur.fetchall()]
    pay_count = 0
    modes = ["cash", "online", "cheque", "card"]
    for i, sid in enumerate(all_sids):
        if i % 4 == 3:
            continue
        cur.execute(
            "INSERT INTO fee_payments "
            "(student_id, amount, payment_date, payment_mode, transaction_id, status) "
            "VALUES (%s,15000,NOW(),%s,%s,'completed')",
            (sid, random.choice(modes), f"TXN-DEMO-{1000+i}")
        )
        pay_count += 1

    # ── Library books ─────────────────────────────────────────────────────────
    books = [
        ("978-0-13-468599-1", "Clean Code",                  "Robert C. Martin",  5),
        ("978-0-13-235088-4", "The Pragmatic Programmer",    "Hunt & Thomas",     3),
        ("978-0-06-112008-4", "To Kill a Mockingbird",       "Harper Lee",        4),
        ("978-0-7432-7356-5", "The Great Gatsby",            "F. Scott Fitzgerald",3),
        ("978-0-19-953556-9", "Oxford Mathematics Grade 10", "Oxford Press",      6),
        ("978-0-07-340743-2", "Concepts of Physics Vol 1",   "H.C. Verma",        8),
        ("978-0-07-340744-9", "Concepts of Physics Vol 2",   "H.C. Verma",        8),
        ("978-81-203-4874-2", "Organic Chemistry",           "Morrison & Boyd",   4),
        ("978-0-13-110362-7", "The C Programming Language",  "Kernighan & Ritchie",3),
        ("978-0-13-597444-5", "Introduction to Algorithms",  "CLRS",              2),
    ]
    book_ids = []
    for isbn, title, author, qty in books:
        cur.execute(
            "INSERT IGNORE INTO library_books (isbn, title, author, quantity, available) "
            "VALUES (%s,%s,%s,%s,%s)",
            (isbn, title, author, qty, qty)
        )
        cur.execute("SELECT id FROM library_books WHERE isbn=%s", (isbn,))
        book_ids.append(cur.fetchone()[0])

    # ── Library issues (some returned, some still out) ────────────────────────
    issue_count = 0
    today = datetime.date.today()
    cur.execute("SELECT id FROM students")
    all_sids_lib = [r[0] for r in cur.fetchall()]
    for i, sid in enumerate(all_sids_lib):
        bid = book_ids[i % len(book_ids)]
        due = today - datetime.timedelta(days=random.randint(-14, 14))
        if i % 3 == 0:          # returned on time
            ret = due - datetime.timedelta(days=random.randint(1, 3))
            cur.execute(
                "INSERT INTO library_issues "
                "(student_id, book_id, issue_date, due_date, return_date, status, fine) "
                "VALUES (%s,%s,DATE_SUB(%s, INTERVAL 14 DAY),%s,%s,'returned',0)",
                (sid, bid, due, due, ret)
            )
        elif i % 3 == 1:        # overdue
            overdue_due = today - datetime.timedelta(days=random.randint(5, 20))
            fine = random.randint(1, 4) * 5
            cur.execute(
                "INSERT INTO library_issues "
                "(student_id, book_id, issue_date, due_date, status, fine) "
                "VALUES (%s,%s,DATE_SUB(%s, INTERVAL 21 DAY),%s,'overdue',%s)",
                (sid, bid, overdue_due, overdue_due, fine)
            )
            cur.execute(
                "UPDATE library_books SET available=GREATEST(0,available-1) WHERE id=%s",
                (bid,)
            )
        else:                   # currently issued
            cur.execute(
                "INSERT INTO library_issues "
                "(student_id, book_id, issue_date, due_date, status, fine) "
                "VALUES (%s,%s,DATE_SUB(NOW(), INTERVAL 5 DAY),%s,'issued',0)",
                (sid, bid, today + datetime.timedelta(days=9))
            )
            cur.execute(
                "UPDATE library_books SET available=GREATEST(0,available-1) WHERE id=%s",
                (bid,)
            )
        issue_count += 1

    print(f"     fee_structure rows: {len(class_ids)*2}  payments: {pay_count}  "
          f"books: {len(book_ids)}  issues: {issue_count}")
    return book_ids


def _remove_fees_library(cur):
    print("  [3/9] Removing fees & library …")
    # fee_payments already removed via student cascade in _remove_core
    # fee_structure: remove for demo classes
    for cname in ["Class 9","Class 10","Class 11","Class 12"]:
        cur.execute(
            "DELETE fs FROM fee_structure fs "
            "JOIN classes c ON fs.class_id=c.id WHERE c.name=%s", (cname,)
        )
    # library issues already removed via student cascade
    # remove demo books by ISBN prefix
    demo_isbns = [
        "978-0-13-468599-1","978-0-13-235088-4","978-0-06-112008-4",
        "978-0-7432-7356-5","978-0-19-953556-9","978-0-07-340743-2",
        "978-0-07-340744-9","978-81-203-4874-2","978-0-13-110362-7",
        "978-0-13-597444-5",
    ]
    for isbn in demo_isbns:
        cur.execute("DELETE FROM library_books WHERE isbn=%s", (isbn,))


# ─────────────────────────────────────────────────────────────────────────────
# STEP 4 — Assignments, submissions, doubts
# ─────────────────────────────────────────────────────────────────────────────
def _inject_assignments_doubts(cur, class_ids, subject_ids, teacher_ids, student_ids):
    print("  [4/9] Assignments, submissions, doubts …")
    import datetime, random
    random.seed(13)
    dm.ensure_assignment_tables()
    dm.ensure_doubt_table()

    today = datetime.date.today()
    subj_list   = list(subject_ids.items())   # [(name, id), ...]
    teacher_list= list(teacher_ids.values())

    # ── Assignments (3 per class) ─────────────────────────────────────────────
    assignment_ids = []   # (assignment_id, class_id)
    titles = [
        "Chapter Summary", "Problem Set", "Lab Report",
        "Essay Writing",   "Project Work", "Revision Sheet",
    ]
    for ci, (cname, cid) in enumerate(class_ids.items()):
        for j in range(3):
            sname, sid = subj_list[(ci + j) % len(subj_list)]
            tid = teacher_list[(ci + j) % len(teacher_list)]
            due = today + datetime.timedelta(days=random.randint(3, 21))
            cur.execute(
                "INSERT INTO assignments "
                "(title, description, subject_id, class_id, teacher_id, due_date) "
                "VALUES (%s,%s,%s,%s,%s,%s)",
                (
                    f"{titles[(ci+j)%len(titles)]} — {sname}",
                    f"Complete the {titles[(ci+j)%len(titles)].lower()} for {sname}.",
                    sid, cid, tid,
                    datetime.datetime.combine(due, datetime.time(23, 59))
                )
            )
            assignment_ids.append((cur.lastrowid, cid))

    # ── Submissions ───────────────────────────────────────────────────────────────
    # Fetch all students with their class_id for submission matching
    cur.execute("SELECT id, class_id FROM students")
    all_students_sub = cur.fetchall()   # [(student_id, class_id)]
    statuses = ["not_started","drafting","under_review","completed"]
    sub_count = 0
    for (stud_id, stud_class_id) in all_students_sub:
        for aid, acid in assignment_ids:
            if acid != stud_class_id:
                continue
            status = random.choice(statuses)
            grade = round(random.uniform(60, 100), 1) if status == "completed" else None
            cur.execute(
                "INSERT IGNORE INTO submissions "
                "(assignment_id, student_id, status, submitted_at, grade, feedback) "
                "VALUES (%s,%s,%s,%s,%s,%s)",
                (aid, stud_id, status,
                 datetime.datetime.now() if status in ("under_review","completed") else None,
                 grade,
                 "Good work!" if grade and grade >= 80 else ("Needs improvement." if grade else None))
            )
            sub_count += 1

    # ── Doubts (2–3 per student) ──────────────────────────────────────────────────
    doubt_questions = [
        "How do I solve quadratic equations by completing the square?",
        "What is the difference between speed and velocity?",
        "Explain the concept of electronegativity.",
        "How does recursion work in Python?",
        "What are the themes in To Kill a Mockingbird?",
        "How do I balance chemical equations?",
        "What is Newton's third law with examples?",
        "Explain the water cycle in detail.",
        "How do I write a for loop in Python?",
        "What is the difference between mitosis and meiosis?",
    ]
    priorities = ["High", "Medium", "Low"]
    doubt_count = 0
    cur.execute("SELECT id FROM students")
    all_sids_doubt = [r[0] for r in cur.fetchall()]
    for i, stud_id in enumerate(all_sids_doubt):
        sname, _ = subj_list[i % len(subj_list)]
        for j in range(random.randint(2, 3)):
            q = doubt_questions[(i + j) % len(doubt_questions)]
            p = priorities[(i + j) % 3]
            cur.execute(
                "INSERT INTO doubts (student_id, subject, question, priority, resolved) "
                "VALUES (%s,%s,%s,%s,%s)",
                (stud_id, sname, q, p, int(j == 0))
            )
            doubt_count += 1

    print(f"     assignments: {len(assignment_ids)}  submissions: {sub_count}  doubts: {doubt_count}")


def _remove_assignments_doubts(cur):
    print("  [4/9] Removing assignments, submissions, doubts …")
    # submissions & doubts already removed via student cascade in _remove_core
    # remove assignments for demo classes
    for cname in ["Class 9","Class 10","Class 11","Class 12"]:
        cur.execute(
            "DELETE a FROM assignments a "
            "JOIN classes c ON a.class_id=c.id WHERE c.name=%s", (cname,)
        )


# ─────────────────────────────────────────────────────────────────────────────
# REMOVE helpers
# ─────────────────────────────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────
# STEP 5 — Question papers, exam schedule, content files, timetable prefs
# ─────────────────────────────────────────────────────────────────────────────
def _inject_papers_schedule_content(cur, class_ids, subject_ids, teacher_ids, student_ids):
    print("  [5/9] Question papers, exam schedule, content files, timetable prefs …")
    import datetime, random
    random.seed(99)
    dm.ensure_papers_table()

    subj_list   = list(subject_ids.items())
    teacher_list= list(teacher_ids.values())

    # ── Question papers (2 per subject) ──────────────────────────────────────
    paper_count = 0
    for i, (sname, sid) in enumerate(subj_list):
        for year in [2023, 2024]:
            for etype in ["Board", "Midterm"]:
                cur.execute(
                    "INSERT INTO question_papers "
                    "(title, subject, year, exam_type, file_path) "
                    "VALUES (%s,%s,%s,%s,%s)",
                    (
                        f"{sname} {etype} {year}",
                        sname, year, etype,
                        f"assets/papers/{sname.lower().replace(' ','_')}_{etype.lower()}_{year}.pdf"
                    )
                )
                paper_count += 1

    # ── Exam schedule (one exam per subject per class) ────────────────────────
    sched_count = 0
    base = datetime.date.today() + datetime.timedelta(days=30)
    time_slots = ["09:00-11:00", "11:30-13:30", "14:00-16:00"]
    exam_types = ["midterm", "final", "unit_test", "practical"]
    for ci, (cname, cid) in enumerate(class_ids.items()):
        for si, (sname, sid) in enumerate(subj_list):
            edate = base + datetime.timedelta(days=ci * 5 + si)
            # skip weekends
            while edate.weekday() >= 5:
                edate += datetime.timedelta(days=1)
            tid = teacher_list[(ci + si) % len(teacher_list)]
            cur.execute(
                "INSERT INTO exam_schedule "
                "(subject_id, class_id, date, time_slot, teacher_id, exam_type, duration, max_marks) "
                "VALUES (%s,%s,%s,%s,%s,%s,120,100)",
                (sid, cid, edate, time_slots[si % 3], tid,
                 exam_types[(ci + si) % 4])
            )
            sched_count += 1

    # ── Content files (2 per subject) ─────────────────────────────────────────
    # Fetch any real uploader id (admin user)
    cur.execute("SELECT id FROM users WHERE role='admin' LIMIT 1")
    row = cur.fetchone()
    uploader_id = row[0] if row else None

    content_count = 0
    file_types = ["pdf", "pptx", "docx"]
    for ci, (cname, cid) in enumerate(class_ids.items()):
        for si, (sname, sid) in enumerate(subj_list[:4]):   # 4 subjects per class
            for fi, ftype in enumerate(file_types[:2]):
                fname = f"{sname.lower().replace(' ','_')}_notes_ch{fi+1}.{ftype}"
                s3key = f"demo/{cname.replace(' ','')}/{fname}"
                try:
                    cur.execute(
                        "INSERT INTO content_files "
                        "(subject_id, class_id, uploader_id, title, filename, "
                        " s3_key, file_url, filetype, filesize_kb, backend) "
                        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'local')",
                        (sid, cid, uploader_id,
                         f"{sname} Notes Ch {fi+1}", fname,
                         s3key, f"http://localhost/files/{s3key}",
                         ftype, random.randint(200, 2000))
                    )
                    content_count += 1
                except Exception:
                    pass   # table may not exist yet

    # ── Timetable prefs (one per student) ──────────────────────────────────────
    pref_count = 0
    start_hours = [16, 17, 18]
    period_opts = [40, 45, 50]
    break_opts  = [10, 15]
    cur.execute("SELECT id FROM students")
    all_sids_pref = [r[0] for r in cur.fetchall()]
    for i, stud_id in enumerate(all_sids_pref):
        cur.execute(
            "INSERT INTO timetable_prefs "
            "(student_id, start_hour, start_minute, period_mins, break_mins) "
            "VALUES (%s,%s,0,%s,%s) "
            "ON DUPLICATE KEY UPDATE start_hour=VALUES(start_hour)",
            (stud_id,
             start_hours[i % 3],
             period_opts[i % 3],
             break_opts[i % 2])
        )
        pref_count += 1

    print(f"     papers: {paper_count}  exam_schedule: {sched_count}  "
          f"content_files: {content_count}  timetable_prefs: {pref_count}")


def _remove_papers_schedule_content(cur, student_ids):
    print("  [5/9] Removing papers, schedule, content, timetable prefs …")
    # timetable_prefs removed via student cascade in _remove_core
    # question papers: remove by demo subjects
    for sname in ["Mathematics","Physics","Chemistry","Computer Science",
                  "English","Biology","History"]:
        cur.execute("DELETE FROM question_papers WHERE subject=%s", (sname,))
    # exam_schedule: remove for demo classes
    for cname in ["Class 9","Class 10","Class 11","Class 12"]:
        cur.execute(
            "DELETE es FROM exam_schedule es "
            "JOIN classes c ON es.class_id=c.id WHERE c.name=%s", (cname,)
        )
    # content_files: remove for demo classes
    for cname in ["Class 9","Class 10","Class 11","Class 12"]:
        try:
            cur.execute(
                "DELETE cf FROM content_files cf "
                "JOIN classes c ON cf.class_id=c.id WHERE c.name=%s", (cname,)
            )
        except Exception:
            pass


# ─────────────────────────────────────────────────────────────────────────────
# REMOVE helpers
# ─────────────────────────────────────────────────────────────────────────────
# ─────────────────────────────────────────────────────────────────────────────
# STEP 6 — Gamification, home teachers, notification log, parent links
# ─────────────────────────────────────────────────────────────────────────────
def _inject_gamification_misc(cur, class_ids, teacher_ids, student_ids):
    print("  [6/9] Gamification, home teachers, notifications, parent links …")
    import random, json
    random.seed(21)

    # ── Gamification tables ─────────────────────────────────────────────────────
    try:
        from utils import gamification as gm
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "utils"))
    except Exception:
        pass

    # ensure tables exist
    cur.execute("""
        CREATE TABLE IF NOT EXISTS student_gamification (
            student_id     INT PRIMARY KEY,
            xp             INT DEFAULT 0,
            coins          INT DEFAULT 0,
            streak_days    INT DEFAULT 0,
            last_active    DATE,
            badges         TEXT,
            skill_progress TEXT,
            updated_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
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

    badge_pool = ["first_login","score_90","bookworm","perfect_week","streak_7"]
    skill_keys = ["mathematics","physics","chemistry","computer","english"]
    gam_count = 0
    log_count = 0
    cur.execute("SELECT id FROM students")
    all_sids_gam = [r[0] for r in cur.fetchall()]
    for i, stud_id in enumerate(all_sids_gam):
        xp     = random.randint(120, 2400)
        coins  = xp // 20
        streak = random.randint(1, 30)
        badges = ",".join(random.sample(badge_pool, k=random.randint(1, 3)))
        skill_progress = json.dumps({
            k: round(random.uniform(50, 98), 1) for k in skill_keys
        })
        cur.execute(
            "INSERT INTO student_gamification "
            "(student_id, xp, coins, streak_days, last_active, badges, skill_progress) "
            "VALUES (%s,%s,%s,%s,CURDATE(),%s,%s) "
            "ON DUPLICATE KEY UPDATE xp=VALUES(xp)",
            (stud_id, xp, coins, streak, badges, skill_progress)
        )
        gam_count += 1
        # 3 log entries per student
        for ev, detail, xpd in [
            ("login",         f"Daily login (streak {streak})", 5),
            ("academic_sync", "Synced 5 subjects",              xp // 3),
            ("badge",         "Score 90+",                      40),
        ]:
            cur.execute(
                "INSERT INTO gamification_log "
                "(student_id, event_type, detail, xp_delta, coin_delta) "
                "VALUES (%s,%s,%s,%s,0)",
                (stud_id, ev, detail, xpd)
            )
            log_count += 1

    # ── Home teachers ─────────────────────────────────────────────────────
    # David Lee is home teacher for all 4 classes
    cur.execute("SELECT id FROM teachers WHERE name='Mr. David Lee' LIMIT 1")
    row = cur.fetchone()
    david_id = row[0] if row else list(teacher_ids.values())[0]

    ht_count = 0
    for ci, (cname, cid) in enumerate(class_ids.items()):
        cur.execute(
            "CREATE TABLE IF NOT EXISTS home_teachers ("
            "id INT AUTO_INCREMENT PRIMARY KEY,"
            "class_id INT NOT NULL, teacher_id INT NOT NULL,"
            "assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,"
            "UNIQUE (class_id, teacher_id))"
        )
        cur.execute(
            "INSERT IGNORE INTO home_teachers (class_id, teacher_id) VALUES (%s,%s)",
            (cid, david_id)
        )
        ht_count += 1

    # ── Notification log (2 per student) ───────────────────────────────────────
    notif_msgs = [
        ("Attendance Alert",  "You were marked absent today."),
        ("Fee Reminder",      "Term 2 fee is due on 30 Nov."),
        ("Assignment Due",    "Problem Set is due in 3 days."),
        ("Exam Schedule",     "Midterm exams start next week."),
        ("Library Reminder",  "Your book is due for return tomorrow."),
    ]
    notif_count = 0
    cur.execute("SELECT id, user_id FROM students")
    all_studs_notif = cur.fetchall()
    for i, (stud_id, uid) in enumerate(all_studs_notif):
        for j in range(2):
            title, msg = notif_msgs[(i + j) % len(notif_msgs)]
            try:
                cur.execute(
                    "INSERT INTO notification_log (user_id, title, message, channels) "
                    "VALUES (%s,%s,%s,'email')",
                    (uid, title, msg)
                )
                notif_count += 1
            except Exception:
                pass

    # parent_student_link: users table has no 'parent' role allowed by CHECK constraint
    # so we link existing student users as demo parent references instead
    parent_count = 0
    cur.execute("SELECT id FROM students")
    student_list = [r[0] for r in cur.fetchall()]
    for pi in range(0, len(student_list) - 1, 3):
        # link student[pi] as a "parent" watching student[pi+1] (sibling scenario)
        try:
            cur.execute(
                "INSERT IGNORE INTO parent_student_link "
                "(parent_id, student_id, relationship) VALUES (%s,%s,'guardian')",
                (student_list[pi], student_list[pi + 1])
            )
            parent_count += 1
        except Exception:
            pass

    print(f"     gamification: {gam_count}  log: {log_count}  home_teachers: {ht_count}  "
          f"notifications: {notif_count}  parents: {parent_count}")


def _remove_gamification_misc(cur):
    print("  [6/9] Removing gamification, home teachers, notifications, parents …")
    # gamification already removed via student cascade in _remove_core
    # home_teachers: remove for demo classes
    for cname in ["Class 9","Class 10","Class 11","Class 12"]:
        try:
            cur.execute(
                "DELETE ht FROM home_teachers ht "
                "JOIN classes c ON ht.class_id=c.id WHERE c.name=%s", (cname,)
            )
        except Exception:
            pass
    # notification_log: remove for demo users
    cur.execute(
        "DELETE nl FROM notification_log nl "
        "JOIN users u ON nl.user_id=u.id WHERE u.username LIKE %s",
        (DEMO_TAG + "%",)
    )
    # parent_student_link: remove demo guardian links (no separate parent users were created)
    try:
        cur.execute("DELETE FROM parent_student_link WHERE relationship='guardian'")
    except Exception:
        pass


# ─────────────────────────────────────────────────────────────────────────────
# REMOVE helpers
# ─────────────────────────────────────────────────────────────────────────────
def _remove_core(cur):
    print("  [1/9] Removing core entities …")
    # students
    cur.execute(
        "SELECT s.id, s.user_id FROM students s "
        "JOIN users u ON s.user_id=u.id WHERE u.username LIKE %s",
        (DEMO_TAG + "%",)
    )
    for sid, uid in cur.fetchall():
        for tbl, col in [
            ("scores","student_id"), ("attendance","student_id"),
            ("fee_payments","student_id"), ("library_issues","student_id"),
            ("student_gamification","student_id"), ("gamification_log","student_id"),
            ("submissions","student_id"), ("doubts","student_id"),
            ("timetable_prefs","student_id"),
        ]:
            try: cur.execute(f"DELETE FROM {tbl} WHERE {col}=%s", (sid,))
            except Exception: pass
        cur.execute("DELETE FROM students WHERE id=%s", (sid,))
        cur.execute("DELETE FROM users WHERE id=%s", (uid,))

    # teachers
    cur.execute(
        "SELECT t.id, t.user_id FROM teachers t "
        "JOIN users u ON t.user_id=u.id WHERE u.username LIKE %s",
        (DEMO_TAG + "%",)
    )
    for tid, uid in cur.fetchall():
        try: cur.execute("DELETE FROM class_subjects WHERE teacher_id=%s", (tid,))
        except Exception: pass
        try: cur.execute("DELETE FROM home_teachers WHERE teacher_id=%s", (tid,))
        except Exception: pass
        cur.execute("DELETE FROM teachers WHERE id=%s", (tid,))
        cur.execute("DELETE FROM users WHERE id=%s", (uid,))


# ─────────────────────────────────────────────────────────────────────────────
# ENTRY POINTS (stubs — filled in subsequent steps)
# ─────────────────────────────────────────────────────────────────────────────
def inject():
    conn = dm.get_db_connection()
    if not conn:
        print("ERROR: cannot connect to DB"); return
    cur = conn.cursor()
    try:
        print(">> Injecting demo data ...")
        class_ids, subject_ids, teacher_ids, student_ids = _inject_core(cur)
        conn.commit()
        _inject_academic(cur, class_ids, subject_ids, student_ids)
        conn.commit()
        _inject_fees_library(cur, class_ids, student_ids)
        conn.commit()
        _inject_assignments_doubts(cur, class_ids, subject_ids, teacher_ids, student_ids)
        conn.commit()
        _inject_papers_schedule_content(cur, class_ids, subject_ids, teacher_ids, student_ids)
        conn.commit()
        _inject_gamification_misc(cur, class_ids, teacher_ids, student_ids)
        conn.commit()
        print("\n[OK] All demo data injected successfully.")
        print("   Student logins: roll_no = username = password  (e.g. C10-D01 / C10-D01)")
        print("   Teacher logins: __demo__<name> / pass_t00X")
    except Exception as e:
        conn.rollback(); print(f"ERROR: {e}"); raise
    finally:
        cur.close(); conn.close()


def remove():
    conn = dm.get_db_connection()
    if not conn:
        print("ERROR: cannot connect to DB"); return
    cur = conn.cursor()
    try:
        print(">> Removing demo data ...")
        # order matters: dependents first, then core
        _remove_gamification_misc(cur)
        conn.commit()
        _remove_papers_schedule_content(cur, {})
        conn.commit()
        _remove_assignments_doubts(cur)
        conn.commit()
        _remove_fees_library(cur)
        conn.commit()
        _remove_academic(cur, {})
        conn.commit()
        _remove_core(cur)
        conn.commit()
        print("\n[OK] All demo data removed successfully.")
    except Exception as e:
        conn.rollback(); print(f"ERROR: {e}"); raise
    finally:
        cur.close(); conn.close()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "inject"
    if cmd == "inject":
        inject()
    elif cmd == "remove":
        remove()
    else:
        print("Usage: python demo_data.py [inject|remove]")

import sys
sys.path.insert(0, 'core')
import data_manager as dm

conn = dm.get_db_connection()
cur = conn.cursor(dictionary=True)

# Class 10 students
cur.execute("SELECT id, name FROM students WHERE class_id=1")
students = cur.fetchall()
print("Class 10 students:", students)

# Scores per student
for s in students:
    cur.execute("SELECT COUNT(*) as cnt FROM scores WHERE student_id=%s", (s['id'],))
    cnt = cur.fetchone()['cnt']
    cur.execute("SELECT COUNT(*) as cnt FROM attendance WHERE student_id=%s", (s['id'],))
    att = cur.fetchone()['cnt']
    print(f"  {s['name']} (id={s['id']}): scores={cnt}, attendance={att}")

# Test fetch_scores_by_student for student 30 (Sneha - demo)
print("\nfetch_scores_by_student(30):", dm.fetch_scores_by_student(30)[:3])

# Test fetch_scores_by_student for student 1 (Alice - original)
print("fetch_scores_by_student(1):", dm.fetch_scores_by_student(1))

conn.close()

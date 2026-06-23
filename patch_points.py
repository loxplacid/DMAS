import sys
sys.stdout = open('b:/patch_points.txt', 'w', encoding='utf-8')
lines = open('b:/PROJECT CLASS 12/main.py', encoding='utf-8-sig', errors='replace').readlines()

keywords = [
    'Study OS',           # student: after this block
    'LiveStatusBar',      # student: near end of show_student_dashboard
    'show_teacher_dashboard',  # teacher method start
    'tab_view.pack',      # teacher: tabview pack line
    'Logout.*teacher\|teacher.*Logout',  # teacher logout button
    'ctk.CTkButton.*Logout.*logout_action',
]

for i, l in enumerate(lines):
    if any(k in l for k in [
        'Study OS', 'LiveStatusBar', 'show_teacher_dashboard',
        'tab_view.pack(pady=10', 'ctk.CTkButton(self.dashboard_frame, text="',
        'Logout', 'teacher_data'
    ]):
        print(f'{i+1}: {l.rstrip()}')

sys.stdout.close()

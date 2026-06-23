import sys, os
sys.stdout = open('b:/extract_out.txt', 'w', encoding='utf-8')
with open('b:/PROJECT CLASS 12/main.py', encoding='utf-8-sig', errors='replace') as f:
    lines = f.readlines()
print('total lines:', len(lines))
keywords = ['show_student_dashboard', 'CTkTabview', 'tabview', 'tab_view', 'Study', 'Mistake', 'Deep Work', 'student_tab']
for i, l in enumerate(lines):
    if any(k in l for k in keywords):
        print(f'{i+1}: {l.rstrip()}')
sys.stdout.close()

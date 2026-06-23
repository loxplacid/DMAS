import sys
sys.stdout = open('b:/extract_out2.txt', 'w', encoding='utf-8')
with open('b:/PROJECT CLASS 12/main.py', encoding='utf-8-sig', errors='replace') as f:
    lines = f.readlines()

# Find show_student_dashboard
start = None
for i, l in enumerate(lines):
    if 'def show_student_dashboard' in l:
        start = i
        break

if start is not None:
    # Print 200 lines from there
    for i in range(start, min(start+200, len(lines))):
        print(f'{i+1}: {lines[i].rstrip()}')
sys.stdout.close()

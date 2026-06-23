import sys
sys.stdout = open('b:/extract_out3.txt', 'w', encoding='utf-8')
with open('b:/PROJECT CLASS 12/main.py', encoding='utf-8-sig', errors='replace') as f:
    lines = f.readlines()

# Find the last widget added in show_student_dashboard (att_calc line + register_widgets)
for i, l in enumerate(lines):
    if '_att_calc' in l or 'register_widgets' in l or 'adaptive.register' in l:
        for j in range(max(0,i-2), min(len(lines), i+15)):
            print(f'{j+1}: {lines[j].rstrip()}')
        print('---')
sys.stdout.close()

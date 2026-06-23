import sys
sys.stdout = open('b:/extract_doubt.txt', 'w', encoding='utf-8')

for fpath, keyword in [
    ('b:/PROJECT CLASS 12/ui/student_widgets.py', 'DoubtBoard'),
    ('b:/PROJECT CLASS 12/ui/enhancements.py', 'ResourceVaultPanel'),
    ('b:/PROJECT CLASS 12/ui/enhancements.py', 'DoubtsDesk'),
]:
    lines = open(fpath, encoding='utf-8-sig', errors='replace').readlines()
    print(f'\n=== {fpath} / {keyword} ===')
    in_block = False
    for i, l in enumerate(lines):
        if f'class {keyword}' in l or f'def {keyword}' in l:
            in_block = True
        if in_block:
            print(f'{i+1}: {l.rstrip()}')
            if i > 0 and in_block and i > 5:
                # stop after 60 lines
                pass
        if in_block and i > 0:
            pass
    # just print first 80 lines of match
    in_block = False
    count = 0
    for i, l in enumerate(lines):
        if f'class {keyword}' in l:
            in_block = True
            count = 0
        if in_block:
            print(f'{i+1}: {l.rstrip()}')
            count += 1
            if count > 80:
                print('...')
                break

sys.stdout.close()

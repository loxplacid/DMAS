with open('ui/ui_modules.py', encoding='utf-8') as f:
    content = f.read()

old = 'lambda: self.parent.pack_forget()'
new = 'lambda: _close(self.parent)'
count = content.count(old)
content = content.replace(old, new)

with open('ui/ui_modules.py', 'w', encoding='utf-8') as f:
    f.write(content)

with open('patch_result.txt', 'w') as f:
    f.write(f"Replaced: {count}\n")
    f.write(f"pack_forget remaining: {content.count('pack_forget')}\n")
    f.write(f"_close occurrences: {content.count('_close(self.parent)')}\n")

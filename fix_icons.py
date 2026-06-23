# fix_icons.py - Restore all broken ?? icons in main.py
import re

with open('main.py', 'r', encoding='utf-8') as f:
    src = f.read()

# Each tuple: (broken_string, fixed_string)
# Order matters for multi-char sequences like ????? before ??
replacements = [
    # Splash screen
    ('"?? INTELLIGENT ANALYTICS"',       '"\U0001f4ca INTELLIGENT ANALYTICS"'),

    # Login left panel - school icon
    ('text="??",\n                     font=("Segoe UI Variable", 72)',
     'text="\U0001f393",\n                     font=("Segoe UI Variable", 72)'),

    # Feature pills
    ('("??", "AI-Powered Insights")',     '("\U0001f916", "AI-Powered Insights")'),
    ('("??", "Real-time Analytics")',     '("\U0001f4ca", "Real-time Analytics")'),
    ('("??", "Enterprise Security")',     '("\U0001f512", "Enterprise Security")'),
    ('("??", "Cloud Ready")',             '("\u2601\ufe0f", "Cloud Ready")'),

    # Greeting wave
    ('text=f"{_greet} ??",',             'text=f"{_greet} \U0001f44b",'),

    # Eye button (password toggle) - closed eye / open eye
    ('pw_row, text="??", width=40, height=46,',
     'pw_row, text="\U0001f441\ufe0f", width=40, height=46,'),
    ('self._update_monkey_icon("??")\n        self._update_monkey_icon("??")',
     'self._update_monkey_icon("\U0001f648")\n        self._update_monkey_icon("\U0001f649")'),
    # monkey icons
    ('self._update_monkey_icon("??") \n\n    def _on_password_focus_out',
     'self._update_monkey_icon("\U0001f648") \n\n    def _on_password_focus_out'),
    ('self._update_monkey_icon("??") \n\n    def toggle_password',
     'self._update_monkey_icon("\U0001f649") \n\n    def toggle_password'),
    ('self._update_monkey_icon("??")\n        else:\n            self.password_entry.configure(show="*")',
     'self._update_monkey_icon("\U0001f648")\n        else:\n            self.password_entry.configure(show="*")'),
    ('self._update_monkey_icon("??")\n\n    def _custom_input_dialog',
     'self._update_monkey_icon("\U0001f649")\n\n    def _custom_input_dialog'),

    # Role detection hints
    ('"???  Role detected: Admin"',       '"\U0001f6e1\ufe0f  Role detected: Admin"'),
    ('"?????  Role detected: Teacher"',   '"\U0001f468\u200d\U0001f3eb  Role detected: Teacher"'),
    ('"??  Role detected: Student"',      '"\U0001f393  Role detected: Student"'),

    # Caps lock
    ('"??  Caps Lock is ON"',             '"\u26a0\ufe0f  Caps Lock is ON"'),

    # Eye toggle in _toggle_pw_visibility
    ('text="??" if not self._show_pw else "??"',
     'text="\U0001f441\ufe0f" if not self._show_pw else "\U0001f576\ufe0f"'),

    # Spinning dots
    ('dots = ["???", "???", "???"]',
     'dots = ["\u25cf", "\u25cf\u25cf", "\u25cf\u25cf\u25cf"]'),

    # Command palette actions
    ('"icon": "??", "tags": ["home","main"]',       '"icon": "\U0001f3e0", "tags": ["home","main"]'),
    ('"icon": "??", "tags": ["new","enroll"]',       '"icon": "\U0001f393", "tags": ["new","enroll"]'),
    ('"icon": "??", "tags": ["list","students"]',    '"icon": "\U0001f4cb", "tags": ["list","students"]'),
    ('"icon": "??", "tags": ["grades","marks"]',     '"icon": "\U0001f4dd", "tags": ["grades","marks"]'),
    ('"icon": "??", "tags": ["pdf","report"]',       '"icon": "\U0001f4ca", "tags": ["pdf","report"]'),
    ('"icon": "??", "tags": ["report","card"]',      '"icon": "\U0001f4c4", "tags": ["report","card"]'),
    ('"icon": "??", "tags": ["backup","db"]',        '"icon": "\U0001f4be", "tags": ["backup","db"]'),
    ('"icon": "??", "tags": ["qr","code"]',          '"icon": "\U0001f4f1", "tags": ["qr","code"]'),
    ('"icon": "??", "tags": ["theme","dark"]',       '"icon": "\U0001f319", "tags": ["theme","dark"]'),
    ('"icon": "??", "tags": ["database","health"]',  '"icon": "\U0001f4bb", "tags": ["database","health"]'),
    ('"icon": "??", "tags": ["audit","logs"]',       '"icon": "\U0001f4dc", "tags": ["audit","logs"]'),
    ('"icon": "??", "tags": ["web","mobile","api"]', '"icon": "\U0001f310", "tags": ["web","mobile","api"]'),
    ('"icon": "??", "tags": ["blockchain","hash"]',  '"icon": "\U0001f517", "tags": ["blockchain","hash"]'),
    ('"icon": "??", "tags": ["face","biometric"]',   '"icon": "\U0001f464", "tags": ["face","biometric"]'),
    ('"icon": "??", "tags": ["security","sentinel"]','"icon": "\U0001f6e1\ufe0f", "tags": ["security","sentinel"]'),
    ('"icon": "??", "tags": ["email","guardian"]',   '"icon": "\U0001f4e7", "tags": ["email","guardian"]'),
    ('"icon": "??", "tags": ["score","risk","model"]','"icon": "\U0001f3af", "tags": ["score","risk","model"]'),
    ('"icon": "??", "tags": ["update","version"]',   '"icon": "\U0001f504", "tags": ["update","version"]'),
    ('"icon": "??", "tags": ["tenant","branch"]',    '"icon": "\U0001f3e2", "tags": ["tenant","branch"]'),
    ('"icon": "??", "tags": ["crash","debug","log"]','"icon": "\U0001f41b", "tags": ["crash","debug","log"]'),
    ('"icon": "??", "tags": ["encrypt","security","aes"]','"icon": "\U0001f510", "tags": ["encrypt","security","aes"]'),
    ('"icon": "??", "tags": ["exit","signout"]',     '"icon": "\U0001f6aa", "tags": ["exit","signout"]'),

    # Refresh button
    ('text="?? Refresh Data"',           'text="\U0001f504 Refresh Data"'),

    # Teacher management buttons
    ('text="?? View & Manage All Teachers (In-Tab)"',
     'text="\U0001f468\u200d\U0001f3eb View & Manage All Teachers (In-Tab)"'),

    # Student tab buttons
    ('text="?? Import Students"',        'text="\U0001f4e5 Import Students"'),
    ('text="??? Delete Student"',        'text="\U0001f5d1\ufe0f Delete Student"'),
    ('"?? Edit Student Data"',           '"\u270f\ufe0f Edit Student Data"'),
    ('"?? Edit {self.user_class_assignment} Data"',
     '"\u270f\ufe0f Edit {self.user_class_assignment} Data"'),
    ('"?? View All Students"',           '"\U0001f4cb View All Students"'),
    ('"?? View My Class"',               '"\U0001f4cb View My Class"'),

    # Subject tab buttons
    ('text="?? Add Subject and Exams"',  'text="\U0001f4da Add Subject and Exams"'),
    ('text="?? Enter Student Scores (Form)"', 'text="\U0001f4dd Enter Student Scores (Form)"'),
    ('text="?? Import Scores (CSV/JSON)"',    'text="\U0001f4e5 Import Scores (CSV/JSON)"'),

    # Subject list button
    ('text=f"?? {subject}"',             'text=f"\U0001f4da {subject}"'),

    # KPI icons
    ('("Attendance Today", f"{att_pct}%", "??", att_color,',
     '("Attendance Today", f"{att_pct}%", "\U0001f4c5", att_color,'),
    ('("Revenue (Month)", f"?{int(revenue):,}", "??", "#059669",',
     '("Revenue (Month)", f"\u20b9{int(revenue):,}", "\U0001f4b0", "#059669",'),
    ('("Overdue Books", overdue_books, "??",',
     '("Overdue Books", overdue_books, "\U0001f4d6",'),

    # At-risk icon in dashboard
    ('icon = "??"',                      'icon = "\u26a0\ufe0f"'),

    # Sidebar admin tools buttons
    ('text="  ??  Dark / Light"',        'text="  \U0001f319  Dark / Light"'),
    ('text="  ???  DB Health"',          'text="  \U0001f4bb  DB Health"'),
    ('text="  ??  Backup DB"',           'text="  \U0001f4be  Backup DB"'),
    ('text="  ??  Student QR"',          'text="  \U0001f4f1  Student QR"'),
    ('text="  ??  Sentinel Security"',   'text="  \U0001f6e1\ufe0f  Sentinel Security"'),
    ('text="  ??  Email Outbox"',        'text="  \U0001f4e7  Email Outbox"'),
    ('text="  ??  Guardian Pulse"',      'text="  \U0001f493  Guardian Pulse"'),
    ('text="  ??  DB Pulse"',            'text="  \U0001f4bb  DB Pulse"'),
    ('text="  ??  Roadmap Mgr"',         'text="  \U0001f5fa\ufe0f  Roadmap Mgr"'),
    ('text="  ??  Resource Vault"',      'text="  \U0001f4da  Resource Vault"'),
    ('text="  ??  QR Scan Log"',         'text="  \U0001f4f1  QR Scan Log"'),
    ('text="  ??  Peer Benchmark"',      'text="  \U0001f3c6  Peer Benchmark"'),
    ('text="  ??  Gamification"',        'text="  \U0001f3ae  Gamification"'),
    ('text="  ??  Check Updates"',       'text="  \U0001f504  Check Updates"'),
    ('text="  ??  Success Scores"',      'text="  \U0001f3af  Success Scores"'),
    ('text="  ??  Intervention"',        'text="  \U0001f6a8  Intervention"'),
    ('text="  ??  Mobile Server"',       'text="  \U0001f310  Mobile Server"'),
    ('text="  ??  Grade Integrity"',     'text="  \U0001f517  Grade Integrity"'),
    ('text="  ??  Face Login Demo"',     'text="  \U0001f464  Face Login Demo"'),
    ('text="  ??  Multi-Branch"',        'text="  \U0001f3e2  Multi-Branch"'),
    ('text="  ??  Crash Reports"',       'text="  \U0001f41b  Crash Reports"'),
    ('text="  ??  Encryption"',          'text="  \U0001f510  Encryption"'),

    # Encryption window titles/labels
    ('win.title("?? Encryption Status")',
     'win.title("\U0001f510 Encryption Status")'),
    ('text="?? AES-256-GCM Field Encryption"',
     'text="\U0001f510 AES-256-GCM Field Encryption"'),
    ('text="?? Security Override"',
     'text="\u26a0\ufe0f Security Override"'),

    # Success scores window
    ('text="?? Student Success Scores"',
     'text="\U0001f3af Student Success Scores"'),

    # Reports tab
    ('text="?? Generate Personalized Timetable"',
     'text="\U0001f4c5 Generate Personalized Timetable"'),

    # Teacher dashboard - must do ????? before ??
    ('text="????? Teacher Portal"',
     'text="\U0001f468\u200d\U0001f3eb Teacher Portal"'),
    ('text=f"????? Teacher Portal: {teacher_data[\'name\']}"',
     'text=f"\U0001f468\u200d\U0001f3eb Teacher Portal: {teacher_data[\'name\']}"'),

    # Teacher tab names - ????? before ??
    ('tab_view.add("????? Class Student Management")',
     'tab_view.add("\U0001f468\u200d\U0001f3eb Class Student Management")'),
    ('tab_view.add("?? Subject and Score Management")',
     'tab_view.add("\U0001f4da Subject and Score Management")'),
    ('tab_view.add("?? Reports & Analytics")',
     'tab_view.add("\U0001f4ca Reports & Analytics")'),
    ('tab_view.add("????? My Classes (Home Teacher)")',
     'tab_view.add("\U0001f468\u200d\U0001f3eb My Classes (Home Teacher)")'),
    ('tab_view.set("????? Class Student Management")',
     'tab_view.set("\U0001f468\u200d\U0001f3eb Class Student Management")'),
    ('tab_view.add("?? Grading & Analytics")',
     'tab_view.add("\U0001f4ca Grading & Analytics")'),

    # Teacher logout
    ('text="?? Logout", command=self.logout_action,\n                      fg_color=("',
     'text="\U0001f6aa Logout", command=self.logout_action,\n                      fg_color=("'),

    # Grading inner tabs
    ('inner.add("?? Bulk Grading")',      'inner.add("\U0001f4dd Bulk Grading")'),
    ('inner.add("?? Assignment Analytics")', 'inner.add("\U0001f4ca Assignment Analytics")'),

    # Student dashboard header icon
    ('ctk.CTkLabel(hdr, text="??",\n                     font=ctk.CTkFont(size=40))',
     'ctk.CTkLabel(hdr, text="\U0001f393",\n                     font=ctk.CTkFont(size=40))'),

    # Student logout
    ('text="?? Logout", command=self.logout_action,\n                      fg_color="transparent"',
     'text="\U0001f6aa Logout", command=self.logout_action,\n                      fg_color="transparent"'),

    # Student action buttons
    ('text="???  View My Report Card"',  'text="\U0001f4cb  View My Report Card"'),
    ('text="??  Generate Timetable"',    'text="\U0001f4c5  Generate Timetable"'),
    ('text="??  Academic Roadmap"',      'text="\U0001f5fa\ufe0f  Academic Roadmap"'),
    ('text="??  Content Library"',       'text="\U0001f4da  Content Library"'),
    ('text="??  Digital ID Card"',       'text="\U0001f4f1  Digital ID Card"'),
    ('text="??  Peer Benchmark"',        'text="\U0001f3c6  Peer Benchmark"'),
    ('text="??  Gamification Hub"',      'text="\U0001f3ae  Gamification Hub"'),
    ('text="??  Question Papers"',       'text="\U0001f4dc  Question Papers"'),

    # Window titles
    ('view_window.title(f"?? Detailed Report Card: {report_data[\'name\']}")',
     'view_window.title(f"\U0001f4ca Detailed Report Card: {report_data[\'name\']}")'),
    ('report_window.title("?? Class Report Cards")',
     'report_window.title("\U0001f4ca Class Report Cards")'),
    ('view_window.title(f"?? Class Performance Report: {report_data[\'class_name\']}")',
     'view_window.title(f"\U0001f4ca Class Performance Report: {report_data[\'class_name\']}")'),
    ('text="?? Top Performers by Subject"',
     'text="\U0001f3c6 Top Performers by Subject"'),
    ('report_window.title("?? Live Report Card")',
     'report_window.title("\U0001f4ca Live Report Card")'),

    # Timetable no-data
    ('text="?? No Timetable Data"',      'text="\U0001f4c5 No Timetable Data"'),

    # Back buttons
    ('text="?? Back to Data Menu"',      'text="\u2190 Back to Data Menu"'),
    ('text="?? Back to Student Menu"',   'text="\u2190 Back to Student Menu"'),
    ('text="?? Back to Teacher Menu"',   'text="\u2190 Back to Teacher Menu"'),

    # Teacher account list
    ('text="????? Teacher Account List"',
     'text="\U0001f468\u200d\U0001f3eb Teacher Account List"'),

    # Promote/Demote
    ('text="?? Promote"',               'text="\u2b06\ufe0f Promote"'),
    ('text="?? Demote"',                'text="\u2b07\ufe0f Demote"'),

    # Attendance tab
    ('text="?? Attendance Management"', 'text="\U0001f4c5 Attendance Management"'),

    # Fee tab
    ('text="?? Fee Management"',        'text="\U0001f4b0 Fee Management"'),
    ('text="??  Fee Status"',           'text="\U0001f4b0  Fee Status"'),

    # Library tab
    ('text="?? Library Management"',    'text="\U0001f4d6 Library Management"'),

    # Exam tab
    ('text="?? Exam Scheduler"',        'text="\U0001f5d3\ufe0f Exam Scheduler"'),

    # AI tab
    ('text="?? AI-Powered Analytics"',  'text="\U0001f916 AI-Powered Analytics"'),
    ('text="?? Performance Prediction"','text="\U0001f4ca Performance Prediction"'),
    ('text="?? At-Risk Student Detection"', 'text="\u26a0\ufe0f At-Risk Student Detection"'),
    ('text="?? Class Analytics"',       'text="\U0001f4ca Class Analytics"'),

    # Class performance overview
    ('text="?? Class Performance Overview"',
     'text="\U0001f4ca Class Performance Overview"'),
    ('text="?? Students"',              'text="\U0001f393 Students"'),
    ('text="?? Avg Score"',             'text="\U0001f4ca Avg Score"'),

    # _create_compact_stat_card default icon
    ('def _create_compact_stat_card(self, parent, title, value, icon="??")',
     'def _create_compact_stat_card(self, parent, title, value, icon="\U0001f4ca")'),

    # Enhanced features print
    ('print(f"?? Enhanced features not available: {e}")',
     'print(f"\u26a0\ufe0f Enhanced features not available: {e}")'),
]

count = 0
for old, new in replacements:
    if old in src:
        src = src.replace(old, new)
        count += 1
    else:
        print(f"NOT FOUND: {old[:60]!r}")

with open('main.py', 'w', encoding='utf-8') as f:
    f.write(src)

print(f"\nDone. Applied {count}/{len(replacements)} replacements.")

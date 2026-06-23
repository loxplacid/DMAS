"""
undo_redo.py
Command Pattern undo/redo stack.
Usage:
    from undo_redo import history
    history.execute(ScoreEditCommand(student_id, subject_id, old, new))
    history.undo()   # Ctrl+Z
    history.redo()   # Ctrl+Y
"""
from __future__ import annotations
from typing import Callable


class Command:
    """Base command — subclass and implement do() / undo()."""
    description: str = "Action"

    def do(self):
        raise NotImplementedError

    def undo(self):
        raise NotImplementedError


class ScoreEditCommand(Command):
    """Undo/redo a score change in the DB."""
    def __init__(self, student_id: int, exam_id: int,
                 old_score: float, new_score: float,
                 subject_name: str = ""):
        import data_manager as dm
        self._dm         = dm
        self.student_id  = student_id
        self.exam_id     = exam_id
        self.old_score   = old_score
        self.new_score   = new_score
        self.description = f"Score edit: {subject_name} {old_score}→{new_score}"

    def do(self):
        self._write(self.new_score)

    def undo(self):
        self._write(self.old_score)

    def _write(self, score):
        conn = self._dm.get_db_connection()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute(
            "UPDATE scores SET score=%s WHERE student_id=%s AND exam_id=%s",
            (score, self.student_id, self.exam_id)
        )
        conn.commit(); cur.close(); conn.close()


class StudentDeleteCommand(Command):
    """Undo a student deletion by re-inserting the row."""
    def __init__(self, student_row: dict):
        import data_manager as dm
        self._dm  = dm
        self._row = student_row
        self.description = f"Delete student {student_row.get('name','')}"

    def do(self):
        self._dm.delete_student_records(self._row["id"])

    def undo(self):
        conn = self._dm.get_db_connection()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("""
            INSERT IGNORE INTO students (id, name, roll_no, class_id)
            VALUES (%s, %s, %s, %s)
        """, (self._row["id"], self._row["name"],
              self._row["roll_no"], self._row.get("class_id")))
        conn.commit(); cur.close(); conn.close()


class _History:
    """Singleton undo/redo stack."""
    _MAX = 50

    def __init__(self):
        self._done:   list[Command] = []
        self._undone: list[Command] = []
        self._on_change: list[Callable] = []

    def subscribe(self, cb: Callable):
        self._on_change.append(cb)

    def _notify(self):
        for cb in self._on_change:
            try: cb()
            except Exception: pass

    def execute(self, cmd: Command):
        cmd.do()
        self._done.append(cmd)
        if len(self._done) > self._MAX:
            self._done.pop(0)
        self._undone.clear()
        self._notify()

    def undo(self) -> str | None:
        if not self._done:
            return None
        cmd = self._done.pop()
        cmd.undo()
        self._undone.append(cmd)
        self._notify()
        return cmd.description

    def redo(self) -> str | None:
        if not self._undone:
            return None
        cmd = self._undone.pop()
        cmd.do()
        self._done.append(cmd)
        self._notify()
        return cmd.description

    @property
    def can_undo(self) -> bool:
        return bool(self._done)

    @property
    def can_redo(self) -> bool:
        return bool(self._undone)

    @property
    def undo_label(self) -> str:
        return self._done[-1].description if self._done else ""

    @property
    def redo_label(self) -> str:
        return self._undone[-1].description if self._undone else ""


history = _History()

"""
student_widgets package
=======================
Sub-package layout:
    core/        — shared constants (_base)
    charts/      — AttendanceHeatmap, PerformanceRadar
    productivity/ — DailyFlowEngine, AssignmentBoard, SubmissionBlade,
                    DoubtBoard, AttendanceCalculator
    panels/      — AdaptiveDashboard, LiveStatusBar, NotificationBell,
                    QuickAccessWidget, RecommendedVaultWidget,
                    RetentionGauge, FlashcardMode, MemoryTrackerPanel

All names re-exported here so existing code:
    from student_widgets import AttendanceHeatmap
    import student_widgets
continues to work without any changes.
"""

from .charts.heatmap          import AttendanceHeatmap
from .charts.radar            import PerformanceRadar

from .productivity.daily_flow  import DailyFlowEngine
from .productivity.assignments import AssignmentBoard, SubmissionBlade
from .productivity.doubts      import DoubtBoard
from .productivity.attendance  import AttendanceCalculator

from .panels.dashboard_layout  import AdaptiveDashboard, LiveStatusBar, NotificationBell
from .panels.recommendations   import QuickAccessWidget, RecommendedVaultWidget
from .panels.memory            import RetentionGauge, FlashcardMode, MemoryTrackerPanel

# Standalone Toplevels — use data_manager directly, kept flat by design
from .timetable       import TimetableWidget
from .content_library import ContentLibraryWidget

__all__ = [
    "DailyFlowEngine",
    "AttendanceHeatmap",
    "PerformanceRadar",
    "AssignmentBoard",
    "SubmissionBlade",
    "DoubtBoard",
    "AttendanceCalculator",
    "RetentionGauge",
    "FlashcardMode",
    "MemoryTrackerPanel",
    "AdaptiveDashboard",
    "LiveStatusBar",
    "NotificationBell",
    "QuickAccessWidget",
    "RecommendedVaultWidget",
    "TimetableWidget",
    "ContentLibraryWidget",
]

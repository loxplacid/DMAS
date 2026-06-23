"""
student_widgets.py — compatibility shim.
All classes have been moved to the student_widgets/ package.
This file re-exports everything so existing imports continue to work unchanged.
"""
from student_widgets import *  # noqa: F401, F403
from student_widgets import (
    AttendanceHeatmap, PerformanceRadar,
    AssignmentBoard, SubmissionBlade,
    DoubtBoard, AttendanceCalculator,
    RetentionGauge, FlashcardMode, MemoryTrackerPanel,
    AdaptiveDashboard, LiveStatusBar, NotificationBell,
    QuickAccessWidget, RecommendedVaultWidget,
    TimetableWidget, ContentLibraryWidget,
)

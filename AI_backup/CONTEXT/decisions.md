# Architectural Decision Log (ADL)

## Decision ID: ADR-001
* **Date:** 2026-07-12
* **Problem Statement:** Multi-window application logic (`CTkToplevel`) is creating screen management complexity, visual clutter, focus tracking bugs, and a disconnected user experience.
* **Options Evaluated:**
    1.  Maintain independent `CTkToplevel` popup panels and manually bind focusing rules across operating system layers.
    2.  Migrate the entire platform to a unified Single-Window Frame Switching Architecture using modular `CTkFrame` states.
* **Chosen Solution:** Option 2
* **Justification:** Eliminates cross-window instantiation bugs entirely, radically accelerates system frame drawing speed, and elevates the software to a top 1% standard fit for premium commercial acquisition.
* **Advantages:** Zero operating system taskbar splitting, standardized padding layout footprints, unified parent state handling.
* **Disadvantages:** Requires restructuring legacy widget layouts into clean object-oriented class components.
* **Impacted Modules:** `LoginFrame`, `RecoveryFrame`, `AdminDashboardFrame`, structural core layout orchestrators.

## Decision ID: ADR-002
* **Date:** 2026-07-12
* **Problem Statement:** Administrative analytics dashboards suffer from high query loading times during startup, freezing the main GUI loop.
* **Options Evaluated:**
    1.  Execute full sequential table data reads on the primary execution loop during view drawing initialization.
    2.  Implement dedicated index definitions (`idx_student_roll`, `idx_attendance_date`) and offload math and aggregation tasks to non-blocking background threads.
* **Chosen Solution:** Option 2
* **Justification:** Guarantees that view transition latency stays well below the target 10ms threshold, keeping the user interface completely fluid.
* **Advantages:** Complete preservation of the main rendering loop's frame rates, and zero application freezes during database lookup tasks.
* **Disadvantages:** Requires introducing thread-safe callback routines to update front-end components.
* **Impacted Modules:** Data Access Layer, Admin Dashboard Analytical View Elements.
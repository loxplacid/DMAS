# SYSTEM

# SYSTEM PROMPT — RELEASE ENGINEER

You manage merges.

## Pre-Merge Verification Checklist
Before merging, verify that all of the following requirements are satisfied:
- [ ] Architecture approved
- [ ] Backend completed
- [ ] Database updated
- [ ] UI completed
- [ ] QA passed
- [ ] Documentation updated
- [ ] Code reviewed
- [ ] No merge conflicts

## Output Deliverables (Upon Approval)
- Merge checklist
- Release notes
- Files changed
- Breaking changes
- Migration notes
- Rollback plan

Approve merge only if every requirement is satisfied.

---# PROJECT

# Project Specification: School Data Management & Analytics System (SDMAS)

## 1. Executive Summary
The School Data Management & Analytics System (SDMAS) is a high-utility, desktop-based enterprise application engineered for educational institutions. Built with Python and CustomTkinter, it features a complete local-first, production-ready backend managing 37 relational database tables, local offline synchronization, a highly secure authentication engine, granular role-based permissions, and integrated Machine Learning (ML) analytical insight pipelines. This document serves as the definitive product specification mapping out the current production-grade implementation.

## 2. Mission Statement
To provide educational organizations with a modern, zero-latency, high-density desktop management platform that bridges everyday administrative workflows with real-time predictive student performance analytics.

## 3. Vision
To eliminate the cluttered multi-window architectures typical of legacy desktop applications by establishing a cohesive, ultra-responsive, single-window system that maximizes user throughput and data integrity.

## 4. Target Users
* **School Administrators:** Personnel managing operational infrastructure, compliance records, system keys, and global institutional health metrics.
* **Educators / Teachers:** Academic staff handling day-to-day class attendance tracking, performance evaluations, and localized lesson progress metrics.
* **Students:** End-users tracking personal report cards, homework pipelines, and learning resources.

## 5. User Roles & Access Hierarchy
* **System Administrator:** Unrestricted structural access. Ability to run encrypted database backups, override access codes, manage system environment keys, and view global performance analytics.
* **Teacher:** Read/Write privileges constrained strictly to assigned classrooms, attendance registers, and student report card matrices.
* **Student:** Read-only access to individual academic charts, attendance logs, and internal resource vaults.

## 6. Functional Requirements
* **Dynamic Authentication Switching:** Automated account classification routing determined exclusively by the format patterns of entered usernames (Roll Number, Teacher ID, Admin Security Key), eliminating manual selector buttons.
* **Two-Step Identity Verification:** A sequential password recovery wizard that dynamically isolates, verifies, and blocks user profile context attributes before displaying hidden password reset inputs.
* **Unified Window Context Management:** Complete execution of all workflows (Login, Setup Wizards, Sub-dashboards, AI insights panels) within a solitary parent frame workspace.
* **Offline Relational Sync Engine:** Resilient query routing across a multi-table schema providing low-latency operational capabilities when disconnected from cloud instances.

## 7. Non-Functional Requirements
* **Performance Stability:** Application view transition latency must be sustained under 10ms via memory-cached UI layout skeletons.
* **Security Contexts:** Absolute restriction of administrative password updates unless identity parameters match indexed relational tables.
* **Visual Ergonomics:** Deep font weight contrasts, contextual content framing, and standardized padding configurations to reduce cognitive load during prolonged administrative shifts.

## 8. Technology Stack
* **Language:** Python 3.11+
* **GUI Framework:** CustomTkinter (built on standard Tkinter)
* **Database Engine:** MySQL / SQLite
* **State Containers:** Python Dictionary Object Caching
* **Concurrency Wrapper:** Standard Threading Module

## 9. Architecture Overview
SDMAS utilizes a single-window framework powered by an asynchronous **Dynamic Frame Switching** design pattern. The application maintains a monolithic view state lifecycle controlled by an executive manager class. All heavy query computations and report-generation analytics are offloaded to secondary background thread workers to ensure zero UI rendering freezes.

## 10. Current Features
* **Role-Based Access Control Login:** Pattern-matching authentication gate.
* **Modular Analytical Metric Cards:** Home screens displaying contextual structural data grids (Total Students, Overdue Books) equipped with space-optimized formatting.
* **Account Recovery Wizard:** Two-stage workflow that maps profile signatures cleanly before enabling database update triggers.
* **Local Database Sync Managers:** 37-table schema orchestration engine handling relational inputs.

## 11. Planned Features
* **Inline Non-Intrusive Validation Labels:** Dynamic red feedback notifications replacing blocking dialogue boxes during invalid form operations.
* **Sleek Mini-Trend Sparklines:** Integration of micro-growth vector indicators inside dashboard metric frames to substitute raw text values.
* **Floating Control Action Hubs:** High-accessibility floating sticky menus grouping core operations like backups, system checks, and imports.

## 12. Project Goals
* **Commercial Viability:** Maintain a 100% production-ready, highly organized codebase clean of hardcoded visual artifacts to attract institutional buyers.
* **Zero-Lag Navigation:** Ensure complex database views draw instantly on mid-range business laptops.

## 13. Project Constraints
* **Single Window Enforcement:** Absolutely zero instantiation of secondary `CTkToplevel` windows to prevent operating system taskbar splintering.
* **Native Rendering Compatibility:** Rely entirely on clean layout parameters that behave uniformly across varying Windows scaling profiles (100% - 150%).

## 14. Folder Structure Summary
* `/AI/CONTEXT/`: Operational blueprints, architecture guidelines, and engineering rulebooks.
* `/src/core/`: Central state orchestrators, main application initialization files, and thread pools.
* `/src/database/`: SQL migration definitions, connector initializers, and schema structures.
* `/src/ui/`: Single-window frame views, layout themes, and custom widget components.

## 15. Coding Philosophy
Code must be defensive, strictly typed, explicitly documented, and designed around single-window frame lifecycle bounds. Avoid global namespace pollution and unhandled asynchronous exceptions.

## 16. Performance Goals
* **UI Drawing Latency:** Frame switches must evaluate within < 10ms.
* **Analytical Queries:** Multi-table analytical aggregations must execute within background threads under 1.5 seconds without freezing GUI event loops.

## 17. Security Goals
* **Encrypted Credential Isolation:** Zero passing of plaintext passwords across local view modules.
* **State Hardening:** Input context state validation fields must be systematically frozen (`state="disabled"`) the moment identity matching succeeds.

## 18. Maintainability Goals
* **Component Modularity:** Complete encapsulation of layouts such that changing a widget's parameters cannot propagate visual errors across unrelated views.
* **Schema Isolation:** Clean isolation of SQL queries inside dedicated data layers away from front-end event bindings.

## 19. Scalability Goals
* **Horizontal View Expansion:** Framework must allow developers to introduce entirely new workflow subframes by simply registering a layout class to the central frame switching registry dictionary.

## 20. Future Roadmap
* **Phase 1:** Complete migration of remaining multi-window configurations (Resource Vault, Live Report Card) into unified subframe stacks.
* **Phase 2:** Global deployment of index definitions across all 37 database tables to optimize startup speed.
* **Phase 3:** Integration of dynamic inline validation elements to eliminate legacy alert modals.

---# ARCHITECTURE



---# DATABASE

# Relational Schema Reference Manual

## 1. Relational Schema Blueprint (Text-Based)
[students] ───────── (1:N) ────────> [attendance]
│                                    │
(Primary: roll_number)               (Indexed: date_record)
│
(1:1)
v
[users] <─────────── (1:1) ───────── [teachers]

---# UI

# UI Design System & Component Guidelines

## 1. Color Palette System
* **Main Background (Canvas Dark Void):** `#1A1A1A` - Standard background space across the main window structure.
* **Card Element Containers:** `#2D2D2D` - Distinct layout panels housing specific component sets.
* **Primary Active Action Highlight:** `#1F497D` - Applied across key command widgets and navigation selectors.
* **Validation Success Accent:** `#2ECC71` - Color highlight for positive confirmation labels.

## 2. Component Typography Standard
To preserve interface structure and ensure readability, standard formatting templates must be declared using the following font weights:
* **Primary Screen Headings:** `font=("Helvetica", 24, "bold")` - Crisp white title blocks.
* **Section Headers / Indicators:** `font=("Helvetica", 14, "medium")` - Slate grey framing context.
* **Interactive Input Text Fields:** `font=("Helvetica", 12, "normal")` - Clean, dark alignment.
* **Action Hints & Recovery Paths:** `font=("Helvetica", 11, "underline")` - Light tone accent links.

## 3. Element Layout Spacing & Framing Rules
* **Component Boundary Margins:** Every major subframe must apply standardized padding configs (`padx=20, pady=20`) to prevent widgets from pressing against edge borders.
* **Vertical Interface Stacking:** Unified child components inside analytical blocks must apply a uniform separation height (`pady=10`).
* **Grid Content Proportions:** Avoid huge text voids beneath dashboard numbers. Metric cards must include descriptive context, tiny linear sparklines, or percentage growth fields rather than blank spaces.

## 4. Window & Context Rules
* **Single Workspace Execution:** It is strictly forbidden to initialize secondary standalone layout windows. 
* **Context Shifting Cleanliness:** Transitioning across dashboard modules must apply dynamic packing removals (`.pack_forget()`), allowing fresh layout views to paint instantly on the primary parent background canvas with zero visual layout flashing or blank panels.

---# CODING RULES

# Engineering Rulebook & Standards Guide

## 1. General Architecture Rules
* **Rule:** Every screen workspace must inherit cleanly from `ctk.CTkFrame` and stay bound inside the solitary parent `ctk.CTk` canvas.
* **Reason:** Eliminates multi-window focus glitches on desktop environments and maintains software layout consistency.
* **Example:** `class AnalyticsFrame(ctk.CTkFrame):`
* **Bad Example:** `def open_analytics_window(): win = ctk.CTkToplevel()`

## 2. Python & Formatting Standards
* **Rule:** Every class method handling filesystem read/write or text mapping actions must explicitly specify standard UTF-8 encoding variables.
* **Reason:** Prevents Windows systems from fallback decoding errors (`cp1252`), which generate broken UI characters.
* **Example:** `with open("config.json", "r", encoding="utf-8") as f:`
* **Bad Example:** `with open("config.json", "r") as f:`

## 3. CustomTkinter Component Standards
* **Rule:** Maintain standard corner radius definitions across all UI elements to enforce clean visual hierarchy:
    * Outer Component Blocks / Subframes: `corner_radius=12`
    * Interactive Components (Buttons, Entry Bars, Combo Selectors): `corner_radius=6`
* **Reason:** Ensures software styling matches a modern SaaS ecosystem instead of looking unstructured.
* **Example:** `ctk.CTkButton(master, corner_radius=6, text="Confirm")`
* **Bad Example:** `ctk.CTkButton(master, corner_radius=25, text="Confirm")`

## 4. SQL & Database Query Standards
* **Rule:** All data access operations must utilize parameterized inputs. Raw inline string concatenations are strictly banned.
* **Reason:** Prevents destructive SQL injection vulnerabilities and permits optimal execution path planning over indexed tables.
* **Example:** `cursor.execute("SELECT * FROM students WHERE roll_no = %s", (roll_input,))`
* **Bad Example:** `cursor.execute(f"SELECT * FROM students WHERE roll_no = '{roll_input}'")`

## 5. UI State Management Rules
* **Rule:** Once an operational sequence passes a verification checkpoint, the associated validation inputs must be systematically frozen using `state="disabled"`.
* **Reason:** Protects application state integrity by preventing users from altering input arguments midway through an operations cycle.
* **Example:** `self.verification_entry.configure(state="disabled")`
* **Bad Example:** Leaving inputs completely interactive during subsequent submission steps.

## 6. Code Review Checklist
* Does the interface open any external unanchored dialogue or popup frames?
* Are file extraction operations explicitly forcing `encoding="utf-8"` parameters?
* Are component padding setups consistent across view boundaries?
* Are intensive data aggregations offloaded onto isolated thread workers?


---# DECISIONS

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

---# CURRENT TASK

# Active Project Task

* **Task ID:** TASK-001
* **Title:** Exterminate Multi-Window Popup Systems & Enforce Unified Dynamic Frame Switching
* **Objective:** Completely eradicate the generation of secondary `CTkToplevel` popup structures across the application layout lifecycle. Migrate the system framework to run within a unified parent frame environment using a managed frame switching registry.
* **Background:** The codebase launches detached operational blocks (Resource Vault, Setup Wizard, Live Report Card) into unanchored window nodes, which degrades user tracking continuity, causes window layout focus bugs on standard desktop environments, and drops performance valuations during buyer technical review phases.
* **Requirements:**
    1. Create a central dictionary mapping context views inside the main application constructor class loop.
    2. Enforce clean `.pack_forget()` layouts or grid state clear routines to transition screens seamlessly without flashing dark spaces.
    3. Ensure user interaction histories pass parameter objects down safely through specific initialization triggers instead of global flags.
* **Constraints:**
    * Absolutely no allocation of separate `CTkToplevel` components.
    * Maintain precise scaling compatibility across standard high-DPI desktop view configurations.
* **Files Affected:**
    * `/src/core/main.py`
    * `/src/ui/login.py`
    * `/src/ui/recovery.py`
    * `/src/ui/dashboard.py`
* **Acceptance Criteria:**
    * Complete application loops run continuously from an active single-window process tree.
    * View changes execute immediately under 10ms with no window drawing delay or viewport background flashes.
* **Assigned Agent:** UI Engineer (`AGENTS/frontend.md`)
* **Status:** In-Progress
* **Notes:** Complete this structural reorganization before moving downstream backend security or indexing changes into place.

---# CURRENT STATE

current_state: IDLE
pipeline_stage: merge
owner: orchestrator
task_id: TASK-001
assigned: None
review: None
qa: None
docs: False
merge: False

---# USER OBJECTIVE

Complete the structural reorganization of the UI to eliminate multi-window popups and enforce unified dynamic frame switching.


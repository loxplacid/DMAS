# Master Project Backlog

## Overview
This file tracks all systemic tasks required to stabilize, refactor, and prepare the software for production-grade deployment and institutional acquisition. Tasks are categorized by type and sorted strictly by global execution priority.

---

## [P1] Critical Core Refactoring (Highest Priority)

### Task ID: BL-001
* **Title:** Migrate Remaining Standalone Subframes to Single-Window Layout
* **Epic:** Single-Window Architecture Transition
* **Feature:** Main System Window Environment
* **Type:** Technical Debt
* **Priority:** P1
* **Dependencies:** None
* **Estimated Complexity:** High
* **Estimated Time:** 12 Hours
* **Status:** Open
* **Blocked By:** None
* **Assigned Agent:** UI Engineer (`AGENTS/frontend.md`)

### Task ID: BL-002
* **Title:** Fix Character Encoding Artifacts across Windows Client Systems
* **Epic:** System Stabilization
* **Feature:** Global Core UI Rendering
* **Type:** Bug
* **Priority:** P1
* **Dependencies:** None
* **Estimated Complexity:** Medium
* **Estimated Time:** 4 Hours
* **Status:** Open
* **Blocked By:** None
* **Assigned Agent:** Senior Backend Engineer (`AGENTS/backend.md`)

---

## [P2] Identity Security & Performance

### Task ID: BL-003
* **Title:** Implement 2-Step Identity Verification Flow in Password Recovery Window
* **Epic:** Security Hardening
* **Feature:** Account Recovery Wizard
* **Type:** Feature
* **Priority:** P2
* **Dependencies:** BL-001
* **Estimated Complexity:** Medium
* **Estimated Time:** 6 Hours
* **Status:** Open
* **Blocked By:** BL-001
* **Assigned Agent:** Senior Backend Engineer (`AGENTS/backend.md`) / UI Engineer (`AGENTS/frontend.md`)

### Task ID: BL-004
* **Title:** Offload Aggregation Queries to Non-Blocking Thread Workers for Admin Dashboard
* **Epic:** Performance Optimization
* **Feature:** Admin Dash Metrics View
* **Type:** Technical Debt
* **Priority:** P2
* **Dependencies:** None
* **Estimated Complexity:** High
* **Estimated Time:** 8 Hours
* **Status:** Open
* **Blocked By:** None
* **Assigned Agent:** Senior Backend Engineer (`AGENTS/backend.md`)

### Task ID: BL-005
* **Title:** Implement Mapped Database Indexes on Relational Lookup Fields
* **Epic:** Database Performance
* **Feature:** Relational Core Cache
* **Type:** Enhancement
* **Priority:** P2
* **Dependencies:** None
* **Estimated Complexity:** Low
* **Estimated Time:** 3 Hours
* **Status:** Open
* **Blocked By:** None
* **Assigned Agent:** Lead Database Engineer (`AGENTS/database.md`)

---

## [P3] Interface Ergonomics & Polish

### Task ID: BL-006
* **Title:** Standardize Layout Spacing, Typography Weights, and Component Corner Radii
* **Epic:** Visual System Overhaul
* **Feature:** Global Theme Configuration
* **Type:** Enhancement
* **Priority:** P3
* **Dependencies:** BL-001
* **Estimated Complexity:** Medium
* **Estimated Time:** 10 Hours
* **Status:** Open
* **Blocked By:** BL-001
* **Assigned Agent:** UI Engineer (`AGENTS/frontend.md`)

### Task ID: BL-007
* **Title:** Implement Inline Validation Messages to Replace Legacy Alert Popups
* **Epic:** Visual System Overhaul
* **Feature:** Form Input Validation Elements
* **Type:** Enhancement
* **Priority:** P3
* **Dependencies:** BL-006
* **Estimated Complexity:** Medium
* **Estimated Time:** 7 Hours
* **Status:** Open
* **Blocked By:** BL-006
* **Assigned Agent:** UI Engineer (`AGENTS/frontend.md`)
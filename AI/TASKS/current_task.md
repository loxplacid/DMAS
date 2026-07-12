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
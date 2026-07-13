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
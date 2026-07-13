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

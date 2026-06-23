# Modern UI Configuration — Zinc/Slate Elite Theme
INTER_FAMILY = "Inter"
LEXEND_FAMILY = "Lexend"

class ModernColors:
    # ── Backgrounds ───────────────────────────────────────────────────────────
    BG_DEEP       = ("#F4F7FE", "#09090B")   # Cool off-white / Zinc-950
    BG_CARD       = ("#FFFFFF", "#18181B")   # Pure white cards / Zinc-900
    BG_ELEVATED   = ("#EEF2FB", "#27272A")   # Slightly deeper off-white / Zinc-800
    BG_GLASS      = ("#F0F4FC", "#1C1C1F")   # Sidebar tint
    BG_SIDEBAR    = ("#F8FAFF", "#111113")   # Sidebar — barely-blue white

    # ── Borders ───────────────────────────────────────────────────────────────
    BORDER        = ("#E2E8F0", "#27272A")   # Slate-200 / Zinc-800
    BORDER_LIGHT  = ("#CBD5E1", "#3F3F46")   # Slate-300 / Zinc-700

    # ── Text ──────────────────────────────────────────────────────────────────
    TEXT_PRIMARY   = ("#1A202C", "#FAFAFA")  # Near-black / Zinc-50
    TEXT_SECONDARY = ("#4A5568", "#A1A1AA")  # Slate-600 / Zinc-400
    TEXT_MUTED     = ("#718096", "#71717A")  # Slate-500

    # ── Accent (Indigo — softer than pure #4F46E5) ────────────────────────────
    PRIMARY        = ("#4318FF", "#6366F1")  # Deep Indigo / Indigo-500
    PRIMARY_HOVER  = ("#3311CC", "#4F46E5")  # Darker indigo hover
    PRIMARY_SOFT   = ("#EEF2FF", "#1E1B4B")  # Tinted bg for ghost buttons
    ACCENT         = ("#5E72E4", "#818CF8")  # Slate-blue accent

    # ── Semantic ──────────────────────────────────────────────────────────────
    STATUS_ACTIVE  = ("#059669", "#10B981")  # Emerald
    STATUS_WARN    = ("#D97706", "#F59E0B")  # Amber
    STATUS_DANGER  = ("#DC2626", "#EF4444")  # Red
    SHADOW         = ("#000000", "#000000")


class ModernFonts:
    FAMILY = INTER_FAMILY  # Backward compatibility for main.py legacy refs
    # Typography Scale (per task spec)
    # Element     | Font     | Size | Weight
    # Logo(SDMAS) | Lexend   | 30   | bold  
    # Section     | Inter    | 20   | semibold
    # Card Title  | Inter    | 16   | medium
    # Body        | Inter    | 13   | regular
    # Muted       | Inter    | 11   | light

    HEADER_SIZE    = 20   # Section titles
    SUBHEADER_SIZE = 16   # Card titles
    BODY_SIZE      = 13   # Body text
    CAPTION_SIZE   = 11   # Muted text
    NAV_SIZE       = 12   # Sidebar nav

    @staticmethod
    def logo():
        """Lexend Bold 30 for SDMAS logo."""
        return (LEXEND_FAMILY, 30, "bold")

    @staticmethod
    def header():
        """Inter semibold 20 for section titles."""
        return (INTER_FAMILY, ModernFonts.HEADER_SIZE, "bold")

    @staticmethod
    def subheader():
        """Inter medium 16 for card titles."""
        return (INTER_FAMILY, ModernFonts.SUBHEADER_SIZE, "normal")

    @staticmethod
    def body():
        """Inter regular 13 for body text."""
        return (INTER_FAMILY, ModernFonts.BODY_SIZE, "normal")

    @staticmethod
    def caption():
        """Inter light 11 for muted text."""
        return (INTER_FAMILY, ModernFonts.CAPTION_SIZE, "normal")

    @staticmethod
    def nav():
        """Inter medium 12 for navigation."""
        return (INTER_FAMILY, ModernFonts.NAV_SIZE, "normal")


# Demo data for testing
DEMO_STUDENTS = [
    {"id": 1, "name": "Alice Johnson", "roll_no": "C10-001", "class_name": "Class 10", "avg_score": 85.5, "status": "active"},
    {"id": 2, "name": "Bob Smith",     "roll_no": "C10-002", "class_name": "Class 10", "avg_score": 72.3, "status": "active"},
    {"id": 3, "name": "Charlie Brown", "roll_no": "C10-003", "class_name": "Class 10", "avg_score": 45.8, "status": "inactive"},
    {"id": 4, "name": "Diana Prince",  "roll_no": "C11-001", "class_name": "Class 11", "avg_score": 91.2, "status": "active"},
    {"id": 5, "name": "Ethan Hunt",    "roll_no": "C11-002", "class_name": "Class 11", "avg_score": 78.9, "status": "active"},
]

DEMO_SCORES = {
    1: [{"subject": "Math", "score": 88}, {"subject": "Science", "score": 83}],
    2: [{"subject": "Math", "score": 75}, {"subject": "Science", "score": 70}],
    3: [{"subject": "Math", "score": 42}, {"subject": "Science", "score": 48}],
    4: [{"subject": "Math", "score": 95}, {"subject": "Science", "score": 89}],
    5: [{"subject": "Math", "score": 80}, {"subject": "Science", "score": 77}],
}


class Spacing:
    """Consistent spacing scale matching design system."""
    XS   = 4   # Micro padding
    S    = 8   # Tight spacing
    M    = 16  # Cards, margins (sidebar right-margin)
    L    = 20  # Section padding  
    XL   = 24  # Major sections, KPI gaps
    SECTION = 24
    MAJOR  = 32 # Card internal padding
    PAGE   = 48 # Window padding


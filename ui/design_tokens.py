"""
Design Tokens — Single source of truth for all visual properties.

6 Premium Themes · Inter Font · Modular Typography Scale · 4px Spacing Grid
Every UI component reads from here. No hardcoded colors anywhere else.
"""
import os

# ── Font paths ─────────────────────────────────────────────────────────────
FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "fonts")

FONT_FILES = {
    "regular":    os.path.join(FONT_DIR, "Inter-Regular.ttf"),
    "medium":     os.path.join(FONT_DIR, "Inter-Medium.ttf"),
    "semibold":   os.path.join(FONT_DIR, "Inter-SemiBold.ttf"),
    "bold":       os.path.join(FONT_DIR, "Inter-Bold.ttf"),
    "extrabold":  os.path.join(FONT_DIR, "Inter-ExtraBold.ttf"),
}

FONT_FAMILY = "Inter"
FONT_FALLBACK = "'Inter', 'Segoe UI', 'SF Pro Display', system-ui, sans-serif"

# ── Typography scale (1.25 modular) ───────────────────────────────────────
TYPO = {
    "2xs":  9,
    "xs":   10,
    "sm":   11,
    "md":   13,
    "lg":   15,
    "xl":   18,
    "2xl":  22,
    "3xl":  28,
    "4xl":  34,
}

# ── Spacing scale (4px base grid) ─────────────────────────────────────────
SPACE = {
    "2xs":  2,
    "xs":   4,
    "sm":   6,
    "md":   8,
    "lg":   12,
    "xl":   16,
    "2xl":  20,
    "3xl":  24,
    "4xl":  32,
}

# ── Radius scale ──────────────────────────────────────────────────────────
RADIUS = {
    "xs":   4,
    "sm":   8,
    "md":   12,
    "lg":   16,
    "xl":   20,
    "2xl":  24,
    "pill": 999,
}

# ── Animation durations (ms) ──────────────────────────────────────────────
ANIM = {
    "instant":  80,
    "fast":     150,
    "normal":   250,
    "slow":     350,
    "reveal":   500,
}


# ── 6 Premium Theme Palettes ──────────────────────────────────────────────

THEMES = {
    # ── 0. Daylight — Clean, light interface ────────────────────────────────
    "daylight": {
        "id":   "daylight",
        "name": "Daylight",
        "icon": "☀️",
        "is_dark": False,
        "surface_0":    "#F2F2F7",      # App background
        "surface_1":    "#FFFFFF",      # Card background
        "surface_2":    "#F5F5F5",      # Elevated / hover
        "surface_3":    "#E5E5EA",      # Active / dropdown
        "surface_4":    "#D1D1D6",      # Highest elevation
        "border_subtle":  "#E5E5EA",
        "border_default": "#D1D1D6",
        "border_strong":  "#C7C7CC",
        "border_accent":  "#007AFF",
        "text_primary":   "#000000",
        "text_secondary": "#3C3C43",
        "text_tertiary":  "#8E8E93",
        "text_inverse":   "#FFFFFF",
        "accent":         "#007AFF",
        "accent_hover":   "#0051FF",
        "accent_pressed": "#0040CC",
        "accent_subtle":  "#007AFF1F",
        "accent_glow":    "#007AFF33",
        "success":        "#34C759",
        "success_subtle": "#34C7591F",
        "warning":        "#FFCC00",
        "error":          "#FF3B30",
        "error_subtle":   "#FF3B301F",
        "info":           "#5AC8FA",
        "toggle_off":     "#E5E5EA",
        "toggle_on":      "#34C759",
        "scrollbar":      "#D1D1D6",
        "scrollbar_hover":"#C7C7CC",
    },
    
    # ── 1. Midnight Pro — Pure OLED dark, iOS-inspired ─────────────────────
    "midnight_pro": {
        "id":   "midnight_pro",
        "name": "Midnight Pro",
        "icon": "🌙",
        "is_dark": True,
        # Surfaces (dark → light layering)
        "surface_0":    "#000000",      # Deepest / OLED black
        "surface_1":    "#0A0A0C",      # Card background
        "surface_2":    "#141416",      # Elevated / hover
        "surface_3":    "#1C1C1E",      # Active / dropdown
        "surface_4":    "#2C2C2E",      # Highest elevation
        # Borders
        "border_subtle":  "#1A1A1C",
        "border_default": "#2C2C2E",
        "border_strong":  "#3A3A3C",
        "border_accent":  "#0A84FF",
        # Text
        "text_primary":   "#F2F2F7",
        "text_secondary": "#AEAEB2",
        "text_tertiary":  "#636366",
        "text_inverse":   "#000000",
        # Accent
        "accent":         "#0A84FF",
        "accent_hover":   "#409CFF",
        "accent_pressed": "#0066CC",
        "accent_subtle":  "#0A84FF1F",   # 12% opacity
        "accent_glow":    "#0A84FF33",   # 20% opacity
        # Semantic
        "success":        "#30D158",
        "success_subtle": "#30D1581F",
        "warning":        "#FFD60A",
        "error":          "#FF453A",
        "error_subtle":   "#FF453A1F",
        "info":           "#64D2FF",
        # Toggle
        "toggle_off":     "#48484A",
        "toggle_on":      "#30D158",
        # Scrollbar
        "scrollbar":      "#48484A",
        "scrollbar_hover":"#636366",
    },



    # ── 3. Ocean Deep — Deep navy, teal accent ─────────────────────────────
    "ocean_deep": {
        "id":   "ocean_deep",
        "name": "Ocean Deep",
        "icon": "🌊",
        "is_dark": True,
        "surface_0":    "#0B1120",
        "surface_1":    "#0F1729",
        "surface_2":    "#151E33",
        "surface_3":    "#1B263D",
        "surface_4":    "#243048",
        "border_subtle":  "#1B263D",
        "border_default": "#2A3A55",
        "border_strong":  "#3A4E6A",
        "border_accent":  "#00D4AA",
        "text_primary":   "#E8EDF5",
        "text_secondary": "#8899B0",
        "text_tertiary":  "#5A6E88",
        "text_inverse":   "#0B1120",
        "accent":         "#00D4AA",
        "accent_hover":   "#00E8BC",
        "accent_pressed": "#00B892",
        "accent_subtle":  "#00D4AA1F",
        "accent_glow":    "#00D4AA33",
        "success":        "#00E676",
        "success_subtle": "#00E6761F",
        "warning":        "#FFB74D",
        "error":          "#FF5252",
        "error_subtle":   "#FF52521F",
        "info":           "#40C4FF",
        "toggle_off":     "#2A3A55",
        "toggle_on":      "#00D4AA",
        "scrollbar":      "#2A3A55",
        "scrollbar_hover":"#3A4E6A",
    },

    # ── 4. Nord Frost — Arctic cool, pastel blue ───────────────────────────
    "nord_frost": {
        "id":   "nord_frost",
        "name": "Nord Frost",
        "icon": "🧊",
        "is_dark": True,
        "surface_0":    "#2E3440",
        "surface_1":    "#333A47",
        "surface_2":    "#3B4252",
        "surface_3":    "#434C5E",
        "surface_4":    "#4C566A",
        "border_subtle":  "#3B4252",
        "border_default": "#4C566A",
        "border_strong":  "#5E6779",
        "border_accent":  "#88C0D0",
        "text_primary":   "#ECEFF4",
        "text_secondary": "#D8DEE9",
        "text_tertiary":  "#7B88A0",
        "text_inverse":   "#2E3440",
        "accent":         "#88C0D0",
        "accent_hover":   "#8FBCBB",
        "accent_pressed": "#6EA8B8",
        "accent_subtle":  "#88C0D01F",
        "accent_glow":    "#88C0D033",
        "success":        "#A3BE8C",
        "success_subtle": "#A3BE8C1F",
        "warning":        "#EBCB8B",
        "error":          "#BF616A",
        "error_subtle":   "#BF616A1F",
        "info":           "#81A1C1",
        "toggle_off":     "#4C566A",
        "toggle_on":      "#A3BE8C",
        "scrollbar":      "#4C566A",
        "scrollbar_hover":"#5E6779",
    },

    # ── 5. Dracula — Deep purple, pink accent ──────────────────────────────
    "dracula": {
        "id":   "dracula",
        "name": "Dracula",
        "icon": "🧛",
        "is_dark": True,
        "surface_0":    "#21222C",
        "surface_1":    "#272935",
        "surface_2":    "#2D303E",
        "surface_3":    "#343746",
        "surface_4":    "#414558",
        "border_subtle":  "#2D303E",
        "border_default": "#414558",
        "border_strong":  "#565A6E",
        "border_accent":  "#BD93F9",
        "text_primary":   "#F8F8F2",
        "text_secondary": "#C0C0D0",
        "text_tertiary":  "#6272A4",
        "text_inverse":   "#21222C",
        "accent":         "#BD93F9",
        "accent_hover":   "#CDA4FF",
        "accent_pressed": "#A87EE0",
        "accent_subtle":  "#BD93F91F",
        "accent_glow":    "#BD93F933",
        "success":        "#50FA7B",
        "success_subtle": "#50FA7B1F",
        "warning":        "#F1FA8C",
        "error":          "#FF5555",
        "error_subtle":   "#FF55551F",
        "info":           "#8BE9FD",
        "toggle_off":     "#414558",
        "toggle_on":      "#50FA7B",
        "scrollbar":      "#414558",
        "scrollbar_hover":"#565A6E",
    },

    # ── 6. Sunset Glow — Warm amber, coral accent ─────────────────────────
    "sunset_glow": {
        "id":   "sunset_glow",
        "name": "Sunset Glow",
        "icon": "🌅",
        "is_dark": True,
        "surface_0":    "#1A1211",
        "surface_1":    "#201816",
        "surface_2":    "#2A201D",
        "surface_3":    "#342924",
        "surface_4":    "#40332E",
        "border_subtle":  "#2A201D",
        "border_default": "#40332E",
        "border_strong":  "#574840",
        "border_accent":  "#FF6B47",
        "text_primary":   "#F5EDE8",
        "text_secondary": "#B8A8A0",
        "text_tertiary":  "#7A6A62",
        "text_inverse":   "#1A1211",
        "accent":         "#FF6B47",
        "accent_hover":   "#FF8566",
        "accent_pressed": "#E05A3A",
        "accent_subtle":  "#FF6B471F",
        "accent_glow":    "#FF6B4733",
        "success":        "#7BC67E",
        "success_subtle": "#7BC67E1F",
        "warning":        "#FFBA49",
        "error":          "#FF5555",
        "error_subtle":   "#FF55551F",
        "info":           "#72B5E4",
        "toggle_off":     "#40332E",
        "toggle_on":      "#7BC67E",
        "scrollbar":      "#40332E",
        "scrollbar_hover":"#574840",
    },
}


# ── Theme-to-legacy adapter ───────────────────────────────────────────────
# Maps new token names to old keys used by existing code
# This allows gradual migration

def to_legacy(t: dict) -> dict:
    """Convert new token-based theme to legacy key format for backward compat."""
    return {
        "name":       t["name"],
        "bg":         t["surface_0"],
        "bg2":        t["surface_1"],
        "brd":        t["border_default"],
        "fg":         t["text_primary"],
        "fg2":        t["text_secondary"],
        "accent":     t["accent"],
        "btn_t":      t["text_inverse"] if t.get("is_dark") else "#FFFFFF",
        "toggle_off": t["toggle_off"],
        "toggle_on":  t["toggle_on"],
        # Extended keys
        "surface_2":      t["surface_2"],
        "surface_3":      t["surface_3"],
        "surface_4":      t["surface_4"],
        "border_subtle":  t["border_subtle"],
        "border_strong":  t["border_strong"],
        "border_accent":  t["border_accent"],
        "text_tertiary":  t["text_tertiary"],
        "text_inverse":   t["text_inverse"],
        "accent_hover":   t["accent_hover"],
        "accent_pressed": t["accent_pressed"],
        "accent_subtle":  t["accent_subtle"],
        "accent_glow":    t["accent_glow"],
        "success":        t["success"],
        "success_subtle": t["success_subtle"],
        "warning":        t["warning"],
        "error":          t["error"],
        "error_subtle":   t["error_subtle"],
        "info":           t["info"],
        "scrollbar":      t["scrollbar"],
        "scrollbar_hover":t["scrollbar_hover"],
        "is_dark":        t.get("is_dark", True),
        "icon":           t.get("icon", "🎨"),
        "id":             t.get("id", "midnight_pro"),
    }


def generate_qss(t: dict) -> str:
    """Generate complete QSS from a theme token dict. Enhanced ScrollArea + Glow buttons."""
    ff = FONT_FALLBACK
    return f"""
/* StudySupporter — Auto-generated from design tokens */
/* Theme: {t['name']} */

QWidget {{
    font-family: {ff};
    font-size: {TYPO['md']}px;
    color: {t['text_primary']};
}}

QToolTip {{
    background: {t['surface_3']};
    color: {t['text_primary']};
    border: 1px solid {t['border_default']};
    border-radius: {RADIUS['sm']}px;
    padding: {SPACE['xs']}px {SPACE['md']}px;
    font-size: {TYPO['sm']}px;
}}

/* ── Scroll Area Full Fix () ─────────────────────────────────── */
QScrollArea {{
    background: transparent;
    border: none;
}}
QScrollArea > QWidget {{
    background: transparent;
}}
QScrollArea > QWidget > QWidget {{
    background: transparent;
}}
QScrollArea QAbstractScrollArea {{
    background: transparent;
    border: none;
}}
QScrollArea QWidget#qt_scrollarea_viewport {{
    background: transparent;
}}

/* Scroll bars — minimal ink, widen on hover */
QScrollBar:vertical {{
    width: 5px;
    background: transparent;
    margin: 0;
    border-radius: 2px;
}}
QScrollBar::handle:vertical {{
    background: {t['scrollbar']};
    border-radius: 2px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: {t['scrollbar_hover']};
    width: 7px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}
QScrollBar:horizontal {{
    height: 5px;
    background: transparent;
}}
QScrollBar::handle:horizontal {{
    background: {t['scrollbar']};
    border-radius: 2px;
}}

/* Progress bar */
QProgressBar {{
    border: none;
    border-radius: 3px;
    background: {t['surface_2']};
    height: 5px;
}}
QProgressBar::chunk {{
    background: {t['accent']};
    border-radius: 3px;
}}

/* Menu */
QMenu {{
    background: {t['surface_1']};
    color: {t['text_primary']};
    border: 1px solid {t['border_default']};
    border-radius: {RADIUS['md']}px;
    padding: {SPACE['xs']}px;
}}
QMenu::item {{
    padding: {SPACE['md']}px {SPACE['xl']}px;
    border-radius: {SPACE['md']}px;
}}
QMenu::item:selected {{
    background: {t['accent']};
    color: #FFFFFF;
}}
QMenu::item:disabled {{
    color: {t['text_tertiary']};
}}
QMenu::separator {{
    height: 1px;
    background: {t['border_subtle']};
    margin: {SPACE['xs']}px {SPACE['md']}px;
}}

/* Combo box */
QComboBox {{
    background: {t['surface_2']};
    color: {t['text_primary']};
    border: 1px solid {t['border_default']};
    border-radius: {RADIUS['sm']}px;
    padding: {SPACE['sm']}px {SPACE['lg']}px;
    min-width: 100px;
    font-weight: 500;
}}
QComboBox:hover {{
    border-color: {t['accent']};
    background: {t['surface_3']};
}}
QComboBox:focus {{
    border-color: {t['accent']};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox QAbstractItemView {{
    background: {t['surface_2']};
    color: {t['text_primary']};
    border: 1px solid {t['border_default']};
    border-radius: {RADIUS['sm']}px;
    selection-background-color: {t['accent']};
    selection-color: #FFFFFF;
    outline: none;
    padding: {SPACE['xs']}px;
}}

/* Line edit */
QLineEdit {{
    background: {t['surface_2']};
    color: {t['text_primary']};
    border: 1px solid {t['border_default']};
    border-radius: {RADIUS['sm']}px;
    padding: {SPACE['md']}px {SPACE['lg']}px;
    selection-background-color: {t['accent']};
    font-weight: 400;
}}
QLineEdit:hover {{
    border-color: {t['border_strong']};
}}
QLineEdit:focus {{
    border-color: {t['accent']};
}}
QLineEdit::placeholder {{
    color: {t['text_tertiary']};
}}

/* ── Push button base — Glow on hover () ───────────────────── */
QPushButton {{
    background: {t['surface_3']};
    color: {t['text_primary']};
    border: 1px solid {t['border_default']};
    border-radius: {RADIUS['sm']}px;
    padding: {SPACE['md']}px {SPACE['xl']}px;
    font-weight: 600;
    font-size: {TYPO['md']}px;
}}
QPushButton:hover {{
    background: {t['surface_4']};
    border: 2px solid {t['accent']};
}}
QPushButton:pressed {{
    background: {t['surface_2']};
    border: 2px solid {t['accent_pressed']};
}}

/* Text edit */
QTextEdit {{
    background: {t['surface_2']};
    color: {t['text_primary']};
    border: 1px solid {t['border_default']};
    border-radius: {RADIUS['sm']}px;
    selection-background-color: {t['accent']};
    font-weight: 400;
}}
QTextEdit:focus {{
    border-color: {t['accent']};
}}

/* Message box */
QMessageBox {{
    background: {t['surface_0']};
    color: {t['text_primary']};
}}
QMessageBox QPushButton {{
    min-width: 80px;
    min-height: 32px;
}}

/* File dialog */
QFileDialog {{
    background: {t['surface_0']};
    color: {t['text_primary']};
}}

/* Label — prevent border inheritance */
QLabel {{
    border: none;
    background: transparent;
}}
"""


# ── Theme order for UI ────────────────────────────────────────────────────
THEME_ORDER = [
    "daylight",
    "midnight_pro",

    "ocean_deep",
    "nord_frost",
    "dracula",
    "sunset_glow",
]

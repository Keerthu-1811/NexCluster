"""
NexCluster - High-Contrast OEM Automotive Theme Palettes
Tuned specifically for real 5-inch LCD panels (bright highlights, deep contrast, vibrant glows).
"""

from PyQt5.QtGui import QColor


class SportTheme:
    """Sport Mode / Performance Cockpit (Crimson & Carbon)"""
    NAME = "SPORT"

    BG_HOOD = QColor("#05070b")
    BG_CLUSTER = QColor("#0b0f17")
    BG_DIAL = QColor("#070a10")
    BG_PANEL = QColor("#111724")

    BEZEL_OUTER = QColor("#475569")
    BEZEL_INNER = QColor("#1e293b")
    BEZEL_HIGHLIGHT = QColor("#94a3b8")

    ACCENT_GLOW = QColor("#ff1744")
    ACCENT_CORE = QColor("#ff6b81")
    ACCENT_SOFT = QColor(255, 23, 68, 70)
    ACCENT_HALO = QColor(255, 23, 68, 35)
    ACCENT_DIM = QColor("#3b0d17")

    NEEDLE_COLOR = QColor("#ff2a4b")
    NEEDLE_GLOW = QColor(255, 42, 75, 110)
    NEEDLE_HUB = QColor("#1e293b")
    NEEDLE_HUB_RING = QColor("#cbd5e1")

    TEXT_PRIMARY = QColor("#ffffff")
    TEXT_SECONDARY = QColor("#cbd5e1")   # High contrast on 5" LCD
    TEXT_MUTED = QColor("#94a3b8")       # Bright enough to read clearly on LCD
    TICK_MAJOR = QColor("#f8fafc")
    TICK_MINOR = QColor("#64748b")
    TICK_REDLINE = QColor("#ff2a4b")

    FUEL_COLOR = QColor("#ff3d5a")
    FUEL_WARNING = QColor("#ffab00")
    BATT_COLOR = QColor("#00e676")
    BATT_WARNING = QColor("#ff3d00")

    NAV_ARROW = QColor("#ff2a4b")
    NAV_ARROW_BG = QColor(255, 23, 68, 45)
    RIBBON_GLOW = QColor("#ff1744")
    LANE_COLOR = QColor(255, 23, 68, 85)

    BLINKER_ON = QColor("#00e676")
    BLINKER_OFF = QColor("#243244")


class EcoTheme:
    """Eco Mode / Futuristic EV-GT Cockpit (Electric Cyan & Titanium)"""
    NAME = "ECO"

    BG_HOOD = QColor("#05080f")
    BG_CLUSTER = QColor("#09101d")
    BG_DIAL = QColor("#060b14")
    BG_PANEL = QColor("#0f192b")

    BEZEL_OUTER = QColor("#475569")
    BEZEL_INNER = QColor("#1e293b")
    BEZEL_HIGHLIGHT = QColor("#94a3b8")

    ACCENT_GLOW = QColor("#00e5ff")
    ACCENT_CORE = QColor("#84ffff")
    ACCENT_SOFT = QColor(0, 229, 255, 65)
    ACCENT_HALO = QColor(0, 229, 255, 32)
    ACCENT_DIM = QColor("#0a2d3d")

    NEEDLE_COLOR = QColor("#00e5ff")
    NEEDLE_GLOW = QColor(0, 229, 255, 110)
    NEEDLE_HUB = QColor("#1e293b")
    NEEDLE_HUB_RING = QColor("#cbd5e1")

    TEXT_PRIMARY = QColor("#ffffff")
    TEXT_SECONDARY = QColor("#cbd5e1")
    TEXT_MUTED = QColor("#94a3b8")
    TICK_MAJOR = QColor("#f8fafc")
    TICK_MINOR = QColor("#64748b")
    TICK_REDLINE = QColor("#ff3d00")

    FUEL_COLOR = QColor("#00e5ff")
    FUEL_WARNING = QColor("#ffab00")
    BATT_COLOR = QColor("#00e676")
    BATT_WARNING = QColor("#ff3d00")

    NAV_ARROW = QColor("#00e5ff")
    NAV_ARROW_BG = QColor(0, 229, 255, 42)
    RIBBON_GLOW = QColor("#00e5ff")
    LANE_COLOR = QColor(0, 229, 255, 85)

    BLINKER_ON = QColor("#00e676")
    BLINKER_OFF = QColor("#243244")


class DayTheme:
    """Day Mode / Sport Daylight High-Glare Visibility"""
    NAME = "DAY"

    BG_HOOD = QColor("#cbd5e1")
    BG_CLUSTER = QColor("#e2e8f0")
    BG_DIAL = QColor("#f8fafc")
    BG_PANEL = QColor("#ffffff")

    BEZEL_OUTER = QColor("#64748b")
    BEZEL_INNER = QColor("#cbd5e1")
    BEZEL_HIGHLIGHT = QColor("#ffffff")

    ACCENT_GLOW = QColor("#dc2626")
    ACCENT_CORE = QColor("#b91c1c")
    ACCENT_SOFT = QColor(220, 38, 38, 45)
    ACCENT_HALO = QColor(220, 38, 38, 25)
    ACCENT_DIM = QColor("#cbd5e1")

    NEEDLE_COLOR = QColor("#dc2626")
    NEEDLE_GLOW = QColor(220, 38, 38, 70)
    NEEDLE_HUB = QColor("#334155")
    NEEDLE_HUB_RING = QColor("#94a3b8")

    TEXT_PRIMARY = QColor("#0f172a")
    TEXT_SECONDARY = QColor("#334155")
    TEXT_MUTED = QColor("#475569")
    TICK_MAJOR = QColor("#0f172a")
    TICK_MINOR = QColor("#64748b")
    TICK_REDLINE = QColor("#dc2626")

    FUEL_COLOR = QColor("#dc2626")
    FUEL_WARNING = QColor("#d97706")
    BATT_COLOR = QColor("#059669")
    BATT_WARNING = QColor("#dc2626")

    NAV_ARROW = QColor("#dc2626")
    NAV_ARROW_BG = QColor(220, 38, 38, 32)
    RIBBON_GLOW = QColor("#dc2626")
    LANE_COLOR = QColor(220, 38, 38, 65)

    BLINKER_ON = QColor("#16a34a")
    BLINKER_OFF = QColor("#94a3b8")


class DayEcoTheme(DayTheme):
    """Day Mode / Eco Driving (Cobalt Blue Accents)"""
    ACCENT_GLOW = QColor("#0284c7")
    ACCENT_CORE = QColor("#0369a1")
    ACCENT_SOFT = QColor(2, 132, 199, 45)
    ACCENT_HALO = QColor(2, 132, 199, 25)
    NEEDLE_COLOR = QColor("#0284c7")
    NEEDLE_GLOW = QColor(2, 132, 199, 70)
    FUEL_COLOR = QColor("#0284c7")
    NAV_ARROW = QColor("#0284c7")
    NAV_ARROW_BG = QColor(2, 132, 199, 32)
    RIBBON_GLOW = QColor("#0284c7")
    LANE_COLOR = QColor(2, 132, 199, 65)


def get_cluster_theme(drive_mode: str, day_night: str):
    """Select the active theme based on Day/Night sensor and Drive Mode."""
    is_sport = (drive_mode.upper() == "SPORT")
    if day_night.upper() == "DAY":
        return DayTheme if is_sport else DayEcoTheme
    return SportTheme if is_sport else EcoTheme

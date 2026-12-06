"""Visteon Companion palette adapted for the Pi instrument display."""

from types import SimpleNamespace

from PyQt5.QtGui import QColor

ORANGE = "#F58220"
BLUE = "#0066CC"
DARK_BLUE = "#4D9FFF"


def _alpha(value, opacity):
    color = QColor(value)
    color.setAlpha(opacity)
    return color


def _palette(day, sport):
    surface = "#FFFFFF" if day else "#000000"
    panel = "#F5F5F5" if day else "#161616"
    border = "#E5E5E5" if day else "#292929"
    primary = "#171717" if day else "#F5F5F5"
    muted = "#737373" if day else "#A3A3A3"
    blue = BLUE if day else DARK_BLUE
    accent = ORANGE if sport else blue
    accent_text = "#9F4300" if sport and day else accent
    warning = "#B42318" if day else "#FF7468"
    fuel = "#A95100" if day else ORANGE
    success = "#16794E" if day else "#54D99B"
    colors = dict(
        BG_HOOD=surface, BG_CLUSTER=surface, BG_DIAL=surface, BG_PANEL=panel,
        BEZEL_OUTER=border, BEZEL_INNER=border, BEZEL_HIGHLIGHT=border,
        BRAND=ORANGE, ACCENT_GLOW=accent, ACCENT_CORE=accent_text, ACCENT_DIM=border,
        NEEDLE_COLOR=accent, NEEDLE_HUB=panel, NEEDLE_HUB_RING=muted,
        TEXT_PRIMARY=primary, TEXT_SECONDARY=muted, TEXT_MUTED=muted,
        TICK_MAJOR=primary, TICK_MINOR=muted, TICK_REDLINE=warning,
        FUEL_COLOR=ORANGE, FUEL_WARNING=fuel, BATT_COLOR=blue, BATT_WARNING=warning,
        NAV_ARROW=blue, RIBBON_GLOW=accent, BLINKER_ON=success, BLINKER_OFF=border,
    )
    return SimpleNamespace(
        NAME="DAY" if day else ("SPORT" if sport else "ECO"),
        **{name: QColor(value) for name, value in colors.items()},
        ACCENT_SOFT=_alpha(accent, 42),
        ACCENT_HALO=_alpha(accent, 12),
        NEEDLE_GLOW=_alpha(accent, 42),
        NAV_ARROW_BG=_alpha(blue, 22),
        LANE_COLOR=_alpha(blue, 95),
    )


SportTheme = _palette(day=False, sport=True)
EcoTheme = _palette(day=False, sport=False)
DayTheme = _palette(day=True, sport=True)
DayEcoTheme = _palette(day=True, sport=False)


def get_cluster_theme(drive_mode: str, day_night: str):
    sport = drive_mode.upper() == "SPORT"
    if day_night.upper() == "DAY":
        return DayTheme if sport else DayEcoTheme
    return SportTheme if sport else EcoTheme

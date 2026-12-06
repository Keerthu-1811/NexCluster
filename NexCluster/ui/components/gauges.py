"""
NexCluster - Vehicle Health Gauges (Left Zone)
Renders the Fuel Level and Battery Voltage gauges with dynamic warning alerts.
"""

from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QColor, QFont, QPen, QBrush, QLinearGradient
from PyQt5.QtCore import Qt, QRectF
from ui.themes import get_theme
from core.vehicle_state import VehicleState
from config import settings

class VehicleHealthGauges(QWidget):
    def __init__(self, state: VehicleState, parent=None):
        super().__init__(parent)
        self.state = state
        self.setFixedWidth(240)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        theme = get_theme(self.state.day_night_mode)
        w = self.width()
        h = self.height()

        # Card container background
        card_rect = QRectF(10, 10, w - 20, h - 20)
        painter.setBrush(theme.BG_CARD)
        painter.setPen(QPen(theme.BG_CARD_BORDER, 1.5))
        painter.drawRoundedRect(card_rect, 12, 12)

        # -------------------------------------------------------------
        # 1. FUEL LEVEL SECTION (Top Half of Card)
        # -------------------------------------------------------------
        fuel_pct = self.state.fuel_level
        is_low_fuel = (fuel_pct <= settings.FUEL_LOW_WARNING)
        fuel_color = theme.GAUGE_FUEL_LOW if is_low_fuel else theme.GAUGE_FUEL

        # Section Title
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.setPen(theme.TEXT_SECONDARY)
        painter.drawText(26, 42, "FUEL LEVEL")

        # Numerical readout
        painter.setFont(QFont("Segoe UI", 26, QFont.Bold))
        painter.setPen(theme.TEXT_PRIMARY)
        painter.drawText(26, 82, f"{int(fuel_pct)}")
        
        painter.setFont(QFont("Segoe UI", 12, QFont.Bold))
        painter.setPen(theme.TEXT_MUTED)
        painter.drawText(82, 78, "%")

        # Warning indicator
        if is_low_fuel:
            painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
            painter.setPen(theme.GAUGE_FUEL_LOW)
            painter.drawText(125, 78, "[!] LOW FUEL")

        # Fuel Progress Bar (Horizontal Bar with curved corners)
        bar_x = 26
        bar_y = 100
        bar_w = w - 72
        bar_h = 16

        # Background track
        painter.setBrush(theme.BG_TRACK)
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(QRectF(bar_x, bar_y, bar_w, bar_h), 8, 8)

        # Filled portion
        fill_w = max(6.0, bar_w * (fuel_pct / 100.0))
        painter.setBrush(fuel_color)
        painter.drawRoundedRect(QRectF(bar_x, bar_y, fill_w, bar_h), 8, 8)

        # Fuel Markers (E, 1/2, F)
        painter.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
        painter.setPen(theme.TEXT_MUTED)
        painter.drawText(bar_x, bar_y + 30, "E")
        painter.drawText(bar_x + (bar_w // 2) - 8, bar_y + 30, "1/2")
        painter.drawText(bar_x + bar_w - 6, bar_y + 30, "F")

        # Divider line
        painter.setPen(QPen(theme.BG_CARD_BORDER, 1))
        painter.drawLine(20, h // 2 + 10, w - 20, h // 2 + 10)

        # -------------------------------------------------------------
        # 2. BATTERY VOLTAGE SECTION (Bottom Half of Card)
        # -------------------------------------------------------------
        batt_v = self.state.battery_voltage
        is_low_batt = (batt_v <= settings.BATTERY_LOW_WARNING)
        batt_color = theme.GAUGE_BATTERY_LOW if is_low_batt else theme.GAUGE_BATTERY

        batt_y_offset = h // 2 + 35

        # Section Title
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.setPen(theme.TEXT_SECONDARY)
        painter.drawText(26, batt_y_offset, "BATTERY VOLTAGE")

        # Numerical readout
        painter.setFont(QFont("Segoe UI", 26, QFont.Bold))
        painter.setPen(theme.TEXT_PRIMARY)
        painter.drawText(26, batt_y_offset + 40, f"{batt_v:.1f}")

        painter.setFont(QFont("Segoe UI", 12, QFont.Bold))
        painter.setPen(theme.TEXT_MUTED)
        painter.drawText(90, batt_y_offset + 36, "V")

        # Warning indicator
        if is_low_batt:
            painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
            painter.setPen(theme.GAUGE_BATTERY_LOW)
            painter.drawText(125, batt_y_offset + 36, "[!] LOW VOLT")

        # Battery Bar
        bar2_y = batt_y_offset + 56
        painter.setBrush(theme.BG_TRACK)
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(QRectF(bar_x, bar2_y, bar_w, bar_h), 8, 8)

        # Voltage scale: 10.0V to 15.0V
        v_min = settings.BATTERY_MIN_VOLTAGE
        v_max = settings.BATTERY_MAX_VOLTAGE
        fraction = max(0.0, min(1.0, (batt_v - v_min) / (v_max - v_min)))
        fill_w2 = max(6.0, bar_w * fraction)
        
        painter.setBrush(batt_color)
        painter.drawRoundedRect(QRectF(bar_x, bar2_y, fill_w2, bar_h), 8, 8)

        # Markers (10V, 12.5V, 15V)
        painter.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
        painter.setPen(theme.TEXT_MUTED)
        painter.drawText(bar_x, bar2_y + 30, "10V")
        painter.drawText(bar_x + (bar_w // 2) - 12, bar2_y + 30, "12.5V")
        painter.drawText(bar_x + bar_w - 18, bar2_y + 30, "15V")

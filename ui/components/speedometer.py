"""
NexCluster - Central Driving Dynamics & Speedometer (Center Zone)
Renders the primary digital speedometer dial, speed arc, gear selector, and RPM meter.
"""

from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QColor, QFont, QPen, QBrush, QConicalGradient
from PyQt5.QtCore import Qt, QRectF, QPointF
from ui.themes import get_theme
from core.vehicle_state import VehicleState
from config import settings

class SpeedometerWidget(QWidget):
    def __init__(self, state: VehicleState, parent=None):
        super().__init__(parent)
        self.state = state
        self.setFixedWidth(320)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        theme = get_theme(self.state.day_night_mode)
        w = self.width()
        h = self.height()
        
        is_sport = (self.state.drive_mode == "SPORT")
        accent = theme.ACCENT_SPORT if is_sport else theme.ACCENT_NORMAL
        max_speed = settings.MAX_SPEED_SPORT if is_sport else settings.MAX_SPEED_NORMAL

        # -------------------------------------------------------------
        # 1. SPEEDOMETER DIAL ARC
        # -------------------------------------------------------------
        cx = w / 2.0
        cy = 175.0
        radius = 118.0
        rect = QRectF(cx - radius, cy - radius, radius * 2, radius * 2)

        # Qt arc angles are in 1/16ths of a degree.
        # Sweep: from -210 deg (bottom left) across 240 degrees to +30 deg (bottom right)
        start_angle = -210 * 16
        span_angle = -240 * 16

        # Background track arc
        pen_track = QPen(theme.BG_TRACK, 14, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(pen_track)
        painter.drawArc(rect, start_angle, span_angle)

        # Active speed arc
        current_speed = self.state.speed
        speed_fraction = max(0.0, min(1.0, current_speed / max_speed))
        active_span = int(span_angle * speed_fraction)

        if abs(active_span) > 0:
            pen_active = QPen(accent, 14, Qt.SolidLine, Qt.RoundCap)
            painter.setPen(pen_active)
            painter.drawArc(rect, start_angle, active_span)

        # -------------------------------------------------------------
        # 2. NUMERICAL SPEED & LABELS (Inside Dial)
        # -------------------------------------------------------------
        # Speed text
        painter.setFont(QFont("Segoe UI", 48, QFont.Bold))
        painter.setPen(theme.TEXT_PRIMARY)
        speed_str = f"{int(current_speed)}"
        
        # Center text measurement
        fm = painter.fontMetrics()
        tw = fm.horizontalAdvance(speed_str)
        painter.drawText(int(cx - tw / 2.0), int(cy + 15), speed_str)

        # "km/h" unit
        painter.setFont(QFont("Segoe UI", 12, QFont.Bold))
        painter.setPen(theme.TEXT_SECONDARY)
        painter.drawText(int(cx - 20), int(cy + 42), "km/h")

        # Ready Indicator
        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        painter.setPen(QColor("#00e676"))
        painter.drawText(int(cx - 20), int(cy - 65), "READY")

        # -------------------------------------------------------------
        # 3. GEAR & MODE BADGE (Below Dial)
        # -------------------------------------------------------------
        gear_y = int(cy + 92)
        gear_rect = QRectF(cx - 45, gear_y, 90, 32)
        painter.setBrush(theme.BG_CARD)
        painter.setPen(QPen(accent, 1.5))
        painter.drawRoundedRect(gear_rect, 16, 16)

        painter.setFont(QFont("Segoe UI", 13, QFont.Bold))
        painter.setPen(accent)
        gear_text = self.state.gear
        fm_g = painter.fontMetrics()
        gw = fm_g.horizontalAdvance(gear_text)
        painter.drawText(int(cx - gw / 2.0), gear_y + 22, gear_text)

        # -------------------------------------------------------------
        # 4. RPM METER & ACCELERATOR STATUS (Bottom Section)
        # -------------------------------------------------------------
        rpm_y = gear_y + 52
        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        painter.setPen(theme.TEXT_SECONDARY)
        painter.drawText(30, rpm_y, "TACHOMETER")
        
        # RPM value
        current_rpm = int(self.state.rpm)
        painter.setPen(theme.TEXT_PRIMARY)
        painter.drawText(w - 95, rpm_y, f"{current_rpm} RPM")

        # RPM bar
        bar_x = 30
        bar_y = rpm_y + 12
        bar_w = w - 60
        bar_h = 10

        painter.setBrush(theme.BG_TRACK)
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(QRectF(bar_x, bar_y, bar_w, bar_h), 5, 5)

        rpm_fraction = max(0.0, min(1.0, current_rpm / 7500.0))
        fill_rpm_w = max(4.0, bar_w * rpm_fraction)
        
        # RPM color shifts to red near redline (>6000)
        rpm_color = QColor("#ff1744") if current_rpm > 6000 else accent
        painter.setBrush(rpm_color)
        painter.drawRoundedRect(QRectF(bar_x, bar_y, fill_rpm_w, bar_h), 5, 5)

        # Accelerator Input Feedback
        accel_y = bar_y + 32
        if self.state.accelerator_pressed:
            painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
            painter.setPen(accent)
            painter.drawText(int(cx - 65), accel_y, ">> ACCELERATING <<")
        else:
            painter.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
            painter.setPen(theme.TEXT_MUTED)
            painter.drawText(int(cx - 30), accel_y, "COASTING")

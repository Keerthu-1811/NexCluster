"""
NexCluster - Cockpit Top Status Bar
Displays Turn Signals, Time, Theme Indicator, and BLE Connectivity Status.
"""

from datetime import datetime
from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QColor, QFont, QPen, QPolygonF
from PyQt5.QtCore import Qt, QPointF, QTimer
from ui.themes import get_theme
from core.vehicle_state import VehicleState

class StatusBarWidget(QWidget):
    def __init__(self, state: VehicleState, parent=None):
        super().__init__(parent)
        self.state = state
        self.setFixedHeight(38)
        
        # Blinker timer (toggle every 400ms)
        self._blinker_on = False
        self._blinker_timer = QTimer(self)
        self._blinker_timer.timeout.connect(self._toggle_blinker)
        self._blinker_timer.start(400)

    def _toggle_blinker(self):
        self._blinker_on = not self._blinker_on

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        theme = get_theme(self.state.day_night_mode)
        w = self.width()
        h = self.height()

        # Bottom separator border
        painter.setPen(QPen(theme.BG_CARD_BORDER, 1))
        painter.drawLine(0, h - 1, w, h - 1)

        # 1. Left Blinker Arrow
        left_active = (self.state.turn_signal in ("LEFT", "HAZARD")) and self._blinker_on
        left_color = theme.BLINKER_ACTIVE if left_active else theme.BLINKER_INACTIVE
        self._draw_arrow(painter, 20, h // 2, direction="LEFT", color=left_color)

        # 2. Right Blinker Arrow
        right_active = (self.state.turn_signal in ("RIGHT", "HAZARD")) and self._blinker_on
        right_color = theme.BLINKER_ACTIVE if right_active else theme.BLINKER_INACTIVE
        self._draw_arrow(painter, w - 20, h // 2, direction="RIGHT", color=right_color)

        # 3. Driving Mode Badge (Left Center)
        mode_str = self.state.drive_mode
        accent = theme.ACCENT_SPORT if mode_str == "SPORT" else theme.ACCENT_NORMAL
        painter.setPen(accent)
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.drawText(65, 24, f"MODE: {mode_str}")

        # 4. Center Clock
        time_str = datetime.now().strftime("%I:%M %p")
        painter.setPen(theme.TEXT_PRIMARY)
        painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
        painter.drawText(w // 2 - 40, 24, time_str)

        # 5. Day / Night Indicator (Right Center)
        theme_str = self.state.day_night_mode
        theme_icon = "DAY [SUN]" if theme_str == "DAY" else "NIGHT [MOON]"
        painter.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        painter.setPen(theme.TEXT_SECONDARY)
        painter.drawText(w - 240, 24, theme_icon)

        # 6. BLE Status (Near Right Blinker)
        ble_connected = self.state.ble_connected
        ble_color = theme.BLE_CONNECTED if ble_connected else theme.BLE_DISCONNECTED
        ble_text = "BLE: PAIRED" if ble_connected else "BLE: STANDBY"
        painter.setPen(ble_color)
        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        painter.drawText(w - 140, 24, ble_text)

    def _draw_arrow(self, painter: QPainter, cx: int, cy: int, direction: str, color: QColor):
        painter.save()
        painter.setBrush(color)
        painter.setPen(Qt.NoPen)
        
        arrow = QPolygonF()
        if direction == "LEFT":
            arrow.append(QPointF(cx - 10, cy))
            arrow.append(QPointF(cx, cy - 8))
            arrow.append(QPointF(cx, cy - 3))
            arrow.append(QPointF(cx + 8, cy - 3))
            arrow.append(QPointF(cx + 8, cy + 3))
            arrow.append(QPointF(cx, cy + 3))
            arrow.append(QPointF(cx, cy + 8))
        else:
            arrow.append(QPointF(cx + 10, cy))
            arrow.append(QPointF(cx, cy - 8))
            arrow.append(QPointF(cx, cy - 3))
            arrow.append(QPointF(cx - 8, cy - 3))
            arrow.append(QPointF(cx - 8, cy + 3))
            arrow.append(QPointF(cx, cy + 3))
            arrow.append(QPointF(cx, cy + 8))
            
        painter.drawPolygon(arrow)
        painter.restore()

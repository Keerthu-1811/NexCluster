"""
NexCluster - Smartphone Navigation & Trip Telemetry (Right Zone)
Renders turn-by-turn guidance, distance to maneuvers, road name, and trip odometer.
"""

from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QColor, QFont, QPen, QBrush, QPolygonF
from PyQt5.QtCore import Qt, QRectF, QPointF
from ui.themes import get_theme
from core.vehicle_state import VehicleState

class NavigationCard(QWidget):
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

        # Outer card container
        card_rect = QRectF(10, 10, w - 20, h - 20)
        painter.setBrush(theme.BG_CARD)
        painter.setPen(QPen(theme.BG_CARD_BORDER, 1.5))
        painter.drawRoundedRect(card_rect, 12, 12)

        # -------------------------------------------------------------
        # 1. NAVIGATION MANEUVER SECTION (Top Half)
        # -------------------------------------------------------------
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.setPen(theme.TEXT_SECONDARY)
        painter.drawText(26, 42, "NAVIGATION")

        # Draw Turn Maneuver Arrow
        cx = w / 2.0
        cy = 95.0
        self._draw_maneuver_icon(painter, cx, cy, self.state.nav_icon, theme.NAV_ARROW)

        # Distance to next turn
        dist_y = 160
        painter.setFont(QFont("Segoe UI", 22, QFont.Bold))
        painter.setPen(theme.TEXT_PRIMARY)
        dist_text = self.state.nav_distance
        fm = painter.fontMetrics()
        dw = fm.horizontalAdvance(dist_text)
        painter.drawText(int(cx - dw / 2.0), dist_y, dist_text)

        # Road / Street Name
        road_y = dist_y + 24
        painter.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
        painter.setPen(theme.TEXT_SECONDARY)
        road_text = self.state.nav_road
        fm_r = painter.fontMetrics()
        rw = fm_r.horizontalAdvance(road_text)
        painter.drawText(int(cx - rw / 2.0), road_y, road_text)

        # Divider line
        painter.setPen(QPen(theme.BG_CARD_BORDER, 1))
        painter.drawLine(20, h // 2 + 10, w - 20, h // 2 + 10)

        # -------------------------------------------------------------
        # 2. TRIP COMPUTER SECTION (Bottom Half)
        # -------------------------------------------------------------
        trip_y_offset = h // 2 + 35

        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.setPen(theme.TEXT_SECONDARY)
        painter.drawText(26, trip_y_offset, "TRIP COMPUTER")

        # Trip Odometer
        painter.setFont(QFont("Segoe UI", 20, QFont.Bold))
        painter.setPen(theme.TEXT_PRIMARY)
        painter.drawText(26, trip_y_offset + 38, f"{self.state.trip_km:.1f}")
        
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.setPen(theme.TEXT_MUTED)
        painter.drawText(95, trip_y_offset + 35, "km")

        # Estimated Range
        est_range_km = int(self.state.fuel_level * 4.5)
        painter.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
        painter.setPen(theme.TEXT_SECONDARY)
        painter.drawText(26, trip_y_offset + 72, f"Range: ~{est_range_km} km")

        # Cockpit Health Badge
        badge_y = trip_y_offset + 92
        badge_rect = QRectF(26, badge_y, w - 52, 26)
        painter.setBrush(theme.BG_TRACK)
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(badge_rect, 6, 6)

        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        painter.setPen(QColor("#00e676"))
        painter.drawText(int(cx - 45), int(badge_y + 17), "[ SYSTEM ACTIVE ]")

    def _draw_maneuver_icon(self, painter: QPainter, cx: float, cy: float, icon_type: str, color: QColor):
        painter.save()
        painter.setPen(QPen(color, 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.setBrush(Qt.NoBrush)

        if icon_type == "turn_right":
            # Right angle turn arrow pointing right
            painter.drawLine(int(cx - 20), int(cy + 20), int(cx - 20), int(cy - 10))
            painter.drawLine(int(cx - 20), int(cy - 10), int(cx + 15), int(cy - 10))
            # Arrow head
            head = QPolygonF([
                QPointF(cx + 10, cy - 20),
                QPointF(cx + 25, cy - 10),
                QPointF(cx + 10, cy)
            ])
            painter.setBrush(color)
            painter.drawPolygon(head)

        elif icon_type == "turn_left":
            # Left angle turn arrow pointing left
            painter.drawLine(int(cx + 20), int(cy + 20), int(cx + 20), int(cy - 10))
            painter.drawLine(int(cx + 20), int(cy - 10), int(cx - 15), int(cy - 10))
            # Arrow head
            head = QPolygonF([
                QPointF(cx - 10, cy - 20),
                QPointF(cx - 25, cy - 10),
                QPointF(cx - 10, cy)
            ])
            painter.setBrush(color)
            painter.drawPolygon(head)

        elif icon_type == "uturn":
            painter.drawArc(QRectF(cx - 18, cy - 20, 36, 36), 0, 180 * 16)
            painter.drawLine(int(cx + 18), int(cy - 2), int(cx + 18), int(cy + 18))
            painter.drawLine(int(cx - 18), int(cy - 2), int(cx - 18), int(cy + 18))
            # Arrow head on left leg pointing down
            head = QPolygonF([
                QPointF(cx - 26, cy + 12),
                QPointF(cx - 18, cy + 24),
                QPointF(cx - 10, cy + 12)
            ])
            painter.setBrush(color)
            painter.drawPolygon(head)

        else:  # "straight" default
            painter.drawLine(int(cx), int(cy + 22), int(cx), int(cy - 15))
            head = QPolygonF([
                QPointF(cx - 12, cy - 8),
                QPointF(cx, cy - 24),
                QPointF(cx + 12, cy - 8)
            ])
            painter.setBrush(color)
            painter.drawPolygon(head)

        painter.restore()

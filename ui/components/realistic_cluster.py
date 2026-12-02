"""
NexCluster - Flagship Automotive Digital Instrument Cluster
Clean OEM cockpit (800x480 logical canvas, scales responsively to fill any display).
Aligned with Visteon Dashboard Integration Contract v1:
- Supports ECO / SPORT driving modes & DAY / NIGHT themes
- Handles nullable telemetry (None -> '--'), 0 as valid reading, SIM badge,
  WS disconnect / >3s stale dimming, and independent Navigation rendering
- Multi-stage OEM ignition boot animation (scanline, ring trace, welcome flash, needle & LED sweep)
"""

import math
from datetime import datetime
from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import (
    QPainter, QColor, QFont, QPen, QPixmap,
    QLinearGradient, QRadialGradient, QPolygonF
)
from PyQt5.QtCore import Qt, QRectF, QPointF, QTimer

from core.vehicle_state import VehicleState
from config import settings
from ui.themes import get_cluster_theme

DESIGN_W = 800.0
DESIGN_H = 480.0


class RealisticClusterWidget(QWidget):
    def __init__(self, state: VehicleState, parent=None, enable_startup_sweep: bool = True):
        super().__init__(parent)
        self.state = state
        self.setMinimumSize(640, 384)

        self.left_cx = 166.0
        self.right_cx = 634.0
        self.dial_cy = 246.0

        self.dial_radius = 148.0
        self.bezel_radius = 161.0

        self._blinker_on = False
        self._blinker_timer = QTimer(self)
        self._blinker_timer.timeout.connect(self._toggle_blinker)
        self._blinker_timer.start(400)

        self._boot_duration = 2.3
        self._boot_elapsed = 0.0 if enable_startup_sweep else 99.0

        self._backdrop_cache = {}

    def _toggle_blinker(self):
        self._blinker_on = not self._blinker_on

    def advance_animations(self, dt: float):
        if self._boot_elapsed < self._boot_duration:
            self._boot_elapsed += dt

    def is_booting(self) -> bool:
        spd = 0.0 if self.state.speed is None else self.state.speed
        return self._boot_elapsed < self._boot_duration and spd <= 1.0

    def _get_sweep_factor(self) -> float:
        if not self.is_booting():
            return 0.0
        t0, t1 = 0.55, 1.95
        if self._boot_elapsed < t0 or self._boot_elapsed > t1:
            return 0.0
        u = (self._boot_elapsed - t0) / (t1 - t0)
        return math.sin(u * math.pi) ** 1.35

    def _get_led_chase_ratio(self) -> float:
        if not self.is_booting():
            return -1.0
        t0, t1 = 0.45, 1.85
        if self._boot_elapsed < t0:
            return 0.0
        if self._boot_elapsed > t1:
            return -1.0
        u = (self._boot_elapsed - t0) / (t1 - t0)
        return math.sin(u * math.pi)

    # -----------------------------------------------------------------
    # CACHED CARBON-TECH BACKDROP
    # -----------------------------------------------------------------
    def _get_backdrop(self, theme_key: str, theme) -> QPixmap:
        if theme_key in self._backdrop_cache:
            return self._backdrop_cache[theme_key]

        pix = QPixmap(int(DESIGN_W), int(DESIGN_H))
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing)

        bg_grad = QLinearGradient(0, 0, 0, DESIGN_H)
        bg_grad.setColorAt(0.0, theme.BG_HOOD)
        bg_grad.setColorAt(0.45, theme.BG_CLUSTER)
        bg_grad.setColorAt(1.0, theme.BG_HOOD)
        p.fillRect(0, 0, int(DESIGN_W), int(DESIGN_H), bg_grad)

        weave_color = QColor(255, 255, 255, 7) if theme.NAME != "DAY" else QColor(0, 0, 0, 8)
        p.setPen(QPen(weave_color, 1))
        for x in range(-480, 900, 14):
            p.drawLine(x, 0, x + 480, 480)

        for cx in (self.left_cx, self.right_cx):
            halo = QRadialGradient(cx, self.dial_cy, self.bezel_radius + 45)
            halo.setColorAt(0.55, theme.ACCENT_HALO)
            halo.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setBrush(halo)
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(cx, self.dial_cy), self.bezel_radius + 45, self.bezel_radius + 45)

        mid_halo = QRadialGradient(400, 220, 150)
        mid_halo.setColorAt(0.0, theme.ACCENT_HALO)
        mid_halo.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setBrush(mid_halo)
        p.drawEllipse(QPointF(400, 220), 150, 150)

        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(theme.BEZEL_OUTER, 2.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        hood = QPolygonF([
            QPointF(16, 46),
            QPointF(166, 12),
            QPointF(286, 32),
            QPointF(332, 62),
            QPointF(468, 62),
            QPointF(514, 32),
            QPointF(634, 12),
            QPointF(784, 46),
            QPointF(792, 246),
            QPointF(784, 444),
            QPointF(634, 468),
            QPointF(500, 434),
            QPointF(300, 434),
            QPointF(166, 468),
            QPointF(16, 444),
            QPointF(8, 246),
            QPointF(16, 46),
        ])
        p.drawPolyline(hood)

        p.end()
        self._backdrop_cache[theme_key] = pix
        return pix

    # -----------------------------------------------------------------
    # MASTER PAINT EVENT
    # -----------------------------------------------------------------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        theme = get_cluster_theme(self.state.drive_mode, self.state.day_night_mode)
        theme_key = f"{self.state.drive_mode}_{self.state.day_night_mode}"

        w = float(self.width())
        h = float(self.height())

        painter.fillRect(0, 0, int(w), int(h), theme.BG_HOOD)

        scale = min(w / DESIGN_W, h / DESIGN_H)
        offset_x = (w - DESIGN_W * scale) / 2.0
        offset_y = (h - DESIGN_H * scale) / 2.0

        painter.translate(offset_x, offset_y)
        painter.scale(scale, scale)

        booting = self.is_booting()
        t = self._boot_elapsed

        ring_prog = min(1.0, t / 0.65) if booting else 1.0
        content_alpha = max(0.0, min(1.0, (t - 0.40) / 0.60)) if booting else 1.0

        # Dim sensor dials cleanly on WebSocket disconnect or >3s stale data
        ws_offline = self.state.external_speed_mode and (not self.state.ws_connected)
        is_stale = self.state.is_telemetry_stale()
        sensor_dim = 0.40 if ws_offline else (0.65 if is_stale else 1.0)

        if booting and t < 0.45:
            painter.setOpacity(max(0.15, t / 0.45))
        painter.drawPixmap(0, 0, self._get_backdrop(theme_key, theme))
        painter.setOpacity(1.0)

        self._draw_top_hud(painter, theme, booting, t, ws_offline, is_stale)
        self._draw_speedometer(painter, theme, ring_prog, content_alpha * sensor_dim)
        self._draw_tachometer(painter, theme, ring_prog, content_alpha * sensor_dim)
        self._draw_center_mid(painter, theme, booting, t, sensor_dim)

        if booting and t < 0.75:
            self._draw_boot_overlay(painter, theme, t)

    # -----------------------------------------------------------------
    # BOOTUP IGNITION OVERLAY (Clean Laser Scanline)
    # -----------------------------------------------------------------
    def _draw_boot_overlay(self, painter: QPainter, theme, t: float):
        if t >= 0.75:
            return
        painter.save()
        scan_u = t / 0.75
        scan_x = scan_u * DESIGN_W
        scan_grad = QLinearGradient(scan_x - 70, 0, scan_x + 12, 0)
        scan_grad.setColorAt(0.0, QColor(0, 0, 0, 0))
        scan_grad.setColorAt(0.85, theme.ACCENT_SOFT)
        scan_grad.setColorAt(1.0, theme.ACCENT_CORE)
        painter.setPen(QPen(scan_grad, 3))
        painter.drawLine(int(scan_x), 18, int(scan_x), int(DESIGN_H - 18))
        painter.restore()

    # -----------------------------------------------------------------
    # TOP MINIMAL HUD (BLE + SIM tag + Blinker Arrows + WS/Stale warning)
    # -----------------------------------------------------------------
    def _draw_top_hud(self, painter: QPainter, theme, booting: bool, t: float, ws_offline: bool, is_stale: bool):
        painter.save()

        # Left Badge: BLE Status + Protocol Version + SIM indicator
        ble = self.state.ble_connected
        if ble is True:
            ble_color = QColor("#38bdf8")
            ble_text = "BLE PAIRED"
            dot_color = ble_color
        elif ble is False:
            ble_color = theme.TEXT_SECONDARY
            ble_text = "BLE READY"
            dot_color = theme.TEXT_MUTED
        else:
            ble_color = theme.TEXT_MUTED
            ble_text = "BLE --"
            dot_color = theme.TEXT_MUTED

        is_sim = (self.state.telemetry_source == "simulated")
        pill_w = 162 if is_sim else 118
        ble_pill = QRectF(18, 12, pill_w, 24)
        painter.setBrush(theme.BG_PANEL)
        painter.setPen(QPen(ble_color if ble is True else theme.BEZEL_INNER, 1.2))
        painter.drawRoundedRect(ble_pill, 12, 12)

        painter.setBrush(dot_color)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(32, 24), 4.0, 4.0)

        painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
        painter.setPen(ble_color)
        painter.drawText(43, 28, f"{ble_text}  v{self.state.protocol_version}")

        if is_sim:
            sim_pill = QRectF(138, 15, 36, 18)
            painter.setBrush(QColor(255, 171, 0, 40))
            painter.setPen(QPen(QColor("#ffab00"), 1.0))
            painter.drawRoundedRect(sim_pill, 9, 9)
            painter.setFont(QFont("Segoe UI", 7, QFont.Bold))
            painter.setPen(QColor("#ffab00"))
            painter.drawText(146, 27, "SIM")

        # Welcome double hazard flash during boot
        welcome_flash = booting and ((0.25 <= t <= 0.45) or (0.65 <= t <= 0.85))
        left_active = welcome_flash or ((self.state.turn_signal in ("LEFT", "HAZARD")) and self._blinker_on)
        right_active = welcome_flash or ((self.state.turn_signal in ("RIGHT", "HAZARD")) and self._blinker_on)

        self._draw_blinker_arrow(painter, 344, 24, "LEFT", theme.BLINKER_ON if left_active else theme.BLINKER_OFF)
        self._draw_blinker_arrow(painter, 456, 24, "RIGHT", theme.BLINKER_ON if right_active else theme.BLINKER_OFF)

        # Top-Right: ONLY shown when WS is offline or telemetry is >3s stale
        if ws_offline or is_stale:
            warn_txt = "WS OFFLINE" if ws_offline else "STALE DATA"
            warn_col = QColor("#ff3d00") if ws_offline else QColor("#ffab00")
            warn_pill = QRectF(668, 12, 114, 24)
            painter.setBrush(theme.BG_PANEL)
            painter.setPen(QPen(warn_col, 1.3))
            painter.drawRoundedRect(warn_pill, 12, 12)
            painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
            painter.setPen(warn_col)
            fm_w = painter.fontMetrics()
            painter.drawText(int(725 - fm_w.horizontalAdvance(warn_txt) / 2), 28, warn_txt)

        painter.restore()

    # -----------------------------------------------------------------
    # LEFT DIAL: SPEEDOMETER & 10-LED FUEL SUB-GAUGE
    # -----------------------------------------------------------------
    def _draw_speedometer(self, painter: QPainter, theme, ring_prog: float, opacity: float):
        cx, cy = self.left_cx, self.dial_cy
        r = self.dial_radius

        sweep = self._get_sweep_factor()
        base_speed = 0.0 if self.state.speed is None else self.state.speed
        disp_speed = max(base_speed, sweep * 260.0)
        speed_clamped = max(0.0, min(260.0, disp_speed))

        self._draw_dial_bezel(painter, cx, cy, speed_clamped / 260.0, ring_prog, theme)

        if opacity <= 0.01:
            return

        painter.save()
        painter.setOpacity(opacity)

        for v in range(0, 261, 10):
            angle_deg = 140.0 + v * 1.0
            rad = math.radians(angle_deg)
            is_major = (v % 20 == 0)
            is_lit = (self.state.speed is not None or sweep > 0) and (v <= speed_clamped + 0.5)

            r_outer = r - 12
            r_inner = r_outer - (11 if is_major else 5)
            x1 = cx + r_inner * math.cos(rad)
            y1 = cy + r_inner * math.sin(rad)
            x2 = cx + r_outer * math.cos(rad)
            y2 = cy + r_outer * math.sin(rad)

            tick_col = theme.ACCENT_CORE if is_lit else (theme.TICK_MAJOR if is_major else theme.TICK_MINOR)
            painter.setPen(QPen(tick_col, 2.0 if is_major else 1.2))
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

            if is_major:
                r_text = r - 33
                tx = cx + r_text * math.cos(rad)
                ty = cy + r_text * math.sin(rad)

                painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
                painter.setPen(theme.ACCENT_CORE if is_lit else theme.TEXT_PRIMARY)
                txt = str(v)
                fm = painter.fontMetrics()
                painter.drawText(int(tx - fm.horizontalAdvance(txt) / 2), int(ty + fm.ascent() / 2 - 2), txt)

        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        painter.setPen(theme.TEXT_SECONDARY)
        painter.drawText(int(cx - 16), int(cy + 36), "km/h")

        self._draw_fuel_subgauge(painter, cx, cy, theme)

        needle_angle = 140.0 + speed_clamped * 1.0
        self._draw_needle(painter, cx, cy, needle_angle, r - 20, theme)
        painter.restore()

    def _draw_fuel_subgauge(self, painter: QPainter, cx: float, cy: float, theme):
        chase = self._get_led_chase_ratio()
        raw_fuel = self.state.fuel_level
        fuel_val = 0.0 if raw_fuel is None else max(0.0, min(100.0, raw_fuel))
        disp_pct = max(fuel_val, chase * 100.0) if chase >= 0.0 else fuel_val

        is_low = (chase < 0.0) and (raw_fuel is not None) and (raw_fuel <= settings.FUEL_LOW_WARNING)
        fuel_col = theme.FUEL_WARNING if is_low else theme.FUEL_COLOR

        r_seg = 90.0
        num_segs = 10
        lit_segs = 0 if (raw_fuel is None and chase < 0.0) else int(round((disp_pct / 100.0) * num_segs))

        for i in range(num_segs):
            frac = i / (num_segs - 1)
            deg = 122.0 - frac * 64.0
            rad = math.radians(deg)
            p1 = QPointF(cx + (r_seg - 4) * math.cos(rad), cy + (r_seg - 4) * math.sin(rad))
            p2 = QPointF(cx + (r_seg + 4) * math.cos(rad), cy + (r_seg + 4) * math.sin(rad))

            seg_col = (theme.FUEL_WARNING if (is_low or i < 2) else fuel_col) if i < lit_segs else theme.BG_PANEL
            painter.setPen(QPen(seg_col, 4.5, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(p1, p2)

        painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
        painter.setPen(theme.TEXT_MUTED)
        painter.drawText(int(cx - 65), int(cy + 88), "E")
        painter.drawText(int(cx + 55), int(cy + 88), "F")

        painter.save()
        painter.setPen(QPen(fuel_col, 1.4))
        painter.setBrush(fuel_col)
        painter.drawRoundedRect(QRectF(cx - 28, cy + 56, 8, 11), 1.5, 1.5)
        painter.setBrush(Qt.NoBrush)
        painter.drawLine(int(cx - 20), int(cy + 60), int(cx - 16), int(cy + 60))
        painter.drawLine(int(cx - 16), int(cy + 60), int(cx - 16), int(cy + 66))

        if raw_fuel is None:
            fuel_txt = "--%"
        else:
            fuel_txt = f"{int(round(raw_fuel))}%" + (" !" if is_low else "")

        painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
        painter.setPen(fuel_col if is_low else theme.TEXT_PRIMARY)
        painter.drawText(int(cx - 10), int(cy + 68), fuel_txt)
        painter.restore()

    # -----------------------------------------------------------------
    # RIGHT DIAL: TACHOMETER & 10-LED BATTERY SUB-GAUGE
    # -----------------------------------------------------------------
    def _draw_tachometer(self, painter: QPainter, theme, ring_prog: float, opacity: float):
        cx, cy = self.right_cx, self.dial_cy
        r = self.dial_radius

        sweep = self._get_sweep_factor()
        disp_rpm = max(self.state.rpm, sweep * 8000.0)
        rpm_clamped = max(0.0, min(8000.0, disp_rpm))

        self._draw_dial_bezel(painter, cx, cy, rpm_clamped / 8000.0, ring_prog, theme)

        if opacity <= 0.01:
            return

        painter.save()
        painter.setOpacity(opacity)

        for step in range(0, 17):
            rpm_val = step * 500.0
            angle_deg = 140.0 + (rpm_val / 8000.0) * 260.0
            rad = math.radians(angle_deg)
            is_major = (step % 2 == 0)
            is_redline = (rpm_val >= 6000.0)
            is_lit = (rpm_val <= rpm_clamped + 50.0)

            r_outer = r - 12
            r_inner = r_outer - (11 if is_major else 5)
            x1 = cx + r_inner * math.cos(rad)
            y1 = cy + r_inner * math.sin(rad)
            x2 = cx + r_outer * math.cos(rad)
            y2 = cy + r_outer * math.sin(rad)

            if is_redline:
                tick_col = theme.TICK_REDLINE
            elif is_lit:
                tick_col = theme.ACCENT_CORE
            else:
                tick_col = theme.TICK_MAJOR if is_major else theme.TICK_MINOR

            painter.setPen(QPen(tick_col, 2.2 if is_major else 1.2))
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

            if is_major:
                rpm_unit = step // 2
                r_text = r - 33
                tx = cx + r_text * math.cos(rad)
                ty = cy + r_text * math.sin(rad)

                painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
                painter.setPen(theme.TICK_REDLINE if is_redline else (theme.ACCENT_CORE if is_lit else theme.TEXT_PRIMARY))
                txt = str(rpm_unit)
                fm = painter.fontMetrics()
                painter.drawText(int(tx - fm.horizontalAdvance(txt) / 2), int(ty + fm.ascent() / 2 - 2), txt)

        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        painter.setPen(theme.TEXT_SECONDARY)
        painter.drawText(int(cx - 32), int(cy + 36), "x1000 r/min")

        self._draw_battery_subgauge(painter, cx, cy, theme)

        needle_angle = 140.0 + (rpm_clamped / 8000.0) * 260.0
        self._draw_needle(painter, cx, cy, needle_angle, r - 20, theme)
        painter.restore()

    def _draw_battery_subgauge(self, painter: QPainter, cx: float, cy: float, theme):
        chase = self._get_led_chase_ratio()
        raw_batt = self.state.battery_voltage
        v_min, v_max = settings.BATTERY_MIN_VOLTAGE, settings.BATTERY_MAX_VOLTAGE
        actual_frac = 0.0 if raw_batt is None else max(0.0, min(1.0, (raw_batt - v_min) / (v_max - v_min)))
        disp_frac = max(actual_frac, chase) if chase >= 0.0 else actual_frac

        is_low = (chase < 0.0) and (raw_batt is not None) and (raw_batt <= settings.BATTERY_LOW_WARNING)
        batt_col = theme.BATT_WARNING if is_low else theme.BATT_COLOR

        r_seg = 90.0
        num_segs = 10
        lit_segs = 0 if (raw_batt is None and chase < 0.0) else max(1, int(round(disp_frac * num_segs)))

        for i in range(num_segs):
            seg_frac = i / (num_segs - 1)
            deg = 122.0 - seg_frac * 64.0
            rad = math.radians(deg)
            p1 = QPointF(cx + (r_seg - 4) * math.cos(rad), cy + (r_seg - 4) * math.sin(rad))
            p2 = QPointF(cx + (r_seg + 4) * math.cos(rad), cy + (r_seg + 4) * math.sin(rad))

            seg_col = (theme.BATT_WARNING if is_low else batt_col) if i < lit_segs else theme.BG_PANEL
            painter.setPen(QPen(seg_col, 4.5, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(p1, p2)

        painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
        painter.setPen(theme.TEXT_MUTED)
        painter.drawText(int(cx - 74), int(cy + 88), "10V")
        painter.drawText(int(cx + 50), int(cy + 88), "15V")

        painter.save()
        painter.setPen(QPen(batt_col, 1.4))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(QRectF(cx - 32, cy + 57, 13, 9), 1.5, 1.5)
        painter.setBrush(batt_col)
        painter.drawRect(QRectF(cx - 19, cy + 59, 2, 5))

        batt_txt = "--.-V" if raw_batt is None else f"{raw_batt:.1f}V"
        painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
        painter.setPen(batt_col if is_low else theme.TEXT_PRIMARY)
        painter.drawText(int(cx - 13), int(cy + 68), batt_txt)
        painter.restore()

    # -----------------------------------------------------------------
    # DIAL BEZEL, COMET TRAIL & NEEDLE PRIMITIVES
    # -----------------------------------------------------------------
    def _draw_dial_bezel(self, painter: QPainter, cx: float, cy: float, fill_ratio: float, ring_prog: float, theme):
        if ring_prog >= 0.99:
            outer_grad = QRadialGradient(cx, cy, self.bezel_radius)
            outer_grad.setColorAt(0.84, theme.BEZEL_INNER)
            outer_grad.setColorAt(0.92, theme.BEZEL_OUTER)
            outer_grad.setColorAt(0.97, theme.BEZEL_HIGHLIGHT)
            outer_grad.setColorAt(1.00, theme.BEZEL_INNER)

            painter.setBrush(outer_grad)
            painter.setPen(QPen(theme.BEZEL_HIGHLIGHT, 1.2))
            painter.drawEllipse(QPointF(cx, cy), self.bezel_radius, self.bezel_radius)

            face_grad = QRadialGradient(cx, cy, self.dial_radius)
            face_grad.setColorAt(0.0, theme.BG_PANEL)
            face_grad.setColorAt(0.75, theme.BG_DIAL)
            face_grad.setColorAt(1.0, theme.BG_HOOD)
            painter.setBrush(face_grad)
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(cx, cy), self.dial_radius - 6, self.dial_radius - 6)

        if fill_ratio > 0.01 and ring_prog >= 0.99:
            r_trail = self.dial_radius - 8
            trail_rect = QRectF(cx - r_trail, cy - r_trail, r_trail * 2, r_trail * 2)
            start_qt = -140 * 16
            span_qt = -int(260 * 16 * max(0.0, min(1.0, fill_ratio)))
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(theme.ACCENT_SOFT, 14, Qt.SolidLine, Qt.FlatCap))
            painter.drawArc(trail_rect, start_qt, span_qt)

        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(theme.ACCENT_GLOW, 3.2, Qt.SolidLine, Qt.RoundCap))
        if ring_prog < 0.99:
            ring_rect = QRectF(cx - self.dial_radius, cy - self.dial_radius, self.dial_radius * 2, self.dial_radius * 2)
            painter.drawArc(ring_rect, 90 * 16, -int(360 * 16 * ring_prog))
        else:
            painter.drawEllipse(QPointF(cx, cy), self.dial_radius, self.dial_radius)

    def _draw_needle(self, painter: QPainter, cx: float, cy: float, angle_deg: float, length: float, theme):
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(angle_deg)

        glow_poly = QPolygonF([
            QPointF(-14.0, -5.5),
            QPointF(length + 4, -2.2),
            QPointF(length + 9, 0.0),
            QPointF(length + 4, 2.2),
            QPointF(-14.0, 5.5),
        ])
        painter.setBrush(theme.NEEDLE_GLOW)
        painter.setPen(Qt.NoPen)
        painter.drawPolygon(glow_poly)

        needle = QPolygonF([
            QPointF(-15.0, -3.5),
            QPointF(-15.0, 3.5),
            QPointF(0.0, 4.2),
            QPointF(length, 1.3),
            QPointF(length + 7, 0.0),
            QPointF(length, -1.3),
            QPointF(0.0, -4.2),
        ])
        painter.setBrush(theme.NEEDLE_COLOR)
        painter.drawPolygon(needle)

        painter.setBrush(theme.NEEDLE_HUB)
        painter.setPen(QPen(theme.NEEDLE_HUB_RING, 2.2))
        painter.drawEllipse(QPointF(0, 0), 17, 17)

        painter.setBrush(theme.ACCENT_CORE)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(0, 0), 5.5, 5.5)

        painter.restore()

    # -----------------------------------------------------------------
    # CENTER MULTI-INFORMATION DISPLAY (MID)
    # -----------------------------------------------------------------
    def _draw_center_mid(self, painter: QPainter, theme, booting: bool, t: float, sensor_dim: float):
        cx = 400.0

        # Signature Glowing Connecting Light Bar (stops cleanly before bezels)
        ribbon_y = 372.0
        ribbon_prog = max(0.0, min(1.0, (t - 0.25) / 0.55)) if booting else 1.0
        if ribbon_prog > 0.02:
            painter.save()
            half_span = 100.0 * ribbon_prog
            flat_half = min(68.0, half_span)
            pts = [QPointF(400.0 - flat_half, ribbon_y), QPointF(400.0 + flat_half, ribbon_y)]
            if half_span > 68.0:
                wing = half_span - 68.0
                wing_frac = wing / 32.0
                pts.insert(0, QPointF(332.0 - wing, ribbon_y - 24.0 * wing_frac))
                pts.append(QPointF(468.0 + wing, ribbon_y - 24.0 * wing_frac))
            ribbon_poly = QPolygonF(pts)
            painter.setPen(QPen(theme.ACCENT_SOFT, 8.0, Qt.SolidLine, Qt.RoundCap))
            painter.setBrush(Qt.NoBrush)
            painter.drawPolyline(ribbon_poly)
            painter.setPen(QPen(theme.RIBBON_GLOW, 3.0, Qt.SolidLine, Qt.RoundCap))
            painter.drawPolyline(ribbon_poly)
            painter.restore()

        mid_alpha = max(0.0, min(1.0, (t - 0.55) / 0.55)) if booting else 1.0
        if mid_alpha <= 0.01:
            return

        # Top MID Row & Bottom Telemetry follow sensor freshness
        painter.save()
        painter.setOpacity(mid_alpha * sensor_dim)

        gear_rect = QRectF(290, 82, 36, 26)
        painter.setBrush(theme.BG_PANEL)
        painter.setPen(QPen(theme.ACCENT_GLOW, 1.6))
        painter.drawRoundedRect(gear_rect, 8, 8)
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.setPen(theme.ACCENT_CORE)
        fm_gr = painter.fontMetrics()
        painter.drawText(int(308 - fm_gr.horizontalAdvance(self.state.gear) / 2), 100, self.state.gear)

        time_str = datetime.now().strftime("%H:%M")
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.setPen(theme.TEXT_SECONDARY)
        painter.drawText(466, 100, time_str)

        spd_text = "--" if self.state.speed is None else str(int(round(self.state.speed)))
        painter.setFont(QFont("Segoe UI", 30, QFont.Bold))
        fm_s = painter.fontMetrics()
        sw = fm_s.horizontalAdvance(spd_text)

        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        fm_k = painter.fontMetrics()
        kw = fm_k.horizontalAdvance("km/h")

        start_x = int(398 - (sw + 4 + kw) / 2.0)

        painter.setFont(QFont("Segoe UI", 30, QFont.Bold))
        painter.setPen(theme.TEXT_PRIMARY)
        painter.drawText(start_x, 107, spd_text)

        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        painter.setPen(theme.TEXT_SECONDARY)
        painter.drawText(start_x + sw + 4, 105, "km/h")

        # Bottom Dock: Trip, ECO / SPORT Mode Pill, Estimated Range
        trip_str = f"{int(self.state.trip_km)} km"
        range_str = "-- km" if self.state.fuel_level is None else f"{int(self.state.fuel_level * 4.5)} km"

        painter.setFont(QFont("Segoe UI", 11, QFont.Bold))
        painter.setPen(theme.TEXT_PRIMARY)
        painter.drawText(278, int(ribbon_y + 34), trip_str)
        painter.drawText(472, int(ribbon_y + 34), range_str)

        mode_str = self.state.drive_mode  # "ECO" or "SPORT"
        mode_rect = QRectF(cx - 48, ribbon_y + 15, 96, 26)
        painter.setBrush(theme.NAV_ARROW_BG if mode_str == "SPORT" else theme.BG_PANEL)
        painter.setPen(QPen(theme.ACCENT_GLOW, 1.8))
        painter.drawRoundedRect(mode_rect, 13, 13)

        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        painter.setPen(theme.ACCENT_CORE if mode_str == "SPORT" else theme.ACCENT_GLOW)
        fm_m = painter.fontMetrics()
        painter.drawText(int(cx - fm_m.horizontalAdvance(mode_str) / 2), int(ribbon_y + 33), mode_str)
        painter.restore()

        # Navigation Guidance renders INDEPENDENTLY of vehicle sensor freshness per contract
        painter.save()
        painter.setOpacity(mid_alpha if not (self.state.external_speed_mode and not self.state.ws_connected) else mid_alpha * 0.40)

        nav_stat = self.state.nav_status
        nav_stat_color = theme.NAV_ARROW if nav_stat == "ACTIVE" else (
            QColor("#00e676") if nav_stat == "ARRIVED" else theme.TEXT_SECONDARY
        )
        nav_badge = QRectF(cx - 56, 128, 112, 22)
        painter.setBrush(theme.BG_PANEL)
        painter.setPen(QPen(nav_stat_color, 1.2))
        painter.drawRoundedRect(nav_badge, 11, 11)

        nav_lbl = f"NAV: {nav_stat}"
        painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
        painter.setPen(nav_stat_color)
        fm_ns = painter.fontMetrics()
        painter.drawText(int(cx - fm_ns.horizontalAdvance(nav_lbl) / 2), 143, nav_lbl)

        arrow_cy = 216.0
        self._draw_adas_horizon(painter, cx, arrow_cy, theme)
        self._draw_navigation_maneuver(painter, cx, arrow_cy, self.state.nav_icon, theme)

        dist_str = self.state.nav_distance
        painter.setFont(QFont("Segoe UI", 16, QFont.Bold))
        painter.setPen(theme.TEXT_PRIMARY)
        fm_d = painter.fontMetrics()
        painter.drawText(int(cx - fm_d.horizontalAdvance(dist_str) / 2), 292, dist_str)

        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        painter.setPen(theme.TEXT_SECONDARY)
        fm_r = painter.fontMetrics()
        road_str = fm_r.elidedText(self.state.nav_road, Qt.ElideRight, 144)
        painter.drawText(int(cx - fm_r.horizontalAdvance(road_str) / 2), 314, road_str)

        painter.restore()

    def _draw_adas_horizon(self, painter: QPainter, cx: float, cy: float, theme):
        painter.save()
        horiz_grad = QLinearGradient(cx - 68, cy - 36, cx + 68, cy - 36)
        horiz_grad.setColorAt(0.0, QColor(0, 0, 0, 0))
        horiz_grad.setColorAt(0.5, theme.LANE_COLOR)
        horiz_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setPen(QPen(horiz_grad, 1.6))
        painter.drawLine(int(cx - 68), int(cy - 36), int(cx + 68), int(cy - 36))

        painter.setPen(QPen(theme.LANE_COLOR, 1.8, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(int(cx - 58), int(cy + 42), int(cx - 18), int(cy - 36))
        painter.drawLine(int(cx + 58), int(cy + 42), int(cx + 18), int(cy - 36))

        painter.setPen(QPen(theme.ACCENT_SOFT, 1.5, Qt.DashLine))
        painter.drawLine(int(cx), int(cy + 42), int(cx), int(cy - 32))
        painter.restore()

    def _draw_navigation_maneuver(self, painter: QPainter, cx: float, cy: float, icon_type: str, theme):
        painter.save()
        icon = (icon_type or "straight").lower().strip()

        arrow_grad = QLinearGradient(cx, cy + 28, cx, cy - 30)
        arrow_grad.setColorAt(0.0, theme.NAV_ARROW)
        arrow_grad.setColorAt(1.0, theme.ACCENT_CORE)

        if icon in ("turn_right", "right"):
            painter.setPen(QPen(theme.NAV_ARROW, 7.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.setBrush(Qt.NoBrush)
            painter.drawLine(int(cx - 13), int(cy + 26), int(cx - 13), int(cy - 8))
            painter.drawLine(int(cx - 13), int(cy - 8), int(cx + 13), int(cy - 8))
            head = QPolygonF([
                QPointF(cx + 9, cy - 19),
                QPointF(cx + 28, cy - 8),
                QPointF(cx + 9, cy + 3),
            ])
            painter.setBrush(arrow_grad)
            painter.setPen(Qt.NoPen)
            painter.drawPolygon(head)

        elif icon in ("turn_left", "left"):
            painter.setPen(QPen(theme.NAV_ARROW, 7.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.setBrush(Qt.NoBrush)
            painter.drawLine(int(cx + 13), int(cy + 26), int(cx + 13), int(cy - 8))
            painter.drawLine(int(cx + 13), int(cy - 8), int(cx - 13), int(cy - 8))
            head = QPolygonF([
                QPointF(cx - 9, cy - 19),
                QPointF(cx - 28, cy - 8),
                QPointF(cx - 9, cy + 3),
            ])
            painter.setBrush(arrow_grad)
            painter.setPen(Qt.NoPen)
            painter.drawPolygon(head)

        elif icon in ("slight_right",):
            painter.setPen(QPen(theme.NAV_ARROW, 7.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.setBrush(Qt.NoBrush)
            painter.drawLine(int(cx - 8), int(cy + 26), int(cx - 8), int(cy + 2))
            painter.drawLine(int(cx - 8), int(cy + 2), int(cx + 13), int(cy - 17))
            head = QPolygonF([
                QPointF(cx + 2, cy - 21),
                QPointF(cx + 24, cy - 27),
                QPointF(cx + 18, cy - 5),
            ])
            painter.setBrush(arrow_grad)
            painter.setPen(Qt.NoPen)
            painter.drawPolygon(head)

        elif icon in ("slight_left",):
            painter.setPen(QPen(theme.NAV_ARROW, 7.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.setBrush(Qt.NoBrush)
            painter.drawLine(int(cx + 8), int(cy + 26), int(cx + 8), int(cy + 2))
            painter.drawLine(int(cx + 8), int(cy + 2), int(cx - 13), int(cy - 17))
            head = QPolygonF([
                QPointF(cx - 2, cy - 21),
                QPointF(cx - 24, cy - 27),
                QPointF(cx - 18, cy - 5),
            ])
            painter.setBrush(arrow_grad)
            painter.setPen(Qt.NoPen)
            painter.drawPolygon(head)

        elif icon in ("uturn", "u_turn", "u-turn"):
            painter.setPen(QPen(theme.NAV_ARROW, 6.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.setBrush(Qt.NoBrush)
            painter.drawArc(QRectF(cx - 15, cy - 24, 30, 30), 0, 180 * 16)
            painter.drawLine(int(cx + 15), int(cy - 9), int(cx + 15), int(cy + 26))
            painter.drawLine(int(cx - 15), int(cy - 9), int(cx - 15), int(cy + 13))
            head = QPolygonF([
                QPointF(cx - 24, cy + 9),
                QPointF(cx - 15, cy + 26),
                QPointF(cx - 6, cy + 9),
            ])
            painter.setBrush(arrow_grad)
            painter.setPen(Qt.NoPen)
            painter.drawPolygon(head)

        elif icon in ("arrive", "destination", "finish"):
            painter.setBrush(arrow_grad)
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(cx, cy - 9), 16, 16)
            pin_tip = QPolygonF([
                QPointF(cx - 14, cy - 2),
                QPointF(cx + 14, cy - 2),
                QPointF(cx, cy + 25),
            ])
            painter.drawPolygon(pin_tip)
            painter.setBrush(theme.BG_CLUSTER)
            painter.drawEllipse(QPointF(cx, cy - 9), 6.5, 6.5)

        else:  # "straight"
            arrow_head = QPolygonF([
                QPointF(cx - 24, cy - 7),
                QPointF(cx, cy - 31),
                QPointF(cx + 24, cy - 7),
                QPointF(cx + 10, cy - 7),
                QPointF(cx + 10, cy + 26),
                QPointF(cx - 10, cy + 26),
                QPointF(cx - 10, cy - 7),
            ])
            painter.setBrush(arrow_grad)
            painter.setPen(Qt.NoPen)
            painter.drawPolygon(arrow_head)

        painter.restore()

    def _draw_blinker_arrow(self, painter: QPainter, cx: int, cy: int, direction: str, color: QColor):
        painter.save()
        painter.setBrush(color)
        painter.setPen(Qt.NoPen)

        arrow = QPolygonF()
        if direction == "LEFT":
            arrow.append(QPointF(cx - 11, cy))
            arrow.append(QPointF(cx - 1, cy - 8))
            arrow.append(QPointF(cx - 1, cy - 3))
            arrow.append(QPointF(cx + 10, cy - 3))
            arrow.append(QPointF(cx + 10, cy + 3))
            arrow.append(QPointF(cx - 1, cy + 3))
            arrow.append(QPointF(cx - 1, cy + 8))
        else:
            arrow.append(QPointF(cx + 11, cy))
            arrow.append(QPointF(cx + 1, cy - 8))
            arrow.append(QPointF(cx + 1, cy - 3))
            arrow.append(QPointF(cx - 10, cy - 3))
            arrow.append(QPointF(cx - 10, cy + 3))
            arrow.append(QPointF(cx + 1, cy + 3))
            arrow.append(QPointF(cx + 1, cy + 8))

        painter.drawPolygon(arrow)
        painter.restore()

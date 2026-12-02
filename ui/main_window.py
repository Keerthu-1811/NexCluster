"""
NexCluster - Master Instrument Cluster Window (800x480)
Integrates the High-Fidelity Automotive Dual-Dial Cockpit View.
"""

from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QKeyEvent

from config import settings
from core.vehicle_state import VehicleState
from core.physics_engine import PhysicsEngine
from ui.components.realistic_cluster import RealisticClusterWidget

class ClusterMainWindow(QMainWindow):
    def __init__(self, state: VehicleState, physics: PhysicsEngine, is_kiosk=False):
        super().__init__()
        self.state = state
        self.physics = physics
        self.is_kiosk = is_kiosk
        
        self.setWindowTitle("NexCluster - Automotive Digital Cockpit")
        self.resize(settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)

        if self.is_kiosk:
            self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
            self.showFullScreen()
            self.setCursor(Qt.BlankCursor)

        self._init_ui()
        self._start_render_loop()

    def _init_ui(self):
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # High-Fidelity Dual-Dial Cockpit Canvas
        self.cluster_view = RealisticClusterWidget(self.state, self)
        layout.addWidget(self.cluster_view)

    def _start_render_loop(self):
        """Runs the 60 FPS physics and redraw loop."""
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._on_tick)
        self.timer.start(settings.UI_UPDATE_INTERVAL_MS)

    def _on_tick(self):
        dt = settings.UI_UPDATE_INTERVAL_MS / 1000.0
        
        # Advance vehicle physics & startup sweep animations
        self.physics.update(dt)
        self.cluster_view.advance_animations(dt)
        
        # Redraw cluster at 60 FPS
        self.cluster_view.update()

    # -----------------------------------------------------------------
    # PC Keyboard Simulator Shortcuts
    # -----------------------------------------------------------------
    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        if key == Qt.Key_Space:
            self.state.set_accelerator(True)
        elif key == Qt.Key_M:
            self.state.toggle_drive_mode()
        elif key == Qt.Key_L:
            new_theme = "DAY" if self.state.day_night_mode == "NIGHT" else "NIGHT"
            self.state.set_day_night_mode(new_theme)
        elif key == Qt.Key_C:
            self.state.set_ble_status(not self.state.ble_connected)
        elif key == Qt.Key_R:
            self.cluster_view._boot_elapsed = 0.0
        elif key == Qt.Key_Left:
            new_sig = "NONE" if self.state.turn_signal == "LEFT" else "LEFT"
            self.state.set_turn_signal(new_sig)
        elif key == Qt.Key_Right:
            new_sig = "NONE" if self.state.turn_signal == "RIGHT" else "RIGHT"
            self.state.set_turn_signal(new_sig)
        elif key == Qt.Key_Up:
            self.state.update_fuel(self.state.fuel_level + 5.0)
        elif key == Qt.Key_Down:
            self.state.update_fuel(self.state.fuel_level - 5.0)
        elif key == Qt.Key_B:
            new_v = 11.2 if self.state.battery_voltage > 12.0 else 13.2
            self.state.update_battery(new_v)
        elif key == Qt.Key_N:
            turns = [
                ("straight", "8.6 km", "Grand Avenue", "ACTIVE"),
                ("turn_right", "350 m", "Tech Park Road", "ACTIVE"),
                ("turn_left", "150 m", "Visteon Campus Rd", "ACTIVE"),
                ("uturn", "500 m", "Highway Flyover", "ACTIVE"),
                ("arrive", "0 m", "Visteon Gate 1", "ARRIVED"),
            ]
            current_idx = 0
            for i, (icon, _, _, _) in enumerate(turns):
                if icon == self.state.nav_icon:
                    current_idx = (i + 1) % len(turns)
                    break
            self.state.update_nav(*turns[current_idx])
        elif key == Qt.Key_F11 or key == Qt.Key_Escape:
            if self.isFullScreen():
                self.showNormal()
                self.setCursor(Qt.ArrowCursor)
            else:
                self.showFullScreen()
                self.setCursor(Qt.BlankCursor)
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key_Space:
            self.state.set_accelerator(False)
        super().keyReleaseEvent(event)

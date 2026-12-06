"""GUI-independent client. Call latest() from the GUI thread."""
import json
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from websockets.exceptions import WebSocketException
from websockets.sync.client import connect


@dataclass(frozen=True)
class DashboardSnapshot:
    state: dict[str, Any]
    received: float

    def stale(self, timeout: float = 3) -> bool:
        try:
            updated = datetime.fromisoformat(self.state["updated_at"])
            age = (datetime.now(timezone.utc) - updated).total_seconds()
        except (TypeError, KeyError, ValueError):
            return True
        return time.monotonic() - self.received > timeout or age > timeout


class DashboardClient:
    def __init__(self, url: str = "ws://127.0.0.1:8000/ws/vehicle"):
        self.url = url
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._latest = None
        self._thread = None

    def latest(self) -> DashboardSnapshot | None:
        with self._lock:
            return self._latest

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="visteon-dashboard", daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5)

    def _run(self) -> None:
        delay = 0.25
        while not self._stop.is_set():
            try:
                with connect(self.url, open_timeout=2, close_timeout=1, max_size=65536) as connection:
                    last = time.monotonic()
                    while not self._stop.is_set():
                        try:
                            packet = connection.recv(timeout=0.5)
                        except TimeoutError:
                            if time.monotonic() - last > 3:
                                break
                            continue
                        state = json.loads(packet)
                        if not isinstance(state, dict) or state.get("protocol_version") != 1:
                            raise ValueError("Unsupported vehicle snapshot")
                        last = time.monotonic()
                        delay = 0.25
                        with self._lock:
                            self._latest = DashboardSnapshot(state, last)
            except (OSError, TimeoutError, ValueError, WebSocketException):
                pass
            finally:
                with self._lock:
                    self._latest = None
            self._stop.wait(delay)
            delay = min(delay * 2, 5)

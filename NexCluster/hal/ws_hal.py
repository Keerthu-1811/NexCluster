"""
NexCluster - WebSocket Hardware Abstraction Layer (Dashboard Integration Contract v1)
Connects to FastAPI backend at ws://127.0.0.1:8000/ws/vehicle with bounded reconnect backoff.
Includes a zero-dependency RFC 6455 WebSocket client so it runs cleanly on Raspberry Pi OS
and Windows without requiring extra packages.
"""

import base64
import hashlib
import json
import os
import socket
import struct
import threading
import time
from urllib.parse import urlparse

from config import settings
from core.vehicle_state import VehicleState
from hal.base_hal import BaseHAL


class _SimpleWSClient:
    """Minimal RFC 6455 WebSocket client using Python stdlib sockets."""

    def __init__(self, url: str, timeout: float = 10.0):
        parsed = urlparse(url)
        self.host = parsed.hostname or "127.0.0.1"
        self.port = parsed.port or (443 if parsed.scheme == "wss" else 80)
        self.path = parsed.path or "/"
        if parsed.query:
            self.path += "?" + parsed.query
        self.timeout = timeout
        self.sock = None
        self._buf = bytearray()

    def connect(self):
        self.sock = socket.create_connection((self.host, self.port), timeout=5.0)
        self.sock.settimeout(self.timeout)

        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {self.path} HTTP/1.1\r\n"
            f"Host: {self.host}:{self.port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))

        while b"\r\n\r\n" not in self._buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("WebSocket handshake EOF")
            self._buf.extend(chunk)

        header_end = self._buf.index(b"\r\n\r\n") + 4
        headers_raw = bytes(self._buf[:header_end]).decode("latin1")
        del self._buf[:header_end]

        status_line = headers_raw.split("\r\n", 1)[0]
        if "101" not in status_line:
            raise ConnectionError(f"WebSocket handshake failed: {status_line}")

    def _read_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(max(4096, n - len(self._buf)))
            if not chunk:
                raise ConnectionError("WebSocket connection closed")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _send_frame(self, opcode: int, payload: bytes = b""):
        length = len(payload)
        mask_key = os.urandom(4)
        header = bytearray([0x80 | (opcode & 0x0F)])
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask_key)
        masked = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def recv_text(self) -> str:
        """Read next complete text message, automatically replying to Pings."""
        fragments = []
        while True:
            b1, b2 = self._read_exact(2)
            fin = (b1 & 0x80) != 0
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F

            if length == 126:
                (length,) = struct.unpack("!H", self._read_exact(2))
            elif length == 127:
                (length,) = struct.unpack("!Q", self._read_exact(8))

            mask_key = self._read_exact(4) if masked else None
            payload = self._read_exact(length) if length > 0 else b""
            if masked and mask_key:
                payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))

            if opcode == 0x8:  # Close
                try:
                    self._send_frame(0x8, b"")
                except Exception:
                    pass
                raise ConnectionError("Server closed WebSocket")
            if opcode == 0x9:  # Ping -> Pong
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:  # Pong
                continue
            if opcode in (0x1, 0x0):  # Text or Continuation
                fragments.append(payload)
                if fin:
                    return b"".join(fragments).decode("utf-8", errors="replace")

    def close(self):
        if self.sock:
            try:
                self._send_frame(0x8, b"")
            except Exception:
                pass
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None


class WebSocketHAL(BaseHAL):
    """Consumes authoritative vehicle & navigation snapshots from FastAPI /ws/vehicle."""

    def __init__(self, state: VehicleState, ws_url: str = settings.WS_VEHICLE_URL, *, hardware_only=False):
        super().__init__(state)
        self.ws_url = ws_url
        self.hardware_only = hardware_only
        self._thread = None
        self._client = None

        # Configure VehicleState for backend-driven telemetry
        self.state.external_speed_mode = True
        self.state.telemetry_source = "sensor" if hardware_only else "simulated"
        self.state.ws_connected = False

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        print(f"[WS HAL] Connecting to FastAPI backend at {self.ws_url} ...")

    def _run_loop(self):
        backoff = 0.5
        while self._running:
            client = _SimpleWSClient(self.ws_url, timeout=10.0)
            self._client = client
            try:
                client.connect()
                backoff = 0.5
                print(f"[WS HAL] Connected to {self.ws_url}")

                while self._running:
                    msg = client.recv_text()
                    data = json.loads(msg)
                    if isinstance(data, dict):
                        if self.hardware_only and data.get("telemetry_source") != "sensor":
                            raise ValueError("Hardware dashboard requires sensor telemetry")
                        self.state.apply_ws_snapshot(data)
            except Exception as err:
                if self._running:
                    self.state.set_ws_connected(False)
                    print(f"[WS HAL] Disconnected ({err}). Reconnecting in {backoff:.1f}s...")
                    time.sleep(backoff)
                    backoff = min(5.0, backoff * 2.0)
            finally:
                client.close()
                self._client = None

    def stop(self):
        self._running = False
        if self._client:
            self._client.close()
        self.state.set_ws_connected(False)
        print("[WS HAL] Stopped.")

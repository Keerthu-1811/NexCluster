"""Persistent distance counters for one backend process."""
import json
import logging
import math
import os
import tempfile
from pathlib import Path


class TripMeters:
    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.odo_km = 0.0
        self.active_trip = "A"
        self.distance = {"A": 0.0, "B": 0.0}
        self.seconds = {"A": 0.0, "B": 0.0}
        self.dirty = False
        if self.path is not None and self.path.is_file():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                odo = float(data["odo_km"])
                trips = {key: float(data[f"trip_{key.lower()}_km"]) for key in self.distance}
                elapsed = {key: float(data.get(f"trip_{key.lower()}_seconds", 0)) for key in self.seconds}
                if not all(math.isfinite(n) and n >= 0 for n in [odo, *trips.values(), *elapsed.values()]):
                    raise ValueError("invalid trip counters")
                if data["active_trip"] not in ("A", "B"):
                    raise ValueError("invalid active trip")
                self.odo_km, self.distance, self.seconds = odo, trips, elapsed
                self.active_trip = data["active_trip"]
            except (OSError, ValueError, TypeError, KeyError):
                logging.getLogger(__name__).exception("Could not load trip file %s", self.path)

    def step(self, speed, seconds):
        if speed is None or speed <= 0 or seconds <= 0:
            return
        delta = speed * seconds / 3600
        self.odo_km += delta
        for key in self.distance:
            self.distance[key] += delta
            self.seconds[key] += seconds
        self.dirty = True

    def select_next(self):
        self.active_trip = "B" if self.active_trip == "A" else "A"
        self.dirty = True

    def reset(self):
        self.distance[self.active_trip] = self.seconds[self.active_trip] = 0
        self.dirty = True

    def values(self):
        seconds = self.seconds[self.active_trip]
        return dict(
            odo_km=self.odo_km, trip_a_km=self.distance["A"],
            trip_b_km=self.distance["B"], active_trip=self.active_trip,
            trip_a_seconds=self.seconds["A"], trip_b_seconds=self.seconds["B"],
            average_speed_kmh=(3600 * self.distance[self.active_trip] / seconds if seconds else None),
        )

    def save(self):
        if self.path is None or not self.dirty:
            return
        tmp = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, delete=False) as out:
                tmp = Path(out.name)
                json.dump(self.values(), out, allow_nan=False)
                out.flush()
                os.fsync(out.fileno())
            tmp.replace(self.path)
            self.dirty = False
        except OSError:
            logging.getLogger(__name__).exception("Could not save trip file %s", self.path)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)

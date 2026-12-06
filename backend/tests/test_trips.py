import asyncio
import pytest

from app.models import SimulatedSensors
from app.state import VehicleStateStore
from app.trips import TripMeters


def test_both_trips_persist_and_only_active_trip_resets(tmp_path):
    path = tmp_path / "trips.json"
    meters = TripMeters(path)
    meters.step(36, 10)
    meters.select_next()
    meters.reset()
    meters.save()
    restored = TripMeters(path)
    assert restored.active_trip == "B"
    assert restored.odo_km == pytest.approx(0.1)
    assert restored.distance == {"A": pytest.approx(0.1), "B": 0}
    restored.select_next()
    assert restored.values()["average_speed_kmh"] == pytest.approx(36)


def test_range_brake_and_reverse():
    async def run():
        now = [0.0]
        store = VehicleStateStore(clock=lambda: now[0], tank_liters=45, economy=14)
        assert (await store.snapshot()).range_km is None
        snapshot = await store.set_simulation(SimulatedSensors(fuel_percent=50, instant_km_per_l=20))
        assert snapshot.range_km == pytest.approx(321.75)
        await store.simulator_key("parking_brake")
        await store.simulator_key("gear_d")
        await store.simulator_key("accelerate")
        now[0] += 0.2
        await store.advance_keyboard_simulation()
        snapshot = await store.snapshot()
        assert snapshot.parking_warning and snapshot.simulated_speed_kmh == 0
        await store.simulator_key("parking_brake")
        await store.simulator_key("gear_n")
        now[0] += 0.2
        await store.advance_keyboard_simulation()
        snapshot = await store.snapshot()
        assert not snapshot.parking_warning and snapshot.gear == "N" and snapshot.simulated_speed_kmh == 0
        await store.simulator_key("gear_r")
        for _ in range(30):
            await store.simulator_key("accelerate")
            now[0] += 0.2
            await store.advance_keyboard_simulation()
            await store.advance_trip_meters()
        snapshot = await store.snapshot()
        assert snapshot.gear == "R" and snapshot.simulated_speed_kmh == 20
        assert snapshot.odo_km > 0

    asyncio.run(run())

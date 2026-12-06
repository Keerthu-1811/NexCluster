import asyncio

from app.models import NavigationState, SimulatedSensors
from app.state import VehicleStateStore


def test_simulation_is_published_and_reset_preserves_navigation():
    async def scenario():
        store = VehicleStateStore()
        queue = store.subscribe()
        guidance = NavigationState(sequence=5, navigation_active=True, timestamp_ms=0)
        await store.set_navigation(guidance)
        await store.set_simulation(
            SimulatedSensors(fuel_percent=74, simulated_speed_kmh=48)
        )
        frame = queue.get_nowait()
        assert frame.telemetry_source == "simulated"
        assert frame.fuel_percent == 74
        assert frame.simulated_speed_kmh == 48
        assert frame.navigation == guidance
        assert (await store.snapshot()).updated_at >= frame.updated_at

        await store.set_simulation(None)
        frame = queue.get_nowait()
        assert frame.telemetry_source == "sensor"
        assert frame.fuel_percent is None
        assert frame.navigation == guidance

    asyncio.run(scenario())

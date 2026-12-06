import asyncio
import os
from contextlib import asynccontextmanager, suppress
from typing import Literal
from fastapi import Body, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from .config import hardware_adapter, vehicle_source
from .state import VehicleStateStore
from .models import NavigationState, SimulatedSensors, VehicleState

def optional_positive(name):
    value = os.getenv(name)
    return None if value is None else float(value)


store = VehicleStateStore(
    trip_path=os.getenv("VISTEON_TRIP_FILE"),
    tank_liters=optional_positive("VISTEON_TANK_LITERS"),
    economy=optional_positive("VISTEON_ECONOMY_KM_PER_L"),
)
source = vehicle_source()


async def maintenance():
    while True:
        await store.expire_navigation()
        if source == "simulation":
            await store.advance_keyboard_simulation()
        await store.advance_trip_meters()
        await asyncio.sleep(0.1)


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with asyncio.TaskGroup() as tasks:
        running = [tasks.create_task(maintenance())]
        try:
            readiness = []
            if source == "hardware":
                adapter = hardware_adapter()
                from .hardware import hardware_loop

                hardware_ready = asyncio.Event()
                readiness.append(hardware_ready)
                running.append(tasks.create_task(hardware_loop(store, adapter, hardware_ready)))
            bench_ble = source == "simulation" and os.getenv("VISTEON_SIMULATION_BLE") == "1"
            if source == "hardware" or bench_ble:
                from .bluez import peripheral

                ble_ready = asyncio.Event()
                readiness.append(ble_ready)
                running.append(tasks.create_task(
                    peripheral(store, ble_ready, allow_simulation=bench_ble)
                ))
            async with asyncio.timeout(25):
                for ready in readiness:
                    await ready.wait()
            yield
        finally:
            for task in running:
                task.cancel()
            store.trips.save()


app = FastAPI(title="Visteon cluster backend", version="0.1.0", lifespan=lifespan)


if source == "simulation":
    @app.post("/api/v1/dev/simulator/key", tags=["Simulation"], status_code=204)
    async def simulator_key(action: Literal[
        "fuel_up", "fuel_down", "battery", "mode", "theme",
        "accelerate", "release", "navigation", "parking_brake",
        "gear_p", "gear_r", "gear_n", "gear_d"
    ]):
        await store.simulator_key(action)


@app.post("/api/v1/trips/action", tags=["Trip meters"], status_code=204)
async def trip_action(action: Literal["next", "reset"]):
    await store.trip_key(action)


if source == "simulation":

    @app.put("/api/v1/dev/vehicle/state", tags=["Simulation"])
    async def simulate_vehicle(sensors: SimulatedSensors = Body(openapi_examples={
        "normal": {"summary": "Eco, daytime", "value": {"fuel_percent": 74,
            "battery_voltage": 12.6, "simulated_speed_kmh": 48, "driving_mode": "eco",
            "accelerator_pressed": False, "ambient_light_condition": "bright", "display_theme": "day"}},
        "low-fuel": {"summary": "Sport, low fuel, nighttime", "value": {"fuel_percent": 6,
            "battery_voltage": 11.8, "simulated_speed_kmh": 35, "driving_mode": "sport",
            "accelerator_pressed": True, "ambient_light_condition": "dark", "display_theme": "night"}},
        "unavailable": {"summary": "Fuel and battery unavailable", "value": {
            "fuel_percent": None, "battery_voltage": None, "simulated_speed_kmh": 0}},
    })) -> VehicleState:
        return await store.set_simulation(sensors)

    @app.delete("/api/v1/dev/vehicle/state", tags=["Simulation"])
    async def clear_simulation() -> VehicleState:
        return await store.set_simulation(None)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/vehicle/state")
async def vehicle_state():
    return await store.snapshot()


@app.get("/api/v1/navigation/state")
async def navigation_state():
    return (await store.snapshot()).navigation


@app.post("/api/v1/navigation/state")
async def receive_navigation(guidance: NavigationState = Body(openapi_examples={
    "active": {"value": {"sequence": 42, "navigation_active": True, "maneuver": "turn_left",
        "distance_to_turn_m": 180, "instruction": "Turn left", "timestamp_ms": 0}},
    "inactive": {"value": {"sequence": 43, "navigation_active": False, "timestamp_ms": 0}},
})):
    if source == "hardware":
        raise HTTPException(403, "Hardware mode accepts navigation over BLE")
    await store.set_navigation(guidance)
    return {"sequence": guidance.sequence}


@app.websocket("/ws/vehicle")
async def vehicle_socket(socket: WebSocket):
    await socket.accept()
    queue = store.subscribe()
    disconnected = asyncio.create_task(socket.receive())
    update = None
    try:
        await socket.send_json((await store.snapshot()).model_dump(mode="json"))
        while True:
            update = asyncio.create_task(queue.get())
            done, _ = await asyncio.wait(
                {disconnected, update}, timeout=1, return_when=asyncio.FIRST_COMPLETED
            )
            if disconnected in done:
                if disconnected.result()["type"] == "websocket.disconnect":
                    break
                disconnected = asyncio.create_task(socket.receive())
            if update in done:
                frame = update.result()
            else:
                update.cancel()
                with suppress(asyncio.CancelledError):
                    await update
                frame = await store.snapshot()
            await socket.send_json(frame.model_dump(mode="json"))
    except WebSocketDisconnect:
        pass
    finally:
        for task in (disconnected, update):
            if task is not None and not task.done():
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
        store.unsubscribe(queue)

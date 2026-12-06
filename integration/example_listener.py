import argparse
import json
import time

from dashboard_client import DashboardClient


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="ws://127.0.0.1:8000/ws/vehicle")
    client = DashboardClient(parser.parse_args().url)
    client.start()
    previous = None
    try:
        while True:
            snapshot = client.latest()
            text = "Disconnected" if snapshot is None else (
                "Telemetry stale" if snapshot.stale() else json.dumps(snapshot.state)
            )
            if text != previous:
                print(text, flush=True)
                previous = text
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        client.close()


if __name__ == "__main__":
    main()

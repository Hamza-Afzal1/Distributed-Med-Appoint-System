import logging
import threading
import time

from backend.api_client import HospitalApiClient
from backend.config import GATEWAY_HOST, GATEWAY_PORT, GATEWAY_URL
from backend.node_server import create_app
from frontend.main_app import MedNetApp


def start_embedded_backend() -> None:
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    flask_app = create_app(node_code=None, use_peer_http=False)
    flask_app.run(
        host=GATEWAY_HOST,
        port=GATEWAY_PORT,
        debug=False,
        threaded=True,
        use_reloader=False,
    )


def wait_for_backend(client: HospitalApiClient, attempts: int = 50, delay: float = 0.15) -> bool:
    for _ in range(attempts):
        if client.is_alive():
            return True
        time.sleep(delay)
    return False


def main() -> None:
    client = HospitalApiClient(base_url=GATEWAY_URL, api_mode="gateway")

    if client.is_alive():
        print(f"[MedNet] Connected to existing backend at {GATEWAY_URL}.")
    else:
        print(f"[MedNet] Starting embedded Python backend at {GATEWAY_URL} ...")
        backend_thread = threading.Thread(target=start_embedded_backend, daemon=True)
        backend_thread.start()

        if wait_for_backend(client):
            print("[MedNet] Backend ready (Aziz Fatima, Faisal Hospital & Shaukat Khanum).")
        else:
            print(f"[MedNet] Warning: Backend did not respond on {GATEWAY_URL} within timeout.")

    app = MedNetApp(client)
    app.mainloop()


if __name__ == "__main__":
    main()

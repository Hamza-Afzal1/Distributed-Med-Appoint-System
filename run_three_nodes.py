import threading
import time

from backend.config import HOSPITAL_NODES, NODE_ORDER
from backend.node_server import create_app


def _serve_node(code: str) -> None:
    cfg = HOSPITAL_NODES[code]
    app = create_app(node_code=code, use_peer_http=True)
    app.run(host=cfg.api_host, port=cfg.api_port, debug=False, threaded=True, use_reloader=False)


def main() -> None:
    print("=" * 72)
    print("  MedNet 3-Node Distributed Hospital Mesh Backend")
    print("=" * 72)
    threads = []
    for code in NODE_ORDER:
        cfg = HOSPITAL_NODES[code]
        print(f"  Starting {code} ({cfg.name}) -> {cfg.api_base_url}  [DB: {cfg.pg_dbname}]")
        t = threading.Thread(target=_serve_node, args=(code,), daemon=True)
        t.start()
        threads.append(t)
        time.sleep(0.25)

    print("\n  All 3 independent hospital node servers are running!")
    print("  Launch frontend with:  API_MODE=mesh python run_frontend.py")
    print("  Press Ctrl+C to stop all nodes.")
    print("=" * 72)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down all 3 hospital nodes...")


if __name__ == "__main__":
    main()

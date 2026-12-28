from backend.config import GATEWAY_HOST, GATEWAY_PORT
from backend.node_server import create_app


def main() -> None:
    app = create_app(node_code=None, use_peer_http=False)
    db = app.config["MEDNET_DB"]
    print("=" * 68)
    print("  MedNet Distributed Medical Appointment System — Backend API")
    print("=" * 68)
    print(f"  Server URL : http://{GATEWAY_HOST}:{GATEWAY_PORT}")
    print(f"  DB Engine  : {db.active_engine.upper()} (driver: {db.pg_driver or 'sqlite3'})")
    if db.fallback_reason:
        print(f"  Note       : {db.fallback_reason}")
    print("  Nodes      : H1 (hospital_aziz_fatima), H2 (hospital_faisal), H3 (hospital_shaukat_khanum)")
    print("=" * 68)
    app.run(host=GATEWAY_HOST, port=GATEWAY_PORT, debug=False, threaded=True)


if __name__ == "__main__":
    main()

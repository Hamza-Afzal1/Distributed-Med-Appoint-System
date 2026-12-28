"""Flask REST API server for the Distributed Medical Appointment System.

Supports two deployment topologies:
  1. Gateway Mode (run_backend.py / embedded in app.py):
     One Flask server connecting to all 3 hospital PostgreSQL databases.
  2. Distributed Node Mesh Mode (run_three_nodes.py):
     Three independent Flask server processes (ports 5001, 5002, 5003), each
     connected ONLY to its own hospital database and querying the other two
     hospitals over HTTP via /api/peer/* endpoints!
"""
from typing import Optional

from flask import Flask, jsonify, request

from .config import (
    APPOINTMENT_STATUSES,
    BLOOD_GROUPS,
    DEPARTMENTS,
    HOSPITAL_NODES,
    NODE_ORDER,
    REFERRAL_PRIORITIES,
    REFERRAL_STATUSES,
    TIME_SLOTS,
    VISIT_TYPES,
)
from .db_manager import DistributedDBManager, NodeOfflineError
from .hospital_service import HospitalService


def create_app(
    node_code: Optional[str] = None,
    use_peer_http: bool = False,
    db_manager: Optional[DistributedDBManager] = None,
) -> Flask:
    """Create a Flask app configured as either the unified gateway or a single hospital node."""
    app = Flask(__name__)
    target_nodes = [node_code] if node_code else list(NODE_ORDER)
    db = db_manager or DistributedDBManager(target_nodes=target_nodes)
    service = HospitalService(db=db, local_node=node_code, use_peer_http=use_peer_http)

    app.config["MEDNET_DB"] = db
    app.config["MEDNET_SERVICE"] = service
    app.config["MEDNET_NODE"] = node_code or "GATEWAY"

    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, Accept"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        return response

    @app.before_request
    def handle_preflight():
        if request.method == "OPTIONS":
            return "", 204

    @app.errorhandler(ValueError)
    def handle_value_error(exc):
        return jsonify({"error": str(exc)}), 400

    @app.errorhandler(NodeOfflineError)
    def handle_offline(exc):
        return jsonify({"error": str(exc), "offline": True}), 503

    @app.errorhandler(Exception)
    def handle_generic(exc):
        return jsonify({"error": str(exc)}), 500

    @app.get("/")
    def index():
        return jsonify(
            {
                "service": "MedNet Distributed Medical Appointment System",
                "mode": "mesh-node" if use_peer_http else "unified-gateway",
                "node": node_code or "GATEWAY",
                "db_engine": db.active_engine,
                "hospitals": [HOSPITAL_NODES[c].to_public_dict() for c in NODE_ORDER],
            }
        )

    @app.get("/api/meta")
    def meta():
        return jsonify(
            {
                "hospitals": [HOSPITAL_NODES[c].to_public_dict() for c in NODE_ORDER],
                "departments": DEPARTMENTS,
                "appointment_statuses": APPOINTMENT_STATUSES,
                "visit_types": VISIT_TYPES,
                "referral_priorities": REFERRAL_PRIORITIES,
                "referral_statuses": REFERRAL_STATUSES,
                "blood_groups": BLOOD_GROUPS,
                "time_slots": TIME_SLOTS,
                "db_engine": db.active_engine,
                "fallback_reason": db.fallback_reason,
                "server_node": node_code or "GATEWAY",
            }
        )

    @app.get("/api/health")
    def health():
        return jsonify(service.get_cluster_status())

    @app.post("/api/auth/login")
    def login():
        body = request.get_json(silent=True) or {}
        user = service.authenticate(
            username=body.get("username", ""),
            password=body.get("password", ""),
            preferred_node=body.get("preferred_node"),
        )
        return jsonify({"user": user})

    @app.get("/api/dashboard")
    def dashboard():
        active_node = (request.args.get("active_node") or node_code or "H1").upper()
        return jsonify(service.get_dashboard_summary(active_node=active_node))

    @app.get("/api/doctors")
    def list_doctors():
        return jsonify(
            service.list_doctors(
                hospital=request.args.get("hospital", "ALL"),
                department=request.args.get("department", ""),
                search=request.args.get("search", ""),
                active_node=(request.args.get("active_node") or node_code or "H1").upper(),
                scope=request.args.get("scope", "all"),
            )
        )

    @app.post("/api/doctors")
    def create_doctor():
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "system")
        return jsonify(service.create_doctor(body, actor=actor)), 201

    @app.get("/api/doctors/<hospital>/<doctor_code>/slots")
    def doctor_slots(hospital: str, doctor_code: str):
        return jsonify(service.get_doctor_slots(hospital, doctor_code, request.args.get("date", "")))

    @app.put("/api/doctors/<hospital>/<doctor_code>")
    def update_doctor(hospital: str, doctor_code: str):
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "system")
        return jsonify(service.update_doctor(hospital, doctor_code, body, actor=actor))

    @app.get("/api/patients")
    def list_patients():
        return jsonify(
            service.list_patients(
                hospital=request.args.get("hospital", "ALL"),
                search=request.args.get("search", ""),
                active_node=(request.args.get("active_node") or node_code or "H1").upper(),
                scope=request.args.get("scope", "all"),
            )
        )

    @app.post("/api/patients")
    def create_patient():
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "system")
        return jsonify(service.create_patient(body, actor=actor)), 201

    @app.put("/api/patients/<hospital>/<ghid>")
    def update_patient(hospital: str, ghid: str):
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "system")
        return jsonify(service.update_patient(hospital, ghid, body, actor=actor))

    @app.get("/api/patients/<ghid>/history")
    def patient_history(ghid: str):
        active_node = (request.args.get("active_node") or node_code or "H1").upper()
        return jsonify(service.get_patient_network_history(ghid, active_node=active_node))

    @app.get("/api/appointments")
    def list_appointments():
        return jsonify(
            service.list_appointments(
                hospital=request.args.get("hospital", "ALL"),
                status=request.args.get("status", "ALL"),
                date_filter=request.args.get("date", ""),
                search=request.args.get("search", ""),
                active_node=(request.args.get("active_node") or node_code or "H1").upper(),
                scope=request.args.get("scope", "all"),
            )
        )

    @app.post("/api/appointments")
    def create_appointment():
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "system")
        return jsonify(service.create_appointment(body, actor=actor)), 201

    @app.put("/api/appointments/<hospital>/<appointment_code>")
    def update_appointment(hospital: str, appointment_code: str):
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "system")
        return jsonify(service.update_appointment(hospital, appointment_code, body, actor=actor))

    @app.delete("/api/appointments/<hospital>/<appointment_code>")
    def delete_appointment(hospital: str, appointment_code: str):
        actor = request.args.get("actor", "system")
        return jsonify(service.delete_appointment(hospital, appointment_code, actor=actor))

    @app.get("/api/referrals")
    def list_referrals():
        return jsonify(
            service.list_referrals(
                hospital=request.args.get("hospital", "ALL"),
                direction=request.args.get("direction", "all"),
                active_node=(request.args.get("active_node") or node_code or "H1").upper(),
            )
        )

    @app.post("/api/referrals")
    def create_referral():
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "system")
        return jsonify(service.create_referral(body, actor=actor)), 201

    @app.put("/api/referrals/<to_hospital>/<referral_code>")
    def update_referral(to_hospital: str, referral_code: str):
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "system")
        return jsonify(service.update_referral(to_hospital, referral_code, body, actor=actor))

    @app.get("/api/audit")
    def list_audit():
        limit = int(request.args.get("limit", "80"))
        return jsonify(
            service.list_audit_logs(
                hospital=request.args.get("hospital", "ALL"),
                limit=limit,
                active_node=(request.args.get("active_node") or node_code or "H1").upper(),
            )
        )

    @app.post("/api/cluster/nodes/<target_node>/simulate")
    def simulate_node(target_node: str):
        target_node = target_node.upper()
        if target_node not in HOSPITAL_NODES:
            raise ValueError(f"Unknown node: {target_node}")
        body = request.get_json(silent=True) or {}
        offline = bool(body.get("offline", False))
        if use_peer_http and node_code and target_node != node_code:
            res = service._peer_http(target_node, "POST", "/api/peer/simulate", payload={"offline": offline})
            return jsonify(res)
        db.set_node_simulated_offline(target_node, offline)
        return jsonify({"node": target_node, "simulated_offline": offline})

    @app.post("/api/cluster/init")
    def init_cluster():
        body = request.get_json(silent=True) or {}
        force = bool(body.get("force_seed", False))
        return jsonify(db.initialize_all_nodes(force_seed=force))

    def _own_code() -> str:
        return node_code or "H1"

    @app.get("/api/peer/health")
    def peer_health():
        return jsonify(db.check_node_health(_own_code()))

    @app.post("/api/peer/simulate")
    def peer_simulate():
        body = request.get_json(silent=True) or {}
        offline = bool(body.get("offline", False))
        db.set_node_simulated_offline(_own_code(), offline)
        return jsonify({"node": _own_code(), "simulated_offline": offline})

    @app.post("/api/peer/auth")
    def peer_auth():
        body = request.get_json(silent=True) or {}
        user = service.check_local_auth(body.get("username", ""), body.get("password", ""))
        return jsonify({"user": user})

    @app.get("/api/peer/doctors")
    def peer_doctors():
        rows = service._query_doctors_local(
            _own_code(),
            department=request.args.get("department", ""),
            search=request.args.get("search", ""),
        )
        return jsonify({"items": rows})

    @app.post("/api/peer/doctors")
    def peer_create_doctor():
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "peer")
        body["hospital_code"] = _own_code()
        return jsonify(service.create_doctor(body, actor=actor)), 201

    @app.get("/api/peer/doctors/<doctor_code>/slots")
    def peer_doctor_slots(doctor_code: str):
        return jsonify(service.get_doctor_slots(_own_code(), doctor_code, request.args.get("date", "")))

    @app.put("/api/peer/doctors/<doctor_code>")
    def peer_update_doctor(doctor_code: str):
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "peer")
        return jsonify(service.update_doctor(_own_code(), doctor_code, body, actor=actor))

    @app.get("/api/peer/patients")
    def peer_patients():
        rows = service._query_patients_local(_own_code(), search=request.args.get("search", ""))
        return jsonify({"items": rows})

    @app.post("/api/peer/patients")
    def peer_create_patient():
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "peer")
        body["home_hospital"] = _own_code()
        return jsonify(service.create_patient(body, actor=actor)), 201

    @app.put("/api/peer/patients/<ghid>")
    def peer_update_patient(ghid: str):
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "peer")
        return jsonify(service.update_patient(_own_code(), ghid, body, actor=actor))

    @app.get("/api/peer/appointments")
    def peer_appointments():
        rows = service._query_appointments_local(
            _own_code(),
            status=request.args.get("status", "ALL"),
            date_filter=request.args.get("date", ""),
            search=request.args.get("search", ""),
        )
        return jsonify({"items": rows})

    @app.post("/api/peer/appointments")
    def peer_create_appointment():
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "peer")
        body["hospital_code"] = _own_code()
        return jsonify(service.create_appointment(body, actor=actor)), 201

    @app.put("/api/peer/appointments/<appointment_code>")
    def peer_update_appointment(appointment_code: str):
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "peer")
        return jsonify(service.update_appointment(_own_code(), appointment_code, body, actor=actor))

    @app.delete("/api/peer/appointments/<appointment_code>")
    def peer_delete_appointment(appointment_code: str):
        actor = request.args.get("actor", "peer")
        return jsonify(service.delete_appointment(_own_code(), appointment_code, actor=actor))

    @app.get("/api/peer/referrals")
    def peer_referrals():
        rows = db.query_all(_own_code(), "SELECT * FROM referrals ORDER BY referral_code DESC")
        return jsonify({"items": rows})

    @app.post("/api/peer/referrals")
    def peer_create_referral():
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "peer")
        own = _own_code()
        ref_code = body["referral_code"]
        db.execute(
            own,
            """
            INSERT INTO referrals
                (referral_code, global_health_id, patient_name, from_hospital, to_hospital,
                 referring_doctor, target_department, priority, diagnosis, clinical_notes,
                 status, linked_appointment, created_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                ref_code, body["global_health_id"], body["patient_name"], body["from_hospital"],
                own, body.get("referring_doctor", "Attending Physician"), body["target_department"],
                body.get("priority", "Routine"), body["diagnosis"], body.get("clinical_notes", ""),
                "Pending", None, actor,
            ),
        )
        service._audit(
            own,
            "REFERRAL",
            "REFERRAL",
            ref_code,
            f"Received referral {ref_code} from {body['from_hospital']} via peer API",
            actor=actor,
            peer_hospital=body["from_hospital"],
        )
        row = db.query_one(own, "SELECT * FROM referrals WHERE referral_code = %s", (ref_code,))
        row["from_hospital_name"] = HOSPITAL_NODES[row["from_hospital"]].short_name
        row["to_hospital_name"] = HOSPITAL_NODES[own].short_name
        return jsonify(row), 201

    @app.put("/api/peer/referrals/<referral_code>")
    def peer_update_referral(referral_code: str):
        body = request.get_json(silent=True) or {}
        actor = body.pop("actor", "peer")
        return jsonify(service.update_referral(_own_code(), referral_code, body, actor=actor))

    @app.get("/api/peer/audit")
    def peer_audit():
        limit = int(request.args.get("limit", "80"))
        rows = db.query_all(_own_code(), "SELECT * FROM audit_logs ORDER BY log_id DESC LIMIT %s", (limit,))
        return jsonify({"items": rows})

    @app.post("/api/peer/audit")
    def peer_create_audit():
        body = request.get_json(silent=True) or {}
        service._audit(
            _own_code(),
            body.get("action_type", "EVENT"),
            body.get("entity_type", "SYSTEM"),
            body.get("entity_id"),
            body.get("description", ""),
            actor=body.get("actor", "peer"),
            peer_hospital=body.get("peer_hospital"),
        )
        return jsonify({"ok": True}), 201

    return app

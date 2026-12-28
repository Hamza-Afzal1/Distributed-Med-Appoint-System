"""Distributed hospital domain service coordinating all 3 hospital databases."""

import json
import random
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from .config import HOSPITAL_NODES, NODE_ORDER, TIME_SLOTS
from .db_manager import DistributedDBManager, NodeOfflineError
from .seed_data import verify_password


def _validate_iso_date(value: str, label: str = "Date") -> str:
    value = (value or "").strip()
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(f"{label} must be in YYYY-MM-DD format (got '{value}').") from exc
    return value


def _validate_time_hhmm(value: str) -> str:
    value = (value or "").strip()
    try:
        datetime.strptime(value, "%H:%M")
    except ValueError as exc:
        raise ValueError(f"Appointment time must be in HH:MM format (got '{value}').") from exc
    return value


def _validate_positive_fee(value: Any) -> float:
    try:
        fee = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("Consultation fee must be a valid number.") from exc
    if fee < 0:
        raise ValueError("Consultation fee cannot be negative.")
    return fee


class HospitalService:
    """Business logic for federated queries, cross-hospital bookings, referrals & analytics.

    Can operate in:
      - Unified Gateway Mode (local_node=None): queries all 3 DB nodes directly.
      - Per-Hospital Node Mesh Mode (local_node='H1'/'H2'/'H3'): queries its OWN
        PostgreSQL/SQLite DB directly and fetches peer hospital data over HTTP API!
    """

    def __init__(
        self,
        db: DistributedDBManager,
        local_node: Optional[str] = None,
        use_peer_http: bool = False,
    ) -> None:
        self.db = db
        self.local_node = local_node
        self.use_peer_http = use_peer_http

    def _is_remote(self, node_code: str) -> bool:
        return bool(self.use_peer_http and self.local_node and node_code != self.local_node)

    def _peer_http(
        self,
        node_code: str,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        payload: Optional[Dict[str, Any]] = None,
        timeout: float = 3.5,
    ) -> Any:
        cfg = HOSPITAL_NODES[node_code]
        url = f"{cfg.api_base_url}{path}"
        if params:
            clean = {k: v for k, v in params.items() if v is not None and v != ""}
            if clean:
                url = f"{url}?{urllib.parse.urlencode(clean)}"
        data_bytes = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            try:
                msg = json.loads(body).get("error", body)
            except Exception:
                msg = body or str(exc)
            raise RuntimeError(f"{cfg.short_name} ({node_code}) API error: {msg}") from exc
        except Exception as exc:
            raise NodeOfflineError(f"Peer node {cfg.short_name} ({node_code}) unreachable: {exc}") from exc

    def _resolve_target_nodes(
        self,
        hospital: str = "ALL",
        active_node: str = "H1",
        scope: str = "all",
    ) -> List[str]:
        h = (hospital or "ALL").upper()
        if h in HOSPITAL_NODES:
            return [h]
        if scope == "peers":
            return [c for c in NODE_ORDER if c != active_node]
        if scope == "local":
            return [active_node] if active_node in HOSPITAL_NODES else list(NODE_ORDER)
        return list(NODE_ORDER)

    def _audit(
        self,
        node_code: str,
        action_type: str,
        entity_type: str,
        entity_id: Optional[str],
        description: str,
        actor: str = "system",
        peer_hospital: Optional[str] = None,
    ) -> None:
        if node_code not in HOSPITAL_NODES:
            return
        try:
            if self._is_remote(node_code):
                self._peer_http(
                    node_code,
                    "POST",
                    "/api/peer/audit",
                    payload={
                        "hospital_code": node_code,
                        "peer_hospital": peer_hospital,
                        "action_type": action_type,
                        "entity_type": entity_type,
                        "entity_id": entity_id,
                        "actor": actor,
                        "description": description,
                    },
                )
            else:
                self.db.execute(
                    node_code,
                    """
                    INSERT INTO audit_logs
                        (hospital_code, peer_hospital, action_type, entity_type, entity_id, actor, description)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (node_code, peer_hospital, action_type, entity_type, entity_id, actor, description),
                )
        except Exception:
            # Audit logging must never break primary clinical workflows
            pass

    @staticmethod
    def _decorate_hospital(rows: List[Dict[str, Any]], node_code: str, source_tag: str = "local") -> List[Dict[str, Any]]:
        cfg = HOSPITAL_NODES[node_code]
        for r in rows:
            r.setdefault("source_node", node_code)
            r["hospital_name"] = HOSPITAL_NODES.get(r.get("hospital_code", node_code), cfg).short_name
            r["source_db"] = cfg.pg_dbname
            r["fetch_via"] = source_tag
        return rows

    def _now_str(self) -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def authenticate(self, username: str, password: str, preferred_node: Optional[str] = None) -> Dict[str, Any]:
        username = (username or "").strip()
        if not username or not password:
            raise ValueError("Username and password are required.")

        search_order = list(NODE_ORDER)
        if preferred_node in HOSPITAL_NODES:
            search_order.remove(preferred_node)
            search_order.insert(0, preferred_node)

        for code in search_order:
            try:
                if self._is_remote(code):
                    res = self._peer_http(code, "POST", "/api/peer/auth", payload={"username": username, "password": password})
                    if res and res.get("user"):
                        return res["user"]
                    continue
                row = self.db.query_one(
                    code,
                    "SELECT user_id, username, password_hash, full_name, role, hospital_code, email, is_active FROM users WHERE username = %s",
                    (username,),
                )
                if row and row.get("is_active") and verify_password(password, row["password_hash"]):
                    row.pop("password_hash", None)
                    cfg = HOSPITAL_NODES[row["hospital_code"]]
                    row["hospital_name"] = cfg.name
                    row["hospital_short_name"] = cfg.short_name
                    return row
            except Exception:
                continue
        raise ValueError("Invalid username or password.")

    def check_local_auth(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        if not self.local_node:
            return None
        row = self.db.query_one(
            self.local_node,
            "SELECT user_id, username, password_hash, full_name, role, hospital_code, email, is_active FROM users WHERE username = %s",
            (username,),
        )
        if row and row.get("is_active") and verify_password(password, row["password_hash"]):
            row.pop("password_hash", None)
            cfg = HOSPITAL_NODES[row["hospital_code"]]
            row["hospital_name"] = cfg.name
            row["hospital_short_name"] = cfg.short_name
            return row
        return None

    def get_cluster_status(self) -> Dict[str, Any]:
        if not self.use_peer_http or not self.local_node:
            return self.db.get_cluster_status()

        nodes = []
        for code in NODE_ORDER:
            if code == self.local_node:
                nodes.append(self.db.check_node_health(code))
            else:
                try:
                    data = self._peer_http(code, "GET", "/api/peer/health", timeout=2.5)
                    nodes.append(data)
                except Exception as exc:
                    cfg = HOSPITAL_NODES[code]
                    fallback = cfg.to_public_dict()
                    fallback.update(
                        {
                            "engine": self.db.active_engine,
                            "driver": self.db.pg_driver if self.db.active_engine == "postgresql" else "sqlite3",
                            "online": False,
                            "status": "Offline",
                            "latency_ms": 0.0,
                            "simulated_offline": False,
                            "error": str(exc),
                            "counts": {"doctors": 0, "patients": 0, "appointments": 0, "referrals": 0, "audit_logs": 0},
                        }
                    )
                    nodes.append(fallback)
        return {
            "engine": self.db.active_engine,
            "driver": self.db.pg_driver if self.db.active_engine == "postgresql" else "sqlite3",
            "requested_mode": self.db.requested_mode,
            "fallback_reason": self.db.fallback_reason,
            "total_nodes": len(nodes),
            "online_nodes": sum(1 for n in nodes if n["online"]),
            "nodes": nodes,
            "mode": "mesh",
            "local_node": self.local_node,
            "timestamp": self._now_str(),
        }

    def list_doctors(
        self,
        hospital: str = "ALL",
        department: str = "",
        search: str = "",
        active_node: str = "H1",
        scope: str = "all",
    ) -> Dict[str, Any]:
        targets = self._resolve_target_nodes(hospital, active_node, scope)
        items: List[Dict[str, Any]] = []
        warnings: List[str] = []

        for code in targets:
            try:
                if self._is_remote(code):
                    res = self._peer_http(code, "GET", "/api/peer/doctors", params={"department": department, "search": search})
                    rows = res.get("items", [])
                    self._decorate_hospital(rows, code, f"HTTP API ({HOSPITAL_NODES[code].api_port})")
                else:
                    rows = self._query_doctors_local(code, department, search)
                    src = "local DB" if code == active_node else f"DB ({HOSPITAL_NODES[code].pg_dbname})"
                    self._decorate_hospital(rows, code, src)
                items.extend(rows)
            except Exception as exc:
                warnings.append(f"{HOSPITAL_NODES[code].short_name} ({code}): {exc}")

        items.sort(key=lambda r: (r.get("hospital_code", ""), r.get("doctor_code", "")))
        return {"items": items, "count": len(items), "warnings": warnings}

    def _query_doctors_local(self, node_code: str, department: str = "", search: str = "") -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if department and department.upper() != "ALL":
            clauses.append("department = %s")
            params.append(department)
        if search:
            q = f"%{search.strip().lower()}%"
            clauses.append("(LOWER(full_name) LIKE %s OR LOWER(specialization) LIKE %s OR LOWER(doctor_code) LIKE %s OR LOWER(department) LIKE %s)")
            params.extend([q, q, q, q])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        return self.db.query_all(node_code, f"SELECT * FROM doctors {where} ORDER BY doctor_code", params)

    def create_doctor(self, data: Dict[str, Any], actor: str = "system") -> Dict[str, Any]:
        node_code = (data.get("hospital_code") or "H1").upper()
        if node_code not in HOSPITAL_NODES:
            raise ValueError("Invalid hospital code.")
        full_name = (data.get("full_name") or "").strip()
        department = (data.get("department") or "").strip()
        specialization = (data.get("specialization") or department).strip()
        if not full_name or not department:
            raise ValueError("Doctor name and department are required.")

        if self._is_remote(node_code):
            return self._peer_http(node_code, "POST", "/api/peer/doctors", payload={**data, "actor": actor})

        fee = _validate_positive_fee(data.get("consultation_fee") or 2000.0)
        with self.db.node_lock(node_code):
            doc_code = (data.get("doctor_code") or "").strip().upper()
            if not doc_code:
                existing = self.db.query_all(node_code, "SELECT doctor_code FROM doctors")
                nums = []
                for r in existing:
                    tail = r["doctor_code"].split("-D")[-1]
                    if tail.isdigit():
                        nums.append(int(tail))
                next_num = max(nums, default=0) + 1
                doc_code = f"{node_code}-D{next_num:02d}"

            self.db.execute(
                node_code,
                """
                INSERT INTO doctors
                    (doctor_code, hospital_code, full_name, specialization, department, qualification,
                     phone, email, consultation_fee, working_days, shift_start, shift_end, room_no, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    doc_code, node_code, full_name, specialization, department,
                    data.get("qualification") or "MBBS, FCPS", data.get("phone") or "",
                    data.get("email") or "", fee, data.get("working_days") or "Mon-Fri",
                    data.get("shift_start") or "09:00", data.get("shift_end") or "17:00",
                    data.get("room_no") or "", data.get("status") or "Available",
                ),
            )
        self._audit(node_code, "CREATE", "DOCTOR", doc_code, f"Added {full_name} ({department})", actor=actor)
        created = self.db.query_one(node_code, "SELECT * FROM doctors WHERE doctor_code = %s", (doc_code,))
        return self._decorate_hospital([created], node_code, "local DB")[0]

    def update_doctor(self, node_code: str, doctor_code: str, data: Dict[str, Any], actor: str = "system") -> Dict[str, Any]:
        node_code = node_code.upper()
        if self._is_remote(node_code):
            return self._peer_http(node_code, "PUT", f"/api/peer/doctors/{doctor_code}", payload={**data, "actor": actor})

        existing = self.db.query_one(node_code, "SELECT * FROM doctors WHERE doctor_code = %s", (doctor_code,))
        if not existing:
            raise ValueError(f"Doctor {doctor_code} not found on {node_code}.")

        fields = [
            "full_name", "specialization", "department", "qualification",
            "phone", "email", "consultation_fee", "working_days",
            "shift_start", "shift_end", "room_no", "status",
        ]
        updates = []
        params: List[Any] = []
        for f in fields:
            if f in data and data[f] is not None:
                updates.append(f"{f} = %s")
                params.append(float(data[f]) if f == "consultation_fee" else data[f])
        if not updates:
            return self._decorate_hospital([existing], node_code, "local DB")[0]

        params.append(doctor_code)
        self.db.execute(node_code, f"UPDATE doctors SET {', '.join(updates)} WHERE doctor_code = %s", params)
        self._audit(node_code, "UPDATE", "DOCTOR", doctor_code, f"Updated doctor profile {doctor_code}", actor=actor)
        updated = self.db.query_one(node_code, "SELECT * FROM doctors WHERE doctor_code = %s", (doctor_code,))
        return self._decorate_hospital([updated], node_code, "local DB")[0]

    def list_patients(
        self,
        hospital: str = "ALL",
        search: str = "",
        active_node: str = "H1",
        scope: str = "all",
    ) -> Dict[str, Any]:
        targets = self._resolve_target_nodes(hospital, active_node, scope)
        items: List[Dict[str, Any]] = []
        warnings: List[str] = []

        for code in targets:
            try:
                if self._is_remote(code):
                    res = self._peer_http(code, "GET", "/api/peer/patients", params={"search": search})
                    rows = res.get("items", [])
                    self._decorate_hospital(rows, code, f"HTTP API ({HOSPITAL_NODES[code].api_port})")
                else:
                    rows = self._query_patients_local(code, search)
                    src = "local DB" if code == active_node else f"DB ({HOSPITAL_NODES[code].pg_dbname})"
                    self._decorate_hospital(rows, code, src)
                for r in rows:
                    r["home_hospital_name"] = HOSPITAL_NODES.get(r.get("home_hospital", code), HOSPITAL_NODES[code]).short_name
                items.extend(rows)
            except Exception as exc:
                warnings.append(f"{HOSPITAL_NODES[code].short_name} ({code}): {exc}")

        items.sort(key=lambda r: r.get("global_health_id", ""))
        return {"items": items, "count": len(items), "warnings": warnings}

    def _query_patients_local(self, node_code: str, search: str = "") -> List[Dict[str, Any]]:
        if search:
            q = f"%{search.strip().lower()}%"
            return self.db.query_all(
                node_code,
                """
                SELECT * FROM patients
                WHERE LOWER(full_name) LIKE %s OR LOWER(global_health_id) LIKE %s OR LOWER(phone) LIKE %s
                ORDER BY global_health_id
                """,
                (q, q, q),
            )
        return self.db.query_all(node_code, "SELECT * FROM patients ORDER BY global_health_id")

    def find_patient(self, global_health_id: str) -> Optional[Dict[str, Any]]:
        ghid = (global_health_id or "").strip().upper()
        for code in NODE_ORDER:
            try:
                if self._is_remote(code):
                    res = self._peer_http(code, "GET", "/api/peer/patients", params={"search": ghid})
                    for r in res.get("items", []):
                        if r.get("global_health_id", "").upper() == ghid:
                            return r
                else:
                    row = self.db.query_one(code, "SELECT * FROM patients WHERE UPPER(global_health_id) = %s", (ghid,))
                    if row:
                        row["home_hospital_name"] = HOSPITAL_NODES[code].short_name
                        row["source_db"] = HOSPITAL_NODES[code].pg_dbname
                        return row
            except Exception:
                continue
        return None

    def _generate_global_health_id(self, home_hospital: str) -> str:
        year = date.today().year
        prefix = f"GHID-{year}-"
        used = set()
        for code in NODE_ORDER:
            try:
                if self._is_remote(code):
                    res = self._peer_http(code, "GET", "/api/peer/patients")
                    for r in res.get("items", []):
                        used.add(r.get("global_health_id"))
                else:
                    rows = self.db.query_all(code, "SELECT global_health_id FROM patients")
                    for r in rows:
                        used.add(r["global_health_id"])
            except Exception:
                continue

        base = {"H1": 1000, "H2": 2000, "H3": 3000}.get(home_hospital, 4000)
        for seq in range(base + 1, base + 999):
            candidate = f"{prefix}{seq}"
            if candidate not in used:
                return candidate
        return f"{prefix}{random.randint(5000, 9999)}"

    def create_patient(self, data: Dict[str, Any], actor: str = "system") -> Dict[str, Any]:
        node_code = (data.get("home_hospital") or "H1").upper()
        if node_code not in HOSPITAL_NODES:
            raise ValueError("Invalid home hospital code.")
        full_name = (data.get("full_name") or "").strip()
        dob = _validate_iso_date(data.get("date_of_birth") or "", "Date of birth")
        phone = (data.get("phone") or "").strip()
        if not full_name or not phone:
            raise ValueError("Full name and phone number are required.")
        if len(phone) < 7:
            raise ValueError("Please enter a valid phone number.")

        ghid = (data.get("global_health_id") or "").strip().upper() or self._generate_global_health_id(node_code)
        payload = {**data, "global_health_id": ghid, "home_hospital": node_code, "actor": actor}

        if self._is_remote(node_code):
            return self._peer_http(node_code, "POST", "/api/peer/patients", payload=payload)

        self.db.execute(
            node_code,
            """
            INSERT INTO patients
                (global_health_id, home_hospital, full_name, date_of_birth, gender, blood_group,
                 phone, email, address, allergies, chronic_conditions, emergency_contact)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                ghid, node_code, full_name, dob,
                data.get("gender") or "Other", data.get("blood_group") or "O+",
                phone, data.get("email") or "", data.get("address") or "",
                data.get("allergies") or "None", data.get("chronic_conditions") or "None",
                data.get("emergency_contact") or "",
            ),
        )
        self._audit(node_code, "CREATE", "PATIENT", ghid, f"Registered patient {full_name} ({ghid})", actor=actor)
        created = self.db.query_one(node_code, "SELECT * FROM patients WHERE global_health_id = %s", (ghid,))
        created["home_hospital_name"] = HOSPITAL_NODES[node_code].short_name
        created["source_db"] = HOSPITAL_NODES[node_code].pg_dbname
        return created

    def update_patient(self, node_code: str, ghid: str, data: Dict[str, Any], actor: str = "system") -> Dict[str, Any]:
        node_code = node_code.upper()
        if self._is_remote(node_code):
            return self._peer_http(node_code, "PUT", f"/api/peer/patients/{ghid}", payload={**data, "actor": actor})
        fields = [
            "full_name", "date_of_birth", "gender", "blood_group",
            "phone", "email", "address", "allergies", "chronic_conditions", "emergency_contact",
        ]
        updates, params = [], []
        for f in fields:
            if f in data and data[f] is not None:
                updates.append(f"{f} = %s")
                params.append(data[f])
        if updates:
            params.append(ghid)
            self.db.execute(node_code, f"UPDATE patients SET {', '.join(updates)} WHERE global_health_id = %s", params)
            self._audit(node_code, "UPDATE", "PATIENT", ghid, f"Updated patient record {ghid}", actor=actor)
        row = self.db.query_one(node_code, "SELECT * FROM patients WHERE global_health_id = %s", (ghid,))
        if not row:
            raise ValueError(f"Patient {ghid} not found on {node_code}.")
        row["home_hospital_name"] = HOSPITAL_NODES[node_code].short_name
        return row

    def get_patient_network_history(self, global_health_id: str, active_node: str = "H1") -> Dict[str, Any]:
        patient = self.find_patient(global_health_id)
        if not patient:
            raise ValueError(f"Patient {global_health_id} not found in any online hospital DB.")
        appts = self.list_appointments(hospital="ALL", search=global_health_id, active_node=active_node)
        refs = self.list_referrals(hospital="ALL", active_node=active_node)
        pat_refs = [r for r in refs["items"] if r.get("global_health_id") == global_health_id]
        pat_appts = [a for a in appts["items"] if a.get("global_health_id") == global_health_id]
        self._audit(
            active_node,
            "CROSS_READ",
            "PATIENT",
            global_health_id,
            f"Accessed federated medical history across all hospitals for {global_health_id}",
            actor=active_node.lower(),
            peer_hospital="ALL",
        )
        return {
            "patient": patient,
            "appointments": pat_appts,
            "referrals": pat_refs,
            "warnings": appts["warnings"] + refs["warnings"],
        }

    def list_appointments(
        self,
        hospital: str = "ALL",
        status: str = "ALL",
        date_filter: str = "",
        search: str = "",
        active_node: str = "H1",
        scope: str = "all",
    ) -> Dict[str, Any]:
        targets = self._resolve_target_nodes(hospital, active_node, scope)
        items: List[Dict[str, Any]] = []
        warnings: List[str] = []

        for code in targets:
            try:
                if self._is_remote(code):
                    res = self._peer_http(
                        code,
                        "GET",
                        "/api/peer/appointments",
                        params={"status": status, "date": date_filter, "search": search},
                    )
                    rows = res.get("items", [])
                    self._decorate_hospital(rows, code, f"HTTP API ({HOSPITAL_NODES[code].api_port})")
                else:
                    rows = self._query_appointments_local(code, status, date_filter, search)
                    src = "local DB" if code == active_node else f"DB ({HOSPITAL_NODES[code].pg_dbname})"
                    self._decorate_hospital(rows, code, src)
                for r in rows:
                    r["is_cross_hospital"] = bool(r.get("is_cross_hospital"))
                    origin = r.get("origin_hospital", code)
                    r["origin_hospital_name"] = HOSPITAL_NODES.get(origin, HOSPITAL_NODES[code]).short_name
                items.extend(rows)
            except Exception as exc:
                warnings.append(f"{HOSPITAL_NODES[code].short_name} ({code}): {exc}")

        items.sort(key=lambda r: (r.get("appointment_date", ""), r.get("appointment_time", "")), reverse=True)
        return {"items": items, "count": len(items), "warnings": warnings}

    def _query_appointments_local(
        self,
        node_code: str,
        status: str = "ALL",
        date_filter: str = "",
        search: str = "",
    ) -> List[Dict[str, Any]]:
        clauses: List[str] = []
        params: List[Any] = []
        if status and status.upper() != "ALL":
            clauses.append("status = %s")
            params.append(status)
        if date_filter:
            clauses.append("appointment_date = %s")
            params.append(date_filter)
        if search:
            q = f"%{search.strip().lower()}%"
            clauses.append(
                "(LOWER(patient_name) LIKE %s OR LOWER(global_health_id) LIKE %s "
                "OR LOWER(doctor_name) LIKE %s OR LOWER(appointment_code) LIKE %s OR LOWER(department) LIKE %s)"
            )
            params.extend([q, q, q, q, q])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        return self.db.query_all(
            node_code,
            f"SELECT * FROM appointments {where} ORDER BY appointment_date DESC, appointment_time DESC",
            params,
        )

    def get_doctor_slots(self, hospital: str, doctor_code: str, appt_date: str) -> Dict[str, Any]:
        node_code = (hospital or "").upper()
        if node_code not in HOSPITAL_NODES:
            raise ValueError("Invalid hospital code.")
        appt_date = _validate_iso_date(appt_date, "Appointment date")
        if self._is_remote(node_code):
            return self._peer_http(node_code, "GET", f"/api/peer/doctors/{doctor_code}/slots", params={"date": appt_date})
        booked_rows = self.db.query_all(
            node_code,
            """
            SELECT appointment_time, appointment_code, patient_name FROM appointments
            WHERE doctor_code = %s AND appointment_date = %s AND status NOT IN ('Cancelled', 'No-Show')
            """,
            (doctor_code, appt_date),
        )
        booked_map = {r["appointment_time"]: r for r in booked_rows}
        slots = [
            {
                "time": t,
                "available": t not in booked_map,
                "booked_by": booked_map[t]["appointment_code"] if t in booked_map else None,
            }
            for t in TIME_SLOTS
        ]
        return {"hospital_code": node_code, "doctor_code": doctor_code, "date": appt_date, "slots": slots}

    def create_appointment(self, data: Dict[str, Any], actor: str = "system") -> Dict[str, Any]:
        target_h = (data.get("hospital_code") or "H1").upper()
        origin_h = (data.get("origin_hospital") or target_h).upper()
        if target_h not in HOSPITAL_NODES:
            raise ValueError("Invalid target hospital code.")

        ghid = (data.get("global_health_id") or "").strip().upper()
        patient_name = (data.get("patient_name") or "").strip()
        doctor_code = (data.get("doctor_code") or "").strip().upper()
        appt_date = _validate_iso_date(data.get("appointment_date") or "", "Appointment date")
        appt_time = _validate_time_hhmm(data.get("appointment_time") or "")
        reason = (data.get("reason") or "").strip()

        if (not ghid and not patient_name) or not doctor_code or not reason:
            raise ValueError("Patient, doctor, and reason for visit are required.")

        # Auto-register a new patient with a unique Global Health ID when only a name is provided
        if not ghid:
            new_pat = self.create_patient(
                {
                    "home_hospital": origin_h,
                    "full_name": patient_name,
                    "date_of_birth": data.get("date_of_birth") or "1990-01-01",
                    "phone": data.get("phone") or "0300-0000000",
                    "gender": data.get("gender") or "Other",
                    "blood_group": data.get("blood_group") or "O+",
                },
                actor=actor,
            )
            ghid = new_pat["global_health_id"]
            patient_name = new_pat["full_name"]
        elif not patient_name:
            pat = self.find_patient(ghid)
            if not pat:
                raise ValueError(f"Patient {ghid} not found across the hospital network.")
            patient_name = pat["full_name"]

        payload = {
            **data,
            "hospital_code": target_h,
            "origin_hospital": origin_h,
            "global_health_id": ghid,
            "patient_name": patient_name,
            "doctor_code": doctor_code,
            "appointment_date": appt_date,
            "appointment_time": appt_time,
            "reason": reason,
            "actor": actor,
        }

        if self._is_remote(target_h):
            created = self._peer_http(target_h, "POST", "/api/peer/appointments", payload=payload)
            if origin_h != target_h:
                self._audit(
                    origin_h,
                    "CROSS_BOOK",
                    "APPOINTMENT",
                    created.get("appointment_code"),
                    f"Cross-hospital booking for {patient_name} ({ghid}) at {HOSPITAL_NODES[target_h].short_name} on {appt_date} {appt_time}",
                    actor=actor,
                    peer_hospital=target_h,
                )
            return created

        # Atomic conflict check + ID generation under per-node lock
        is_cross = origin_h != target_h
        with self.db.node_lock(target_h):
            doc = self.db.query_one(target_h, "SELECT * FROM doctors WHERE doctor_code = %s", (doctor_code,))
            if not doc:
                raise ValueError(f"Doctor {doctor_code} not found on {HOSPITAL_NODES[target_h].name}.")

            conflict = self.db.query_one(
                target_h,
                """
                SELECT appointment_code, patient_name FROM appointments
                WHERE doctor_code = %s AND appointment_date = %s AND appointment_time = %s
                  AND status NOT IN ('Cancelled', 'No-Show')
                """,
                (doctor_code, appt_date, appt_time),
            )
            if conflict:
                raise ValueError(
                    f"Slot conflict: {doc['full_name']} already has an appointment ({conflict['appointment_code']}) "
                    f"on {appt_date} at {appt_time}."
                )

            base_seq = {"H1": 1000, "H2": 2000, "H3": 3000}.get(target_h, 4000)
            rows = self.db.query_all(target_h, "SELECT appointment_code FROM appointments")
            max_num = base_seq
            for r in rows:
                parts = r["appointment_code"].split("-A")
                if len(parts) == 2 and parts[1].isdigit():
                    max_num = max(max_num, int(parts[1]))
            appt_code = f"{target_h}-A{max_num + 1}"

            self.db.execute(
                target_h,
                """
                INSERT INTO appointments
                    (appointment_code, hospital_code, origin_hospital, global_health_id,
                     patient_name, doctor_code, doctor_name, department, appointment_date,
                     appointment_time, visit_type, status, reason, notes, fee, is_cross_hospital, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    appt_code, target_h, origin_h, ghid, patient_name,
                    doc["doctor_code"], doc["full_name"], doc["department"],
                    appt_date, appt_time, data.get("visit_type") or "Consultation",
                    data.get("status") or "Scheduled", reason, data.get("notes") or "",
                    float(doc["consultation_fee"]), is_cross, actor,
                ),
            )

        action = "CROSS_BOOK" if is_cross else "CREATE"
        desc = (
            f"Booked {'cross-hospital ' if is_cross else ''}appointment {appt_code} "
            f"for {patient_name} with {doc['full_name']} on {appt_date} {appt_time}"
        )
        self._audit(target_h, action, "APPOINTMENT", appt_code, desc, actor=actor, peer_hospital=origin_h if is_cross else None)
        if is_cross and not self._is_remote(origin_h):
            self._audit(
                origin_h,
                "CROSS_BOOK",
                "APPOINTMENT",
                appt_code,
                f"Initiated remote booking at {HOSPITAL_NODES[target_h].short_name} for {patient_name} ({appt_date} {appt_time})",
                actor=actor,
                peer_hospital=target_h,
            )

        created = self.db.query_one(target_h, "SELECT * FROM appointments WHERE appointment_code = %s", (appt_code,))
        created["is_cross_hospital"] = bool(created["is_cross_hospital"])
        created["origin_hospital_name"] = HOSPITAL_NODES.get(origin_h, HOSPITAL_NODES[target_h]).short_name
        return self._decorate_hospital([created], target_h, "local DB")[0]

    def update_appointment(
        self,
        node_code: str,
        appointment_code: str,
        data: Dict[str, Any],
        actor: str = "system",
    ) -> Dict[str, Any]:
        node_code = node_code.upper()
        if self._is_remote(node_code):
            return self._peer_http(
                node_code,
                "PUT",
                f"/api/peer/appointments/{appointment_code}",
                payload={**data, "actor": actor},
            )

        existing = self.db.query_one(
            node_code, "SELECT * FROM appointments WHERE appointment_code = %s", (appointment_code,)
        )
        if not existing:
            raise ValueError(f"Appointment {appointment_code} not found on {node_code}.")

        new_date = _validate_iso_date(data.get("appointment_date", existing["appointment_date"]), "Appointment date")
        new_time = _validate_time_hhmm(data.get("appointment_time", existing["appointment_time"]))
        new_status = data.get("status", existing["status"])
        if (new_date != existing["appointment_date"] or new_time != existing["appointment_time"]) and new_status not in ("Cancelled", "No-Show"):
            conflict = self.db.query_one(
                node_code,
                """
                SELECT appointment_code FROM appointments
                WHERE doctor_code = %s AND appointment_date = %s AND appointment_time = %s
                  AND appointment_code <> %s AND status NOT IN ('Cancelled', 'No-Show')
                """,
                (existing["doctor_code"], new_date, new_time, appointment_code),
            )
            if conflict:
                raise ValueError(f"Slot already booked ({conflict['appointment_code']}) at {new_date} {new_time}.")

        fields = ["status", "appointment_date", "appointment_time", "visit_type", "reason", "notes"]
        updates, params = [], []
        for f in fields:
            if f in data and data[f] is not None:
                updates.append(f"{f} = %s")
                params.append(data[f])
        updates.append("updated_at = %s")
        params.append(self._now_str())
        params.append(appointment_code)
        self.db.execute(node_code, f"UPDATE appointments SET {', '.join(updates)} WHERE appointment_code = %s", params)

        self._audit(
            node_code,
            "UPDATE",
            "APPOINTMENT",
            appointment_code,
            f"Updated {appointment_code} → status={new_status}, slot={new_date} {new_time}",
            actor=actor,
        )
        updated = self.db.query_one(node_code, "SELECT * FROM appointments WHERE appointment_code = %s", (appointment_code,))
        updated["is_cross_hospital"] = bool(updated["is_cross_hospital"])
        updated["origin_hospital_name"] = HOSPITAL_NODES.get(updated["origin_hospital"], HOSPITAL_NODES[node_code]).short_name
        return self._decorate_hospital([updated], node_code, "local DB")[0]

    def delete_appointment(self, node_code: str, appointment_code: str, actor: str = "system") -> Dict[str, Any]:
        node_code = node_code.upper()
        if self._is_remote(node_code):
            return self._peer_http(node_code, "DELETE", f"/api/peer/appointments/{appointment_code}", params={"actor": actor})
        count = self.db.execute(node_code, "DELETE FROM appointments WHERE appointment_code = %s", (appointment_code,))
        if count == 0:
            raise ValueError(f"Appointment {appointment_code} not found on {node_code}.")
        self._audit(node_code, "DELETE", "APPOINTMENT", appointment_code, f"Deleted appointment {appointment_code}", actor=actor)
        return {"deleted": True, "appointment_code": appointment_code}

    def list_referrals(
        self,
        hospital: str = "ALL",
        direction: str = "all",
        active_node: str = "H1",
    ) -> Dict[str, Any]:
        targets = self._resolve_target_nodes(hospital, active_node, "all")
        items: List[Dict[str, Any]] = []
        warnings: List[str] = []

        for code in targets:
            try:
                if self._is_remote(code):
                    res = self._peer_http(code, "GET", "/api/peer/referrals")
                    rows = res.get("items", [])
                    self._decorate_hospital(rows, code, f"HTTP API ({HOSPITAL_NODES[code].api_port})")
                else:
                    rows = self.db.query_all(code, "SELECT * FROM referrals ORDER BY referral_code DESC")
                    self._decorate_hospital(rows, code, "local DB" if code == active_node else f"DB ({HOSPITAL_NODES[code].pg_dbname})")
                for r in rows:
                    r["from_hospital_name"] = HOSPITAL_NODES.get(r["from_hospital"], HOSPITAL_NODES[code]).short_name
                    r["to_hospital_name"] = HOSPITAL_NODES.get(r["to_hospital"], HOSPITAL_NODES[code]).short_name
                items.extend(rows)
            except Exception as exc:
                warnings.append(f"{HOSPITAL_NODES[code].short_name} ({code}): {exc}")

        if direction == "incoming":
            items = [r for r in items if r.get("to_hospital") == active_node]
        elif direction == "outgoing":
            items = [r for r in items if r.get("from_hospital") == active_node]

        items.sort(key=lambda r: r.get("referral_code", ""), reverse=True)
        return {"items": items, "count": len(items), "warnings": warnings}

    def create_referral(self, data: Dict[str, Any], actor: str = "system") -> Dict[str, Any]:
        from_h = (data.get("from_hospital") or "H1").upper()
        to_h = (data.get("to_hospital") or "").upper()
        if from_h not in HOSPITAL_NODES or to_h not in HOSPITAL_NODES or from_h == to_h:
            raise ValueError("Referrals must connect two different valid hospitals.")

        ghid = (data.get("global_health_id") or "").strip().upper()
        diagnosis = (data.get("diagnosis") or "").strip()
        target_dept = (data.get("target_department") or "").strip()
        if not ghid or not diagnosis or not target_dept:
            raise ValueError("Patient, target department, and diagnosis are required.")

        patient_name = data.get("patient_name")
        if not patient_name:
            pat = self.find_patient(ghid)
            if not pat:
                raise ValueError(f"Patient {ghid} not found across the hospital network.")
            patient_name = pat["full_name"]

        existing_refs = self.list_referrals(hospital="ALL", active_node=from_h)["items"]
        year = date.today().year
        max_seq = 0
        for r in existing_refs:
            parts = r.get("referral_code", "").split("-")
            if len(parts) == 3 and parts[2].isdigit():
                max_seq = max(max_seq, int(parts[2]))
        ref_code = f"REF-{year}-{max_seq + 1:03d}"

        payload = {
            **data,
            "referral_code": ref_code,
            "global_health_id": ghid,
            "patient_name": patient_name,
            "from_hospital": from_h,
            "to_hospital": to_h,
            "target_department": target_dept,
            "diagnosis": diagnosis,
            "actor": actor,
        }

        if self._is_remote(to_h):
            created = self._peer_http(to_h, "POST", "/api/peer/referrals", payload=payload)
            self._audit(
                from_h,
                "REFERRAL",
                "REFERRAL",
                ref_code,
                f"Sent {data.get('priority', 'Routine')} referral {ref_code} for {patient_name} to {HOSPITAL_NODES[to_h].short_name}",
                actor=actor,
                peer_hospital=to_h,
            )
            return created

        self.db.execute(
            to_h,
            """
            INSERT INTO referrals
                (referral_code, global_health_id, patient_name, from_hospital, to_hospital,
                 referring_doctor, target_department, priority, diagnosis, clinical_notes,
                 status, linked_appointment, created_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                ref_code, ghid, patient_name, from_h, to_h,
                data.get("referring_doctor") or "Attending Physician",
                target_dept, data.get("priority") or "Routine", diagnosis,
                data.get("clinical_notes") or "", "Pending", None, actor,
            ),
        )
        self._audit(
            to_h,
            "REFERRAL",
            "REFERRAL",
            ref_code,
            f"Received {data.get('priority', 'Routine')} referral {ref_code} from {HOSPITAL_NODES[from_h].short_name} ({patient_name})",
            actor=actor,
            peer_hospital=from_h,
        )
        if not self._is_remote(from_h):
            self._audit(
                from_h,
                "REFERRAL",
                "REFERRAL",
                ref_code,
                f"Dispatched referral {ref_code} for {patient_name} to {HOSPITAL_NODES[to_h].short_name}",
                actor=actor,
                peer_hospital=to_h,
            )
        row = self.db.query_one(to_h, "SELECT * FROM referrals WHERE referral_code = %s", (ref_code,))
        row["from_hospital_name"] = HOSPITAL_NODES[from_h].short_name
        row["to_hospital_name"] = HOSPITAL_NODES[to_h].short_name
        return row

    def update_referral(
        self,
        to_hospital: str,
        referral_code: str,
        data: Dict[str, Any],
        actor: str = "system",
    ) -> Dict[str, Any]:
        to_hospital = to_hospital.upper()
        if self._is_remote(to_hospital):
            return self._peer_http(to_hospital, "PUT", f"/api/peer/referrals/{referral_code}", payload={**data, "actor": actor})

        existing = self.db.query_one(to_hospital, "SELECT * FROM referrals WHERE referral_code = %s", (referral_code,))
        if not existing:
            raise ValueError(f"Referral {referral_code} not found on {to_hospital}.")

        new_status = data.get("status", existing["status"])
        linked_appt = existing.get("linked_appointment")

        # Optionally auto-schedule appointment at receiving hospital upon acceptance
        if new_status == "Accepted" and data.get("auto_book") and not linked_appt:
            docs = self._query_doctors_local(to_hospital, department=existing["target_department"])
            if not docs:
                docs = self._query_doctors_local(to_hospital)
            if docs:
                doc = docs[0]
                appt_date = data.get("appointment_date") or (date.today() + timedelta(days=1)).isoformat()
                appt_time = data.get("appointment_time") or "10:00"
                for slot in [appt_time, "10:30", "11:00", "14:00", "15:00", "16:00"]:
                    try:
                        appt = self.create_appointment(
                            {
                                "hospital_code": to_hospital,
                                "origin_hospital": existing["from_hospital"],
                                "global_health_id": existing["global_health_id"],
                                "patient_name": existing["patient_name"],
                                "doctor_code": doc["doctor_code"],
                                "appointment_date": appt_date,
                                "appointment_time": slot,
                                "visit_type": "Emergency" if existing["priority"] == "Emergency" else "Consultation",
                                "status": "Confirmed",
                                "reason": f"Referral {referral_code}: {existing['diagnosis']}",
                                "notes": existing.get("clinical_notes") or "",
                            },
                            actor=actor,
                        )
                        linked_appt = appt["appointment_code"]
                        break
                    except ValueError:
                        continue

        self.db.execute(
            to_hospital,
            "UPDATE referrals SET status = %s, linked_appointment = %s, updated_at = %s WHERE referral_code = %s",
            (new_status, linked_appt, self._now_str(), referral_code),
        )
        self._audit(
            to_hospital,
            "REFERRAL",
            "REFERRAL",
            referral_code,
            f"Updated referral {referral_code} → {new_status}" + (f" (linked {linked_appt})" if linked_appt else ""),
            actor=actor,
            peer_hospital=existing["from_hospital"],
        )
        row = self.db.query_one(to_hospital, "SELECT * FROM referrals WHERE referral_code = %s", (referral_code,))
        row["from_hospital_name"] = HOSPITAL_NODES[row["from_hospital"]].short_name
        row["to_hospital_name"] = HOSPITAL_NODES[row["to_hospital"]].short_name
        return row

    def list_audit_logs(self, hospital: str = "ALL", limit: int = 80, active_node: str = "H1") -> Dict[str, Any]:
        targets = self._resolve_target_nodes(hospital, active_node, "all")
        items: List[Dict[str, Any]] = []
        warnings: List[str] = []
        for code in targets:
            try:
                if self._is_remote(code):
                    res = self._peer_http(code, "GET", "/api/peer/audit", params={"limit": limit})
                    rows = res.get("items", [])
                else:
                    rows = self.db.query_all(
                        code,
                        "SELECT * FROM audit_logs ORDER BY log_id DESC LIMIT %s",
                        (limit,),
                    )
                for r in rows:
                    r["hospital_name"] = HOSPITAL_NODES.get(r.get("hospital_code", code), HOSPITAL_NODES[code]).short_name
                items.extend(rows)
            except Exception as exc:
                warnings.append(f"{HOSPITAL_NODES[code].short_name} ({code}): {exc}")

        items.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        return {"items": items[:limit], "count": len(items[:limit]), "warnings": warnings}

    def get_dashboard_summary(self, active_node: str = "H1") -> Dict[str, Any]:
        cluster = self.get_cluster_status()
        appts_res = self.list_appointments(hospital="ALL", active_node=active_node)
        docs_res = self.list_doctors(hospital="ALL", active_node=active_node)
        pats_res = self.list_patients(hospital="ALL", active_node=active_node)
        refs_res = self.list_referrals(hospital="ALL", active_node=active_node)
        logs_res = self.list_audit_logs(hospital="ALL", limit=10, active_node=active_node)

        appts = appts_res["items"]
        docs = docs_res["items"]
        pats = pats_res["items"]
        refs = refs_res["items"]

        today_str = date.today().isoformat()
        today_count = sum(1 for a in appts if a.get("appointment_date") == today_str)
        cross_count = sum(1 for a in appts if a.get("is_cross_hospital"))
        pending_refs = sum(1 for r in refs if r.get("status") == "Pending")
        local_appts = sum(1 for a in appts if a.get("hospital_code") == active_node)

        status_counts = Counter(a.get("status", "Scheduled") for a in appts)
        dept_counts = Counter(a.get("department", "Other") for a in appts)

        by_hospital = []
        for code in NODE_ORDER:
            h_appts = [a for a in appts if a.get("hospital_code") == code]
            by_hospital.append(
                {
                    "code": code,
                    "name": HOSPITAL_NODES[code].short_name,
                    "color": HOSPITAL_NODES[code].accent_color,
                    "total": len(h_appts),
                    "completed": sum(1 for a in h_appts if a.get("status") == "Completed"),
                    "active": sum(1 for a in h_appts if a.get("status") in ("Scheduled", "Confirmed")),
                    "cross_hospital": sum(1 for a in h_appts if a.get("is_cross_hospital")),
                }
            )

        trend_days = []
        day_counter = Counter(a.get("appointment_date") for a in appts)
        for offset in range(-3, 4):
            dt = date.today() + timedelta(days=offset)
            iso = dt.isoformat()
            trend_days.append(
                {
                    "date": iso,
                    "label": dt.strftime("%b %d"),
                    "count": day_counter.get(iso, 0),
                    "is_today": offset == 0,
                }
            )

        upcoming = [
            a for a in appts
            if a.get("appointment_date", "") >= today_str and a.get("status") not in ("Cancelled", "No-Show")
        ]
        upcoming.sort(key=lambda a: (a.get("appointment_date", ""), a.get("appointment_time", "")))

        warnings = list(dict.fromkeys(
            appts_res["warnings"] + docs_res["warnings"] + pats_res["warnings"] + refs_res["warnings"]
        ))

        return {
            "active_node": active_node,
            "kpis": {
                "total_appointments": len(appts),
                "local_appointments": local_appts,
                "today_appointments": today_count,
                "cross_hospital_appointments": cross_count,
                "total_patients": len(pats),
                "total_doctors": len(docs),
                "available_doctors": sum(1 for d in docs if d.get("status") == "Available"),
                "pending_referrals": pending_refs,
                "total_referrals": len(refs),
                "online_nodes": cluster["online_nodes"],
                "total_nodes": cluster["total_nodes"],
                "total_revenue": round(sum(float(a.get("fee") or 0.0) for a in appts if a.get("status") != "Cancelled"), 2),
            },
            "charts": {
                "by_hospital": by_hospital,
                "by_status": dict(status_counts),
                "by_department": [
                    {"department": k, "count": v}
                    for k, v in dept_counts.most_common(6)
                ],
                "trend_7d": trend_days,
            },
            "cluster": cluster,
            "upcoming_appointments": upcoming[:20],
            "recent_activity": logs_res["items"][:8],
            "warnings": warnings,
            "timestamp": self._now_str(),
        }

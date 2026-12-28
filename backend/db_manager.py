"""Reliable distributed database manager for the 3 hospital nodes.

Primary engine: PostgreSQL (psycopg v3 or psycopg2) with 3 separate databases:
  - H1: hospital_aziz_fatima    (Aziz Fatima Hospital, Faisalabad)
  - H2: hospital_faisal         (Faisal Hospital, Faisalabad)
  - H3: hospital_shaukat_khanum (Shaukat Khanum Hospital, Lahore)

Automatic fallback (when DB_MODE=auto and PostgreSQL is unreachable or driver
DLL is blocked by OS policy):
  3 separate SQLite WAL database files inside ./data/ with retry/backoff and
  per-node write locking.
"""
import sqlite3
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Dict, Generator, Iterable, List, Optional, Sequence

from .config import (
    DATA_DIR,
    DB_MODE,
    HOSPITAL_NODES,
    NODE_ORDER,
    SQL_SCHEMA_PATH,
    HospitalNodeConfig,
)
from .seed_data import (
    SEED_DOCTORS,
    SEED_PATIENTS,
    build_seed_appointments,
    build_seed_audit_logs,
    build_seed_referrals,
    get_seed_users,
)

# Detect available PostgreSQL driver safely (handles Application Control DLL blocks too)
_PG_DRIVER: Optional[str] = None
_PG_DRIVER_ERROR: Optional[str] = None
_psycopg = None
_psycopg_rows = None
_psycopg2 = None
_psycopg2_extras = None

try:
    import psycopg  # type: ignore
    from psycopg import rows as _pg_rows  # type: ignore

    _PG_DRIVER = "psycopg"
    _psycopg = psycopg
    _psycopg_rows = _pg_rows
except (ImportError, OSError) as exc:
    _PG_DRIVER_ERROR = str(exc)
    try:
        import psycopg2  # type: ignore
        import psycopg2.extras  # type: ignore

        _PG_DRIVER = "psycopg2"
        _PG_DRIVER_ERROR = None
        _psycopg2 = psycopg2
        _psycopg2_extras = psycopg2.extras
    except (ImportError, OSError) as exc2:
        _PG_DRIVER = None
        _PG_DRIVER_ERROR = f"{exc} | psycopg2: {exc2}"


SQLITE_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS hospital_info (
    hospital_code   TEXT PRIMARY KEY,
    hospital_name   TEXT NOT NULL,
    city            TEXT NOT NULL,
    address         TEXT NOT NULL,
    phone           TEXT NOT NULL,
    email           TEXT NOT NULL,
    total_beds      INTEGER NOT NULL DEFAULT 150,
    emergency_24h   INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    user_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT UNIQUE NOT NULL,
    password_hash   TEXT NOT NULL,
    full_name       TEXT NOT NULL,
    role            TEXT NOT NULL,
    hospital_code   TEXT NOT NULL,
    email           TEXT,
    is_active       INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS doctors (
    doctor_code     TEXT PRIMARY KEY,
    hospital_code   TEXT NOT NULL,
    full_name       TEXT NOT NULL,
    specialization  TEXT NOT NULL,
    department      TEXT NOT NULL,
    qualification   TEXT NOT NULL DEFAULT 'MBBS, FCPS',
    phone           TEXT,
    email           TEXT,
    consultation_fee REAL NOT NULL DEFAULT 2000.0,
    working_days    TEXT NOT NULL DEFAULT 'Mon-Fri',
    shift_start     TEXT NOT NULL DEFAULT '09:00',
    shift_end       TEXT NOT NULL DEFAULT '17:00',
    room_no         TEXT,
    status          TEXT NOT NULL DEFAULT 'Available',
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS patients (
    global_health_id TEXT PRIMARY KEY,
    home_hospital    TEXT NOT NULL,
    full_name        TEXT NOT NULL,
    date_of_birth    TEXT NOT NULL,
    gender           TEXT NOT NULL,
    blood_group      TEXT NOT NULL DEFAULT 'O+',
    phone            TEXT NOT NULL,
    email            TEXT,
    address          TEXT,
    allergies        TEXT DEFAULT 'None',
    chronic_conditions TEXT DEFAULT 'None',
    emergency_contact TEXT,
    registered_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS appointments (
    appointment_code   TEXT PRIMARY KEY,
    hospital_code      TEXT NOT NULL,
    origin_hospital    TEXT NOT NULL,
    global_health_id   TEXT NOT NULL,
    patient_name       TEXT NOT NULL,
    doctor_code        TEXT NOT NULL,
    doctor_name        TEXT NOT NULL,
    department         TEXT NOT NULL,
    appointment_date   TEXT NOT NULL,
    appointment_time   TEXT NOT NULL,
    visit_type         TEXT NOT NULL DEFAULT 'Consultation',
    status             TEXT NOT NULL DEFAULT 'Scheduled',
    reason             TEXT NOT NULL,
    notes              TEXT DEFAULT '',
    fee                REAL NOT NULL DEFAULT 2000.0,
    is_cross_hospital  INTEGER NOT NULL DEFAULT 0,
    created_by         TEXT NOT NULL DEFAULT 'system',
    created_at         TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at         TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS referrals (
    referral_code       TEXT PRIMARY KEY,
    global_health_id    TEXT NOT NULL,
    patient_name        TEXT NOT NULL,
    from_hospital       TEXT NOT NULL,
    to_hospital         TEXT NOT NULL,
    referring_doctor    TEXT NOT NULL,
    target_department   TEXT NOT NULL,
    priority            TEXT NOT NULL DEFAULT 'Routine',
    diagnosis           TEXT NOT NULL,
    clinical_notes      TEXT DEFAULT '',
    status              TEXT NOT NULL DEFAULT 'Pending',
    linked_appointment  TEXT,
    created_by          TEXT NOT NULL DEFAULT 'system',
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_logs (
    log_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    hospital_code       TEXT NOT NULL,
    peer_hospital       TEXT,
    action_type         TEXT NOT NULL,
    entity_type         TEXT NOT NULL,
    entity_id           TEXT,
    actor               TEXT NOT NULL DEFAULT 'system',
    description         TEXT NOT NULL,
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_appointments_date ON appointments(appointment_date);
CREATE INDEX IF NOT EXISTS idx_appointments_status ON appointments(status);
CREATE INDEX IF NOT EXISTS idx_appointments_patient ON appointments(global_health_id);
CREATE INDEX IF NOT EXISTS idx_appointments_doctor ON appointments(doctor_code);
CREATE INDEX IF NOT EXISTS idx_doctors_dept ON doctors(department);
CREATE INDEX IF NOT EXISTS idx_referrals_status ON referrals(status);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at);
"""


class NodeOfflineError(RuntimeError):
    """Raised when a distributed hospital node is unreachable or simulated offline."""


class DistributedDBManager:
    """Manages resilient connections, locking, retries, and seeding across 3 hospital DBs."""

    def __init__(self, target_nodes: Optional[List[str]] = None) -> None:
        self._lock = threading.RLock()
        self._node_locks: Dict[str, threading.RLock] = {code: threading.RLock() for code in NODE_ORDER}
        self.target_nodes = target_nodes or list(NODE_ORDER)
        self.requested_mode = DB_MODE
        self.active_engine: str = "sqlite"
        self.pg_driver: Optional[str] = _PG_DRIVER
        self.fallback_reason: Optional[str] = None
        self._simulated_offline: Dict[str, bool] = {code: False for code in NODE_ORDER}

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._select_engine()
        self.initialize_all_nodes()

    def node_lock(self, node_code: str) -> threading.RLock:
        return self._node_locks.setdefault(node_code, threading.RLock())

    def _select_engine(self) -> None:
        if self.requested_mode == "sqlite":
            self.active_engine = "sqlite"
            self.fallback_reason = "Running with 3 separate local SQLite hospital databases (DB_MODE=sqlite)."
            return

        if _PG_DRIVER is None:
            if self.requested_mode == "postgresql":
                raise RuntimeError(
                    "DB_MODE=postgresql requested, but no usable PostgreSQL driver is available.\n"
                    f"Detail: {_PG_DRIVER_ERROR}"
                )
            self.active_engine = "sqlite"
            self.fallback_reason = (
                "PostgreSQL native driver unavailable on this system; running in reliable 3-Node SQLite Mode "
                "(Aziz Fatima, Faisal Hospital & Shaukat Khanum each have their own database file)."
            )
            return

        pg_errors: List[str] = []
        reachable = 0
        for code in self.target_nodes:
            cfg = HOSPITAL_NODES[code]
            try:
                conn = self._open_pg_connection(cfg, timeout=2)
                conn.close()
                reachable += 1
            except Exception as exc:
                pg_errors.append(f"{code} ({cfg.pg_host}:{cfg.pg_port}/{cfg.pg_dbname}): {exc}")

        if reachable == len(self.target_nodes) or (self.requested_mode == "postgresql" and reachable > 0):
            self.active_engine = "postgresql"
            self.fallback_reason = None
        elif self.requested_mode == "postgresql":
            raise RuntimeError("Could not connect to PostgreSQL hospital nodes:\n" + "\n".join(pg_errors))
        else:
            self.active_engine = "sqlite"
            self.fallback_reason = (
                f"PostgreSQL servers unreachable ({len(pg_errors)} offline); running in 3-Node SQLite Mode. "
                "Start PostgreSQL with 'docker-compose up -d' to switch automatically."
            )

    def _open_pg_connection(self, cfg: HospitalNodeConfig, timeout: int = 3):
        if _PG_DRIVER == "psycopg":
            return _psycopg.connect(
                host=cfg.pg_host,
                port=cfg.pg_port,
                dbname=cfg.pg_dbname,
                user=cfg.pg_user,
                password=cfg.pg_password,
                connect_timeout=timeout,
                row_factory=_psycopg_rows.dict_row,
            )
        if _PG_DRIVER == "psycopg2":
            return _psycopg2.connect(
                host=cfg.pg_host,
                port=cfg.pg_port,
                dbname=cfg.pg_dbname,
                user=cfg.pg_user,
                password=cfg.pg_password,
                connect_timeout=timeout,
                cursor_factory=_psycopg2_extras.RealDictCursor,
            )
        raise RuntimeError("No PostgreSQL driver available")

    def _open_sqlite_connection(self, cfg: HospitalNodeConfig) -> sqlite3.Connection:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(cfg.sqlite_path), timeout=15.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def set_node_simulated_offline(self, node_code: str, offline: bool) -> None:
        with self._lock:
            self._simulated_offline[node_code] = bool(offline)

    def is_node_simulated_offline(self, node_code: str) -> bool:
        with self._lock:
            return self._simulated_offline.get(node_code, False)

    @contextmanager
    def connection(self, node_code: str) -> Generator[Any, None, None]:
        if node_code not in HOSPITAL_NODES:
            raise ValueError(f"Unknown hospital node: {node_code}")
        if self.is_node_simulated_offline(node_code):
            raise NodeOfflineError(
                f"{HOSPITAL_NODES[node_code].name} ({node_code}) is currently offline (simulated fault)."
            )
        cfg = HOSPITAL_NODES[node_code]
        conn = None
        try:
            if self.active_engine == "postgresql":
                conn = self._open_pg_connection(cfg, timeout=3)
            else:
                conn = self._open_sqlite_connection(cfg)
            yield conn
            conn.commit()
        except NodeOfflineError:
            raise
        except Exception:
            if conn is not None:
                try:
                    conn.rollback()
                except Exception:
                    pass
            raise
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def _adapt_sql(self, sql: str) -> str:
        return sql.replace("%s", "?") if self.active_engine == "sqlite" else sql

    @staticmethod
    def _normalize_row(row: Any) -> Dict[str, Any]:
        out = dict(row)
        for k, v in list(out.items()):
            if hasattr(v, "isoformat"):
                out[k] = v.isoformat(sep=" ", timespec="seconds") if isinstance(v, datetime) else v.isoformat()
            elif type(v).__name__ == "Decimal":
                out[k] = float(v)
        return out

    def _run_with_retry(self, fn):
        last_exc: Optional[Exception] = None
        for attempt in range(3):
            try:
                return fn()
            except NodeOfflineError:
                raise
            except sqlite3.OperationalError as exc:
                last_exc = exc
                if "locked" in str(exc).lower() and attempt < 2:
                    time.sleep(0.12 * (attempt + 1))
                    continue
                raise
            except Exception as exc:
                last_exc = exc
                if attempt < 1 and self.active_engine == "postgresql" and "connection" in str(exc).lower():
                    time.sleep(0.15)
                    continue
                raise
        raise last_exc  # type: ignore[misc]

    def query_all(self, node_code: str, sql: str, params: Sequence[Any] = ()) -> List[Dict[str, Any]]:
        sql_final = self._adapt_sql(sql)

        def _op() -> List[Dict[str, Any]]:
            with self.connection(node_code) as conn:
                cur = conn.cursor()
                cur.execute(sql_final, tuple(params))
                rows = cur.fetchall()
                cur.close()
                return [self._normalize_row(r) for r in rows]

        return self._run_with_retry(_op)

    def query_one(self, node_code: str, sql: str, params: Sequence[Any] = ()) -> Optional[Dict[str, Any]]:
        rows = self.query_all(node_code, sql, params)
        return rows[0] if rows else None

    def execute(self, node_code: str, sql: str, params: Sequence[Any] = ()) -> int:
        sql_final = self._adapt_sql(sql)
        adapted_params = tuple(
            int(p) if (self.active_engine == "sqlite" and isinstance(p, bool)) else p
            for p in params
        )

        def _op() -> int:
            with self.node_lock(node_code):
                with self.connection(node_code) as conn:
                    cur = conn.cursor()
                    cur.execute(sql_final, adapted_params)
                    count = cur.rowcount if cur.rowcount is not None else 0
                    cur.close()
                    return count

        return self._run_with_retry(_op)

    def initialize_all_nodes(self, force_seed: bool = False) -> Dict[str, Any]:
        results: Dict[str, Any] = {}
        appts_map = build_seed_appointments()
        refs_map = build_seed_referrals()
        logs_map = build_seed_audit_logs()

        for code in self.target_nodes:
            if self.is_node_simulated_offline(code):
                results[code] = {"status": "offline", "seeded": False}
                continue
            try:
                self._init_schema(code)
                seeded = self._seed_node(
                    code,
                    appts_map.get(code, []),
                    refs_map.get(code, []),
                    logs_map.get(code, []),
                    force=force_seed,
                )
                results[code] = {"status": "ok", "seeded": seeded}
            except Exception as exc:
                results[code] = {"status": "error", "error": str(exc)}
        return results

    def _init_schema(self, node_code: str) -> None:
        if self.active_engine == "sqlite":
            with self.connection(node_code) as conn:
                conn.executescript(SQLITE_SCHEMA_SQL)
        else:
            schema_sql = SQL_SCHEMA_PATH.read_text(encoding="utf-8")
            with self.connection(node_code) as conn:
                cur = conn.cursor()
                cur.execute(schema_sql)
                cur.close()

    def _seed_node(
        self,
        node_code: str,
        appointments: Iterable[Dict[str, Any]],
        referrals: Iterable[Dict[str, Any]],
        audit_logs: Iterable[Dict[str, Any]],
        force: bool = False,
    ) -> bool:
        cfg = HOSPITAL_NODES[node_code]
        existing = self.query_one(node_code, "SELECT COUNT(*) AS cnt FROM hospital_info")
        if existing and int(existing["cnt"]) > 0 and not force:
            return False

        self.execute(
            node_code,
            """
            INSERT INTO hospital_info
                (hospital_code, hospital_name, city, address, phone, email, total_beds, emergency_24h)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (hospital_code) DO UPDATE SET
                hospital_name = EXCLUDED.hospital_name,
                city = EXCLUDED.city,
                address = EXCLUDED.address,
                phone = EXCLUDED.phone,
                email = EXCLUDED.email,
                total_beds = EXCLUDED.total_beds
            """,
            (cfg.code, cfg.name, cfg.city, cfg.address, cfg.phone, cfg.email, cfg.total_beds, True),
        )

        for u in get_seed_users(node_code):
            self.execute(
                node_code,
                """
                INSERT INTO users (username, password_hash, full_name, role, hospital_code, email, is_active)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (username) DO NOTHING
                """,
                (u["username"], u["password_hash"], u["full_name"], u["role"], u["hospital_code"], u["email"], u["is_active"]),
            )

        for doc in SEED_DOCTORS.get(node_code, []):
            self.execute(
                node_code,
                """
                INSERT INTO doctors
                    (doctor_code, hospital_code, full_name, specialization, department,
                     qualification, phone, email, consultation_fee, working_days,
                     shift_start, shift_end, room_no, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (doctor_code) DO NOTHING
                """,
                (
                    doc["doctor_code"], node_code, doc["full_name"], doc["specialization"],
                    doc["department"], doc["qualification"], doc["phone"], doc["email"],
                    doc["consultation_fee"], doc["working_days"], doc["shift_start"],
                    doc["shift_end"], doc["room_no"], doc["status"],
                ),
            )

        for pat in SEED_PATIENTS.get(node_code, []):
            self.execute(
                node_code,
                """
                INSERT INTO patients
                    (global_health_id, home_hospital, full_name, date_of_birth, gender,
                     blood_group, phone, email, address, allergies, chronic_conditions, emergency_contact)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (global_health_id) DO NOTHING
                """,
                (
                    pat["global_health_id"], node_code, pat["full_name"], pat["date_of_birth"],
                    pat["gender"], pat["blood_group"], pat["phone"], pat["email"], pat["address"],
                    pat["allergies"], pat["chronic_conditions"], pat["emergency_contact"],
                ),
            )

        for appt in appointments:
            self.execute(
                node_code,
                """
                INSERT INTO appointments
                    (appointment_code, hospital_code, origin_hospital, global_health_id,
                     patient_name, doctor_code, doctor_name, department, appointment_date,
                     appointment_time, visit_type, status, reason, notes, fee,
                     is_cross_hospital, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (appointment_code) DO NOTHING
                """,
                (
                    appt["appointment_code"], appt["hospital_code"], appt["origin_hospital"],
                    appt["global_health_id"], appt["patient_name"], appt["doctor_code"],
                    appt["doctor_name"], appt["department"], appt["appointment_date"],
                    appt["appointment_time"], appt["visit_type"], appt["status"],
                    appt["reason"], appt["notes"], appt["fee"], appt["is_cross_hospital"],
                    appt["created_by"],
                ),
            )

        for ref in referrals:
            self.execute(
                node_code,
                """
                INSERT INTO referrals
                    (referral_code, global_health_id, patient_name, from_hospital, to_hospital,
                     referring_doctor, target_department, priority, diagnosis, clinical_notes,
                     status, linked_appointment, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (referral_code) DO NOTHING
                """,
                (
                    ref["referral_code"], ref["global_health_id"], ref["patient_name"],
                    ref["from_hospital"], ref["to_hospital"], ref["referring_doctor"],
                    ref["target_department"], ref["priority"], ref["diagnosis"],
                    ref["clinical_notes"], ref["status"], ref["linked_appointment"],
                    ref["created_by"],
                ),
            )

        for log in audit_logs:
            self.execute(
                node_code,
                """
                INSERT INTO audit_logs
                    (hospital_code, peer_hospital, action_type, entity_type, entity_id,
                     actor, description, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    log["hospital_code"], log["peer_hospital"], log["action_type"],
                    log["entity_type"], log["entity_id"], log["actor"],
                    log["description"], log["created_at"],
                ),
            )
        return True

    def check_node_health(self, node_code: str) -> Dict[str, Any]:
        cfg = HOSPITAL_NODES[node_code]
        base: Dict[str, Any] = cfg.to_public_dict()
        base["engine"] = self.active_engine
        base["driver"] = self.pg_driver if self.active_engine == "postgresql" else "sqlite3"
        base["simulated_offline"] = self.is_node_simulated_offline(node_code)

        t0 = time.perf_counter()
        try:
            counts_row = self.query_one(
                node_code,
                """
                SELECT
                    (SELECT COUNT(*) FROM doctors) AS doctors,
                    (SELECT COUNT(*) FROM patients) AS patients,
                    (SELECT COUNT(*) FROM appointments) AS appointments,
                    (SELECT COUNT(*) FROM referrals) AS referrals,
                    (SELECT COUNT(*) FROM audit_logs) AS audit_logs
                """,
            )
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            base.update(
                {
                    "online": True,
                    "status": "Online",
                    "latency_ms": latency_ms,
                    "error": None,
                    "counts": {k: int((counts_row or {}).get(k, 0)) for k in ("doctors", "patients", "appointments", "referrals", "audit_logs")},
                }
            )
        except Exception as exc:
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            base.update(
                {
                    "online": False,
                    "status": "Offline",
                    "latency_ms": latency_ms,
                    "error": str(exc),
                    "counts": {"doctors": 0, "patients": 0, "appointments": 0, "referrals": 0, "audit_logs": 0},
                }
            )
        return base

    def get_cluster_status(self) -> Dict[str, Any]:
        nodes = [self.check_node_health(code) for code in NODE_ORDER]
        return {
            "engine": self.active_engine,
            "driver": self.pg_driver if self.active_engine == "postgresql" else "sqlite3",
            "requested_mode": self.requested_mode,
            "fallback_reason": self.fallback_reason,
            "total_nodes": len(nodes),
            "online_nodes": sum(1 for n in nodes if n["online"]),
            "nodes": nodes,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

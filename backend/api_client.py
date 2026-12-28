"""HTTP API client used by the Tkinter frontend to talk to the Python backend."""

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

from .config import API_MODE, GATEWAY_URL, HOSPITAL_NODES


class ApiClientError(RuntimeError):
    """Raised when the Python backend returns an error or is unreachable."""


class HospitalApiClient:
    """Thin JSON REST client supporting both Gateway mode and 3-Node Mesh mode."""

    def __init__(self, base_url: Optional[str] = None, api_mode: Optional[str] = None) -> None:
        self.api_mode = (api_mode or API_MODE).lower()
        self.base_url = (base_url or GATEWAY_URL).rstrip("/")

    def set_target_for_hospital(self, node_code: str) -> None:
        """In mesh mode, point the client directly at the active hospital's own Flask server."""
        if self.api_mode == "mesh" and node_code in HOSPITAL_NODES:
            self.base_url = HOSPITAL_NODES[node_code].api_base_url

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        payload: Optional[Dict[str, Any]] = None,
        timeout: float = 8.0,
    ) -> Any:
        url = f"{self.base_url}{path}"
        if params:
            clean = {k: v for k, v in params.items() if v is not None and v != ""}
            if clean:
                url = f"{url}?{urllib.parse.urlencode(clean)}"
        data_bytes = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            try:
                msg = json.loads(body).get("error", body)
            except Exception:
                msg = body or f"HTTP {exc.code}"
            raise ApiClientError(msg) from exc
        except urllib.error.URLError as exc:
            raise ApiClientError(f"Cannot reach backend at {self.base_url}: {exc.reason}") from exc
        except Exception as exc:
            raise ApiClientError(str(exc)) from exc

    def is_alive(self) -> bool:
        try:
            res = self._request("GET", "/", timeout=1.5)
            return isinstance(res, dict) and "MedNet" in str(res.get("service", ""))
        except Exception:
            return False

    def get_doctor_slots(self, hospital: str, doctor_code: str, date_str: str) -> Dict[str, Any]:
        return self._request(
            "GET",
            f"/api/doctors/{hospital}/{doctor_code}/slots",
            params={"date": date_str},
        )

    def get_meta(self) -> Dict[str, Any]:
        return self._request("GET", "/api/meta")

    def get_health(self) -> Dict[str, Any]:
        return self._request("GET", "/api/health")

    def login(self, username: str, password: str, preferred_node: str = "H1") -> Dict[str, Any]:
        return self._request(
            "POST",
            "/api/auth/login",
            payload={"username": username, "password": password, "preferred_node": preferred_node},
        )

    def get_dashboard(self, active_node: str) -> Dict[str, Any]:
        return self._request("GET", "/api/dashboard", params={"active_node": active_node})

    def get_doctors(
        self,
        hospital: str = "ALL",
        department: str = "",
        search: str = "",
        active_node: str = "H1",
        scope: str = "all",
    ) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/api/doctors",
            params={"hospital": hospital, "department": department, "search": search, "active_node": active_node, "scope": scope},
        )

    def create_doctor(self, data: Dict[str, Any], actor: str) -> Dict[str, Any]:
        return self._request("POST", "/api/doctors", payload={**data, "actor": actor})

    def update_doctor(self, hospital: str, doctor_code: str, data: Dict[str, Any], actor: str) -> Dict[str, Any]:
        return self._request("PUT", f"/api/doctors/{hospital}/{doctor_code}", payload={**data, "actor": actor})

    def get_patients(
        self,
        hospital: str = "ALL",
        search: str = "",
        active_node: str = "H1",
        scope: str = "all",
    ) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/api/patients",
            params={"hospital": hospital, "search": search, "active_node": active_node, "scope": scope},
        )

    def create_patient(self, data: Dict[str, Any], actor: str) -> Dict[str, Any]:
        return self._request("POST", "/api/patients", payload={**data, "actor": actor})

    def update_patient(self, hospital: str, ghid: str, data: Dict[str, Any], actor: str) -> Dict[str, Any]:
        return self._request("PUT", f"/api/patients/{hospital}/{ghid}", payload={**data, "actor": actor})

    def get_patient_history(self, ghid: str, active_node: str) -> Dict[str, Any]:
        return self._request("GET", f"/api/patients/{ghid}/history", params={"active_node": active_node})

    def get_appointments(
        self,
        hospital: str = "ALL",
        status: str = "ALL",
        date_filter: str = "",
        search: str = "",
        active_node: str = "H1",
        scope: str = "all",
    ) -> Dict[str, Any]:
        return self._request(
            "GET",
            "/api/appointments",
            params={"hospital": hospital, "status": status, "date": date_filter, "search": search, "active_node": active_node, "scope": scope},
        )

    def create_appointment(self, data: Dict[str, Any], actor: str) -> Dict[str, Any]:
        return self._request("POST", "/api/appointments", payload={**data, "actor": actor})

    def update_appointment(self, hospital: str, appt_code: str, data: Dict[str, Any], actor: str) -> Dict[str, Any]:
        return self._request("PUT", f"/api/appointments/{hospital}/{appt_code}", payload={**data, "actor": actor})

    def delete_appointment(self, hospital: str, appt_code: str, actor: str) -> Dict[str, Any]:
        return self._request("DELETE", f"/api/appointments/{hospital}/{appt_code}", params={"actor": actor})

    def get_referrals(self, hospital: str = "ALL", direction: str = "all", active_node: str = "H1") -> Dict[str, Any]:
        return self._request(
            "GET",
            "/api/referrals",
            params={"hospital": hospital, "direction": direction, "active_node": active_node},
        )

    def create_referral(self, data: Dict[str, Any], actor: str) -> Dict[str, Any]:
        return self._request("POST", "/api/referrals", payload={**data, "actor": actor})

    def update_referral(self, to_hospital: str, ref_code: str, data: Dict[str, Any], actor: str) -> Dict[str, Any]:
        return self._request("PUT", f"/api/referrals/{to_hospital}/{ref_code}", payload={**data, "actor": actor})

    def get_audit_logs(self, hospital: str = "ALL", limit: int = 80, active_node: str = "H1") -> Dict[str, Any]:
        return self._request("GET", "/api/audit", params={"hospital": hospital, "limit": limit, "active_node": active_node})

    def simulate_node(self, node_code: str, offline: bool) -> Dict[str, Any]:
        return self._request("POST", f"/api/cluster/nodes/{node_code}/simulate", payload={"offline": offline})

    def init_cluster(self, force_seed: bool = False) -> Dict[str, Any]:
        return self._request("POST", "/api/cluster/init", payload={"force_seed": force_seed})

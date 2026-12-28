"""Configuration for the 3 distributed hospital nodes and API servers."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SQL_SCHEMA_PATH = BASE_DIR / "db" / "sql" / "schema.sql"


def _load_dotenv(env_path: Path) -> None:
    """Load .env via python-dotenv if installed, otherwise minimal built-in parser."""
    if not env_path.exists():
        return
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv(env_path, override=False)
        return
    except Exception:
        pass
    try:
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except OSError:
        pass


_load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class HospitalNodeConfig:
    code: str
    short_name: str
    name: str
    city: str
    address: str
    phone: str
    email: str
    total_beds: int
    accent_color: str
    accent_light: str
    pg_host: str
    pg_port: int
    pg_dbname: str
    pg_user: str
    pg_password: str
    api_host: str
    api_port: int

    @property
    def sqlite_path(self) -> Path:
        return DATA_DIR / f"{self.pg_dbname}.db"

    @property
    def api_base_url(self) -> str:
        return f"http://{self.api_host}:{self.api_port}"

    def to_public_dict(self) -> Dict[str, object]:
        return {
            "code": self.code,
            "short_name": self.short_name,
            "name": self.name,
            "city": self.city,
            "address": self.address,
            "phone": self.phone,
            "email": self.email,
            "total_beds": self.total_beds,
            "accent_color": self.accent_color,
            "accent_light": self.accent_light,
            "pg_host": self.pg_host,
            "pg_port": self.pg_port,
            "pg_dbname": self.pg_dbname,
            "pg_user": self.pg_user,
            "api_url": self.api_base_url,
            "sqlite_file": str(self.sqlite_path.name),
        }


HOSPITAL_NODES: Dict[str, HospitalNodeConfig] = {
    "H1": HospitalNodeConfig(
        code="H1",
        short_name="Aziz Fatima",
        name="Aziz Fatima Hospital",
        city="Faisalabad",
        address="Main Gulistan Colony, West Canal Rd, Faisalabad",
        phone="+92 41 8780911",
        email="desk@azizfatima.pk",
        total_beds=320,
        accent_color="#0284C7",
        accent_light="#E0F2FE",
        pg_host=os.getenv("H1_DB_HOST", "127.0.0.1"),
        pg_port=int(os.getenv("H1_DB_PORT", "5433")),
        pg_dbname=os.getenv("H1_DB_NAME", "hospital_aziz_fatima"),
        pg_user=os.getenv("H1_DB_USER", "postgres"),
        pg_password=os.getenv("H1_DB_PASSWORD", "postgres"),
        api_host=os.getenv("H1_API_HOST", "127.0.0.1"),
        api_port=int(os.getenv("H1_API_PORT", "5001")),
    ),
    "H2": HospitalNodeConfig(
        code="H2",
        short_name="Faisal Hospital",
        name="Faisal Hospital",
        city="Faisalabad",
        address="Peoples Colony No. 1, Susan Rd, Faisalabad",
        phone="+92 41 8543120",
        email="care@faisalhospital.pk",
        total_beds=240,
        accent_color="#059669",
        accent_light="#D1FAE5",
        pg_host=os.getenv("H2_DB_HOST", "127.0.0.1"),
        pg_port=int(os.getenv("H2_DB_PORT", "5434")),
        pg_dbname=os.getenv("H2_DB_NAME", "hospital_faisal"),
        pg_user=os.getenv("H2_DB_USER", "postgres"),
        pg_password=os.getenv("H2_DB_PASSWORD", "postgres"),
        api_host=os.getenv("H2_API_HOST", "127.0.0.1"),
        api_port=int(os.getenv("H2_API_PORT", "5002")),
    ),
    "H3": HospitalNodeConfig(
        code="H3",
        short_name="Shaukat Khanum",
        name="Shaukat Khanum Hospital",
        city="Lahore",
        address="7-A Block R-3, Johar Town, Lahore",
        phone="+92 42 35905000",
        email="connect@shaukatkhanum.pk",
        total_beds=290,
        accent_color="#6D28D9",
        accent_light="#EDE9FE",
        pg_host=os.getenv("H3_DB_HOST", "127.0.0.1"),
        pg_port=int(os.getenv("H3_DB_PORT", "5435")),
        pg_dbname=os.getenv("H3_DB_NAME", "hospital_shaukat_khanum"),
        pg_user=os.getenv("H3_DB_USER", "postgres"),
        pg_password=os.getenv("H3_DB_PASSWORD", "postgres"),
        api_host=os.getenv("H3_API_HOST", "127.0.0.1"),
        api_port=int(os.getenv("H3_API_PORT", "5003")),
    ),
}

NODE_ORDER: List[str] = ["H1", "H2", "H3"]

DB_MODE: str = os.getenv("DB_MODE", "auto").strip().lower()
USE_POSTGRES_FDW: bool = os.getenv("USE_POSTGRES_FDW", "false").strip().lower() == "true"

GATEWAY_HOST: str = os.getenv("GATEWAY_HOST", "127.0.0.1")
GATEWAY_PORT: int = int(os.getenv("GATEWAY_PORT", "5000"))
GATEWAY_URL: str = f"http://{GATEWAY_HOST}:{GATEWAY_PORT}"

API_MODE: str = os.getenv("API_MODE", "gateway").strip().lower()

CURRENCY_PREFIX: str = "Rs. "

DEPARTMENTS: List[str] = [
    "Cardiology",
    "Oncology",
    "Neurology",
    "Orthopedics",
    "Pediatrics",
    "Internal Medicine",
    "Dermatology",
    "Radiology",
    "Emergency",
    "ENT",
]

APPOINTMENT_STATUSES: List[str] = [
    "Scheduled",
    "Confirmed",
    "Completed",
    "Cancelled",
    "No-Show",
]

VISIT_TYPES: List[str] = [
    "Consultation",
    "Follow-Up",
    "Emergency",
    "Telehealth",
]

REFERRAL_PRIORITIES: List[str] = ["Routine", "Urgent", "Emergency"]
REFERRAL_STATUSES: List[str] = ["Pending", "Accepted", "Completed", "Declined"]
BLOOD_GROUPS: List[str] = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
TIME_SLOTS: List[str] = [
    "08:30", "09:00", "09:30", "10:00", "10:30", "11:00", "11:30",
    "13:00", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00", "16:30",
]

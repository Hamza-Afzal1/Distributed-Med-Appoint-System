# MedNet — Distributed Medical Appointment System

A full-stack **Distributed Medical Appointment System** built with:
- **Database**: **PostgreSQL** with **3 separate distributed hospital databases** (`hospital_aziz_fatima`, `hospital_faisal`, `hospital_shaukat_khanum`), plus native **`postgres_fdw`** cross-database federated SQL views so every hospital database can query the other two directly.
- **Backend**: **Python (Flask REST API)** supporting both a **Unified Gateway** (port `5000`) and a **3-Node Microservice Mesh** (independent servers on ports `5001`, `5002`, `5003` communicating over HTTP).
- **Frontend**: **Python Tkinter** desktop application with a modern Healthcare SaaS UI, KPI dashboard, custom Canvas charts, cross-hospital explorer, appointment scheduler, patient/doctor directories, inter-hospital referrals, and cluster fault-tolerance monitor.

> **Instant Demo Mode:** If PostgreSQL isn't installed or running yet, `DB_MODE=auto` (default) cleanly starts **3 separate SQLite node database files** inside `./data/` so you can run and test the entire app immediately. Switching to PostgreSQL requires zero code changes!

---

## Architecture — 3 Distributed Hospitals

| Node | Hospital Name | PostgreSQL Database | Default Port | Mesh API Port |
|------|---------------|---------------------|--------------|---------------|
| **H1** | Aziz Fatima Hospital (Faisalabad) | `hospital_aziz_fatima` | `5433` | `5001` |
| **H2** | Faisal Hospital (Faisalabad) | `hospital_faisal` | `5434` | `5002` |
| **H3** | Shaukat Khanum Hospital (Lahore) | `hospital_shaukat_khanum` | `5435` | `5003` |

Each hospital database contains its own tables: `hospital_info`, `users`, `doctors`, `patients`, `appointments`, `referrals`, and `audit_logs`.
- **Global Health IDs** (`GHID-2026-XXXX`) uniquely identify patients across all 3 hospitals.
- **Cross-Hospital Visibility**: Every hospital can inspect the **other two hospitals'** doctors, patients, appointments, and referrals via the **Other Hospitals Data** screen (or federated SQL views via `postgres_fdw`).
- **Remote Booking**: Staff logged into H1 can book an appointment slot directly into H2 or H3's database (tagged with `origin_hospital → hospital_code`).
- **Inter-Hospital Referrals**: Send referrals between hospitals and accept them with **one-click auto-booking** at the receiving hospital.
- **Fault Tolerance**: Use **Cluster & Audit Monitor → Simulate Node Offline** to verify the remaining 2 hospitals keep running cleanly with partial-degradation warnings instead of crashing.

---

## Project Structure

```text
distributed_medical_system/
├── app.py                        # One-click launcher (starts backend + Tkinter GUI)
├── run_backend.py                # Standalone unified Flask API gateway (port 5000)
├── run_three_nodes.py            # 3 independent hospital API servers (ports 5001/5002/5003)
├── run_frontend.py               # Standalone Tkinter frontend client
├── docker-compose.yml            # 3 separate PostgreSQL 16 containers (5433/5434/5435)
├── requirements.txt              # Python dependencies
├── .env.example                  # Copy to .env to customize PostgreSQL credentials
├── db/
│   ├── setup_postgresql.py       # Creates 3 PG DBs, applies schema, seeds data & FDW views
│   └── sql/
│       ├── schema.sql            # PostgreSQL table schema for each hospital node
│       └── postgres_fdw_setup.sql # SQL template for native postgres_fdw cross-DB views
├── backend/
│   ├── config.py                 # Node configs & .env loader
│   ├── seed_data.py              # Realistic sample data (doctors, patients, appts, referrals)
│   ├── db_manager.py             # PostgreSQL (psycopg/psycopg2) + 3-node SQLite fallback
│   ├── hospital_service.py       # Distributed domain logic, analytics & peer HTTP federation
│   ├── node_server.py            # Flask REST API + /api/peer/* endpoints
│   └── api_client.py             # HTTP client used by Tkinter frontend
└── frontend/
    ├── theme.py                  # Healthcare SaaS palette & ttk styling
    ├── charts.py                 # Custom Tkinter Canvas charts (Bar, Donut, Trend, Dept)
    ├── widgets.py                # Reusable KPI cards, DataTable, ScrollableFrame, modals
    ├── login_window.py           # Staff sign-in & quick demo hospital switcher
    ├── views_dashboard.py        # Executive Dashboard
    ├── views_network.py          # Other Hospitals Data Explorer (Peer DB viewer)
    ├── views_clinical.py         # Appointments, Patients (with cross-DB history) & Doctors
    ├── views_referrals_cluster.py # Referrals & Cluster/Audit Monitor
    └── main_app.py               # Main navigation shell
```

---

## Quick Start (Runs Immediately)

```powershell
git clone https://github.com/anasparvaiz01-png/Distributed-Medical-Appoinment-System.git
cd Distributed-Medical-Appoinment-System
python app.py
```

### Demo Staff Logins
All demo accounts use password **`admin123`** (or click the **Quick Demo Access** buttons on the login screen):
- **Aziz Fatima Hospital (H1)**: `h1_admin`
- **Faisal Hospital (H2)**: `h2_admin`
- **Shaukat Khanum Hospital (H3)**: `h3_admin`
- **Network Super Admin**: `net_admin`

---

## Connecting to 3 Real PostgreSQL Databases

### Option A: Docker Compose (Recommended — 3 separate PostgreSQL instances)
1. Install Python PostgreSQL driver:
   ```powershell
   pip install -r requirements.txt
   ```
2. Start 3 separate PostgreSQL 16 servers on ports `5433`, `5434`, and `5435`:
   ```powershell
   docker-compose up -d
   ```
3. Initialize schema, seed all 3 hospitals, and configure native `postgres_fdw` cross-database views:
   ```powershell
   python db/setup_postgresql.py --setup-fdw --docker-network
   ```
4. Launch the app (it automatically detects PostgreSQL!):
   ```powershell
   python app.py
   ```

### Option B: Local PostgreSQL Installation (1 server, 3 separate databases)
1. Copy `.env.example` to `.env` and set `H1_DB_PORT=5432`, `H2_DB_PORT=5432`, `H3_DB_PORT=5432` (plus your password).
2. Run:
   ```powershell
   python db/setup_postgresql.py --setup-fdw
   python app.py
   ```

---

## Running as 3 Independent Backend Node Servers (Mesh Mode)

To run each hospital as its own separate Python backend process connected to its own database:

Terminal 1 (starts H1 on `:5001`, H2 on `:5002`, H3 on `:5003`):
```powershell
python run_three_nodes.py
```

Terminal 2 (Tkinter frontend talks directly to each hospital's server):
```powershell
$env:API_MODE="mesh"
python run_frontend.py
```

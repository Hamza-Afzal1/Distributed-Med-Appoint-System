import argparse
import os
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.config import HOSPITAL_NODES, NODE_ORDER, SQL_SCHEMA_PATH
from backend.db_manager import DistributedDBManager, _PG_DRIVER


def _connect_admin(host: str, port: int, user: str, password: str):
    if _PG_DRIVER == "psycopg":
        import psycopg

        return psycopg.connect(
            host=host,
            port=port,
            dbname="postgres",
            user=user,
            password=password,
            autocommit=True,
            connect_timeout=5,
        )
    if _PG_DRIVER == "psycopg2":
        import psycopg2

        conn = psycopg2.connect(
            host=host,
            port=port,
            dbname="postgres",
            user=user,
            password=password,
            connect_timeout=5,
        )
        conn.autocommit = True
        return conn
    raise RuntimeError(
        "Neither 'psycopg' nor 'psycopg2' is installed.\n"
        "Run: pip install \"psycopg[binary]\""
    )


def ensure_databases_exist() -> None:
    print("[1/3] Checking & creating the 3 PostgreSQL hospital databases...")
    for code in NODE_ORDER:
        cfg = HOSPITAL_NODES[code]
        conn = _connect_admin(cfg.pg_host, cfg.pg_port, cfg.pg_user, cfg.pg_password)
        try:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (cfg.pg_dbname,))
            exists = cur.fetchone() is not None
            if not exists:
                cur.execute(f'CREATE DATABASE "{cfg.pg_dbname}"')
                print(f"  + Created database {cfg.pg_dbname} on {cfg.pg_host}:{cfg.pg_port}")
            else:
                print(f"  = Database {cfg.pg_dbname} already exists on {cfg.pg_host}:{cfg.pg_port}")
            cur.close()
        finally:
            conn.close()


def setup_postgres_fdw(docker_network: bool = False) -> None:
    print("[3/3] Configuring postgres_fdw cross-database links & federated views...")
    service_host_map = {
        "H1": "pg_aziz_fatima",
        "H2": "pg_faisal",
        "H3": "pg_shaukat_khanum",
    }
    for local_code in NODE_ORDER:
        local_cfg = HOSPITAL_NODES[local_code]
        peers = [c for c in NODE_ORDER if c != local_code]

        if _PG_DRIVER == "psycopg":
            import psycopg

            conn = psycopg.connect(
                host=local_cfg.pg_host,
                port=local_cfg.pg_port,
                dbname=local_cfg.pg_dbname,
                user=local_cfg.pg_user,
                password=local_cfg.pg_password,
                autocommit=True,
            )
        else:
            import psycopg2

            conn = psycopg2.connect(
                host=local_cfg.pg_host,
                port=local_cfg.pg_port,
                dbname=local_cfg.pg_dbname,
                user=local_cfg.pg_user,
                password=local_cfg.pg_password,
            )
            conn.autocommit = True

        try:
            cur = conn.cursor()
            cur.execute("CREATE EXTENSION IF NOT EXISTS postgres_fdw;")

            for peer_code in peers:
                peer_cfg = HOSPITAL_NODES[peer_code]
                srv = f"srv_{peer_code.lower()}"
                schema = f"fdw_{peer_code.lower()}"
                host = service_host_map[peer_code] if docker_network else peer_cfg.pg_host
                port = 5432 if docker_network else peer_cfg.pg_port

                cur.execute(
                    f"CREATE SERVER IF NOT EXISTS {srv} FOREIGN DATA WRAPPER postgres_fdw "
                    f"OPTIONS (host '{host}', port '{port}', dbname '{peer_cfg.pg_dbname}');"
                )
                cur.execute(
                    f"DROP USER MAPPING IF EXISTS FOR \"{local_cfg.pg_user}\" SERVER {srv};"
                )
                cur.execute(
                    f"CREATE USER MAPPING FOR \"{local_cfg.pg_user}\" SERVER {srv} "
                    f"OPTIONS (user '{peer_cfg.pg_user}', password '{peer_cfg.pg_password}');"
                )
                cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE;")
                cur.execute(f"CREATE SCHEMA {schema};")
                cur.execute(
                    f"IMPORT FOREIGN SCHEMA public "
                    f"LIMIT TO (hospital_info, doctors, patients, appointments, referrals) "
                    f"FROM SERVER {srv} INTO {schema};"
                )

            for table in ("doctors", "patients", "appointments", "referrals"):
                unions = [f"SELECT 'local' AS data_source, * FROM public.{table}"]
                for peer_code in peers:
                    schema = f"fdw_{peer_code.lower()}"
                    unions.append(f"SELECT '{schema}' AS data_source, * FROM {schema}.{table}")
                cur.execute(
                    f"CREATE OR REPLACE VIEW v_network_{table} AS\n" + "\nUNION ALL\n".join(unions) + ";"
                )
            cur.close()
            print(f"  + {local_cfg.pg_dbname}: FDW linked to {', '.join(peers)} + federated views ready")
        finally:
            conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize the 3 distributed PostgreSQL hospital databases.")
    parser.add_argument("--setup-fdw", action="store_true", help="Also configure postgres_fdw foreign tables & views.")
    parser.add_argument("--docker-network", action="store_true", help="Use Docker service names for FDW peer hosts.")
    parser.add_argument("--force-seed", action="store_true", help="Re-run seed inserts (ON CONFLICT DO NOTHING).")
    args = parser.parse_args()

    os.environ["DB_MODE"] = "postgresql"
    ensure_databases_exist()

    print(f"[2/3] Applying schema ({SQL_SCHEMA_PATH.name}) & seeding data...")
    db = DistributedDBManager(target_nodes=list(NODE_ORDER))
    results = db.initialize_all_nodes(force_seed=args.force_seed)
    for code, res in results.items():
        print(f"  * {code} ({HOSPITAL_NODES[code].pg_dbname}): {res}")

    if args.setup_fdw:
        setup_postgres_fdw(docker_network=args.docker_network)
    else:
        print("[3/3] Skipped postgres_fdw (pass --setup-fdw to create native SQL federated views).")

    print("\nPostgreSQL distributed setup complete!")


if __name__ == "__main__":
    main()

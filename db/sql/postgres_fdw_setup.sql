-- =============================================================================
-- PostgreSQL Foreign Data Wrapper (postgres_fdw) Setup Template
-- =============================================================================
-- Links the 3 hospital PostgreSQL databases so each hospital can query the
-- other two directly inside SQL via federated views:
--   - v_network_doctors
--   - v_network_patients
--   - v_network_appointments
--   - v_network_referrals
--
-- Hospitals:
--   H1 -> hospital_aziz_fatima    (Aziz Fatima Hospital, Faisalabad)    :5433
--   H2 -> hospital_faisal         (Faisal Hospital, Faisalabad)         :5434
--   H3 -> hospital_shaukat_khanum (Shaukat Khanum Hospital, Lahore)     :5435
--
-- In Docker Compose network mode, use service names:
--   pg_aziz_fatima, pg_faisal, pg_shaukat_khanum (port 5432)
-- =============================================================================

-- =============================================================================
-- RUN ON: hospital_aziz_fatima (H1)
-- =============================================================================
/*
CREATE EXTENSION IF NOT EXISTS postgres_fdw;

CREATE SERVER IF NOT EXISTS srv_h2
    FOREIGN DATA WRAPPER postgres_fdw
    OPTIONS (host '127.0.0.1', port '5434', dbname 'hospital_faisal');

CREATE SERVER IF NOT EXISTS srv_h3
    FOREIGN DATA WRAPPER postgres_fdw
    OPTIONS (host '127.0.0.1', port '5435', dbname 'hospital_shaukat_khanum');

CREATE USER MAPPING IF NOT EXISTS FOR postgres SERVER srv_h2 OPTIONS (user 'postgres', password 'postgres');
CREATE USER MAPPING IF NOT EXISTS FOR postgres SERVER srv_h3 OPTIONS (user 'postgres', password 'postgres');

CREATE SCHEMA IF NOT EXISTS fdw_h2;
CREATE SCHEMA IF NOT EXISTS fdw_h3;

IMPORT FOREIGN SCHEMA public LIMIT TO (hospital_info, doctors, patients, appointments, referrals) FROM SERVER srv_h2 INTO fdw_h2;
IMPORT FOREIGN SCHEMA public LIMIT TO (hospital_info, doctors, patients, appointments, referrals) FROM SERVER srv_h3 INTO fdw_h3;

CREATE OR REPLACE VIEW v_network_doctors AS
    SELECT 'local' AS data_source, * FROM public.doctors
    UNION ALL SELECT 'fdw_h2' AS data_source, * FROM fdw_h2.doctors
    UNION ALL SELECT 'fdw_h3' AS data_source, * FROM fdw_h3.doctors;

CREATE OR REPLACE VIEW v_network_patients AS
    SELECT 'local' AS data_source, * FROM public.patients
    UNION ALL SELECT 'fdw_h2' AS data_source, * FROM fdw_h2.patients
    UNION ALL SELECT 'fdw_h3' AS data_source, * FROM fdw_h3.patients;

CREATE OR REPLACE VIEW v_network_appointments AS
    SELECT 'local' AS data_source, * FROM public.appointments
    UNION ALL SELECT 'fdw_h2' AS data_source, * FROM fdw_h2.appointments
    UNION ALL SELECT 'fdw_h3' AS data_source, * FROM fdw_h3.appointments;

CREATE OR REPLACE VIEW v_network_referrals AS
    SELECT 'local' AS data_source, * FROM public.referrals
    UNION ALL SELECT 'fdw_h2' AS data_source, * FROM fdw_h2.referrals
    UNION ALL SELECT 'fdw_h3' AS data_source, * FROM fdw_h3.referrals;
*/

-- =============================================================================
-- RUN ON: hospital_faisal (H2)
-- =============================================================================
/*
CREATE EXTENSION IF NOT EXISTS postgres_fdw;

CREATE SERVER IF NOT EXISTS srv_h1
    FOREIGN DATA WRAPPER postgres_fdw
    OPTIONS (host '127.0.0.1', port '5433', dbname 'hospital_aziz_fatima');

CREATE SERVER IF NOT EXISTS srv_h3
    FOREIGN DATA WRAPPER postgres_fdw
    OPTIONS (host '127.0.0.1', port '5435', dbname 'hospital_shaukat_khanum');

CREATE USER MAPPING IF NOT EXISTS FOR postgres SERVER srv_h1 OPTIONS (user 'postgres', password 'postgres');
CREATE USER MAPPING IF NOT EXISTS FOR postgres SERVER srv_h3 OPTIONS (user 'postgres', password 'postgres');

CREATE SCHEMA IF NOT EXISTS fdw_h1;
CREATE SCHEMA IF NOT EXISTS fdw_h3;

IMPORT FOREIGN SCHEMA public LIMIT TO (hospital_info, doctors, patients, appointments, referrals) FROM SERVER srv_h1 INTO fdw_h1;
IMPORT FOREIGN SCHEMA public LIMIT TO (hospital_info, doctors, patients, appointments, referrals) FROM SERVER srv_h3 INTO fdw_h3;

CREATE OR REPLACE VIEW v_network_doctors AS
    SELECT 'local' AS data_source, * FROM public.doctors
    UNION ALL SELECT 'fdw_h1' AS data_source, * FROM fdw_h1.doctors
    UNION ALL SELECT 'fdw_h3' AS data_source, * FROM fdw_h3.doctors;

CREATE OR REPLACE VIEW v_network_patients AS
    SELECT 'local' AS data_source, * FROM public.patients
    UNION ALL SELECT 'fdw_h1' AS data_source, * FROM fdw_h1.patients
    UNION ALL SELECT 'fdw_h3' AS data_source, * FROM fdw_h3.patients;

CREATE OR REPLACE VIEW v_network_appointments AS
    SELECT 'local' AS data_source, * FROM public.appointments
    UNION ALL SELECT 'fdw_h1' AS data_source, * FROM fdw_h1.appointments
    UNION ALL SELECT 'fdw_h3' AS data_source, * FROM fdw_h3.appointments;

CREATE OR REPLACE VIEW v_network_referrals AS
    SELECT 'local' AS data_source, * FROM public.referrals
    UNION ALL SELECT 'fdw_h1' AS data_source, * FROM fdw_h1.referrals
    UNION ALL SELECT 'fdw_h3' AS data_source, * FROM fdw_h3.referrals;
*/

-- =============================================================================
-- RUN ON: hospital_shaukat_khanum (H3)
-- =============================================================================
/*
CREATE EXTENSION IF NOT EXISTS postgres_fdw;

CREATE SERVER IF NOT EXISTS srv_h1
    FOREIGN DATA WRAPPER postgres_fdw
    OPTIONS (host '127.0.0.1', port '5433', dbname 'hospital_aziz_fatima');

CREATE SERVER IF NOT EXISTS srv_h2
    FOREIGN DATA WRAPPER postgres_fdw
    OPTIONS (host '127.0.0.1', port '5434', dbname 'hospital_faisal');

CREATE USER MAPPING IF NOT EXISTS FOR postgres SERVER srv_h1 OPTIONS (user 'postgres', password 'postgres');
CREATE USER MAPPING IF NOT EXISTS FOR postgres SERVER srv_h2 OPTIONS (user 'postgres', password 'postgres');

CREATE SCHEMA IF NOT EXISTS fdw_h1;
CREATE SCHEMA IF NOT EXISTS fdw_h2;

IMPORT FOREIGN SCHEMA public LIMIT TO (hospital_info, doctors, patients, appointments, referrals) FROM SERVER srv_h1 INTO fdw_h1;
IMPORT FOREIGN SCHEMA public LIMIT TO (hospital_info, doctors, patients, appointments, referrals) FROM SERVER srv_h2 INTO fdw_h2;

CREATE OR REPLACE VIEW v_network_doctors AS
    SELECT 'local' AS data_source, * FROM public.doctors
    UNION ALL SELECT 'fdw_h1' AS data_source, * FROM fdw_h1.doctors
    UNION ALL SELECT 'fdw_h2' AS data_source, * FROM fdw_h2.doctors;

CREATE OR REPLACE VIEW v_network_patients AS
    SELECT 'local' AS data_source, * FROM public.patients
    UNION ALL SELECT 'fdw_h1' AS data_source, * FROM fdw_h1.patients
    UNION ALL SELECT 'fdw_h2' AS data_source, * FROM fdw_h2.patients;

CREATE OR REPLACE VIEW v_network_appointments AS
    SELECT 'local' AS data_source, * FROM public.appointments
    UNION ALL SELECT 'fdw_h1' AS data_source, * FROM fdw_h1.appointments
    UNION ALL SELECT 'fdw_h2' AS data_source, * FROM fdw_h2.appointments;

CREATE OR REPLACE VIEW v_network_referrals AS
    SELECT 'local' AS data_source, * FROM public.referrals
    UNION ALL SELECT 'fdw_h1' AS data_source, * FROM fdw_h1.referrals
    UNION ALL SELECT 'fdw_h2' AS data_source, * FROM fdw_h2.referrals;
*/

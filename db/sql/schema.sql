-- Distributed Medical Appointment System
-- PostgreSQL Node Schema (applied identically to each of the 3 hospital databases):
--   1. hospital_aziz_fatima   (H1 - Aziz Fatima Hospital, Faisalabad)
--   2. hospital_faisal        (H2 - Faisal Hospital, Faisalabad)
--   3. hospital_shaukat_khanum (H3 - Shaukat Khanum Hospital, Lahore)

CREATE TABLE IF NOT EXISTS hospital_info (
    hospital_code   VARCHAR(10) PRIMARY KEY,
    hospital_name   VARCHAR(120) NOT NULL,
    city            VARCHAR(80) NOT NULL,
    address         VARCHAR(200) NOT NULL,
    phone           VARCHAR(40) NOT NULL,
    email           VARCHAR(120) NOT NULL,
    total_beds      INTEGER NOT NULL DEFAULT 150,
    emergency_24h   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    user_id         SERIAL PRIMARY KEY,
    username        VARCHAR(60) UNIQUE NOT NULL,
    password_hash   VARCHAR(256) NOT NULL,
    full_name       VARCHAR(120) NOT NULL,
    role            VARCHAR(30) NOT NULL, -- 'admin', 'doctor', 'receptionist', 'network_admin'
    hospital_code   VARCHAR(10) NOT NULL,
    email           VARCHAR(120),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS doctors (
    doctor_code     VARCHAR(20) PRIMARY KEY,
    hospital_code   VARCHAR(10) NOT NULL,
    full_name       VARCHAR(120) NOT NULL,
    specialization  VARCHAR(80) NOT NULL,
    department      VARCHAR(80) NOT NULL,
    qualification   VARCHAR(80) NOT NULL DEFAULT 'MBBS, FCPS',
    phone           VARCHAR(40),
    email           VARCHAR(120),
    consultation_fee NUMERIC(10, 2) NOT NULL DEFAULT 2000.00,
    working_days    VARCHAR(60) NOT NULL DEFAULT 'Mon-Fri',
    shift_start     VARCHAR(10) NOT NULL DEFAULT '09:00',
    shift_end       VARCHAR(10) NOT NULL DEFAULT '17:00',
    room_no         VARCHAR(20),
    status          VARCHAR(20) NOT NULL DEFAULT 'Available', -- 'Available', 'On Leave', 'Busy'
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS patients (
    global_health_id VARCHAR(24) PRIMARY KEY, -- Unique across all 3 hospitals (e.g., GHID-2026-1001)
    home_hospital    VARCHAR(10) NOT NULL,
    full_name        VARCHAR(120) NOT NULL,
    date_of_birth    VARCHAR(12) NOT NULL,
    gender           VARCHAR(15) NOT NULL,
    blood_group      VARCHAR(8) NOT NULL DEFAULT 'O+',
    phone            VARCHAR(40) NOT NULL,
    email            VARCHAR(120),
    address          VARCHAR(200),
    allergies        VARCHAR(200) DEFAULT 'None',
    chronic_conditions VARCHAR(200) DEFAULT 'None',
    emergency_contact VARCHAR(120),
    registered_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS appointments (
    appointment_code   VARCHAR(24) PRIMARY KEY,
    hospital_code      VARCHAR(10) NOT NULL,      -- Target hospital owning this appointment slot
    origin_hospital    VARCHAR(10) NOT NULL,      -- Hospital from which it was booked (differs for cross-hospital booking)
    global_health_id   VARCHAR(24) NOT NULL,
    patient_name       VARCHAR(120) NOT NULL,
    doctor_code        VARCHAR(20) NOT NULL,
    doctor_name        VARCHAR(120) NOT NULL,
    department         VARCHAR(80) NOT NULL,
    appointment_date   VARCHAR(12) NOT NULL,      -- YYYY-MM-DD
    appointment_time   VARCHAR(10) NOT NULL,      -- HH:MM
    visit_type         VARCHAR(30) NOT NULL DEFAULT 'Consultation', -- 'Consultation', 'Follow-Up', 'Emergency', 'Telehealth'
    status             VARCHAR(20) NOT NULL DEFAULT 'Scheduled',    -- 'Scheduled', 'Confirmed', 'Completed', 'Cancelled', 'No-Show'
    reason             VARCHAR(300) NOT NULL,
    notes              VARCHAR(400) DEFAULT '',
    fee                NUMERIC(10, 2) NOT NULL DEFAULT 2000.00,
    is_cross_hospital  BOOLEAN NOT NULL DEFAULT FALSE,
    created_by         VARCHAR(60) NOT NULL DEFAULT 'system',
    created_at         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS referrals (
    referral_code       VARCHAR(24) PRIMARY KEY,
    global_health_id    VARCHAR(24) NOT NULL,
    patient_name        VARCHAR(120) NOT NULL,
    from_hospital       VARCHAR(10) NOT NULL,
    to_hospital         VARCHAR(10) NOT NULL,
    referring_doctor    VARCHAR(120) NOT NULL,
    target_department   VARCHAR(80) NOT NULL,
    priority            VARCHAR(20) NOT NULL DEFAULT 'Routine', -- 'Routine', 'Urgent', 'Emergency'
    diagnosis           VARCHAR(240) NOT NULL,
    clinical_notes      VARCHAR(400) DEFAULT '',
    status              VARCHAR(20) NOT NULL DEFAULT 'Pending', -- 'Pending', 'Accepted', 'Completed', 'Declined'
    linked_appointment  VARCHAR(24),
    created_by          VARCHAR(60) NOT NULL DEFAULT 'system',
    created_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_logs (
    log_id              SERIAL PRIMARY KEY,
    hospital_code       VARCHAR(10) NOT NULL,
    peer_hospital       VARCHAR(10),
    action_type         VARCHAR(40) NOT NULL, -- 'CREATE', 'UPDATE', 'DELETE', 'CROSS_READ', 'CROSS_BOOK', 'REFERRAL', 'HEALTH_CHECK'
    entity_type         VARCHAR(30) NOT NULL, -- 'APPOINTMENT', 'PATIENT', 'DOCTOR', 'REFERRAL', 'NODE'
    entity_id           VARCHAR(30),
    actor               VARCHAR(60) NOT NULL DEFAULT 'system',
    description         VARCHAR(400) NOT NULL,
    created_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_appointments_date ON appointments(appointment_date);
CREATE INDEX IF NOT EXISTS idx_appointments_status ON appointments(status);
CREATE INDEX IF NOT EXISTS idx_appointments_patient ON appointments(global_health_id);
CREATE INDEX IF NOT EXISTS idx_appointments_doctor ON appointments(doctor_code);
CREATE INDEX IF NOT EXISTS idx_doctors_dept ON doctors(department);
CREATE INDEX IF NOT EXISTS idx_referrals_status ON referrals(status);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at);

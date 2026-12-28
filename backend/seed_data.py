"""Seed dataset generator for Aziz Fatima, Faisal, and Shaukat Khanum hospitals."""

import hashlib
import hmac
from datetime import date, datetime, timedelta
from typing import Any, Dict, List


_PASSWORD_SALT = "mednet-pk-distributed-salt-v2"


def hash_password(password: str) -> str:
    """Deterministic salted PBKDF2-HMAC-SHA256 hash."""
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        _PASSWORD_SALT.encode("utf-8"),
        100_000,
    )
    return dk.hex()


def verify_password(password: str, stored_hash: str) -> bool:
    return hmac.compare_digest(hash_password(password), stored_hash)


def get_seed_users(node_code: str) -> List[Dict[str, Any]]:
    pw_admin = hash_password("admin123")
    pw_staff = hash_password("staff123")
    mapping = {
        "H1": [
            ("h1_admin", pw_admin, "Dr. Tariq Mehmood", "admin", "H1", "t.mehmood@azizfatima.pk"),
            ("h1_desk", pw_staff, "Sana Aftab", "receptionist", "H1", "s.aftab@azizfatima.pk"),
            ("net_admin", pw_admin, "Dr. Adeel Farooq (Network)", "network_admin", "H1", "network@mednet.pk"),
        ],
        "H2": [
            ("h2_admin", pw_admin, "Dr. Kamran Siddiqui", "admin", "H2", "k.siddiqui@faisalhospital.pk"),
            ("h2_desk", pw_staff, "Hira Nadeem", "receptionist", "H2", "h.nadeem@faisalhospital.pk"),
        ],
        "H3": [
            ("h3_admin", pw_admin, "Dr. Ayesha Qureshi", "admin", "H3", "a.qureshi@shaukatkhanum.pk"),
            ("h3_desk", pw_staff, "Bilal Raza", "receptionist", "H3", "b.raza@shaukatkhanum.pk"),
        ],
    }
    return [
        {
            "username": u,
            "password_hash": p,
            "full_name": fn,
            "role": role,
            "hospital_code": hc,
            "email": email,
            "is_active": True,
        }
        for u, p, fn, role, hc, email in mapping.get(node_code, [])
    ]


SEED_DOCTORS: Dict[str, List[Dict[str, Any]]] = {
    "H1": [
        {"doctor_code": "H1-D01", "full_name": "Dr. Usman Malik", "specialization": "Interventional Cardiology", "department": "Cardiology", "qualification": "MBBS, FCPS", "phone": "+92 300 4112001", "email": "u.malik@azizfatima.pk", "consultation_fee": 2500.0, "working_days": "Mon-Fri", "shift_start": "09:00", "shift_end": "16:30", "room_no": "C-204", "status": "Available"},
        {"doctor_code": "H1-D02", "full_name": "Dr. Sadia Cheema", "specialization": "Clinical Neurology", "department": "Neurology", "qualification": "MBBS, FCPS", "phone": "+92 300 4112002", "email": "s.cheema@azizfatima.pk", "consultation_fee": 2800.0, "working_days": "Mon-Thu", "shift_start": "08:30", "shift_end": "16:00", "room_no": "N-312", "status": "Available"},
        {"doctor_code": "H1-D03", "full_name": "Dr. Imran Akram", "specialization": "Internal Medicine", "department": "Internal Medicine", "qualification": "MBBS, MD", "phone": "+92 300 4112003", "email": "i.akram@azizfatima.pk", "consultation_fee": 1800.0, "working_days": "Mon-Sat", "shift_start": "09:00", "shift_end": "17:00", "room_no": "M-108", "status": "Available"},
        {"doctor_code": "H1-D04", "full_name": "Dr. Haris Javed", "specialization": "Joint Replacement", "department": "Orthopedics", "qualification": "MBBS, MS Ortho", "phone": "+92 300 4112004", "email": "h.javed@azizfatima.pk", "consultation_fee": 2400.0, "working_days": "Tue-Sat", "shift_start": "10:00", "shift_end": "17:00", "room_no": "O-215", "status": "Available"},
        {"doctor_code": "H1-D05", "full_name": "Dr. Maham Tariq", "specialization": "Pediatric Medicine", "department": "Pediatrics", "qualification": "MBBS, DCH, FCPS", "phone": "+92 300 4112005", "email": "m.tariq@azizfatima.pk", "consultation_fee": 1600.0, "working_days": "Mon-Fri", "shift_start": "08:30", "shift_end": "15:30", "room_no": "P-110", "status": "Available"},
        {"doctor_code": "H1-D06", "full_name": "Dr. Waqas Anwar", "specialization": "Emergency Trauma", "department": "Emergency", "qualification": "MBBS, MCPS", "phone": "+92 300 4112006", "email": "w.anwar@azizfatima.pk", "consultation_fee": 2000.0, "working_days": "Mon-Sun", "shift_start": "08:00", "shift_end": "17:00", "room_no": "ER-01", "status": "Busy"},
    ],
    "H2": [
        {"doctor_code": "H2-D01", "full_name": "Dr. Noman Sheikh", "specialization": "Clinical Cardiology", "department": "Cardiology", "qualification": "MBBS, FCPS", "phone": "+92 321 5123001", "email": "n.sheikh@faisalhospital.pk", "consultation_fee": 2400.0, "working_days": "Mon-Fri", "shift_start": "09:00", "shift_end": "16:30", "room_no": "2B-14", "status": "Available"},
        {"doctor_code": "H2-D02", "full_name": "Dr. Amna Zafar", "specialization": "Clinical Dermatology", "department": "Dermatology", "qualification": "MBBS, FCPS Derm", "phone": "+92 321 5123002", "email": "a.zafar@faisalhospital.pk", "consultation_fee": 2000.0, "working_days": "Tue-Fri", "shift_start": "09:00", "shift_end": "16:00", "room_no": "1A-22", "status": "Available"},
        {"doctor_code": "H2-D03", "full_name": "Dr. Farhan Butt", "specialization": "Diagnostic Radiology", "department": "Radiology", "qualification": "MBBS, FCPS Rad", "phone": "+92 321 5123003", "email": "f.butt@faisalhospital.pk", "consultation_fee": 2200.0, "working_days": "Mon-Fri", "shift_start": "08:30", "shift_end": "17:00", "room_no": "R-05", "status": "Available"},
        {"doctor_code": "H2-D04", "full_name": "Dr. Rabia Yousaf", "specialization": "Pediatric Cardiology", "department": "Pediatrics", "qualification": "MBBS, FCPS", "phone": "+92 321 5123004", "email": "r.yousaf@faisalhospital.pk", "consultation_fee": 2100.0, "working_days": "Mon-Fri", "shift_start": "08:30", "shift_end": "16:00", "room_no": "3A-08", "status": "Available"},
        {"doctor_code": "H2-D05", "full_name": "Dr. Salman Ashraf", "specialization": "ENT Surgery", "department": "ENT", "qualification": "MBBS, MS ENT", "phone": "+92 321 5123005", "email": "s.ashraf@faisalhospital.pk", "consultation_fee": 1900.0, "working_days": "Mon-Sat", "shift_start": "10:00", "shift_end": "16:30", "room_no": "1B-07", "status": "Available"},
        {"doctor_code": "H2-D06", "full_name": "Dr. Danish Raza", "specialization": "Internal Medicine", "department": "Internal Medicine", "qualification": "MBBS, MRCP", "phone": "+92 321 5123006", "email": "d.raza@faisalhospital.pk", "consultation_fee": 1700.0, "working_days": "Mon-Sat", "shift_start": "09:00", "shift_end": "16:30", "room_no": "1C-11", "status": "On Leave"},
    ],
    "H3": [
        {"doctor_code": "H3-D01", "full_name": "Dr. Faisal Sultan", "specialization": "Medical Oncology", "department": "Oncology", "qualification": "MBBS, MD, FACP", "phone": "+92 333 6134001", "email": "f.sultan@shaukatkhanum.pk", "consultation_fee": 3500.0, "working_days": "Mon-Fri", "shift_start": "09:00", "shift_end": "16:00", "room_no": "SK-501", "status": "Available"},
        {"doctor_code": "H3-D02", "full_name": "Dr. Zainab Bukhari", "specialization": "Radiation Oncology", "department": "Oncology", "qualification": "MBBS, FCPS, FRCR", "phone": "+92 333 6134002", "email": "z.bukhari@shaukatkhanum.pk", "consultation_fee": 3200.0, "working_days": "Mon-Thu", "shift_start": "08:30", "shift_end": "16:00", "room_no": "SK-410", "status": "Available"},
        {"doctor_code": "H3-D03", "full_name": "Dr. Omar Hayat", "specialization": "Neuro-Oncology", "department": "Neurology", "qualification": "MBBS, FRCS", "phone": "+92 333 6134003", "email": "o.hayat@shaukatkhanum.pk", "consultation_fee": 3400.0, "working_days": "Mon-Fri", "shift_start": "09:00", "shift_end": "16:30", "room_no": "SK-309", "status": "Available"},
        {"doctor_code": "H3-D04", "full_name": "Dr. Mehwish Gillani", "specialization": "Nuclear Radiology", "department": "Radiology", "qualification": "MBBS, FCPS", "phone": "+92 333 6134004", "email": "m.gillani@shaukatkhanum.pk", "consultation_fee": 3000.0, "working_days": "Tue-Fri", "shift_start": "09:00", "shift_end": "16:30", "room_no": "SK-203", "status": "Available"},
        {"doctor_code": "H3-D05", "full_name": "Dr. Asad Ullah Khan", "specialization": "Onco-Orthopedics", "department": "Orthopedics", "qualification": "MBBS, FCPS Ortho", "phone": "+92 333 6134005", "email": "a.khan@shaukatkhanum.pk", "consultation_fee": 2900.0, "working_days": "Mon-Fri", "shift_start": "09:00", "shift_end": "17:00", "room_no": "SK-218", "status": "Available"},
        {"doctor_code": "H3-D06", "full_name": "Dr. Fatima Kazmi", "specialization": "Cardio-Oncology", "department": "Cardiology", "qualification": "MBBS, FCPS Card", "phone": "+92 333 6134006", "email": "f.kazmi@shaukatkhanum.pk", "consultation_fee": 3100.0, "working_days": "Mon-Fri", "shift_start": "08:30", "shift_end": "16:00", "room_no": "SK-114", "status": "Available"},
    ],
}

SEED_PATIENTS: Dict[str, List[Dict[str, Any]]] = {
    "H1": [
        {"global_health_id": "GHID-2026-1001", "full_name": "Amina Tariq", "date_of_birth": "1986-04-12", "gender": "Female", "blood_group": "O+", "phone": "+92 301 7011101", "email": "amina.t@mail.pk", "address": "Gulistan Colony, Faisalabad", "allergies": "Penicillin", "chronic_conditions": "Hypertension", "emergency_contact": "Tariq Mahmood (+92 301 7019901)"},
        {"global_health_id": "GHID-2026-1002", "full_name": "Muhammad Hamza", "date_of_birth": "1974-09-23", "gender": "Male", "blood_group": "A+", "phone": "+92 301 7011102", "email": "m.hamza@mail.pk", "address": "Madina Town, Faisalabad", "allergies": "None", "chronic_conditions": "Type 2 Diabetes", "emergency_contact": "Nadia Hamza (+92 301 7019902)"},
        {"global_health_id": "GHID-2026-1003", "full_name": "Ayesha Siddiqa", "date_of_birth": "1995-02-05", "gender": "Female", "blood_group": "B+", "phone": "+92 301 7011103", "email": "ayesha.s@mail.pk", "address": "Samanabad, Faisalabad", "allergies": "Sulfa drugs", "chronic_conditions": "Migraine", "emergency_contact": "Zeeshan Ali (+92 301 7019903)"},
        {"global_health_id": "GHID-2026-1004", "full_name": "Rashid Mehmood", "date_of_birth": "1968-11-30", "gender": "Male", "blood_group": "AB+", "phone": "+92 301 7011104", "email": "r.mehmood@mail.pk", "address": "D-Ground, Faisalabad", "allergies": "None", "chronic_conditions": "Osteoarthritis", "emergency_contact": "Saima Rashid (+92 301 7019904)"},
        {"global_health_id": "GHID-2026-1005", "full_name": "Zain Ali", "date_of_birth": "2018-07-19", "gender": "Male", "blood_group": "O-", "phone": "+92 301 7011105", "email": "ali.family@mail.pk", "address": "Kohinoor City, Faisalabad", "allergies": "Peanuts", "chronic_conditions": "Asthma", "emergency_contact": "Usman Ali (+92 301 7019905)"},
        {"global_health_id": "GHID-2026-1006", "full_name": "Sadia Nawaz", "date_of_birth": "1991-12-08", "gender": "Female", "blood_group": "A-", "phone": "+92 301 7011106", "email": "sadia.n@mail.pk", "address": "Canal Road, Faisalabad", "allergies": "None", "chronic_conditions": "None", "emergency_contact": "Nawaz Ahmed (+92 301 7019906)"},
    ],
    "H2": [
        {"global_health_id": "GHID-2026-2001", "full_name": "Bilal Ahmed", "date_of_birth": "1982-03-14", "gender": "Male", "blood_group": "B+", "phone": "+92 322 7022101", "email": "bilal.a@mail.pk", "address": "Peoples Colony, Faisalabad", "allergies": "Latex", "chronic_conditions": "Arrhythmia", "emergency_contact": "Hina Bilal (+92 322 7028801)"},
        {"global_health_id": "GHID-2026-2002", "full_name": "Rubina Kausar", "date_of_birth": "1964-06-27", "gender": "Female", "blood_group": "O+", "phone": "+92 322 7022102", "email": "rubina.k@mail.pk", "address": "Susan Road, Faisalabad", "allergies": "Aspirin", "chronic_conditions": "Early Stage Lymphoma", "emergency_contact": "Fawad Kausar (+92 322 7028802)"},
        {"global_health_id": "GHID-2026-2003", "full_name": "Saad Ullah", "date_of_birth": "1990-10-03", "gender": "Male", "blood_group": "A+", "phone": "+92 322 7022103", "email": "saad.u@mail.pk", "address": "Batala Colony, Faisalabad", "allergies": "None", "chronic_conditions": "Eczema", "emergency_contact": "Khadija Saad (+92 322 7028803)"},
        {"global_health_id": "GHID-2026-2004", "full_name": "Fatima Noor", "date_of_birth": "2016-01-25", "gender": "Female", "blood_group": "AB-", "phone": "+92 322 7022104", "email": "noor.home@mail.pk", "address": "Model Town, Faisalabad", "allergies": "None", "chronic_conditions": "Heart Murmur (Monitoring)", "emergency_contact": "Nasir Noor (+92 322 7028804)"},
        {"global_health_id": "GHID-2026-2005", "full_name": "Arslan Iqbal", "date_of_birth": "1979-08-11", "gender": "Male", "blood_group": "O+", "phone": "+92 322 7022105", "email": "arslan.i@mail.pk", "address": "Jaranwala Rd, Faisalabad", "allergies": "Iodine", "chronic_conditions": "Hyperlipidemia", "emergency_contact": "Iqbal Hussain (+92 322 7028805)"},
        {"global_health_id": "GHID-2026-2006", "full_name": "Nimra Shah", "date_of_birth": "1988-05-16", "gender": "Female", "blood_group": "B-", "phone": "+92 322 7022106", "email": "nimra.s@mail.pk", "address": "Eden Valley, Faisalabad", "allergies": "None", "chronic_conditions": "Hypothyroidism", "emergency_contact": "Shahbaz Khan (+92 322 7028806)"},
    ],
    "H3": [
        {"global_health_id": "GHID-2026-3001", "full_name": "Yusuf Malik", "date_of_birth": "1971-01-09", "gender": "Male", "blood_group": "O+", "phone": "+92 334 7033101", "email": "y.malik@mail.pk", "address": "Johar Town, Lahore", "allergies": "None", "chronic_conditions": "Cervical Disc Herniation", "emergency_contact": "Aisha Malik (+92 334 7037701)"},
        {"global_health_id": "GHID-2026-3002", "full_name": "Kiran Sohail", "date_of_birth": "1997-07-22", "gender": "Female", "blood_group": "A+", "phone": "+92 334 7033102", "email": "kiran.s@mail.pk", "address": "Model Town, Lahore", "allergies": "Codeine", "chronic_conditions": "Bone Lesion Follow-Up", "emergency_contact": "Sohail Ahmed (+92 334 7037702)"},
        {"global_health_id": "GHID-2026-3003", "full_name": "Hassan Raza", "date_of_birth": "1985-11-17", "gender": "Male", "blood_group": "B+", "phone": "+92 334 7033103", "email": "h.raza@mail.pk", "address": "DHA Phase 5, Lahore", "allergies": "None", "chronic_conditions": "Chronic Sinusitis", "emergency_contact": "Maria Hassan (+92 334 7037703)"},
        {"global_health_id": "GHID-2026-3004", "full_name": "Tahira Begum", "date_of_birth": "1960-02-28", "gender": "Female", "blood_group": "A-", "phone": "+92 334 7033104", "email": "tahira.b@mail.pk", "address": "Gulberg III, Lahore", "allergies": "Penicillin", "chronic_conditions": "Atrial Fibrillation", "emergency_contact": "Nabeel Ahmed (+92 334 7037704)"},
        {"global_health_id": "GHID-2026-3005", "full_name": "Owais Javed", "date_of_birth": "1977-04-04", "gender": "Male", "blood_group": "AB+", "phone": "+92 334 7033105", "email": "owais.j@mail.pk", "address": "Wapda Town, Lahore", "allergies": "None", "chronic_conditions": "Thyroid Nodule", "emergency_contact": "Zara Owais (+92 334 7037705)"},
        {"global_health_id": "GHID-2026-3006", "full_name": "Laiba Farooq", "date_of_birth": "1993-09-12", "gender": "Female", "blood_group": "O-", "phone": "+92 334 7033106", "email": "laiba.f@mail.pk", "address": "Bahria Town, Lahore", "allergies": "Ibuprofen", "chronic_conditions": "None", "emergency_contact": "Farooq Khan (+92 334 7037706)"},
    ],
}


def build_seed_appointments() -> Dict[str, List[Dict[str, Any]]]:
    today = date.today()
    d = lambda offset: (today + timedelta(days=offset)).isoformat()

    doc_map = {doc["doctor_code"]: (code, doc) for code, docs in SEED_DOCTORS.items() for doc in docs}
    pat_map = {pat["global_health_id"]: pat for pats in SEED_PATIENTS.values() for pat in pats}

    raw = [
        ("H1-A1001", "H1", "H1", "GHID-2026-1001", "H1-D01", d(-3), "09:30", "Consultation", "Completed", "Annual blood pressure & ECG review", "BP stable at 128/82"),
        ("H1-A1002", "H1", "H1", "GHID-2026-1002", "H1-D03", d(-2), "10:00", "Follow-Up", "Completed", "Diabetes HbA1c lab follow-up", "Metformin adjusted"),
        ("H1-A1003", "H1", "H2", "GHID-2026-2001", "H1-D01", d(-1), "11:00", "Consultation", "Completed", "Interventional cardiology review (from Faisal Hospital)", "Referred via network"),
        ("H1-A1004", "H1", "H1", "GHID-2026-1003", "H1-D02", d(-1), "14:00", "Consultation", "Completed", "Persistent migraine episodes", "MRI ordered at H2"),
        ("H1-A1005", "H1", "H1", "GHID-2026-1004", "H1-D04", d(0), "09:00", "Follow-Up", "Confirmed", "Right knee replacement progress check", ""),
        ("H1-A1006", "H1", "H1", "GHID-2026-1005", "H1-D05", d(0), "10:30", "Consultation", "Confirmed", "Pediatric asthma inhaler check", ""),
        ("H1-A1007", "H1", "H3", "GHID-2026-3004", "H1-D01", d(0), "13:30", "Consultation", "Scheduled", "Shared cardiology second opinion", "Origin: Shaukat Khanum"),
        ("H1-A1008", "H1", "H1", "GHID-2026-1006", "H1-D03", d(0), "15:00", "Telehealth", "Scheduled", "General wellness lab report review", ""),
        ("H1-A1009", "H1", "H1", "GHID-2026-1001", "H1-D01", d(1), "11:30", "Follow-Up", "Confirmed", "Stress echocardiogram review", ""),
        ("H1-A1010", "H1", "H2", "GHID-2026-2005", "H1-D03", d(2), "09:30", "Consultation", "Scheduled", "Lipid panel cross-hospital consultation", ""),
        ("H1-A1011", "H1", "H1", "GHID-2026-1002", "H1-D06", d(2), "14:30", "Emergency", "Cancelled", "Cleared after phone triage", "Patient rescheduled"),
        ("H1-A1012", "H1", "H1", "GHID-2026-1004", "H1-D04", d(3), "10:00", "Follow-Up", "Scheduled", "Physiotherapy milestone review", ""),

        ("H2-A2001", "H2", "H2", "GHID-2026-2002", "H2-D03", d(-3), "10:30", "Consultation", "Completed", "Initial CT chest & staging scan", "Forwarded to Shaukat Khanum"),
        ("H2-A2002", "H2", "H2", "GHID-2026-2003", "H2-D02", d(-2), "13:00", "Consultation", "Completed", "Eczema flare management", "Prescribed topical regimen"),
        ("H2-A2003", "H2", "H1", "GHID-2026-1003", "H2-D03", d(-1), "09:00", "Consultation", "Completed", "Brain MRI imaging from Aziz Fatima", "Report shared to H1"),
        ("H2-A2004", "H2", "H2", "GHID-2026-2004", "H2-D04", d(-1), "15:00", "Follow-Up", "No-Show", "Pediatric murmur routine check", "Follow-up call placed"),
        ("H2-A2005", "H2", "H2", "GHID-2026-2001", "H2-D01", d(0), "09:30", "Follow-Up", "Confirmed", "Holter monitor review", ""),
        ("H2-A2006", "H2", "H3", "GHID-2026-3002", "H2-D03", d(0), "11:00", "Consultation", "Confirmed", "Follow-up MRI imaging (from Shaukat Khanum)", "Cross-hospital radiology"),
        ("H2-A2007", "H2", "H2", "GHID-2026-2006", "H2-D06", d(0), "14:00", "Telehealth", "Scheduled", "Thyroid panel follow-up", ""),
        ("H2-A2008", "H2", "H2", "GHID-2026-2002", "H2-D01", d(1), "10:00", "Follow-Up", "Confirmed", "Cardiac fitness pre-chemo check", ""),
        ("H2-A2009", "H2", "H1", "GHID-2026-1005", "H2-D04", d(1), "13:30", "Consultation", "Scheduled", "Pediatric allergy & cardiopulmonary consult", ""),
        ("H2-A2010", "H2", "H2", "GHID-2026-2003", "H2-D02", d(2), "11:30", "Follow-Up", "Scheduled", "Skin response assessment", ""),
        ("H2-A2011", "H2", "H2", "GHID-2026-2005", "H2-D01", d(3), "09:00", "Consultation", "Scheduled", "Preventive cardiac screening", ""),
        ("H2-A2012", "H2", "H3", "GHID-2026-3003", "H2-D05", d(3), "15:30", "Telehealth", "Cancelled", "Patient requested next week", ""),

        ("H3-A3001", "H3", "H3", "GHID-2026-3001", "H3-D03", d(-3), "09:00", "Consultation", "Completed", "Neurology nerve compression review", "PT recommended"),
        ("H3-A3002", "H3", "H3", "GHID-2026-3002", "H3-D05", d(-2), "14:00", "Follow-Up", "Completed", "Orthopedic biopsy & scan follow-up", "Referred to H2 for MRI"),
        ("H3-A3003", "H3", "H3", "GHID-2026-3005", "H3-D04", d(-1), "10:30", "Consultation", "Completed", "Thyroid nuclear medicine scan", "Benign uptake pattern"),
        ("H3-A3004", "H3", "H2", "GHID-2026-2002", "H3-D02", d(-1), "13:30", "Consultation", "Completed", "Radiation therapy consult (from Faisal Hospital)", "Shared tumor board"),
        ("H3-A3005", "H3", "H3", "GHID-2026-3004", "H3-D06", d(0), "09:30", "Follow-Up", "Confirmed", "Cardio-oncology rhythm review", ""),
        ("H3-A3006", "H3", "H1", "GHID-2026-1002", "H3-D01", d(0), "11:30", "Consultation", "Confirmed", "Oncology screening consult (from Aziz Fatima)", ""),
        ("H3-A3007", "H3", "H3", "GHID-2026-3001", "H3-D01", d(0), "14:30", "Consultation", "Scheduled", "Multidisciplinary oncology review", ""),
        ("H3-A3008", "H3", "H3", "GHID-2026-3006", "H3-D06", d(0), "16:00", "Emergency", "Confirmed", "Rapid cardiac triage evaluation", ""),
        ("H3-A3009", "H3", "H3", "GHID-2026-3005", "H3-D01", d(1), "10:00", "Follow-Up", "Scheduled", "Thyroid oncology follow-up", ""),
        ("H3-A3010", "H3", "H2", "GHID-2026-2002", "H3-D01", d(2), "13:00", "Consultation", "Scheduled", "Lymphoma Cycle 2 planning (from Faisal)", ""),
        ("H3-A3011", "H3", "H3", "GHID-2026-3003", "H3-D04", d(2), "15:00", "Follow-Up", "Scheduled", "PET-CT follow-up report", ""),
        ("H3-A3012", "H3", "H1", "GHID-2026-1004", "H3-D05", d(3), "11:00", "Follow-Up", "Scheduled", "Orthopedic surgical second opinion (from H1)", ""),
    ]

    result: Dict[str, List[Dict[str, Any]]] = {"H1": [], "H2": [], "H3": []}
    for code, target_h, origin_h, ghid, doc_code, date_str, time_str, vtype, status, reason, notes in raw:
        _, doc = doc_map[doc_code]
        pat = pat_map[ghid]
        result[target_h].append(
            {
                "appointment_code": code,
                "hospital_code": target_h,
                "origin_hospital": origin_h,
                "global_health_id": ghid,
                "patient_name": pat["full_name"],
                "doctor_code": doc_code,
                "doctor_name": doc["full_name"],
                "department": doc["department"],
                "appointment_date": date_str,
                "appointment_time": time_str,
                "visit_type": vtype,
                "status": status,
                "reason": reason,
                "notes": notes,
                "fee": float(doc["consultation_fee"]),
                "is_cross_hospital": origin_h != target_h,
                "created_by": f"{origin_h.lower()}_admin",
            }
        )
    return result


def build_seed_referrals() -> Dict[str, List[Dict[str, Any]]]:
    raw = [
        ("REF-2026-001", "GHID-2026-1003", "Ayesha Siddiqa", "H1", "H2", "Dr. Sadia Cheema", "Radiology", "Urgent", "Recurring atypical migraine", "Requesting high-res 3T brain MRI with contrast at Faisal Hospital.", "Completed", "H2-A2003"),
        ("REF-2026-002", "GHID-2026-2001", "Bilal Ahmed", "H2", "H1", "Dr. Noman Sheikh", "Cardiology", "Urgent", "Intermittent SVT episodes", "Interventional cardiology opinion requested at Aziz Fatima.", "Accepted", "H1-A1003"),
        ("REF-2026-003", "GHID-2026-3002", "Kiran Sohail", "H3", "H2", "Dr. Asad Ullah Khan", "Radiology", "Routine", "Post-biopsy bone follow-up", "Needs follow-up musculoskeletal MRI at Faisal Hospital.", "Accepted", "H2-A2006"),
        ("REF-2026-004", "GHID-2026-2002", "Rubina Kausar", "H2", "H3", "Dr. Farhan Butt", "Oncology", "Emergency", "Localized nodal lymphoma", "Tumor board & radiation oncology evaluation at Shaukat Khanum.", "Completed", "H3-A3004"),
        ("REF-2026-005", "GHID-2026-1005", "Zain Ali", "H1", "H2", "Dr. Maham Tariq", "Pediatrics", "Routine", "Exercise-induced dyspnea", "Pediatric cardiology rule-out consult at Faisal Hospital.", "Pending", None),
        ("REF-2026-006", "GHID-2026-3004", "Tahira Begum", "H3", "H1", "Dr. Fatima Kazmi", "Cardiology", "Urgent", "Refractory atrial fibrillation", "Cross-hospital cardiology consult at Aziz Fatima.", "Pending", None),
        ("REF-2026-007", "GHID-2026-1002", "Muhammad Hamza", "H1", "H3", "Dr. Imran Akram", "Oncology", "Routine", "Preventive oncology screening", "Specialist review requested at Shaukat Khanum.", "Accepted", "H3-A3006"),
        ("REF-2026-008", "GHID-2026-2005", "Arslan Iqbal", "H2", "H1", "Dr. Noman Sheikh", "Internal Medicine", "Routine", "Statin intolerance", "Alternative lipid management consultation at Aziz Fatima.", "Pending", None),
        ("REF-2026-009", "GHID-2026-1004", "Rashid Mehmood", "H1", "H3", "Dr. Haris Javed", "Orthopedics", "Routine", "Post-arthroplasty gait review", "Onco-orthopedics second opinion at Shaukat Khanum.", "Pending", None),
    ]
    result: Dict[str, List[Dict[str, Any]]] = {"H1": [], "H2": [], "H3": []}
    for rcode, ghid, pname, from_h, to_h, rdoc, dept, prio, diag, notes, status, linked in raw:
        result[to_h].append(
            {
                "referral_code": rcode,
                "global_health_id": ghid,
                "patient_name": pname,
                "from_hospital": from_h,
                "to_hospital": to_h,
                "referring_doctor": rdoc,
                "target_department": dept,
                "priority": prio,
                "diagnosis": diag,
                "clinical_notes": notes,
                "status": status,
                "linked_appointment": linked,
                "created_by": f"{from_h.lower()}_admin",
            }
        )
    return result


def build_seed_audit_logs() -> Dict[str, List[Dict[str, Any]]]:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return {
        "H1": [
            {"hospital_code": "H1", "peer_hospital": "H2", "action_type": "CROSS_READ", "entity_type": "DOCTOR", "entity_id": "H2-D03", "actor": "h1_admin", "description": "Viewed radiology specialists on Faisal Hospital DB", "created_at": now_str},
            {"hospital_code": "H1", "peer_hospital": "H3", "action_type": "CROSS_BOOK", "entity_type": "APPOINTMENT", "entity_id": "H3-A3006", "actor": "h1_admin", "description": "Booked remote oncology screening for GHID-2026-1002 at Shaukat Khanum", "created_at": now_str},
        ],
        "H2": [
            {"hospital_code": "H2", "peer_hospital": "H1", "action_type": "REFERRAL", "entity_type": "REFERRAL", "entity_id": "REF-2026-002", "actor": "h2_admin", "description": "Sent urgent cardiology referral for Bilal Ahmed to Aziz Fatima Hospital", "created_at": now_str},
            {"hospital_code": "H2", "peer_hospital": "H3", "action_type": "CROSS_READ", "entity_type": "PATIENT", "entity_id": "GHID-2026-3002", "actor": "h2_desk", "description": "Fetched allergy profile for Kiran Sohail from Shaukat Khanum DB", "created_at": now_str},
        ],
        "H3": [
            {"hospital_code": "H3", "peer_hospital": "H2", "action_type": "CROSS_BOOK", "entity_type": "APPOINTMENT", "entity_id": "H2-A2006", "actor": "h3_admin", "description": "Scheduled cross-hospital MRI slot at Faisal Hospital", "created_at": now_str},
            {"hospital_code": "H3", "peer_hospital": "H1", "action_type": "REFERRAL", "entity_type": "REFERRAL", "entity_id": "REF-2026-006", "actor": "h3_admin", "description": "Dispatched urgent AFib referral for Tahira Begum to Aziz Fatima Hospital", "created_at": now_str},
        ],
    }

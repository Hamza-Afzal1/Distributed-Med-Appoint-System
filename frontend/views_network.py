from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable, Dict

from backend.api_client import HospitalApiClient
from backend.config import CURRENCY_PREFIX, HOSPITAL_NODES, NODE_ORDER
from .theme import (
    BG_APP,
    BG_CARD,
    BORDER,
    FONT_BODY_BOLD,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_TINY,
    HOSPITAL_COLORS,
    PRIMARY,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from .widgets import Card, DataTable, SectionHeader, make_button, show_inline_banner


class NetworkExplorerView(tk.Frame):
    def __init__(
        self,
        master: tk.Misc,
        api: HospitalApiClient,
        get_active_node: Callable[[], str],
        on_book_remote: Callable[[Dict[str, Any]], None],
    ) -> None:
        super().__init__(master, bg=BG_APP)
        self.api = api
        self.get_active_node = get_active_node
        self.on_book_remote = on_book_remote
        self.scope_var = tk.StringVar(value="peers")
        self.search_var = tk.StringVar()
        self._build_ui()

    def _build_ui(self) -> None:
        pad = tk.Frame(self, bg=BG_APP)
        pad.pack(fill="both", expand=True, padx=22, pady=18)

        hdr = SectionHeader(
            pad,
            "Cross-Hospital Network Explorer",
            "Directly view doctors, patients, appointments & referrals stored on peer hospital databases",
        )
        hdr.pack(fill="x", pady=(0, 10))
        make_button(hdr.actions, "↻ Query Remote Nodes", self.refresh, variant="primary").pack(side="left")

        self.banner_box = tk.Frame(pad, bg=BG_APP)
        self.banner_box.pack(fill="x", pady=(0, 8))

        self.peer_cards = tk.Frame(pad, bg=BG_APP)
        self.peer_cards.pack(fill="x", pady=(0, 12))

        bar = Card(pad, padx=14, pady=10)
        bar.pack(fill="x", pady=(0, 10))
        row = tk.Frame(bar.body, bg=BG_CARD)
        row.pack(fill="x")

        tk.Label(row, text="DATA SCOPE:", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_TINY).pack(side="left", padx=(0, 8))
        for val, text in [
            ("peers", "Other Hospitals Only (Peer DBs)"),
            ("all", "All 3 Hospitals (Federated View)"),
        ]:
            rb = tk.Radiobutton(
                row,
                text=text,
                variable=self.scope_var,
                value=val,
                command=self.refresh,
                bg=BG_CARD,
                fg=TEXT_PRIMARY,
                selectcolor="#E0F2FE",
                activebackground=BG_CARD,
                font=FONT_SMALL_BOLD,
                cursor="hand2",
            )
            rb.pack(side="left", padx=(0, 14))

        tk.Label(row, text="SEARCH:", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_TINY).pack(side="left", padx=(8, 6))
        se = ttk.Entry(row, textvariable=self.search_var, width=26, style="Med.TEntry")
        se.pack(side="left", padx=(0, 6))
        se.bind("<Return>", lambda _e: self.refresh())
        make_button(row, "Search", self.refresh, variant="secondary", padx=10, pady=4).pack(side="left")

        self.nb = ttk.Notebook(pad, style="Med.TNotebook")
        self.nb.pack(fill="both", expand=True)

        tab_doc = tk.Frame(self.nb, bg=BG_CARD, padx=10, pady=10)
        self.nb.add(tab_doc, text="  Peer Doctors  ")
        dbar = tk.Frame(tab_doc, bg=BG_CARD)
        dbar.pack(fill="x", pady=(0, 6))
        tk.Label(dbar, text="Select any doctor from another hospital to book a remote appointment directly.", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL).pack(side="left")
        make_button(dbar, "+ Book Remote Appointment with Selected Doctor", self._book_selected_doctor, variant="primary", padx=10, pady=4).pack(side="right")

        self.doc_table = DataTable(
            tab_doc,
            columns=[
                ("node", "Source Node", 95, "w"),
                ("source_db", "PostgreSQL DB", 155, "w"),
                ("code", "Doctor ID", 75, "center"),
                ("name", "Doctor Name", 150, "w"),
                ("dept", "Department", 115, "w"),
                ("spec", "Specialization", 150, "w"),
                ("hours", "Schedule", 125, "center"),
                ("fee", "Fee", 65, "e"),
                ("status", "Status", 82, "center"),
            ],
            height=13,
        )
        self.doc_table.pack(fill="both", expand=True)

        tab_pat = tk.Frame(self.nb, bg=BG_CARD, padx=10, pady=10)
        self.nb.add(tab_pat, text="  Peer Patients  ")
        self.pat_table = DataTable(
            tab_pat,
            columns=[
                ("node", "Home Hospital", 105, "w"),
                ("source_db", "PostgreSQL DB", 155, "w"),
                ("ghid", "Global Health ID", 120, "center"),
                ("name", "Patient Name", 140, "w"),
                ("blood", "Blood", 55, "center"),
                ("gender", "Gender", 65, "center"),
                ("allergies", "Allergies", 120, "w"),
                ("chronic", "Conditions", 145, "w"),
                ("phone", "Phone", 120, "w"),
            ],
            height=13,
        )
        self.pat_table.pack(fill="both", expand=True)

        tab_appt = tk.Frame(self.nb, bg=BG_CARD, padx=10, pady=10)
        self.nb.add(tab_appt, text="  Peer Appointments  ")
        self.appt_table = DataTable(
            tab_appt,
            columns=[
                ("node", "Target Hospital", 105, "w"),
                ("origin", "Booked From", 90, "center"),
                ("source_db", "Source DB", 150, "w"),
                ("code", "Appt Code", 82, "center"),
                ("ghid", "Health ID", 112, "center"),
                ("patient", "Patient", 120, "w"),
                ("doctor", "Doctor", 130, "w"),
                ("slot", "Date / Time", 115, "center"),
                ("status", "Status", 82, "center"),
            ],
            height=13,
        )
        self.appt_table.pack(fill="both", expand=True)

        tab_ref = tk.Frame(self.nb, bg=BG_CARD, padx=10, pady=10)
        self.nb.add(tab_ref, text="  Shared Referrals  ")
        self.ref_table = DataTable(
            tab_ref,
            columns=[
                ("code", "Referral ID", 98, "center"),
                ("from", "From Hospital", 105, "w"),
                ("to", "To Hospital", 105, "w"),
                ("patient", "Patient", 125, "w"),
                ("dept", "Target Dept", 105, "w"),
                ("priority", "Priority", 78, "center"),
                ("diag", "Diagnosis", 200, "w"),
                ("status", "Status", 82, "center"),
            ],
            height=13,
        )
        self.ref_table.pack(fill="both", expand=True)

    def _book_selected_doctor(self) -> None:
        doc = self.doc_table.get_selected_payload()
        if not doc:
            messagebox.showinfo("Select Doctor", "Please select a doctor from the table first.")
            return
        self.on_book_remote(doc)

    def refresh(self) -> None:
        active = self.get_active_node()
        scope = self.scope_var.get()
        search = self.search_var.get().strip()

        for w in self.banner_box.winfo_children():
            w.destroy()

        try:
            health = self.api.get_health()
            docs = self.api.get_doctors(hospital="ALL", search=search, active_node=active, scope=scope)
            pats = self.api.get_patients(hospital="ALL", search=search, active_node=active, scope=scope)
            appts = self.api.get_appointments(hospital="ALL", search=search, active_node=active, scope=scope)
            refs = self.api.get_referrals(hospital="ALL", active_node=active)
        except Exception as exc:
            show_inline_banner(self.banner_box, f"Failed to query hospital network: {exc}", kind="danger").pack(fill="x")
            return

        for w in self.peer_cards.winfo_children():
            w.destroy()
        nodes = [n for n in health.get("nodes", []) if (scope == "all" or n.get("code") != active)]
        for i in range(len(nodes)):
            self.peer_cards.grid_columnconfigure(i, weight=1, uniform="peercards")
        for idx, n in enumerate(nodes):
            code = n.get("code", "")
            accent = HOSPITAL_COLORS.get(code, PRIMARY)
            c = tk.Frame(self.peer_cards, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER)
            c.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 0))
            tk.Frame(c, bg=accent if n.get("online") else "#DC2626", width=5).pack(side="left", fill="y")
            body = tk.Frame(c, bg=BG_CARD)
            body.pack(side="left", fill="both", expand=True, padx=12, pady=9)
            tag = "LOCAL HOME DB" if code == active else "REMOTE PEER DB"
            tk.Label(
                body,
                text=f"{n.get('name', '')}  ({code})   [{tag}]",
                bg=BG_CARD,
                fg=TEXT_PRIMARY,
                font=FONT_BODY_BOLD,
            ).pack(anchor="w")
            status_txt = f"Online • {n.get('latency_ms', 0)} ms" if n.get("online") else "OFFLINE (Unreachable)"
            tk.Label(
                body,
                text=f"Database: {n.get('pg_dbname')}  |  Host: {n.get('pg_host')}:{n.get('pg_port')}  |  {status_txt}",
                bg=BG_CARD,
                fg=TEXT_MUTED,
                font=FONT_TINY,
            ).pack(anchor="w", pady=(2, 0))
            cnt = n.get("counts", {})
            tk.Label(
                body,
                text=f"{cnt.get('doctors', 0)} Doctors   •   {cnt.get('patients', 0)} Patients   •   {cnt.get('appointments', 0)} Appointments   •   {cnt.get('referrals', 0)} Referrals",
                bg=BG_CARD,
                fg=TEXT_SECONDARY,
                font=FONT_SMALL_BOLD,
            ).pack(anchor="w", pady=(4, 0))

        warnings = list(dict.fromkeys(docs.get("warnings", []) + pats.get("warnings", []) + appts.get("warnings", [])))
        if warnings:
            show_inline_banner(self.banner_box, "⚠ Offline nodes skipped: " + " | ".join(warnings), kind="warning").pack(fill="x")

        self.doc_table.set_rows(
            [
                (
                    (
                        f"{d.get('hospital_code')} • {d.get('hospital_name', '')}",
                        d.get("source_db", ""),
                        d.get("doctor_code", ""),
                        d.get("full_name", ""),
                        d.get("department", ""),
                        d.get("specialization", ""),
                        f"{d.get('working_days', '')} {d.get('shift_start', '')}-{d.get('shift_end', '')}",
                        f"{CURRENCY_PREFIX}{float(d.get('consultation_fee', 0)):,.0f}",
                        d.get("status", ""),
                    ),
                    d,
                    f"status_{d.get('status', '')}",
                )
                for d in docs.get("items", [])
            ]
        )

        self.pat_table.set_rows(
            [
                (
                    (
                        f"{p.get('home_hospital')} • {p.get('home_hospital_name', '')}",
                        p.get("source_db", ""),
                        p.get("global_health_id", ""),
                        p.get("full_name", ""),
                        p.get("blood_group", ""),
                        p.get("gender", ""),
                        p.get("allergies", ""),
                        p.get("chronic_conditions", ""),
                        p.get("phone", ""),
                    ),
                    p,
                    None,
                )
                for p in pats.get("items", [])
            ]
        )

        self.appt_table.set_rows(
            [
                (
                    (
                        f"{a.get('hospital_code')} • {a.get('hospital_name', '')}",
                        a.get("origin_hospital", ""),
                        a.get("source_db", ""),
                        a.get("appointment_code", ""),
                        a.get("global_health_id", ""),
                        a.get("patient_name", ""),
                        a.get("doctor_name", ""),
                        f"{a.get('appointment_date', '')} {a.get('appointment_time', '')}",
                        a.get("status", ""),
                    ),
                    a,
                    "cross" if a.get("is_cross_hospital") else f"status_{a.get('status', '')}",
                )
                for a in appts.get("items", [])
            ]
        )

        self.ref_table.set_rows(
            [
                (
                    (
                        r.get("referral_code", ""),
                        f"{r.get('from_hospital')} • {r.get('from_hospital_name', '')}",
                        f"{r.get('to_hospital')} • {r.get('to_hospital_name', '')}",
                        r.get("patient_name", ""),
                        r.get("target_department", ""),
                        r.get("priority", ""),
                        r.get("diagnosis", ""),
                        r.get("status", ""),
                    ),
                    r,
                    f"status_{r.get('priority', '')}" if r.get("priority") == "Emergency" else f"status_{r.get('status', '')}",
                )
                for r in refs.get("items", [])
            ]
        )

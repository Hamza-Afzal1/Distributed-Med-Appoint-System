from __future__ import annotations

import tkinter as tk
from datetime import date, timedelta
from tkinter import messagebox, ttk
from typing import Any, Callable, Dict

from backend.api_client import HospitalApiClient
from backend.config import DEPARTMENTS, HOSPITAL_NODES, NODE_ORDER, REFERRAL_PRIORITIES
from .theme import (
    BG_APP,
    BG_CARD,
    BG_CARD_ALT,
    BORDER,
    DANGER,
    DANGER_LIGHT,
    FONT_BODY_BOLD,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_SUBHEADING,
    FONT_TINY,
    HOSPITAL_COLORS,
    PRIMARY,
    SUCCESS,
    SUCCESS_LIGHT,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from .widgets import Card, DataTable, SectionHeader, center_modal, form_row, make_button, show_inline_banner


class ReferralsView(tk.Frame):
    def __init__(
        self,
        master: tk.Misc,
        api: HospitalApiClient,
        get_active_node: Callable[[], str],
        get_actor: Callable[[], str],
    ) -> None:
        super().__init__(master, bg=BG_APP)
        self.api = api
        self.get_active_node = get_active_node
        self.get_actor = get_actor
        self.dir_var = tk.StringVar(value="all")
        self._build_ui()

    def _build_ui(self) -> None:
        pad = tk.Frame(self, bg=BG_APP)
        pad.pack(fill="both", expand=True, padx=22, pady=18)

        hdr = SectionHeader(
            pad,
            "Inter-Hospital Patient Referrals",
            "Transfer patients seamlessly between Aziz Fatima, Faisal Hospital, and Shaukat Khanum databases",
        )
        hdr.pack(fill="x", pady=(0, 10))
        make_button(hdr.actions, "+ Send New Referral", self._open_send_dialog, variant="primary").pack(side="left", padx=(0, 8))
        make_button(hdr.actions, "↻ Refresh", self.refresh, variant="secondary").pack(side="left")

        fcard = Card(pad, padx=14, pady=10)
        fcard.pack(fill="x", pady=(0, 10))
        r = tk.Frame(fcard.body, bg=BG_CARD)
        r.pack(fill="x")
        tk.Label(r, text="VIEW:", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_TINY).pack(side="left", padx=(0, 10))
        for val, lbl in [
            ("all", "All Network Referrals"),
            ("incoming", "Incoming to Active Hospital"),
            ("outgoing", "Outgoing from Active Hospital"),
        ]:
            tk.Radiobutton(
                r,
                text=lbl,
                variable=self.dir_var,
                value=val,
                command=self.refresh,
                bg=BG_CARD,
                fg=TEXT_PRIMARY,
                selectcolor="#E0F2FE",
                activebackground=BG_CARD,
                font=FONT_SMALL_BOLD,
                cursor="hand2",
            ).pack(side="left", padx=(0, 16))

        self.table = DataTable(
            pad,
            columns=[
                ("code", "Ref ID", 95, "center"),
                ("route", "From → To", 155, "w"),
                ("ghid", "Health ID", 112, "center"),
                ("patient", "Patient", 120, "w"),
                ("dept", "Target Dept", 105, "w"),
                ("prio", "Priority", 78, "center"),
                ("diag", "Diagnosis", 195, "w"),
                ("linked", "Linked Appt", 86, "center"),
                ("status", "Status", 82, "center"),
            ],
            height=15,
        )
        self.table.pack(fill="both", expand=True, pady=(0, 10))

        abar = Card(pad, padx=14, pady=9)
        abar.pack(fill="x")
        ar = tk.Frame(abar.body, bg=BG_CARD)
        ar.pack(fill="x")
        tk.Label(ar, text="Selected Referral Actions:", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(side="left", padx=(0, 10))
        make_button(ar, "✓ Accept & Auto-Book Slot", lambda: self._update_status("Accepted", auto_book=True), variant="success", padx=12, pady=5).pack(side="left", padx=(0, 6))
        make_button(ar, "Accept Only", lambda: self._update_status("Accepted", auto_book=False), variant="outline", padx=10, pady=5).pack(side="left", padx=(0, 6))
        make_button(ar, "★ Mark Completed", lambda: self._update_status("Completed"), variant="secondary", padx=10, pady=5).pack(side="left", padx=(0, 6))
        make_button(ar, "✕ Decline", lambda: self._update_status("Declined"), variant="soft_danger", padx=10, pady=5).pack(side="right")

    def _update_status(self, new_status: str, auto_book: bool = False) -> None:
        item = self.table.get_selected_payload()
        if not item:
            messagebox.showinfo("Select Referral", "Select a referral row first.")
            return
        try:
            res = self.api.update_referral(
                item["to_hospital"],
                item["referral_code"],
                {
                    "status": new_status,
                    "auto_book": auto_book,
                    "appointment_date": (date.today() + timedelta(days=1)).isoformat(),
                },
                actor=self.get_actor(),
            )
            msg = f"Referral {res['referral_code']} updated to {res['status']}."
            if auto_book and res.get("linked_appointment"):
                msg += f"\nAuto-booked appointment {res['linked_appointment']} at {res.get('to_hospital_name', '')}!"
            messagebox.showinfo("Referral Updated", msg)
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _open_send_dialog(self) -> None:
        active = self.get_active_node()
        try:
            pats = self.api.get_patients(hospital="ALL", active_node=active).get("items", [])
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            return
        if not pats:
            return

        win = tk.Toplevel(self)
        win.title("Send Inter-Hospital Referral")
        win.configure(bg=BG_CARD)
        center_modal(win, self, 560, 480)

        body = tk.Frame(win, bg=BG_CARD, padx=24, pady=18)
        body.pack(fill="both", expand=True)
        tk.Label(body, text="Create Inter-Hospital Referral", bg=BG_CARD, fg=TEXT_PRIMARY, font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(body, text=f"Sending from: {active} ({HOSPITAL_NODES[active].name})", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_TINY).pack(anchor="w", pady=(2, 10))

        g = tk.Frame(body, bg=BG_CARD)
        g.pack(fill="x")
        g.grid_columnconfigure(0, weight=1)
        g.grid_columnconfigure(1, weight=1)

        peers = [c for c in NODE_ORDER if c != active]
        to_c = ttk.Combobox(g, values=[f"{c} — {HOSPITAL_NODES[c].name}" for c in peers], state="readonly", style="Med.TCombobox")
        to_c.current(0)
        form_row(g, 0, "RECEIVING HOSPITAL DB *", to_c, 0)

        prio_c = ttk.Combobox(g, values=REFERRAL_PRIORITIES, state="readonly", style="Med.TCombobox")
        prio_c.current(0)
        form_row(g, 0, "PRIORITY", prio_c, 1)

        pat_c = ttk.Combobox(g, values=[f"{p['global_health_id']} — {p['full_name']}" for p in pats], state="readonly", style="Med.TCombobox")
        pat_c.current(0)
        form_row(g, 2, "PATIENT *", pat_c, 0)

        dept_c = ttk.Combobox(g, values=DEPARTMENTS, state="readonly", style="Med.TCombobox")
        dept_c.current(0)
        form_row(g, 2, "TARGET DEPARTMENT *", dept_c, 1)

        tk.Label(body, text="REFERRING DOCTOR", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(anchor="w", pady=(6, 2))
        rdoc_e = ttk.Entry(body, style="Med.TEntry")
        rdoc_e.insert(0, "Attending Physician")
        rdoc_e.pack(fill="x", pady=(0, 8))

        tk.Label(body, text="DIAGNOSIS / REASON FOR REFERRAL *", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(anchor="w", pady=(2, 2))
        diag_e = ttk.Entry(body, style="Med.TEntry")
        diag_e.pack(fill="x", pady=(0, 8))

        tk.Label(body, text="CLINICAL NOTES", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(anchor="w", pady=(2, 2))
        notes_t = tk.Text(body, height=4, font=FONT_SMALL, relief="solid", bd=1)
        notes_t.pack(fill="x", pady=(0, 12))

        def send() -> None:
            pat = pats[pat_c.current()]
            to_h = peers[to_c.current()]
            diag = diag_e.get().strip()
            if not diag:
                messagebox.showwarning("Missing Field", "Please enter a diagnosis.", parent=win)
                return
            try:
                res = self.api.create_referral(
                    {
                        "from_hospital": active,
                        "to_hospital": to_h,
                        "global_health_id": pat["global_health_id"],
                        "patient_name": pat["full_name"],
                        "target_department": dept_c.get(),
                        "priority": prio_c.get(),
                        "referring_doctor": rdoc_e.get().strip() or "Attending Physician",
                        "diagnosis": diag,
                        "clinical_notes": notes_t.get("1.0", "end").strip(),
                    },
                    actor=self.get_actor(),
                )
                messagebox.showinfo(
                    "Referral Sent",
                    f"Dispatched {res['referral_code']} directly to {HOSPITAL_NODES[to_h].name} database!",
                    parent=win,
                )
                win.destroy()
                self.refresh()
            except Exception as exc:
                messagebox.showerror("Error", str(exc), parent=win)

        btns = tk.Frame(body, bg=BG_CARD)
        btns.pack(fill="x")
        make_button(btns, "Cancel", win.destroy, variant="secondary").pack(side="right", padx=(8, 0))
        make_button(btns, "Dispatch Referral", send, variant="primary").pack(side="right")

    def refresh(self) -> None:
        try:
            res = self.api.get_referrals(
                hospital="ALL",
                direction=self.dir_var.get(),
                active_node=self.get_active_node(),
            )
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            return
        self.table.set_rows(
            [
                (
                    (
                        r.get("referral_code", ""),
                        f"{r.get('from_hospital')} ({r.get('from_hospital_name', '')}) → {r.get('to_hospital')}",
                        r.get("global_health_id", ""),
                        r.get("patient_name", ""),
                        r.get("target_department", ""),
                        r.get("priority", ""),
                        r.get("diagnosis", ""),
                        r.get("linked_appointment") or "—",
                        r.get("status", ""),
                    ),
                    r,
                    f"status_{r.get('priority', '')}" if r.get("priority") == "Emergency" and r.get("status") == "Pending" else f"status_{r.get('status', '')}",
                )
                for r in res.get("items", [])
            ]
        )


class ClusterMonitorView(tk.Frame):
    def __init__(
        self,
        master: tk.Misc,
        api: HospitalApiClient,
        get_active_node: Callable[[], str],
    ) -> None:
        super().__init__(master, bg=BG_APP)
        self.api = api
        self.get_active_node = get_active_node
        self._build_ui()

    def _build_ui(self) -> None:
        pad = tk.Frame(self, bg=BG_APP)
        pad.pack(fill="both", expand=True, padx=22, pady=18)

        hdr = SectionHeader(
            pad,
            "Distributed Cluster & Audit Monitor",
            "Monitor all 3 PostgreSQL hospital nodes, test fault tolerance (offline simulation), and inspect cross-DB audit logs",
        )
        hdr.pack(fill="x", pady=(0, 10))
        make_button(hdr.actions, "Re-Check All Nodes", self.refresh, variant="primary").pack(side="left", padx=(0, 8))
        make_button(hdr.actions, "Re-Seed Missing Data", self._reseed, variant="secondary").pack(side="left")

        self.banner_box = tk.Frame(pad, bg=BG_APP)
        self.banner_box.pack(fill="x", pady=(0, 8))

        self.nodes_grid = tk.Frame(pad, bg=BG_APP)
        self.nodes_grid.pack(fill="x", pady=(0, 12))
        for i in range(3):
            self.nodes_grid.grid_columnconfigure(i, weight=1, uniform="clnodes")

        tk.Label(pad, text="FEDERATED CROSS-HOSPITAL AUDIT LOG (ALL 3 NODES)", bg=BG_APP, fg=TEXT_MUTED, font=FONT_TINY).pack(anchor="w", pady=(2, 5))
        self.audit_table = DataTable(
            pad,
            columns=[
                ("time", "Timestamp", 138, "center"),
                ("hosp", "Node", 88, "w"),
                ("peer", "Peer", 62, "center"),
                ("action", "Action", 96, "center"),
                ("entity", "Entity", 92, "center"),
                ("eid", "Record ID", 95, "center"),
                ("actor", "Actor", 85, "center"),
                ("desc", "Description", 320, "w"),
            ],
            height=13,
        )
        self.audit_table.pack(fill="both", expand=True)

    def _toggle_node(self, code: str, make_offline: bool) -> None:
        try:
            self.api.simulate_node(code, make_offline)
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _reseed(self) -> None:
        try:
            self.api.init_cluster(force_seed=True)
            messagebox.showinfo("Initialized", "All online hospital nodes checked and seeded successfully.")
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def refresh(self) -> None:
        for w in self.banner_box.winfo_children():
            w.destroy()
        try:
            health = self.api.get_health()
            logs = self.api.get_audit_logs(hospital="ALL", limit=80, active_node=self.get_active_node())
        except Exception as exc:
            show_inline_banner(self.banner_box, str(exc), kind="danger").pack(fill="x")
            return

        if health.get("fallback_reason"):
            show_inline_banner(self.banner_box, f"Database Mode Info: {health['fallback_reason']}", kind="info").pack(fill="x")

        for w in self.nodes_grid.winfo_children():
            w.destroy()
        for idx, n in enumerate(health.get("nodes", [])):
            code = n.get("code", "")
            online = bool(n.get("online"))
            sim_off = bool(n.get("simulated_offline"))
            accent = HOSPITAL_COLORS.get(code, PRIMARY)

            card = tk.Frame(self.nodes_grid, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER)
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 0))
            tk.Frame(card, bg=accent if online else DANGER, height=4).pack(fill="x")
            body = tk.Frame(card, bg=BG_CARD)
            body.pack(fill="both", expand=True, padx=14, pady=12)

            top = tk.Frame(body, bg=BG_CARD)
            top.pack(fill="x")
            tk.Label(top, text=f"{code} • {n.get('name', '')}", bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_BODY_BOLD).pack(side="left")
            tk.Label(
                top,
                text="ONLINE" if online else "OFFLINE",
                bg=SUCCESS_LIGHT if online else DANGER_LIGHT,
                fg=SUCCESS if online else DANGER,
                font=FONT_TINY,
                padx=7,
                pady=2,
            ).pack(side="right")

            details = [
                f"PostgreSQL DB:  {n.get('pg_dbname')}",
                f"Endpoint:  {n.get('pg_host')}:{n.get('pg_port')}  (user: {n.get('pg_user')})",
                f"Active Engine:  {str(n.get('engine', '')).upper()}  (driver: {n.get('driver')})",
                f"Node API URL:  {n.get('api_url')}",
                f"Health Latency:  {n.get('latency_ms', 0)} ms",
            ]
            for line in details:
                tk.Label(body, text=line, bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_TINY).pack(anchor="w", pady=1)

            cnt = n.get("counts", {})
            stat_bar = tk.Frame(body, bg=BG_CARD_ALT)
            stat_bar.pack(fill="x", pady=(8, 8))
            for lbl, key in [("Doctors", "doctors"), ("Patients", "patients"), ("Appts", "appointments"), ("Refs", "referrals"), ("Logs", "audit_logs")]:
                col = tk.Frame(stat_bar, bg=BG_CARD_ALT)
                col.pack(side="left", expand=True, pady=4)
                tk.Label(col, text=str(cnt.get(key, 0)), bg=BG_CARD_ALT, fg=TEXT_PRIMARY, font=FONT_SMALL_BOLD).pack()
                tk.Label(col, text=lbl, bg=BG_CARD_ALT, fg=TEXT_MUTED, font=("Segoe UI", 7)).pack()

            if online:
                make_button(
                    body,
                    "Simulate Node Offline (Test Fault Tolerance)",
                    lambda c=code: self._toggle_node(c, True),
                    variant="soft_danger",
                    pady=5,
                    font=FONT_TINY,
                ).pack(fill="x")
            elif sim_off:
                make_button(
                    body,
                    "Restore Node Online",
                    lambda c=code: self._toggle_node(c, False),
                    variant="soft_success",
                    pady=5,
                    font=FONT_TINY,
                ).pack(fill="x")
            else:
                tk.Label(body, text=f"Error: {str(n.get('error', ''))[:70]}", bg=BG_CARD, fg=DANGER, font=FONT_TINY, wraplength=280, justify="left").pack(anchor="w")

        self.audit_table.set_rows(
            [
                (
                    (
                        l.get("created_at", ""),
                        f"{l.get('hospital_code')} • {l.get('hospital_name', '')}",
                        l.get("peer_hospital") or "—",
                        l.get("action_type", ""),
                        l.get("entity_type", ""),
                        l.get("entity_id") or "—",
                        l.get("actor", ""),
                        l.get("description", ""),
                    ),
                    l,
                    "cross" if l.get("action_type") in ("CROSS_BOOK", "CROSS_READ") else None,
                )
                for l in logs.get("items", [])
            ]
        )

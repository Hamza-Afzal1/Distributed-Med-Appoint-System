from __future__ import annotations

import tkinter as tk
from datetime import date, timedelta
from tkinter import messagebox, ttk
from typing import Any, Callable, Dict, List, Optional

from backend.api_client import HospitalApiClient
from backend.config import (
    APPOINTMENT_STATUSES,
    BLOOD_GROUPS,
    CURRENCY_PREFIX,
    DEPARTMENTS,
    HOSPITAL_NODES,
    NODE_ORDER,
    TIME_SLOTS,
    VISIT_TYPES,
)
from .theme import (
    BG_APP,
    BG_CARD,
    BORDER,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_SUBHEADING,
    FONT_TINY,
    PRIMARY,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from .widgets import Card, DataTable, SectionHeader, center_modal, form_row, make_button, show_inline_banner


def open_book_appointment_dialog(
    parent: tk.Misc,
    api: HospitalApiClient,
    active_node: str,
    actor: str,
    on_saved: Callable[[], None],
    preset_doctor: Optional[Dict[str, Any]] = None,
    preset_patient: Optional[Dict[str, Any]] = None,
) -> None:
    try:
        pats = api.get_patients(hospital="ALL", active_node=active_node).get("items", [])
        all_docs = api.get_doctors(hospital="ALL", active_node=active_node).get("items", [])
    except Exception as exc:
        messagebox.showerror("Error", f"Could not load patients/doctors:\n{exc}", parent=parent)
        return

    if not pats or not all_docs:
        messagebox.showwarning("Unavailable", "No online patients or doctors found across the network.", parent=parent)
        return

    win = tk.Toplevel(parent)
    win.title("Book Medical Appointment (Local or Cross-Hospital)")
    win.configure(bg=BG_CARD)
    center_modal(win, parent, 600, 560)

    body = tk.Frame(win, bg=BG_CARD, padx=24, pady=18)
    body.pack(fill="both", expand=True)

    tk.Label(body, text="Book Appointment", bg=BG_CARD, fg=TEXT_PRIMARY, font=("Segoe UI", 15, "bold")).pack(anchor="w")
    tk.Label(
        body,
        text=f"Origin Terminal: {active_node} ({HOSPITAL_NODES[active_node].short_name})  •  You can book into ANY of the 3 hospital DBs.",
        bg=BG_CARD,
        fg=TEXT_SECONDARY,
        font=FONT_TINY,
    ).pack(anchor="w", pady=(2, 10))

    grid = tk.Frame(body, bg=BG_CARD)
    grid.pack(fill="x")
    grid.grid_columnconfigure(0, weight=1)
    grid.grid_columnconfigure(1, weight=1)

    h_labels = [f"{c} — {HOSPITAL_NODES[c].name}" for c in NODE_ORDER]
    target_var = tk.StringVar()
    target_combo = ttk.Combobox(grid, textvariable=target_var, values=h_labels, state="readonly", style="Med.TCombobox")
    initial_h = preset_doctor["hospital_code"] if preset_doctor else active_node
    target_combo.current(NODE_ORDER.index(initial_h))
    form_row(grid, 0, "TARGET HOSPITAL (Slot DB)", target_combo, 0)

    visit_combo = ttk.Combobox(grid, values=VISIT_TYPES, state="readonly", style="Med.TCombobox")
    visit_combo.current(0)
    form_row(grid, 0, "VISIT TYPE", visit_combo, 1)

    cross_lbl = tk.Label(body, text="", bg="#FFFBEB", fg="#92400E", font=FONT_TINY, padx=10, pady=4)
    cross_lbl.pack(fill="x", pady=(0, 8))

    grid2 = tk.Frame(body, bg=BG_CARD)
    grid2.pack(fill="x")
    grid2.grid_columnconfigure(0, weight=1)
    grid2.grid_columnconfigure(1, weight=1)

    pat_labels = [f"{p['global_health_id']} — {p['full_name']} ({p['home_hospital']})" for p in pats]
    pat_combo = ttk.Combobox(grid2, values=pat_labels, state="normal", style="Med.TCombobox")
    pat_idx = 0
    if preset_patient:
        for i, p in enumerate(pats):
            if p["global_health_id"] == preset_patient.get("global_health_id"):
                pat_idx = i
                break
    pat_combo.current(pat_idx)
    form_row(grid2, 0, "PATIENT (Select or Type New Name)", pat_combo, 0)

    doc_combo = ttk.Combobox(grid2, values=[], state="readonly", style="Med.TCombobox")
    form_row(grid2, 0, "DOCTOR AT TARGET HOSPITAL", doc_combo, 1)

    filtered_docs: List[Dict[str, Any]] = []

    def update_doctors(_e=None) -> None:
        tcode = NODE_ORDER[target_combo.current()]
        if tcode != active_node:
            cross_lbl.configure(
                text=f"⇄ CROSS-HOSPITAL BOOKING: Writing directly from {active_node} into {tcode} ({HOSPITAL_NODES[tcode].pg_dbname})",
                bg="#FFFBEB",
                fg="#92400E",
            )
        else:
            cross_lbl.configure(
                text=f"● LOCAL BOOKING: Writing to {active_node} ({HOSPITAL_NODES[active_node].pg_dbname})",
                bg="#E0F2FE",
                fg="#075985",
            )
        filtered_docs.clear()
        filtered_docs.extend([d for d in all_docs if d["hospital_code"] == tcode])
        d_labels = [f"{d['doctor_code']} — {d['full_name']} ({d['department']}, {CURRENCY_PREFIX}{float(d['consultation_fee']):,.0f})" for d in filtered_docs]
        doc_combo.configure(values=d_labels)
        if d_labels:
            sel_i = 0
            if preset_doctor:
                for i, d in enumerate(filtered_docs):
                    if d["doctor_code"] == preset_doctor.get("doctor_code"):
                        sel_i = i
                        break
            doc_combo.current(sel_i)
            refresh_slots()

    date_entry = ttk.Entry(grid2, style="Med.TEntry")
    date_entry.insert(0, (date.today() + timedelta(days=1)).isoformat())
    form_row(grid2, 2, "APPOINTMENT DATE (YYYY-MM-DD)", date_entry, 0)

    time_combo = ttk.Combobox(grid2, values=TIME_SLOTS, state="readonly", style="Med.TCombobox")
    time_combo.set("10:00")
    form_row(grid2, 2, "TIME SLOT (Live Availability)", time_combo, 1)

    def refresh_slots(_e=None) -> None:
        if not filtered_docs or doc_combo.current() < 0:
            return
        tcode = NODE_ORDER[target_combo.current()]
        doc = filtered_docs[doc_combo.current()]
        dt_str = date_entry.get().strip()
        try:
            res = api.get_doctor_slots(tcode, doc["doctor_code"], dt_str)
            slot_items = res.get("slots", [])
            labels = [
                f"{s['time']}  (Open)" if s["available"] else f"{s['time']}  [BOOKED]"
                for s in slot_items
            ]
            time_combo.configure(values=labels)
            first_open = next((i for i, s in enumerate(slot_items) if s["available"]), 0)
            if labels:
                time_combo.current(first_open)
        except Exception:
            time_combo.configure(values=TIME_SLOTS)

    target_combo.bind("<<ComboboxSelected>>", update_doctors)
    doc_combo.bind("<<ComboboxSelected>>", refresh_slots)
    date_entry.bind("<FocusOut>", refresh_slots)
    date_entry.bind("<Return>", refresh_slots)
    update_doctors()

    tk.Label(body, text="REASON FOR VISIT", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(anchor="w", pady=(6, 2))
    reason_entry = ttk.Entry(body, style="Med.TEntry")
    reason_entry.pack(fill="x", pady=(0, 8))

    tk.Label(body, text="CLINICAL NOTES (Optional)", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(anchor="w", pady=(2, 2))
    notes_txt = tk.Text(body, height=4, font=FONT_SMALL, relief="solid", bd=1, highlightthickness=0)
    notes_txt.pack(fill="x", pady=(0, 14))

    def save() -> None:
        if not filtered_docs:
            messagebox.showwarning("No Doctors", "No doctors available at target hospital.", parent=win)
            return
        tcode = NODE_ORDER[target_combo.current()]
        raw_pat = pat_combo.get().strip()
        if not raw_pat:
            messagebox.showwarning("Missing Field", "Please select an existing patient or enter a new patient name.", parent=win)
            return
        if raw_pat in pat_labels:
            pat = pats[pat_labels.index(raw_pat)]
            ghid = pat["global_health_id"]
            pat_name = pat["full_name"]
        else:
            ghid = ""
            pat_name = raw_pat
        doc = filtered_docs[doc_combo.current()]
        reason = reason_entry.get().strip()
        if not reason:
            messagebox.showwarning("Missing Field", "Please enter a reason for the appointment.", parent=win)
            return
        try:
            res = api.create_appointment(
                {
                    "hospital_code": tcode,
                    "origin_hospital": active_node,
                    "global_health_id": ghid,
                    "patient_name": pat_name,
                    "doctor_code": doc["doctor_code"],
                    "appointment_date": date_entry.get().strip(),
                    "appointment_time": time_combo.get().strip().split()[0],
                    "visit_type": visit_combo.get(),
                    "status": "Scheduled",
                    "reason": reason,
                    "notes": notes_txt.get("1.0", "end").strip(),
                },
                actor=actor,
            )
            messagebox.showinfo(
                "Appointment Booked",
                f"Created {res['appointment_code']} at {HOSPITAL_NODES[tcode].name}.\n"
                f"Patient: {res['patient_name']} ({res['global_health_id']})\n"
                f"Doctor: {doc['full_name']}\n"
                f"Slot: {res['appointment_date']} {res['appointment_time']}",
                parent=win,
            )
            win.destroy()
            try:
                on_saved(tcode)  # type: ignore[call-arg]
            except TypeError:
                on_saved()
        except Exception as exc:
            messagebox.showerror("Booking Failed", str(exc), parent=win)

    btns = tk.Frame(body, bg=BG_CARD)
    btns.pack(fill="x")
    make_button(btns, "Cancel", win.destroy, variant="secondary").pack(side="right", padx=(8, 0))
    make_button(btns, "Confirm & Book Appointment", save, variant="primary").pack(side="right")


class AppointmentsView(tk.Frame):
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

        self._last_node = get_active_node()
        self.hosp_var = tk.StringVar(value=self._last_node)
        self.status_var = tk.StringVar(value="ALL")
        self.date_var = tk.StringVar()
        self.search_var = tk.StringVar()
        self._build_ui()

    def _build_ui(self) -> None:
        pad = tk.Frame(self, bg=BG_APP)
        pad.pack(fill="both", expand=True, padx=22, pady=18)

        hdr = SectionHeader(
            pad,
            "Appointments Management",
            "Schedule local or cross-hospital appointments, prevent slot conflicts, and manage visit statuses",
        )
        hdr.pack(fill="x", pady=(0, 10))
        make_button(
            hdr.actions,
            "+ Book New Appointment",
            lambda: open_book_appointment_dialog(self, self.api, self.get_active_node(), self.get_actor(), self._on_booked),
            variant="primary",
        ).pack(side="left", padx=(0, 8))
        make_button(hdr.actions, "↻ Refresh", self.refresh, variant="secondary").pack(side="left")

        self.banner_box = tk.Frame(pad, bg=BG_APP)
        self.banner_box.pack(fill="x", pady=(0, 6))

        fcard = Card(pad, padx=14, pady=10)
        fcard.pack(fill="x", pady=(0, 10))
        r = tk.Frame(fcard.body, bg=BG_CARD)
        r.pack(fill="x")

        tk.Label(r, text="Hospital:", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(side="left")
        hc = ttk.Combobox(r, textvariable=self.hosp_var, values=["ALL", "H1", "H2", "H3"], state="readonly", width=7, style="Med.TCombobox")
        hc.pack(side="left", padx=(5, 12))
        hc.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        tk.Label(r, text="Status:", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(side="left")
        sc = ttk.Combobox(r, textvariable=self.status_var, values=["ALL"] + APPOINTMENT_STATUSES, state="readonly", width=12, style="Med.TCombobox")
        sc.pack(side="left", padx=(5, 12))
        sc.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        tk.Label(r, text="Date:", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(side="left")
        de = ttk.Entry(r, textvariable=self.date_var, width=12, style="Med.TEntry")
        de.pack(side="left", padx=(5, 12))

        tk.Label(r, text="Search:", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(side="left")
        se = ttk.Entry(r, textvariable=self.search_var, width=22, style="Med.TEntry")
        se.pack(side="left", padx=(5, 8))
        se.bind("<Return>", lambda _e: self.refresh())

        make_button(r, "Apply", self.refresh, variant="primary", padx=10, pady=4).pack(side="left", padx=(0, 6))
        make_button(r, "Clear", self._clear_filters, variant="secondary", padx=10, pady=4).pack(side="left")

        self.table = DataTable(
            pad,
            columns=[
                ("code", "Appt ID", 84, "center"),
                ("route", "Hospital Route", 118, "w"),
                ("ghid", "Health ID", 112, "center"),
                ("patient", "Patient", 125, "w"),
                ("doctor", "Doctor", 130, "w"),
                ("dept", "Department", 105, "w"),
                ("date", "Date", 88, "center"),
                ("time", "Time", 60, "center"),
                ("type", "Type", 85, "center"),
                ("fee", "Fee", 58, "e"),
                ("status", "Status", 86, "center"),
            ],
            height=15,
            on_double_click=self._edit_selected,
        )
        self.table.pack(fill="both", expand=True, pady=(0, 10))

        abar = Card(pad, padx=14, pady=9)
        abar.pack(fill="x")
        ar = tk.Frame(abar.body, bg=BG_CARD)
        ar.pack(fill="x")
        tk.Label(ar, text="Selected Appointment Actions:", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(side="left", padx=(0, 10))
        make_button(ar, "✓ Confirm", lambda: self._set_status("Confirmed"), variant="soft_success", padx=10, pady=4).pack(side="left", padx=(0, 6))
        make_button(ar, "★ Complete", lambda: self._set_status("Completed"), variant="outline", padx=10, pady=4).pack(side="left", padx=(0, 6))
        make_button(ar, "✕ Cancel", lambda: self._set_status("Cancelled"), variant="soft_warning", padx=10, pady=4).pack(side="left", padx=(0, 6))
        make_button(ar, "✎ Edit / Reschedule", self._edit_selected, variant="secondary", padx=10, pady=4).pack(side="left", padx=(0, 6))
        make_button(ar, "🗑 Delete", self._delete_selected, variant="soft_danger", padx=10, pady=4).pack(side="right")

    def _on_booked(self, target_hospital: Optional[str] = None) -> None:
        if target_hospital and self.hosp_var.get() not in ("ALL", target_hospital):
            self.hosp_var.set(target_hospital)
        self.refresh()

    def _clear_filters(self) -> None:
        self.hosp_var.set(self.get_active_node())
        self.status_var.set("ALL")
        self.date_var.set("")
        self.search_var.set("")
        self.refresh()

    def _set_status(self, new_status: str) -> None:
        item = self.table.get_selected_payload()
        if not item:
            messagebox.showinfo("Select Appointment", "Select an appointment row first.")
            return
        try:
            self.api.update_appointment(
                item["hospital_code"],
                item["appointment_code"],
                {"status": new_status},
                actor=self.get_actor(),
            )
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Update Failed", str(exc))

    def _delete_selected(self) -> None:
        item = self.table.get_selected_payload()
        if not item:
            messagebox.showinfo("Select Appointment", "Select an appointment row first.")
            return
        if not messagebox.askyesno("Confirm Delete", f"Permanently delete {item['appointment_code']} from {item['hospital_code']}?"):
            return
        try:
            self.api.delete_appointment(item["hospital_code"], item["appointment_code"], actor=self.get_actor())
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Delete Failed", str(exc))

    def _edit_selected(self) -> None:
        item = self.table.get_selected_payload()
        if not item:
            messagebox.showinfo("Select Appointment", "Select an appointment row first.")
            return
        win = tk.Toplevel(self)
        win.title(f"Edit / Reschedule {item['appointment_code']}")
        win.configure(bg=BG_CARD)
        center_modal(win, self, 480, 410)

        body = tk.Frame(win, bg=BG_CARD, padx=22, pady=18)
        body.pack(fill="both", expand=True)
        tk.Label(body, text=f"{item['appointment_code']}  •  {item['patient_name']}", bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_SUBHEADING).pack(anchor="w")
        tk.Label(body, text=f"Doctor: {item['doctor_name']}  |  Hospital: {item['hospital_code']} ({item.get('source_db', '')})", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_TINY).pack(anchor="w", pady=(2, 12))

        grid = tk.Frame(body, bg=BG_CARD)
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1)
        grid.grid_columnconfigure(1, weight=1)

        de = ttk.Entry(grid, style="Med.TEntry")
        de.insert(0, item.get("appointment_date", ""))
        form_row(grid, 0, "DATE (YYYY-MM-DD)", de, 0)

        tc = ttk.Combobox(grid, values=TIME_SLOTS, state="readonly", style="Med.TCombobox")
        tc.set(item.get("appointment_time", "10:00"))
        form_row(grid, 0, "TIME", tc, 1)

        sc = ttk.Combobox(grid, values=APPOINTMENT_STATUSES, state="readonly", style="Med.TCombobox")
        sc.set(item.get("status", "Scheduled"))
        form_row(grid, 2, "STATUS", sc, 0)

        vc = ttk.Combobox(grid, values=VISIT_TYPES, state="readonly", style="Med.TCombobox")
        vc.set(item.get("visit_type", "Consultation"))
        form_row(grid, 2, "VISIT TYPE", vc, 1)

        tk.Label(body, text="NOTES", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(anchor="w", pady=(6, 2))
        nt = tk.Text(body, height=5, font=FONT_SMALL, relief="solid", bd=1)
        nt.insert("1.0", item.get("notes", ""))
        nt.pack(fill="x", pady=(0, 14))

        def save() -> None:
            try:
                self.api.update_appointment(
                    item["hospital_code"],
                    item["appointment_code"],
                    {
                        "appointment_date": de.get().strip(),
                        "appointment_time": tc.get(),
                        "status": sc.get(),
                        "visit_type": vc.get(),
                        "notes": nt.get("1.0", "end").strip(),
                    },
                    actor=self.get_actor(),
                )
                win.destroy()
                self.refresh()
            except Exception as exc:
                messagebox.showerror("Error", str(exc), parent=win)

        btns = tk.Frame(body, bg=BG_CARD)
        btns.pack(fill="x")
        make_button(btns, "Cancel", win.destroy, variant="secondary").pack(side="right", padx=(8, 0))
        make_button(btns, "Save Changes", save, variant="primary").pack(side="right")

    def refresh(self) -> None:
        current_node = self.get_active_node()
        if current_node != self._last_node:
            self._last_node = current_node
            self.hosp_var.set(current_node)
        for w in self.banner_box.winfo_children():
            w.destroy()
        try:
            res = self.api.get_appointments(
                hospital=self.hosp_var.get(),
                status=self.status_var.get(),
                date_filter=self.date_var.get().strip(),
                search=self.search_var.get().strip(),
                active_node=self.get_active_node(),
            )
        except Exception as exc:
            show_inline_banner(self.banner_box, str(exc), kind="danger").pack(fill="x")
            return

        if res.get("warnings"):
            show_inline_banner(self.banner_box, "⚠ Offline nodes: " + " | ".join(res["warnings"]), kind="warning").pack(fill="x")

        rows = []
        for a in res.get("items", []):
            if a.get("is_cross_hospital"):
                route = f"⇄ {a.get('origin_hospital')} → {a.get('hospital_code')} ({a.get('hospital_name', '')})"
                tag = "cross"
            else:
                route = f"{a.get('hospital_code')} • {a.get('hospital_name', '')}"
                tag = f"status_{a.get('status', '')}"
            rows.append(
                (
                    (
                        a.get("appointment_code", ""),
                        route,
                        a.get("global_health_id", ""),
                        a.get("patient_name", ""),
                        a.get("doctor_name", ""),
                        a.get("department", ""),
                        a.get("appointment_date", ""),
                        a.get("appointment_time", ""),
                        a.get("visit_type", ""),
                        f"{CURRENCY_PREFIX}{float(a.get('fee', 0)):,.0f}",
                        a.get("status", ""),
                    ),
                    a,
                    tag,
                )
            )
        self.table.set_rows(rows)


class PatientsView(tk.Frame):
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
        self.hosp_var = tk.StringVar(value="ALL")
        self.search_var = tk.StringVar()
        self._build_ui()

    def _build_ui(self) -> None:
        pad = tk.Frame(self, bg=BG_APP)
        pad.pack(fill="both", expand=True, padx=22, pady=18)

        hdr = SectionHeader(
            pad,
            "Federated Patient Directory",
            "Global Health IDs (GHID) allow patients registered at one hospital to be seen seamlessly at all 3 hospitals",
        )
        hdr.pack(fill="x", pady=(0, 10))
        make_button(hdr.actions, "+ Register Patient", self._open_add_dialog, variant="primary").pack(side="left", padx=(0, 8))
        make_button(hdr.actions, "↻ Refresh", self.refresh, variant="secondary").pack(side="left")

        fcard = Card(pad, padx=14, pady=10)
        fcard.pack(fill="x", pady=(0, 10))
        r = tk.Frame(fcard.body, bg=BG_CARD)
        r.pack(fill="x")
        tk.Label(r, text="Home Hospital:", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(side="left")
        hc = ttk.Combobox(r, textvariable=self.hosp_var, values=["ALL", "H1", "H2", "H3"], state="readonly", width=7, style="Med.TCombobox")
        hc.pack(side="left", padx=(5, 14))
        hc.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        tk.Label(r, text="Search (Name / GHID / Phone):", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(side="left")
        se = ttk.Entry(r, textvariable=self.search_var, width=28, style="Med.TEntry")
        se.pack(side="left", padx=(6, 8))
        se.bind("<Return>", lambda _e: self.refresh())
        make_button(r, "Search", self.refresh, variant="primary", padx=10, pady=4).pack(side="left")

        self.table = DataTable(
            pad,
            columns=[
                ("ghid", "Global Health ID", 122, "center"),
                ("name", "Full Name", 145, "w"),
                ("home", "Home Hospital", 112, "w"),
                ("dob", "DOB", 88, "center"),
                ("gender", "Gender", 65, "center"),
                ("blood", "Blood", 52, "center"),
                ("allergies", "Allergies", 118, "w"),
                ("chronic", "Conditions", 148, "w"),
                ("phone", "Phone", 125, "w"),
            ],
            height=15,
            on_double_click=self._view_history,
        )
        self.table.pack(fill="both", expand=True, pady=(0, 10))

        abar = Card(pad, padx=14, pady=9)
        abar.pack(fill="x")
        ar = tk.Frame(abar.body, bg=BG_CARD)
        ar.pack(fill="x")
        make_button(ar, "View Cross-Hospital Medical History", self._view_history, variant="outline", padx=12, pady=5).pack(side="left", padx=(0, 8))
        make_button(ar, "+ Book Appointment for Patient", self._book_for_selected, variant="primary", padx=12, pady=5).pack(side="left")

    def _book_for_selected(self) -> None:
        pat = self.table.get_selected_payload()
        if not pat:
            messagebox.showinfo("Select Patient", "Please select a patient first.")
            return
        open_book_appointment_dialog(self, self.api, self.get_active_node(), self.get_actor(), self.refresh, preset_patient=pat)

    def _view_history(self) -> None:
        pat = self.table.get_selected_payload()
        if not pat:
            messagebox.showinfo("Select Patient", "Please select a patient row first.")
            return
        try:
            hist = self.api.get_patient_history(pat["global_health_id"], active_node=self.get_active_node())
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            return

        win = tk.Toplevel(self)
        win.title(f"Federated History — {pat['full_name']} ({pat['global_health_id']})")
        win.configure(bg=BG_APP)
        center_modal(win, self, 860, 560)

        pad = tk.Frame(win, bg=BG_APP, padx=18, pady=14)
        pad.pack(fill="both", expand=True)

        info_card = Card(pad, padx=16, pady=10)
        info_card.pack(fill="x", pady=(0, 10))
        p = hist["patient"]
        tk.Label(info_card.body, text=f"{p['full_name']}  •  {p['global_health_id']}", bg=BG_CARD, fg=TEXT_PRIMARY, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(
            info_card.body,
            text=f"Home DB: {p['home_hospital']} ({p.get('home_hospital_name', '')})  |  DOB: {p['date_of_birth']}  |  Blood: {p['blood_group']}  |  Allergies: {p['allergies']}  |  Conditions: {p['chronic_conditions']}",
            bg=BG_CARD,
            fg=TEXT_SECONDARY,
            font=FONT_SMALL,
        ).pack(anchor="w", pady=(3, 0))

        tk.Label(pad, text=f"APPOINTMENTS ACROSS ALL 3 HOSPITALS ({len(hist['appointments'])})", bg=BG_APP, fg=TEXT_MUTED, font=FONT_TINY).pack(anchor="w", pady=(2, 4))
        atab = DataTable(
            pad,
            columns=[
                ("code", "Appt ID", 82, "center"),
                ("hosp", "Hospital", 110, "w"),
                ("origin", "From", 65, "center"),
                ("doc", "Doctor", 130, "w"),
                ("dept", "Dept", 100, "w"),
                ("slot", "Date / Time", 115, "center"),
                ("reason", "Reason", 170, "w"),
                ("status", "Status", 82, "center"),
            ],
            height=7,
        )
        atab.pack(fill="both", expand=True, pady=(0, 10))
        atab.set_rows(
            [
                (
                    (
                        a["appointment_code"], f"{a['hospital_code']} • {a.get('hospital_name', '')}",
                        a["origin_hospital"], a["doctor_name"], a["department"],
                        f"{a['appointment_date']} {a['appointment_time']}", a["reason"], a["status"],
                    ),
                    a,
                    "cross" if a.get("is_cross_hospital") else f"status_{a.get('status', '')}",
                )
                for a in hist["appointments"]
            ]
        )

        tk.Label(pad, text=f"INTER-HOSPITAL REFERRALS ({len(hist['referrals'])})", bg=BG_APP, fg=TEXT_MUTED, font=FONT_TINY).pack(anchor="w", pady=(2, 4))
        rtab = DataTable(
            pad,
            columns=[
                ("code", "Ref ID", 95, "center"),
                ("route", "Route", 115, "center"),
                ("dept", "Target Dept", 105, "w"),
                ("prio", "Priority", 80, "center"),
                ("diag", "Diagnosis", 230, "w"),
                ("status", "Status", 85, "center"),
            ],
            height=4,
        )
        rtab.pack(fill="x", pady=(0, 8))
        rtab.set_rows(
            [
                ((r["referral_code"], f"{r['from_hospital']} → {r['to_hospital']}", r["target_department"], r["priority"], r["diagnosis"], r["status"]), r, f"status_{r['status']}")
                for r in hist["referrals"]
            ]
        )
        make_button(pad, "Close", win.destroy, variant="secondary").pack(anchor="e")

    def _open_add_dialog(self) -> None:
        win = tk.Toplevel(self)
        win.title("Register New Patient (Global Health ID)")
        win.configure(bg=BG_CARD)
        center_modal(win, self, 560, 500)

        body = tk.Frame(win, bg=BG_CARD, padx=24, pady=18)
        body.pack(fill="both", expand=True)
        tk.Label(body, text="Register Patient", bg=BG_CARD, fg=TEXT_PRIMARY, font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(body, text="A unique Global Health ID (GHID) will be assigned automatically.", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_TINY).pack(anchor="w", pady=(2, 10))

        g = tk.Frame(body, bg=BG_CARD)
        g.pack(fill="x")
        g.grid_columnconfigure(0, weight=1)
        g.grid_columnconfigure(1, weight=1)

        hc = ttk.Combobox(g, values=[f"{c} — {HOSPITAL_NODES[c].short_name}" for c in NODE_ORDER], state="readonly", style="Med.TCombobox")
        hc.current(NODE_ORDER.index(self.get_active_node()))
        form_row(g, 0, "HOME HOSPITAL DB", hc, 0)

        name_e = ttk.Entry(g, style="Med.TEntry")
        form_row(g, 0, "FULL NAME *", name_e, 1)

        dob_e = ttk.Entry(g, style="Med.TEntry")
        dob_e.insert(0, "1990-01-15")
        form_row(g, 2, "DATE OF BIRTH (YYYY-MM-DD) *", dob_e, 0)

        gen_c = ttk.Combobox(g, values=["Female", "Male", "Other"], state="readonly", style="Med.TCombobox")
        gen_c.current(0)
        form_row(g, 2, "GENDER", gen_c, 1)

        blood_c = ttk.Combobox(g, values=BLOOD_GROUPS, state="readonly", style="Med.TCombobox")
        blood_c.set("O+")
        form_row(g, 4, "BLOOD GROUP", blood_c, 0)

        phone_e = ttk.Entry(g, style="Med.TEntry")
        form_row(g, 4, "PHONE *", phone_e, 1)

        email_e = ttk.Entry(g, style="Med.TEntry")
        form_row(g, 6, "EMAIL", email_e, 0)

        allergy_e = ttk.Entry(g, style="Med.TEntry")
        allergy_e.insert(0, "None")
        form_row(g, 6, "ALLERGIES", allergy_e, 1)

        cond_e = ttk.Entry(g, style="Med.TEntry")
        cond_e.insert(0, "None")
        form_row(g, 8, "CHRONIC CONDITIONS", cond_e, 0)

        em_e = ttk.Entry(g, style="Med.TEntry")
        form_row(g, 8, "EMERGENCY CONTACT", em_e, 1)

        def save() -> None:
            try:
                res = self.api.create_patient(
                    {
                        "home_hospital": NODE_ORDER[hc.current()],
                        "full_name": name_e.get().strip(),
                        "date_of_birth": dob_e.get().strip(),
                        "gender": gen_c.get(),
                        "blood_group": blood_c.get(),
                        "phone": phone_e.get().strip(),
                        "email": email_e.get().strip(),
                        "allergies": allergy_e.get().strip() or "None",
                        "chronic_conditions": cond_e.get().strip() or "None",
                        "emergency_contact": em_e.get().strip(),
                    },
                    actor=self.get_actor(),
                )
                messagebox.showinfo(
                    "Registered",
                    f"Patient {res['full_name']} registered!\nGlobal Health ID: {res['global_health_id']}\nStored on: {res['home_hospital']} ({res.get('source_db', '')})",
                    parent=win,
                )
                win.destroy()
                self.refresh()
            except Exception as exc:
                messagebox.showerror("Error", str(exc), parent=win)

        btns = tk.Frame(body, bg=BG_CARD)
        btns.pack(fill="x", pady=(14, 0))
        make_button(btns, "Cancel", win.destroy, variant="secondary").pack(side="right", padx=(8, 0))
        make_button(btns, "Register Patient", save, variant="primary").pack(side="right")

    def refresh(self) -> None:
        try:
            res = self.api.get_patients(
                hospital=self.hosp_var.get(),
                search=self.search_var.get().strip(),
                active_node=self.get_active_node(),
            )
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            return
        self.table.set_rows(
            [
                (
                    (
                        p.get("global_health_id", ""),
                        p.get("full_name", ""),
                        f"{p.get('home_hospital')} • {p.get('home_hospital_name', '')}",
                        p.get("date_of_birth", ""),
                        p.get("gender", ""),
                        p.get("blood_group", ""),
                        p.get("allergies", ""),
                        p.get("chronic_conditions", ""),
                        p.get("phone", ""),
                    ),
                    p,
                    None,
                )
                for p in res.get("items", [])
            ]
        )


class DoctorsView(tk.Frame):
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
        self.hosp_var = tk.StringVar(value="ALL")
        self.dept_var = tk.StringVar(value="ALL")
        self.search_var = tk.StringVar()
        self._build_ui()

    def _build_ui(self) -> None:
        pad = tk.Frame(self, bg=BG_APP)
        pad.pack(fill="both", expand=True, padx=22, pady=18)

        hdr = SectionHeader(
            pad,
            "Doctors Directory (All 3 Hospitals)",
            "View specialists, schedules, rooms, consultation fees, and availability across the hospital network",
        )
        hdr.pack(fill="x", pady=(0, 10))
        make_button(hdr.actions, "+ Add Doctor", self._open_add_dialog, variant="primary").pack(side="left", padx=(0, 8))
        make_button(hdr.actions, "↻ Refresh", self.refresh, variant="secondary").pack(side="left")

        fcard = Card(pad, padx=14, pady=10)
        fcard.pack(fill="x", pady=(0, 10))
        r = tk.Frame(fcard.body, bg=BG_CARD)
        r.pack(fill="x")

        tk.Label(r, text="Hospital:", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(side="left")
        hc = ttk.Combobox(r, textvariable=self.hosp_var, values=["ALL", "H1", "H2", "H3"], state="readonly", width=7, style="Med.TCombobox")
        hc.pack(side="left", padx=(5, 12))
        hc.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        tk.Label(r, text="Department:", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(side="left")
        dc = ttk.Combobox(r, textvariable=self.dept_var, values=["ALL"] + DEPARTMENTS, state="readonly", width=16, style="Med.TCombobox")
        dc.pack(side="left", padx=(5, 12))
        dc.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        tk.Label(r, text="Search:", bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).pack(side="left")
        se = ttk.Entry(r, textvariable=self.search_var, width=22, style="Med.TEntry")
        se.pack(side="left", padx=(5, 8))
        se.bind("<Return>", lambda _e: self.refresh())
        make_button(r, "Apply", self.refresh, variant="primary", padx=10, pady=4).pack(side="left")

        self.table = DataTable(
            pad,
            columns=[
                ("code", "Doctor ID", 75, "center"),
                ("hosp", "Hospital", 110, "w"),
                ("name", "Doctor Name", 150, "w"),
                ("dept", "Department", 112, "w"),
                ("spec", "Specialization", 148, "w"),
                ("qual", "Qual", 78, "center"),
                ("days", "Schedule", 125, "center"),
                ("room", "Room", 60, "center"),
                ("fee", "Fee", 58, "e"),
                ("status", "Status", 82, "center"),
            ],
            height=15,
            on_double_click=self._book_with_selected,
        )
        self.table.pack(fill="both", expand=True, pady=(0, 10))

        abar = Card(pad, padx=14, pady=9)
        abar.pack(fill="x")
        ar = tk.Frame(abar.body, bg=BG_CARD)
        ar.pack(fill="x")
        make_button(ar, "+ Book Appointment with Selected Doctor", self._book_with_selected, variant="primary", padx=12, pady=5).pack(side="left", padx=(0, 8))
        make_button(ar, "Set Available", lambda: self._set_status("Available"), variant="soft_success", padx=10, pady=5).pack(side="left", padx=(0, 6))
        make_button(ar, "Set On Leave", lambda: self._set_status("On Leave"), variant="secondary", padx=10, pady=5).pack(side="left")

    def _book_with_selected(self) -> None:
        doc = self.table.get_selected_payload()
        if not doc:
            messagebox.showinfo("Select Doctor", "Select a doctor row first.")
            return
        open_book_appointment_dialog(self, self.api, self.get_active_node(), self.get_actor(), self.refresh, preset_doctor=doc)

    def _set_status(self, new_status: str) -> None:
        doc = self.table.get_selected_payload()
        if not doc:
            messagebox.showinfo("Select Doctor", "Select a doctor row first.")
            return
        try:
            self.api.update_doctor(doc["hospital_code"], doc["doctor_code"], {"status": new_status}, actor=self.get_actor())
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _open_add_dialog(self) -> None:
        win = tk.Toplevel(self)
        win.title("Add Doctor to Hospital Node")
        win.configure(bg=BG_CARD)
        center_modal(win, self, 540, 460)

        body = tk.Frame(win, bg=BG_CARD, padx=24, pady=18)
        body.pack(fill="both", expand=True)
        tk.Label(body, text="Add Specialist / Doctor", bg=BG_CARD, fg=TEXT_PRIMARY, font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 10))

        g = tk.Frame(body, bg=BG_CARD)
        g.pack(fill="x")
        g.grid_columnconfigure(0, weight=1)
        g.grid_columnconfigure(1, weight=1)

        hc = ttk.Combobox(g, values=[f"{c} — {HOSPITAL_NODES[c].short_name}" for c in NODE_ORDER], state="readonly", style="Med.TCombobox")
        hc.current(NODE_ORDER.index(self.get_active_node()))
        form_row(g, 0, "HOSPITAL NODE DB", hc, 0)

        name_e = ttk.Entry(g, style="Med.TEntry")
        form_row(g, 0, "FULL NAME *", name_e, 1)

        dc = ttk.Combobox(g, values=DEPARTMENTS, state="readonly", style="Med.TCombobox")
        dc.current(0)
        form_row(g, 2, "DEPARTMENT *", dc, 0)

        spec_e = ttk.Entry(g, style="Med.TEntry")
        form_row(g, 2, "SPECIALIZATION", spec_e, 1)

        qual_e = ttk.Entry(g, style="Med.TEntry")
        qual_e.insert(0, "MD")
        form_row(g, 4, "QUALIFICATION", qual_e, 0)

        fee_e = ttk.Entry(g, style="Med.TEntry")
        fee_e.insert(0, "2500")
        form_row(g, 4, "CONSULTATION FEE (PKR)", fee_e, 1)

        days_e = ttk.Entry(g, style="Med.TEntry")
        days_e.insert(0, "Mon-Fri")
        form_row(g, 6, "WORKING DAYS", days_e, 0)

        room_e = ttk.Entry(g, style="Med.TEntry")
        room_e.insert(0, "A-101")
        form_row(g, 6, "ROOM NO.", room_e, 1)

        def save() -> None:
            try:
                self.api.create_doctor(
                    {
                        "hospital_code": NODE_ORDER[hc.current()],
                        "full_name": name_e.get().strip(),
                        "department": dc.get(),
                        "specialization": spec_e.get().strip() or dc.get(),
                        "qualification": qual_e.get().strip() or "MD",
                        "consultation_fee": float(fee_e.get().strip() or "100"),
                        "working_days": days_e.get().strip() or "Mon-Fri",
                        "room_no": room_e.get().strip(),
                    },
                    actor=self.get_actor(),
                )
                win.destroy()
                self.refresh()
            except Exception as exc:
                messagebox.showerror("Error", str(exc), parent=win)

        btns = tk.Frame(body, bg=BG_CARD)
        btns.pack(fill="x", pady=(14, 0))
        make_button(btns, "Cancel", win.destroy, variant="secondary").pack(side="right", padx=(8, 0))
        make_button(btns, "Add Doctor", save, variant="primary").pack(side="right")

    def refresh(self) -> None:
        try:
            res = self.api.get_doctors(
                hospital=self.hosp_var.get(),
                department=self.dept_var.get(),
                search=self.search_var.get().strip(),
                active_node=self.get_active_node(),
            )
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            return
        self.table.set_rows(
            [
                (
                    (
                        d.get("doctor_code", ""),
                        f"{d.get('hospital_code')} • {d.get('hospital_name', '')}",
                        d.get("full_name", ""),
                        d.get("department", ""),
                        d.get("specialization", ""),
                        d.get("qualification", ""),
                        f"{d.get('working_days', '')} {d.get('shift_start', '')}-{d.get('shift_end', '')}",
                        d.get("room_no", ""),
                        f"{CURRENCY_PREFIX}{float(d.get('consultation_fee', 0)):,.0f}",
                        d.get("status", ""),
                    ),
                    d,
                    f"status_{d.get('status', '')}",
                )
                for d in res.get("items", [])
            ]
        )

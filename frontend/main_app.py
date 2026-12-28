from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import ttk
from typing import Any, Dict, Optional

from backend.api_client import HospitalApiClient
from backend.config import HOSPITAL_NODES, NODE_ORDER
from .login_window import LoginWindow
from .theme import (
    BG_APP,
    BG_CARD,
    BORDER,
    DANGER,
    FONT_BODY_BOLD,
    FONT_SMALL_BOLD,
    FONT_TINY,
    HOSPITAL_COLORS,
    PRIMARY,
    SIDEBAR_BG,
    SIDEBAR_HOVER,
    SIDEBAR_MUTED,
    SIDEBAR_SURFACE,
    SIDEBAR_TEXT,
    SIDEBAR_TEXT_BRIGHT,
    SUCCESS,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    apply_theme,
)
from .views_clinical import AppointmentsView, DoctorsView, PatientsView, open_book_appointment_dialog
from .views_dashboard import DashboardView
from .views_network import NetworkExplorerView
from .views_referrals_cluster import ClusterMonitorView, ReferralsView
from .widgets import ToastManager, make_button, run_async


class MedNetApp(tk.Tk):
    def __init__(self, api: HospitalApiClient) -> None:
        super().__init__()
        self.api = api
        self.title("MedNet — Aziz Fatima | Faisal Hospital | Shaukat Khanum")
        self.geometry("1380x840")
        self.minsize(1140, 700)
        self.configure(bg=BG_APP)
        apply_theme(self)

        self.toast = ToastManager(self)
        self.meta: Dict[str, Any] = {}
        try:
            self.meta = self.api.get_meta()
        except Exception as exc:
            self.toast.show(f"Backend not ready yet: {exc}", kind="warning", duration_ms=5000)

        self.current_user: Optional[Dict[str, Any]] = None
        self.active_node: str = "H1"
        self.current_page: str = "dashboard"
        self.nav_buttons: Dict[str, tk.Button] = {}
        self.nav_bars: Dict[str, tk.Frame] = {}
        self.views: Dict[str, tk.Frame] = {}
        self.node_dot_labels: Dict[str, tk.Label] = {}
        self.status_text_var = tk.StringVar(value="Ready")
        self.sync_time_var = tk.StringVar(value="Not synced yet")

        self._container = tk.Frame(self, bg=BG_APP)
        self._container.pack(fill="both", expand=True)

        self.show_login()

    def _clear_container(self) -> None:
        self.toast.dismiss()
        for w in self._container.winfo_children():
            w.destroy()
        self.nav_buttons.clear()
        self.nav_bars.clear()
        self.views.clear()
        self.node_dot_labels.clear()

    def show_login(self) -> None:
        self.current_user = None
        self._clear_container()
        login = LoginWindow(self._container, self.api, self.meta, on_success=self._on_login_success)
        login.pack(fill="both", expand=True)

    def _on_login_success(self, user: Dict[str, Any], node_code: str) -> None:
        self.current_user = user
        self.active_node = node_code
        self.api.set_target_for_hospital(node_code)
        self._build_shell()
        self.navigate("dashboard")
        self.toast.show(f"Signed in to {HOSPITAL_NODES[node_code].name} as {user.get('full_name', '')}", kind="success")

    def _get_active_node(self) -> str:
        return self.active_node

    def _get_actor(self) -> str:
        return self.current_user.get("username", "staff") if self.current_user else "staff"

    def _notify(self, msg: str, kind: str = "success") -> None:
        self.toast.show(msg, kind=kind)

    def _build_shell(self) -> None:
        self._clear_container()

        sidebar = tk.Frame(self._container, bg=SIDEBAR_BG, width=258)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=SIDEBAR_BG)
        brand.pack(fill="x", padx=18, pady=(20, 14))
        bc = tk.Canvas(brand, width=32, height=32, bg=SIDEBAR_BG, highlightthickness=0)
        bc.pack(side="left")
        bc.create_rectangle(1, 1, 31, 31, fill=PRIMARY, outline="")
        bc.create_rectangle(13, 7, 19, 25, fill="#FFFFFF", outline="")
        bc.create_rectangle(7, 13, 25, 19, fill="#FFFFFF", outline="")
        btxt = tk.Frame(brand, bg=SIDEBAR_BG)
        btxt.pack(side="left", padx=(10, 0))
        tk.Label(btxt, text="MedNet", bg=SIDEBAR_BG, fg="#FFFFFF", font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(btxt, text="3-Hospital Grid", bg=SIDEBAR_BG, fg=SIDEBAR_MUTED, font=FONT_TINY).pack(anchor="w")

        sw = tk.Frame(sidebar, bg=SIDEBAR_SURFACE, highlightthickness=1, highlightbackground="#1E2D4A")
        sw.pack(fill="x", padx=14, pady=(0, 14))
        sw_in = tk.Frame(sw, bg=SIDEBAR_SURFACE)
        sw_in.pack(fill="x", padx=10, pady=8)
        tk.Label(sw_in, text="SWITCH HOSPITAL TERMINAL", bg=SIDEBAR_SURFACE, fg="#94A3B8", font=("Segoe UI", 7, "bold")).pack(anchor="w")
        self.node_switcher = ttk.Combobox(
            sw_in,
            values=[f"{c} — {HOSPITAL_NODES[c].short_name}" for c in NODE_ORDER],
            state="readonly",
            style="Med.TCombobox",
        )
        self.node_switcher.current(NODE_ORDER.index(self.active_node))
        self.node_switcher.pack(fill="x", pady=(4, 0))
        self.node_switcher.bind("<<ComboboxSelected>>", self._on_switch_node)

        tk.Label(sidebar, text="NAVIGATION", bg=SIDEBAR_BG, fg=SIDEBAR_MUTED, font=("Segoe UI", 7, "bold")).pack(
            anchor="w", padx=18, pady=(4, 4)
        )
        nav_items = [
            ("dashboard", "▤   Dashboard"),
            ("network", "⇄   Other Hospitals Data"),
            ("appointments", "◷   Appointments"),
            ("patients", "☺   Patients Directory"),
            ("doctors", "✚   Doctors Directory"),
            ("referrals", "↗   Inter-Hospital Referrals"),
            ("cluster", "⚙   Cluster & Audit Monitor"),
        ]
        for key, label in nav_items:
            row = tk.Frame(sidebar, bg=SIDEBAR_BG)
            row.pack(fill="x", padx=8, pady=1)
            bar = tk.Frame(row, bg=SIDEBAR_BG, width=4)
            bar.pack(side="left", fill="y")
            btn = tk.Button(
                row, text=label, anchor="w", bg=SIDEBAR_BG, fg=SIDEBAR_TEXT,
                activebackground=SIDEBAR_HOVER, activeforeground=SIDEBAR_TEXT_BRIGHT,
                relief="flat", bd=0, padx=14, pady=10, cursor="hand2",
                font=FONT_SMALL_BOLD, command=lambda k=key: self.navigate(k),
            )
            btn.pack(side="left", fill="x", expand=True)
            btn.bind("<Enter>", lambda _e, k=key: self._on_nav_hover(k, True))
            btn.bind("<Leave>", lambda _e, k=key: self._on_nav_hover(k, False))
            self.nav_buttons[key] = btn
            self.nav_bars[key] = bar

        bottom = tk.Frame(sidebar, bg=SIDEBAR_BG)
        bottom.pack(side="bottom", fill="x", padx=14, pady=14)
        tk.Frame(bottom, bg="#1E2D4A", height=1).pack(fill="x", pady=(0, 10))
        tk.Label(bottom, text="HOSPITAL DATABASE NODES", bg=SIDEBAR_BG, fg=SIDEBAR_MUTED, font=("Segoe UI", 7, "bold")).pack(anchor="w", pady=(0, 4))
        for code in NODE_ORDER:
            row = tk.Frame(bottom, bg=SIDEBAR_BG)
            row.pack(fill="x", pady=1)
            dot = tk.Label(row, text="●", bg=SIDEBAR_BG, fg=SUCCESS, font=FONT_TINY)
            dot.pack(side="left")
            tk.Label(row, text=f" {code}  {HOSPITAL_NODES[code].short_name}", bg=SIDEBAR_BG, fg=SIDEBAR_TEXT, font=FONT_TINY).pack(side="left")
            self.node_dot_labels[code] = dot

        engine = (self.meta.get("db_engine") or "sqlite").upper()
        tk.Label(
            bottom,
            text=f"ENGINE: {engine}",
            bg=SIDEBAR_SURFACE,
            fg="#38BDF8" if engine == "POSTGRESQL" else "#FBBF24",
            font=("Segoe UI", 7, "bold"),
            pady=4,
        ).pack(fill="x", pady=(10, 8))
        make_button(bottom, "Sign Out", self.show_login, variant="secondary", pady=5, font=FONT_TINY).pack(fill="x")

        right = tk.Frame(self._container, bg=BG_APP)
        right.pack(side="left", fill="both", expand=True)

        topbar = tk.Frame(right, bg=BG_CARD, height=58, highlightthickness=1, highlightbackground=BORDER)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        self.topbar_hosp_badge = tk.Label(
            topbar, text="", bg=HOSPITAL_COLORS[self.active_node], fg="#FFFFFF",
            font=FONT_SMALL_BOLD, padx=12, pady=4,
        )
        self.topbar_hosp_badge.pack(side="left", padx=(20, 10))
        self.topbar_title = tk.Label(topbar, text="", bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_BODY_BOLD)
        self.topbar_title.pack(side="left")

        make_button(
            topbar, "Logout", self.show_login, variant="soft_danger", padx=12, pady=5, font=FONT_TINY
        ).pack(side="right", padx=(0, 20))

        user_box = tk.Frame(topbar, bg=BG_CARD)
        user_box.pack(side="right", padx=(0, 12))
        uname = self.current_user.get("full_name", "Staff") if self.current_user else "Staff"
        urole = (self.current_user.get("role", "admin") if self.current_user else "").replace("_", " ").title()
        tk.Label(user_box, text=uname, bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_SMALL_BOLD).pack(anchor="e")
        tk.Label(user_box, text=f"{urole}  •  API: {self.api.base_url}", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 7)).pack(anchor="e")

        self.view_host = tk.Frame(right, bg=BG_APP)
        self.view_host.pack(fill="both", expand=True)

        sbar = tk.Frame(right, bg="#FFFFFF", height=26, highlightthickness=1, highlightbackground=BORDER)
        sbar.pack(fill="x", side="bottom")
        sbar.pack_propagate(False)
        tk.Label(sbar, textvariable=self.status_text_var, bg="#FFFFFF", fg=TEXT_SECONDARY, font=("Segoe UI", 8)).pack(side="left", padx=14)
        tk.Label(sbar, textvariable=self.sync_time_var, bg="#FFFFFF", fg=TEXT_MUTED, font=("Segoe UI", 8)).pack(side="right", padx=14)

        self.views["dashboard"] = DashboardView(
            self.view_host,
            on_navigate=self.navigate,
            on_book_quick=lambda: open_book_appointment_dialog(
                self, self.api, self.active_node, self._get_actor(), self._after_mutation
            ),
            on_refresh=self.refresh_current,
            on_explore_hospital=self._explore_specific_hospital,
        )
        self.views["network"] = NetworkExplorerView(
            self.view_host,
            api=self.api,
            get_active_node=self._get_active_node,
            on_book_remote=lambda doc: open_book_appointment_dialog(
                self, self.api, self.active_node, self._get_actor(), self._after_mutation, preset_doctor=doc
            ),
        )
        self.views["appointments"] = AppointmentsView(self.view_host, self.api, self._get_active_node, self._get_actor)
        self.views["patients"] = PatientsView(self.view_host, self.api, self._get_active_node, self._get_actor)
        self.views["doctors"] = DoctorsView(self.view_host, self.api, self._get_active_node, self._get_actor)
        self.views["referrals"] = ReferralsView(self.view_host, self.api, self._get_active_node, self._get_actor)
        self.views["cluster"] = ClusterMonitorView(self.view_host, self.api, self._get_active_node)

        self._update_topbar()

    def _after_mutation(self) -> None:
        self.refresh_current()
        self.toast.show("Saved successfully and synced across hospital nodes.", kind="success")

    def _explore_specific_hospital(self, node_code: str) -> None:
        net_view = self.views.get("network")
        if net_view and hasattr(net_view, "scope_var"):
            net_view.scope_var.set("all" if node_code == self.active_node else "peers")
        self.navigate("network")
        self.toast.show(f"Viewing data for {HOSPITAL_NODES[node_code].name}", kind="info")

    def _on_nav_hover(self, key: str, entering: bool) -> None:
        if key == self.current_page:
            return
        self.nav_buttons[key].configure(bg=SIDEBAR_HOVER if entering else SIDEBAR_BG)

    def _update_topbar(self) -> None:
        cfg = HOSPITAL_NODES[self.active_node]
        self.topbar_hosp_badge.configure(text=f"NODE {cfg.code}", bg=HOSPITAL_COLORS[cfg.code])
        self.topbar_title.configure(text=f"{cfg.name}  —  {cfg.city}   (DB: {cfg.pg_dbname})")

    def _on_switch_node(self, _e=None) -> None:
        self.active_node = NODE_ORDER[self.node_switcher.current()]
        self.api.set_target_for_hospital(self.active_node)
        self._update_topbar()
        self.navigate(self.current_page)
        self.toast.show(f"Switched active terminal to {HOSPITAL_NODES[self.active_node].name}", kind="info")

    def _update_sidebar_dots(self, cluster: Dict[str, Any]) -> None:
        online = 0
        nodes = cluster.get("nodes", [])
        for n in nodes:
            code = n.get("code", "")
            lbl = self.node_dot_labels.get(code)
            is_on = bool(n.get("online"))
            if is_on:
                online += 1
            if lbl:
                lbl.configure(fg=SUCCESS if is_on else DANGER)
        if nodes:
            self.status_text_var.set(f"● {online}/{len(nodes)} hospital nodes online  •  Active: {HOSPITAL_NODES[self.active_node].name}")

    def navigate(self, page_key: str) -> None:
        if page_key not in self.views:
            return
        self.current_page = page_key
        accent = HOSPITAL_COLORS.get(self.active_node, PRIMARY)
        for k, btn in self.nav_buttons.items():
            if k == page_key:
                btn.configure(bg=SIDEBAR_HOVER, fg=SIDEBAR_TEXT_BRIGHT)
                self.nav_bars[k].configure(bg=accent)
            else:
                btn.configure(bg=SIDEBAR_BG, fg=SIDEBAR_TEXT)
                self.nav_bars[k].configure(bg=SIDEBAR_BG)

        for k, view in self.views.items():
            if k == page_key:
                view.pack(fill="both", expand=True)
            else:
                view.pack_forget()
        self.refresh_current()

    def refresh_current(self) -> None:
        if not self.current_user:
            return
        self.status_text_var.set(f"Syncing {self.current_page} data...")
        if self.current_page == "dashboard":
            active = self.active_node

            def _fetch():
                return self.api.get_dashboard(active_node=active)

            def _done(data: Dict[str, Any]) -> None:
                self.views["dashboard"].render(data, active)
                self._update_sidebar_dots(data.get("cluster", {}))
                self.sync_time_var.set(f"Last synced: {datetime.now().strftime('%H:%M:%S')}")

            def _err(exc: Exception) -> None:
                self.status_text_var.set(f"Error: {exc}")
                self.toast.show(f"Failed to load dashboard: {exc}", kind="error")

            run_async(self, _fetch, _done, _err)
        else:
            try:
                view = self.views[self.current_page]
                if hasattr(view, "refresh"):
                    view.refresh()
                self.sync_time_var.set(f"Last synced: {datetime.now().strftime('%H:%M:%S')}")
            except Exception as exc:
                self.toast.show(f"Failed to refresh view: {exc}", kind="error")

            run_async(
                self,
                self.api.get_health,
                lambda cluster: self._update_sidebar_dots(cluster),
                None,
            )

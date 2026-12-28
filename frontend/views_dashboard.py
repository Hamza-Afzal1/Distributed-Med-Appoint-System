from __future__ import annotations

import tkinter as tk
from datetime import datetime
from typing import Any, Callable, Dict

from backend.config import CURRENCY_PREFIX, HOSPITAL_NODES
from .charts import DepartmentBarChart, HospitalBarChart, StatusDonutChart, TrendLineChart
from .theme import (
    BG_APP,
    BG_CARD,
    BG_CARD_ALT,
    BORDER,
    DANGER,
    DANGER_LIGHT,
    EMERALD,
    EMERALD_LIGHT,
    FONT_BODY_BOLD,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_SUBHEADING,
    FONT_TINY,
    HOSPITAL_BG_COLORS,
    HOSPITAL_COLORS,
    PRIMARY,
    PRIMARY_LIGHT,
    SHADOW,
    SUCCESS,
    SUCCESS_LIGHT,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    VIOLET,
    VIOLET_LIGHT,
    WARNING,
)
from .widgets import Card, DataTable, KpiCard, ScrollableFrame, make_button, show_inline_banner


class DashboardView(tk.Frame):
    def __init__(
        self,
        master: tk.Misc,
        on_navigate: Callable[[str], None],
        on_book_quick: Callable[[], None],
        on_refresh: Callable[[], None],
        on_explore_hospital: Callable[[str], None],
    ) -> None:
        super().__init__(master, bg=BG_APP)
        self.on_navigate = on_navigate
        self.on_book_quick = on_book_quick
        self.on_refresh = on_refresh
        self.on_explore_hospital = on_explore_hospital

        self.scroll = ScrollableFrame(self, bg=BG_APP)
        self.scroll.pack(fill="both", expand=True)
        self.content = self.scroll.inner
        self._build_ui()

    def _build_ui(self) -> None:
        pad = tk.Frame(self.content, bg=BG_APP)
        pad.pack(fill="both", expand=True, padx=22, pady=18)

        self.hero = tk.Frame(pad, bg="#0F172A", highlightthickness=0)
        self.hero.pack(fill="x", pady=(0, 12))
        self.hero_stripe = tk.Frame(self.hero, bg=PRIMARY, height=3)
        self.hero_stripe.pack(fill="x")
        h_in = tk.Frame(self.hero, bg="#0F172A")
        h_in.pack(fill="x", padx=22, pady=16)

        h_left = tk.Frame(h_in, bg="#0F172A")
        h_left.pack(side="left", fill="x", expand=True)
        self.hero_title = tk.Label(
            h_left, text="MedNet Distributed Command Center", bg="#0F172A", fg="#FFFFFF", font=("Segoe UI", 17, "bold")
        )
        self.hero_title.pack(anchor="w")
        self.hero_sub = tk.Label(
            h_left,
            text="Live overview across Aziz Fatima Hospital, Faisal Hospital & Shaukat Khanum Hospital",
            bg="#0F172A", fg="#94A3B8", font=FONT_SMALL,
        )
        self.hero_sub.pack(anchor="w", pady=(3, 0))

        h_right = tk.Frame(h_in, bg="#0F172A")
        h_right.pack(side="right")
        make_button(h_right, "+ Book Appointment", self.on_book_quick, variant="primary", padx=14, pady=8).pack(side="left", padx=(0, 8))
        make_button(h_right, "Explore Peer DBs", lambda: self.on_navigate("network"), variant="secondary", padx=12, pady=8).pack(side="left", padx=(0, 8))
        make_button(h_right, "↻ Refresh", self.on_refresh, variant="secondary", padx=12, pady=8).pack(side="left")

        self.banner_box = tk.Frame(pad, bg=BG_APP)
        self.banner_box.pack(fill="x", pady=(0, 8))

        kpi_row = tk.Frame(pad, bg=BG_APP)
        kpi_row.pack(fill="x", pady=(0, 14))
        for i in range(5):
            kpi_row.grid_columnconfigure(i, weight=1, uniform="kpi")

        self.kpi_total = KpiCard(kpi_row, "Total Appointments", "0", "All 3 hospital DBs", PRIMARY, PRIMARY_LIGHT, "▤")
        self.kpi_today = KpiCard(kpi_row, "Today's Visits", "0", "Scheduled today", EMERALD, EMERALD_LIGHT, "◷")
        self.kpi_cross = KpiCard(kpi_row, "Cross-Hospital", "0", "Booked across nodes", WARNING, "#FEF3C7", "⇄")
        self.kpi_patdoc = KpiCard(kpi_row, "Patients / Doctors", "0 / 0", "Federated directory", VIOLET, VIOLET_LIGHT, "✚")
        self.kpi_refs = KpiCard(kpi_row, "Pending Referrals", "0", "Awaiting acceptance", "#E11D48", "#FFE4E6", "↗")

        for idx, card in enumerate([self.kpi_total, self.kpi_today, self.kpi_cross, self.kpi_patdoc, self.kpi_refs]):
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 10, 0))

        tk.Label(pad, text="CONNECTED HOSPITAL DATABASE NODES", bg=BG_APP, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(
            anchor="w", pady=(0, 6)
        )
        self.nodes_row = tk.Frame(pad, bg=BG_APP)
        self.nodes_row.pack(fill="x", pady=(0, 14))
        for i in range(3):
            self.nodes_row.grid_columnconfigure(i, weight=1, uniform="nodes")

        c1 = tk.Frame(pad, bg=BG_APP)
        c1.pack(fill="x", pady=(0, 14))
        c1.grid_columnconfigure(0, weight=3, uniform="ch1")
        c1.grid_columnconfigure(1, weight=2, uniform="ch1")

        bar_card = Card(c1, padx=16, pady=12)
        bar_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(bar_card.body, text="Appointments by Hospital Node", bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_SUBHEADING).pack(anchor="w")
        tk.Label(bar_card.body, text="Hover over any bar for exact breakdown across the 3 databases", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_TINY).pack(anchor="w", pady=(0, 6))
        self.hospital_chart = HospitalBarChart(bar_card.body, height=230)
        self.hospital_chart.pack(fill="both", expand=True)

        donut_card = Card(c1, padx=16, pady=12)
        donut_card.grid(row=0, column=1, sticky="nsew")
        tk.Label(donut_card.body, text="Appointment Status Mix", bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_SUBHEADING).pack(anchor="w")
        tk.Label(donut_card.body, text="Combined status ratio across the network", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_TINY).pack(anchor="w", pady=(0, 6))
        self.status_chart = StatusDonutChart(donut_card.body, height=230)
        self.status_chart.pack(fill="both", expand=True)

        c2 = tk.Frame(pad, bg=BG_APP)
        c2.pack(fill="x", pady=(0, 14))
        c2.grid_columnconfigure(0, weight=1, uniform="ch2")
        c2.grid_columnconfigure(1, weight=1, uniform="ch2")

        trend_card = Card(c2, padx=16, pady=12)
        trend_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(trend_card.body, text="7-Day Appointment Trend", bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_SUBHEADING).pack(anchor="w")
        tk.Label(trend_card.body, text="Hover over any node to view daily count", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_TINY).pack(anchor="w", pady=(0, 6))
        self.trend_chart = TrendLineChart(trend_card.body, height=190)
        self.trend_chart.pack(fill="both", expand=True)

        dept_card = Card(c2, padx=16, pady=12)
        dept_card.grid(row=0, column=1, sticky="nsew")
        tk.Label(dept_card.body, text="Top Medical Departments", bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_SUBHEADING).pack(anchor="w")
        tk.Label(dept_card.body, text="Highest demand specialties across all 3 hospitals", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_TINY).pack(anchor="w", pady=(0, 6))
        self.dept_chart = DepartmentBarChart(dept_card.body, height=190)
        self.dept_chart.pack(fill="both", expand=True)

        bottom = tk.Frame(pad, bg=BG_APP)
        bottom.pack(fill="x", pady=(0, 10))
        bottom.grid_columnconfigure(0, weight=3, uniform="bot")
        bottom.grid_columnconfigure(1, weight=2, uniform="bot")

        up_card = Card(bottom, padx=14, pady=12)
        up_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        up_hdr = tk.Frame(up_card.body, bg=BG_CARD)
        up_hdr.pack(fill="x", pady=(0, 8))
        tk.Label(up_hdr, text="Upcoming Network Appointments", bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_SUBHEADING).pack(side="left")
        make_button(up_hdr, "View All →", lambda: self.on_navigate("appointments"), variant="outline", padx=9, pady=3, font=FONT_TINY).pack(side="right")

        self.upcoming_table = DataTable(
            up_card.body,
            columns=[
                ("code", "Appt ID", 84, "center"),
                ("hosp", "Hospital", 118, "w"),
                ("patient", "Patient", 125, "w"),
                ("doctor", "Doctor", 132, "w"),
                ("slot", "Date / Time", 115, "center"),
                ("status", "Status", 86, "center"),
            ],
            height=7,
        )
        self.upcoming_table.pack(fill="both", expand=True)

        act_card = Card(bottom, padx=14, pady=12)
        act_card.grid(row=0, column=1, sticky="nsew")
        act_hdr = tk.Frame(act_card.body, bg=BG_CARD)
        act_hdr.pack(fill="x", pady=(0, 8))
        tk.Label(act_hdr, text="Cross-Hospital Activity Feed", bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_SUBHEADING).pack(side="left")
        make_button(act_hdr, "Monitor →", lambda: self.on_navigate("cluster"), variant="outline", padx=9, pady=3, font=FONT_TINY).pack(side="right")

        self.activity_box = tk.Frame(act_card.body, bg=BG_CARD)
        self.activity_box.pack(fill="both", expand=True)

    def render(self, data: Dict[str, Any], active_node: str) -> None:
        cfg = HOSPITAL_NODES[active_node]
        self.hero_stripe.configure(bg=HOSPITAL_COLORS[active_node])
        self.hero_title.configure(text=f"{cfg.name} — Network Dashboard")
        self.hero_sub.configure(
            text=f"{cfg.city}  •  Active Node {cfg.code}  •  Connected to Aziz Fatima, Faisal Hospital & Shaukat Khanum"
        )

        for w in self.banner_box.winfo_children():
            w.destroy()
        cluster = data.get("cluster", {})
        if cluster.get("engine") == "sqlite":
            show_inline_banner(
                self.banner_box,
                "Running in 3-Node SQLite Mode (hospital_aziz_fatima.db, hospital_faisal.db, hospital_shaukat_khanum.db). "
                "Start PostgreSQL or 'docker-compose up -d' + 'python db/setup_postgresql.py --setup-fdw --docker-network' for live PostgreSQL.",
                kind="info",
            ).pack(fill="x", pady=(0, 6))
        warnings = data.get("warnings") or []
        if warnings:
            show_inline_banner(
                self.banner_box,
                "Partial Network Degradation — " + " | ".join(warnings),
                kind="warning",
            ).pack(fill="x", pady=(0, 6))

        k = data.get("kpis", {})
        self.kpi_total.update_data(
            str(k.get("total_appointments", 0)),
            f"{k.get('local_appointments', 0)} local  •  {CURRENCY_PREFIX}{k.get('total_revenue', 0):,.0f}",
        )
        self.kpi_today.update_data(
            str(k.get("today_appointments", 0)),
            f"{k.get('online_nodes', 0)}/{k.get('total_nodes', 3)} hospital nodes online",
        )
        self.kpi_cross.update_data(str(k.get("cross_hospital_appointments", 0)), "Shared remote bookings")
        self.kpi_patdoc.update_data(
            f"{k.get('total_patients', 0)} / {k.get('total_doctors', 0)}",
            f"{k.get('available_doctors', 0)} doctors available now",
        )
        self.kpi_refs.update_data(
            str(k.get("pending_referrals", 0)),
            f"{k.get('total_referrals', 0)} total referrals",
        )

        for w in self.nodes_row.winfo_children():
            w.destroy()
        for idx, node in enumerate(cluster.get("nodes", [])):
            code = node.get("code", "H1")
            online = bool(node.get("online"))
            is_active = code == active_node
            accent = HOSPITAL_COLORS.get(code, PRIMARY)
            accent_bg = HOSPITAL_BG_COLORS.get(code, PRIMARY_LIGHT)

            card = tk.Frame(
                self.nodes_row,
                bg=BG_CARD,
                highlightthickness=2 if is_active else 1,
                highlightbackground=accent if is_active else BORDER,
            )
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 10, 0))
            tk.Frame(card, bg=accent if online else DANGER, height=4).pack(fill="x")

            inner = tk.Frame(card, bg=BG_CARD)
            inner.pack(fill="both", expand=True, padx=14, pady=11)

            top = tk.Frame(inner, bg=BG_CARD)
            top.pack(fill="x")
            tk.Label(top, text=node.get("name", ""), bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_BODY_BOLD).pack(side="left")

            pill_bg = SUCCESS_LIGHT if online else DANGER_LIGHT
            pill_fg = SUCCESS if online else DANGER
            pill_txt = f"● ONLINE ({node.get('latency_ms', 0)}ms)" if online else "● OFFLINE"
            tk.Label(top, text=pill_txt, bg=pill_bg, fg=pill_fg, font=FONT_TINY, padx=7, pady=2).pack(side="right")

            sub_row = tk.Frame(inner, bg=BG_CARD)
            sub_row.pack(fill="x", pady=(3, 8))
            tag_txt = f"NODE {code}  •  ACTIVE" if is_active else f"NODE {code}  •  {node.get('city', '').upper()}"
            tk.Label(sub_row, text=tag_txt, bg=accent_bg, fg=accent, font=("Segoe UI", 7, "bold"), padx=6, pady=1).pack(side="left")
            tk.Label(sub_row, text=f"  {node.get('pg_dbname', '')}  (:{node.get('pg_port', '')})", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_TINY).pack(side="left")

            cnt = node.get("counts", {})
            stats = tk.Frame(inner, bg=BG_CARD_ALT)
            stats.pack(fill="x", pady=(0, 8))
            for lbl, val in [
                ("Doctors", cnt.get("doctors", 0)),
                ("Patients", cnt.get("patients", 0)),
                ("Appts", cnt.get("appointments", 0)),
                ("Referrals", cnt.get("referrals", 0)),
            ]:
                col = tk.Frame(stats, bg=BG_CARD_ALT)
                col.pack(side="left", expand=True, fill="x", pady=5)
                tk.Label(col, text=str(val), bg=BG_CARD_ALT, fg=TEXT_PRIMARY, font=FONT_SMALL_BOLD).pack()
                tk.Label(col, text=lbl, bg=BG_CARD_ALT, fg=TEXT_MUTED, font=FONT_TINY).pack()

            make_button(
                inner,
                f"View {node.get('short_name', code)} Data →",
                lambda c=code: self.on_explore_hospital(c),
                variant="outline" if not is_active else "secondary",
                pady=4,
                font=FONT_TINY,
            ).pack(fill="x")
            tk.Frame(card, bg=SHADOW, height=2).pack(fill="x", side="bottom")

        charts = data.get("charts", {})
        self.hospital_chart.set_data(charts.get("by_hospital", []))
        self.status_chart.set_data(charts.get("by_status", {}))
        self.trend_chart.set_data(charts.get("trend_7d", []))
        self.dept_chart.set_data(charts.get("by_department", []))

        rows = []
        for a in data.get("upcoming_appointments", []):
            hosp_txt = a.get("hospital_name", a.get("hospital_code", ""))
            if a.get("is_cross_hospital"):
                hosp_txt = f"⇄ {a.get('origin_hospital')}→{a.get('hospital_code')}"
            tag = "cross" if a.get("is_cross_hospital") else f"status_{a.get('status', '')}"
            rows.append(
                (
                    (
                        a.get("appointment_code", ""),
                        hosp_txt,
                        a.get("patient_name", ""),
                        a.get("doctor_name", ""),
                        f"{a.get('appointment_date', '')} {a.get('appointment_time', '')}",
                        a.get("status", ""),
                    ),
                    a,
                    tag,
                )
            )
        self.upcoming_table.set_rows(rows)

        for w in self.activity_box.winfo_children():
            w.destroy()
        acts = data.get("recent_activity", [])
        if not acts:
            tk.Label(self.activity_box, text="No recent activity logged.", bg=BG_CARD, fg=TEXT_MUTED, font=FONT_SMALL).pack(pady=16)
        else:
            for item in acts[:6]:
                row = tk.Frame(self.activity_box, bg=BG_CARD)
                row.pack(fill="x", pady=3)
                atype = item.get("action_type", "INFO")
                badge_color = {
                    "CROSS_BOOK": WARNING,
                    "REFERRAL": VIOLET,
                    "CROSS_READ": EMERALD,
                    "DELETE": DANGER,
                }.get(atype, PRIMARY)
                tk.Label(row, text=atype, bg=badge_color, fg="#FFFFFF", font=("Segoe UI", 7, "bold"), width=11, pady=2).pack(
                    side="left", padx=(0, 8), anchor="n", pady=2
                )
                txt_box = tk.Frame(row, bg=BG_CARD)
                txt_box.pack(side="left", fill="x", expand=True)
                tk.Label(
                    txt_box, text=item.get("description", ""), bg=BG_CARD, fg=TEXT_PRIMARY,
                    font=FONT_TINY, anchor="w", justify="left", wraplength=290,
                ).pack(anchor="w")
                tk.Label(
                    txt_box,
                    text=f"{item.get('hospital_code', '')}  •  {item.get('actor', '')}  •  {item.get('created_at', '')}",
                    bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 7),
                ).pack(anchor="w")
                tk.Frame(self.activity_box, bg=BORDER, height=1).pack(fill="x", pady=(2, 0))

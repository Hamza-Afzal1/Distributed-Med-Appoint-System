from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, Optional

from backend.api_client import HospitalApiClient
from backend.config import HOSPITAL_NODES, NODE_ORDER
from .theme import (
    BG_APP,
    BG_CARD,
    BORDER,
    DANGER,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_TINY,
    HOSPITAL_COLORS,
    PRIMARY,
    SIDEBAR_BG,
    SIDEBAR_SURFACE,
    SIDEBAR_TEXT,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from .widgets import make_button


class LoginWindow(tk.Frame):
    def __init__(
        self,
        master: tk.Misc,
        api: HospitalApiClient,
        meta: Dict[str, Any],
        on_success: Callable[[Dict[str, Any], str], None],
    ) -> None:
        super().__init__(master, bg=BG_APP)
        self.api = api
        self.meta = meta
        self.on_success = on_success
        self._show_pw = False
        self._build_ui()

    def _build_ui(self) -> None:
        left = tk.Frame(self, bg=SIDEBAR_BG, width=450)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        hero = tk.Frame(left, bg=SIDEBAR_BG)
        hero.pack(fill="both", expand=True, padx=40, pady=40)

        logo = tk.Frame(hero, bg=SIDEBAR_BG)
        logo.pack(anchor="w")
        badge = tk.Canvas(logo, width=38, height=38, bg=SIDEBAR_BG, highlightthickness=0)
        badge.pack(side="left")
        badge.create_rectangle(2, 2, 36, 36, fill=PRIMARY, outline="")
        badge.create_rectangle(15, 9, 23, 29, fill="#FFFFFF", outline="")
        badge.create_rectangle(9, 15, 29, 23, fill="#FFFFFF", outline="")
        tk.Label(logo, text="MedNet", bg=SIDEBAR_BG, fg="#FFFFFF", font=("Segoe UI", 22, "bold")).pack(
            side="left", padx=(10, 0)
        )
        tk.Label(logo, text="PAKISTAN", bg="#1E293B", fg="#38BDF8", font=("Segoe UI", 7, "bold"), padx=6, pady=2).pack(
            side="left", padx=(10, 0)
        )

        ecg = tk.Canvas(hero, width=360, height=44, bg=SIDEBAR_BG, highlightthickness=0)
        ecg.pack(anchor="w", pady=(18, 8))
        ecg.create_line(
            0, 24, 90, 24, 108, 24, 120, 14, 132, 32, 144, 6, 156, 38, 168, 24,
            195, 24, 212, 18, 228, 24, 360, 24,
            fill="#0EA5E9", width=2,
        )
        ecg.create_oval(140, 2, 148, 10, fill="#10B981", outline="")

        tk.Label(
            hero,
            text="Distributed Medical\nAppointment System",
            bg=SIDEBAR_BG,
            fg="#FFFFFF",
            font=("Segoe UI", 21, "bold"),
            justify="left",
        ).pack(anchor="w", pady=(4, 10))

        tk.Label(
            hero,
            text=(
                "Real-time healthcare network linking 3 independent hospital\n"
                "databases with cross-hospital data visibility, remote slot\n"
                "booking, and instant inter-hospital patient referrals."
            ),
            bg=SIDEBAR_BG,
            fg=SIDEBAR_TEXT,
            font=FONT_SMALL,
            justify="left",
        ).pack(anchor="w", pady=(0, 24))

        tk.Label(hero, text="CONNECTED HOSPITAL DATABASES", bg=SIDEBAR_BG, fg="#64748B", font=("Segoe UI", 7, "bold")).pack(
            anchor="w", pady=(0, 8)
        )
        for code in NODE_ORDER:
            cfg = HOSPITAL_NODES[code]
            card = tk.Frame(hero, bg=SIDEBAR_SURFACE, highlightthickness=1, highlightbackground="#1E2D4A")
            card.pack(fill="x", pady=5)
            tk.Frame(card, bg=HOSPITAL_COLORS[code], width=5).pack(side="left", fill="y")
            info = tk.Frame(card, bg=SIDEBAR_SURFACE)
            info.pack(side="left", fill="x", expand=True, padx=12, pady=9)
            top = tk.Frame(info, bg=SIDEBAR_SURFACE)
            top.pack(fill="x")
            tk.Label(top, text=cfg.name, bg=SIDEBAR_SURFACE, fg="#FFFFFF", font=FONT_SMALL_BOLD).pack(side="left")
            tk.Label(top, text=cfg.city.upper(), bg="#1E293B", fg="#94A3B8", font=("Segoe UI", 7, "bold"), padx=5, pady=1).pack(side="right")
            tk.Label(
                info,
                text=f"Node {code}  •  DB: {cfg.pg_dbname}  •  Port {cfg.pg_port}",
                bg=SIDEBAR_SURFACE,
                fg="#94A3B8",
                font=FONT_TINY,
            ).pack(anchor="w", pady=(2, 0))

        engine = (self.meta.get("db_engine") or "sqlite").upper()
        badge_bg = "#064E3B" if engine == "POSTGRESQL" else "#172554"
        badge_fg = "#6EE7B7" if engine == "POSTGRESQL" else "#7DD3FC"
        badge_txt = (
            "● POSTGRESQL ENGINE — 3 Distributed Databases"
            if engine == "POSTGRESQL"
            else "● 3-NODE LOCAL DB ENGINE — Ready to Launch"
        )
        tk.Label(hero, text=f"   {badge_txt}   ", bg=badge_bg, fg=badge_fg, font=FONT_TINY, pady=6).pack(
            anchor="w", side="bottom", pady=(16, 0)
        )

        right = tk.Frame(self, bg=BG_APP)
        right.pack(side="left", fill="both", expand=True)

        box = tk.Frame(right, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER, width=480)
        box.place(relx=0.5, rely=0.5, anchor="center")

        inner = tk.Frame(box, bg=BG_CARD)
        inner.pack(fill="both", expand=True, padx=38, pady=32)

        tk.Label(inner, text="Welcome back", bg=BG_CARD, fg=TEXT_PRIMARY, font=("Segoe UI", 21, "bold")).pack(anchor="w")
        tk.Label(
            inner,
            text="Choose your hospital terminal or use a one-click demo card below.",
            bg=BG_CARD,
            fg=TEXT_SECONDARY,
            font=FONT_SMALL,
        ).pack(anchor="w", pady=(2, 18))

        tk.Label(inner, text="ACTIVE HOSPITAL TERMINAL", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 7, "bold")).pack(anchor="w")
        node_labels = [f"{c} — {HOSPITAL_NODES[c].name} ({HOSPITAL_NODES[c].city})" for c in NODE_ORDER]
        self.node_combo = ttk.Combobox(inner, values=node_labels, state="readonly", style="Med.TCombobox", width=44)
        self.node_combo.current(0)
        self.node_combo.pack(fill="x", pady=(4, 14))

        tk.Label(inner, text="USERNAME", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 7, "bold")).pack(anchor="w")
        self.user_entry = ttk.Entry(inner, style="Med.TEntry", font=FONT_BODY)
        self.user_entry.insert(0, "h1_admin")
        self.user_entry.pack(fill="x", pady=(4, 14))

        tk.Label(inner, text="PASSWORD", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 7, "bold")).pack(anchor="w")
        pw_row = tk.Frame(inner, bg=BG_CARD)
        pw_row.pack(fill="x", pady=(4, 6))
        self.pass_entry = ttk.Entry(pw_row, show="•", style="Med.TEntry", font=FONT_BODY)
        self.pass_entry.insert(0, "admin123")
        self.pass_entry.pack(side="left", fill="x", expand=True)
        self.pass_entry.bind("<Return>", lambda _e: self._do_login())

        self.eye_btn = tk.Button(
            pw_row, text="Show", command=self._toggle_pw, bg="#F1F5F9", fg=TEXT_SECONDARY,
            relief="flat", bd=0, cursor="hand2", font=FONT_TINY, padx=10, pady=6,
        )
        self.eye_btn.pack(side="left", padx=(6, 0))

        self.err_label = tk.Label(inner, text="", bg=BG_CARD, fg=DANGER, font=FONT_SMALL, wraplength=390, justify="left")
        self.err_label.pack(anchor="w", pady=(2, 10))

        self.login_btn = make_button(
            inner, "Sign In to Hospital Terminal  →", self._do_login, variant="primary", pady=10, font=FONT_BODY_BOLD
        )
        self.login_btn.pack(fill="x")

        tk.Frame(inner, bg=BORDER, height=1).pack(fill="x", pady=(20, 12))
        tk.Label(inner, text="QUICK ONE-CLICK TERMINAL ACCESS (password: admin123)", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 7, "bold")).pack(anchor="w", pady=(0, 8))

        qrow = tk.Frame(inner, bg=BG_CARD)
        qrow.pack(fill="x")
        for idx, (short, uname, hcode) in enumerate(
            [
                ("Aziz Fatima", "h1_admin", "H1"),
                ("Faisal Hospital", "h2_admin", "H2"),
                ("Shaukat Khanum", "h3_admin", "H3"),
            ]
        ):
            accent = HOSPITAL_COLORS[hcode]
            b = tk.Button(
                qrow,
                text=f"{hcode}\n{short}",
                command=lambda u=uname, h=hcode, i=idx: self._quick_login(u, h, i),
                bg="#F8FAFC",
                fg=accent,
                activebackground="#E2E8F0",
                activeforeground=accent,
                relief="flat",
                highlightthickness=1,
                highlightbackground=accent,
                cursor="hand2",
                font=("Segoe UI", 8, "bold"),
                pady=7,
            )
            b.pack(side="left", fill="x", expand=True, padx=(0 if idx == 0 else 6, 0))

        make_button(
            inner,
            "Network Super Admin  (All 3 Hospitals)",
            lambda: self._quick_login("net_admin", "H1", 0),
            variant="secondary",
            pady=7,
            font=FONT_TINY,
        ).pack(fill="x", pady=(8, 0))

    def _toggle_pw(self) -> None:
        self._show_pw = not self._show_pw
        self.pass_entry.configure(show="" if self._show_pw else "•")
        self.eye_btn.configure(text="Hide" if self._show_pw else "Show")

    def _quick_login(self, username: str, hospital_code: str, combo_idx: int) -> None:
        self.node_combo.current(combo_idx)
        self.user_entry.delete(0, "end")
        self.user_entry.insert(0, username)
        self.pass_entry.delete(0, "end")
        self.pass_entry.insert(0, "admin123")
        self._do_login(forced_node=hospital_code)

    def _do_login(self, forced_node: Optional[str] = None) -> None:
        self.err_label.configure(text="")
        node_code = forced_node or NODE_ORDER[self.node_combo.current()]
        username = self.user_entry.get().strip()
        password = self.pass_entry.get()
        if not username or not password:
            self.err_label.configure(text="Please enter both username and password.")
            return
        self.login_btn.configure(text="Connecting...", state="disabled")
        self.update_idletasks()
        try:
            self.api.set_target_for_hospital(node_code)
            res = self.api.login(username, password, preferred_node=node_code)
            self.on_success(res["user"], node_code)
        except Exception as exc:
            self.err_label.configure(text=str(exc))
            self.login_btn.configure(text="Sign In to Hospital Terminal  →", state="normal")

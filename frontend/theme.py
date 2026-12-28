from __future__ import annotations

import tkinter as tk
from tkinter import ttk

SIDEBAR_BG = "#0B1220"
SIDEBAR_SURFACE = "#131D31"
SIDEBAR_HOVER = "#1A2742"
SIDEBAR_ACTIVE = "#0284C7"
SIDEBAR_TEXT = "#CBD5E1"
SIDEBAR_TEXT_BRIGHT = "#FFFFFF"
SIDEBAR_MUTED = "#64748B"
SIDEBAR_BORDER = "#1E2D4A"

BG_APP = "#F4F6FA"
BG_CARD = "#FFFFFF"
BG_CARD_ALT = "#F8FAFC"
BG_INPUT = "#FFFFFF"
BORDER = "#E5EAF2"
BORDER_DARK = "#CBD5E1"
SHADOW = "#DCE3EE"

TEXT_PRIMARY = "#0F172A"
TEXT_SECONDARY = "#475569"
TEXT_MUTED = "#94A3B8"

PRIMARY = "#0284C7"
PRIMARY_DARK = "#0369A1"
PRIMARY_LIGHT = "#E0F2FE"

EMERALD = "#059669"
EMERALD_LIGHT = "#D1FAE5"

VIOLET = "#6D28D9"
VIOLET_LIGHT = "#EDE9FE"

TEAL = "#0D9488"
TEAL_LIGHT = "#CCFBF1"

SUCCESS = "#16A34A"
SUCCESS_LIGHT = "#DCFCE7"

WARNING = "#D97706"
WARNING_LIGHT = "#FEF3C7"

DANGER = "#DC2626"
DANGER_LIGHT = "#FEE2E2"

HOSPITAL_COLORS = {
    "H1": "#0284C7",  # Aziz Fatima Hospital — Ocean Blue
    "H2": "#059669",  # Faisal Hospital — Emerald Teal
    "H3": "#6D28D9",  # Shaukat Khanum Hospital — Royal Violet
}

HOSPITAL_BG_COLORS = {
    "H1": "#E0F2FE",
    "H2": "#D1FAE5",
    "H3": "#EDE9FE",
}

STATUS_COLORS = {
    "Confirmed": (SUCCESS, SUCCESS_LIGHT),
    "Completed": ("#0369A1", "#E0F2FE"),
    "Scheduled": ("#4338CA", "#EEF2FF"),
    "Cancelled": (DANGER, DANGER_LIGHT),
    "No-Show": (WARNING, WARNING_LIGHT),
    "Pending": (WARNING, WARNING_LIGHT),
    "Accepted": (EMERALD, EMERALD_LIGHT),
    "Declined": (DANGER, DANGER_LIGHT),
    "Available": (SUCCESS, SUCCESS_LIGHT),
    "Busy": (WARNING, WARNING_LIGHT),
    "On Leave": ("#64748B", "#F1F5F9"),
    "Online": (SUCCESS, SUCCESS_LIGHT),
    "Offline": (DANGER, DANGER_LIGHT),
    "Routine": (PRIMARY, PRIMARY_LIGHT),
    "Urgent": (WARNING, WARNING_LIGHT),
    "Emergency": (DANGER, DANGER_LIGHT),
}

FONT_FAMILY = "Segoe UI"
FONT_TITLE = (FONT_FAMILY, 19, "bold")
FONT_HEADING = (FONT_FAMILY, 13, "bold")
FONT_SUBHEADING = (FONT_FAMILY, 11, "bold")
FONT_BODY = (FONT_FAMILY, 10)
FONT_BODY_BOLD = (FONT_FAMILY, 10, "bold")
FONT_SMALL = (FONT_FAMILY, 9)
FONT_SMALL_BOLD = (FONT_FAMILY, 9, "bold")
FONT_TINY = (FONT_FAMILY, 8)
FONT_KPI = (FONT_FAMILY, 23, "bold")


def apply_theme(root: tk.Misc) -> ttk.Style:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(".", font=FONT_BODY, background=BG_APP, foreground=TEXT_PRIMARY)

    style.configure(
        "Med.Treeview",
        background=BG_CARD,
        foreground=TEXT_PRIMARY,
        fieldbackground=BG_CARD,
        rowheight=34,
        borderwidth=0,
        relief="flat",
        font=FONT_SMALL,
    )
    style.configure(
        "Med.Treeview.Heading",
        background="#F8FAFC",
        foreground="#334155",
        font=FONT_SMALL_BOLD,
        padding=(10, 9),
        relief="flat",
        borderwidth=0,
    )
    style.map("Med.Treeview.Heading", background=[("active", "#E2E8F0")])
    style.map(
        "Med.Treeview",
        background=[("selected", "#DBEAFE")],
        foreground=[("selected", "#0F172A")],
    )

    style.configure("Med.TNotebook", background=BG_APP, borderwidth=0)
    style.configure(
        "Med.TNotebook.Tab",
        background="#E5EAF2",
        foreground=TEXT_SECONDARY,
        padding=(16, 8),
        font=FONT_SMALL_BOLD,
        borderwidth=0,
    )
    style.map(
        "Med.TNotebook.Tab",
        background=[("selected", BG_CARD), ("active", "#CBD5E1")],
        foreground=[("selected", PRIMARY), ("active", TEXT_PRIMARY)],
    )

    style.configure(
        "Med.TCombobox",
        fieldbackground=BG_INPUT,
        background=BG_INPUT,
        foreground=TEXT_PRIMARY,
        bordercolor=BORDER_DARK,
        arrowcolor=TEXT_SECONDARY,
        padding=6,
    )

    style.configure(
        "Med.Vertical.TScrollbar",
        background="#CBD5E1",
        troughcolor=BG_CARD_ALT,
        borderwidth=0,
        arrowsize=11,
    )

    style.configure(
        "Med.TEntry",
        fieldbackground=BG_INPUT,
        foreground=TEXT_PRIMARY,
        bordercolor=BORDER_DARK,
        padding=6,
    )

    return style

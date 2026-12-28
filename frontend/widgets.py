from __future__ import annotations

import threading
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, List, Optional, Sequence, Tuple

from .theme import (
    BG_APP,
    BG_CARD,
    BG_CARD_ALT,
    BORDER,
    DANGER,
    DANGER_LIGHT,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_KPI,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_TINY,
    PRIMARY,
    PRIMARY_DARK,
    PRIMARY_LIGHT,
    SHADOW,
    STATUS_COLORS,
    SUCCESS,
    SUCCESS_LIGHT,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    WARNING,
    WARNING_LIGHT,
)


def run_async(
    widget: tk.Misc,
    worker: Callable[[], Any],
    on_success: Callable[[Any], None],
    on_error: Optional[Callable[[Exception], None]] = None,
) -> None:
    """Execute blocking I/O in a daemon thread and safely dispatch results to Tk main thread."""
    def _target() -> None:
        try:
            result = worker()
            if widget.winfo_exists():
                widget.after(0, lambda: _safe_call(on_success, result))
        except Exception as exc:
            err = exc
            if on_error and widget.winfo_exists():
                widget.after(0, lambda: _safe_call(on_error, err))

    def _safe_call(fn: Callable[[Any], None], arg: Any) -> None:
        try:
            if widget.winfo_exists():
                fn(arg)
        except tk.TclError:
            pass

    threading.Thread(target=_target, daemon=True).start()


class ToastManager:
    def __init__(self, root: tk.Misc) -> None:
        self.root = root
        self._active_frame: Optional[tk.Frame] = None
        self._after_id: Optional[str] = None

    def show(self, message: str, kind: str = "success", duration_ms: int = 3400) -> None:
        self.dismiss()
        palette = {
            "success": ("#065F46", "#ECFDF5", "#10B981", "✓"),
            "error": ("#991B1B", "#FEF2F2", "#EF4444", "✕"),
            "warning": ("#92400E", "#FFFBEB", "#F59E0B", "⚠"),
            "info": ("#075985", "#F0F9FF", "#0EA5E9", "ℹ"),
        }
        fg, bg, stripe, icon = palette.get(kind, palette["info"])
        frame = tk.Frame(self.root, bg=bg, highlightthickness=1, highlightbackground=stripe)
        tk.Frame(frame, bg=stripe, width=5).pack(side="left", fill="y")
        tk.Label(frame, text=icon, bg=bg, fg=stripe, font=FONT_BODY_BOLD, padx=10).pack(side="left")
        tk.Label(
            frame,
            text=message,
            bg=bg,
            fg=fg,
            font=FONT_SMALL_BOLD,
            wraplength=360,
            justify="left",
            padx=4,
            pady=10,
        ).pack(side="left", padx=(0, 12))
        close_btn = tk.Label(frame, text="×", bg=bg, fg=fg, font=FONT_BODY_BOLD, cursor="hand2", padx=8)
        close_btn.pack(side="right", anchor="n", pady=4)
        close_btn.bind("<Button-1>", lambda _e: self.dismiss())

        frame.place(relx=0.985, rely=0.94, anchor="se")
        frame.lift()
        self._active_frame = frame
        self._after_id = self.root.after(duration_ms, self.dismiss)

    def dismiss(self) -> None:
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        if self._active_frame is not None:
            try:
                self._active_frame.destroy()
            except Exception:
                pass
            self._active_frame = None


def make_button(
    master: tk.Misc,
    text: str,
    command: Optional[Callable[[], Any]] = None,
    variant: str = "primary",
    padx: int = 14,
    pady: int = 7,
    font=FONT_SMALL_BOLD,
) -> tk.Button:
    styles = {
        "primary": (PRIMARY, "#FFFFFF", PRIMARY_DARK),
        "secondary": ("#F1F5F9", TEXT_PRIMARY, "#E2E8F0"),
        "outline": (BG_CARD, PRIMARY, PRIMARY_LIGHT),
        "success": (SUCCESS, "#FFFFFF", "#15803D"),
        "warning": (WARNING, "#FFFFFF", "#B45309"),
        "danger": (DANGER, "#FFFFFF", "#B91C1C"),
        "soft_danger": (DANGER_LIGHT, DANGER, "#FECACA"),
        "soft_success": (SUCCESS_LIGHT, SUCCESS, "#BBF7D0"),
        "soft_warning": (WARNING_LIGHT, WARNING, "#FDE68A"),
        "ghost": (BG_APP, TEXT_SECONDARY, "#E2E8F0"),
    }
    bg, fg, active_bg = styles.get(variant, styles["primary"])
    bd = 1 if variant in ("outline", "secondary") else 0
    hl = PRIMARY if variant == "outline" else BORDER
    btn = tk.Button(
        master,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=active_bg,
        activeforeground=fg,
        relief="flat",
        bd=0,
        highlightthickness=bd,
        highlightbackground=hl,
        cursor="hand2",
        font=font,
        padx=padx,
        pady=pady,
    )
    btn.bind("<Enter>", lambda _e: btn.configure(bg=active_bg))
    btn.bind("<Leave>", lambda _e: btn.configure(bg=bg))
    return btn


class Card(tk.Frame):
    def __init__(self, master: tk.Misc, padx: int = 16, pady: int = 14, bg: str = BG_CARD, **kwargs) -> None:
        super().__init__(
            master,
            bg=bg,
            highlightthickness=1,
            highlightbackground=BORDER,
            bd=0,
            **kwargs,
        )
        self.body = tk.Frame(self, bg=bg)
        self.body.pack(fill="both", expand=True, padx=padx, pady=pady)
        tk.Frame(self, bg=SHADOW, height=2).pack(fill="x", side="bottom")


class KpiCard(tk.Frame):
    def __init__(
        self,
        master: tk.Misc,
        title: str,
        value: str = "0",
        subtitle: str = "",
        accent: str = PRIMARY,
        accent_bg: str = PRIMARY_LIGHT,
        icon_text: str = "●",
    ) -> None:
        super().__init__(
            master,
            bg=BG_CARD,
            highlightthickness=1,
            highlightbackground=BORDER,
            bd=0,
        )
        tk.Frame(self, bg=accent, height=3).pack(fill="x", side="top")
        inner = tk.Frame(self, bg=BG_CARD)
        inner.pack(fill="both", expand=True, padx=16, pady=12)

        top = tk.Frame(inner, bg=BG_CARD)
        top.pack(fill="x")
        tk.Label(top, text=title.upper(), bg=BG_CARD, fg=TEXT_MUTED, font=FONT_TINY).pack(side="left")

        icon_c = tk.Canvas(top, width=28, height=28, bg=BG_CARD, highlightthickness=0)
        icon_c.pack(side="right")
        icon_c.create_oval(2, 2, 26, 26, fill=accent_bg, outline="")
        icon_c.create_text(14, 14, text=icon_text, fill=accent, font=("Segoe UI", 10, "bold"))

        self.val_label = tk.Label(inner, text=value, bg=BG_CARD, fg=TEXT_PRIMARY, font=FONT_KPI)
        self.val_label.pack(anchor="w", pady=(2, 3))

        self.sub_label = tk.Label(inner, text=subtitle, bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_TINY)
        self.sub_label.pack(anchor="w")

        tk.Frame(self, bg=SHADOW, height=2).pack(fill="x", side="bottom")

    def update_data(self, value: str, subtitle: Optional[str] = None) -> None:
        self.val_label.configure(text=value)
        if subtitle is not None:
            self.sub_label.configure(text=subtitle)


class DataTable(tk.Frame):
    def __init__(
        self,
        master: tk.Misc,
        columns: Sequence[Tuple[str, str, int, str]],
        height: int = 12,
        on_select: Optional[Callable[[], None]] = None,
        on_double_click: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(master, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER)
        self._col_keys = [c[0] for c in columns]
        self._row_payloads: dict[str, Any] = {}

        self.tree = ttk.Treeview(
            self,
            columns=self._col_keys,
            show="headings",
            height=height,
            style="Med.Treeview",
            selectmode="browse",
        )
        for key, heading, width, anchor in columns:
            self.tree.heading(key, text=heading, anchor=anchor)
            self.tree.column(key, width=width, minwidth=56, anchor=anchor, stretch=True)

        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview, style="Med.Vertical.TScrollbar")
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.tree.tag_configure("odd", background="#FFFFFF")
        self.tree.tag_configure("even", background="#F8FAFC")
        for status_name, (fg, bg) in STATUS_COLORS.items():
            self.tree.tag_configure(f"status_{status_name}", foreground=fg, background=bg)
        self.tree.tag_configure("cross", background="#FFFBEB", foreground="#92400E")
        self.tree.tag_configure("offline", background="#FEF2F2", foreground="#991B1B")

        if on_select:
            self.tree.bind("<<TreeviewSelect>>", lambda _e: on_select())
        if on_double_click:
            self.tree.bind("<Double-1>", lambda _e: on_double_click())

    def set_rows(self, rows: List[Tuple[Sequence[Any], Any, Optional[str]]]) -> None:
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self._row_payloads.clear()
        for idx, (values, payload, tag) in enumerate(rows):
            tags = [tag] if tag else ["even" if idx % 2 else "odd"]
            iid = self.tree.insert("", "end", values=values, tags=tuple(tags))
            self._row_payloads[iid] = payload

    def get_selected_payload(self) -> Optional[Any]:
        sel = self.tree.selection()
        if not sel:
            return None
        return self._row_payloads.get(sel[0])


class ScrollableFrame(tk.Frame):
    def __init__(self, master: tk.Misc, bg: str = BG_APP, **kwargs) -> None:
        super().__init__(master, bg=bg, **kwargs)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview, style="Med.Vertical.TScrollbar")
        self.inner = tk.Frame(self.canvas, bg=bg)

        self._window_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.vsb.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.vsb.pack(side="right", fill="y")

        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._window_id, width=e.width))
        self.canvas.bind("<Enter>", lambda _e: self.canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        self.canvas.bind("<Leave>", lambda _e: self.canvas.unbind_all("<MouseWheel>"))

    def _on_mousewheel(self, event) -> None:
        if self.inner.winfo_height() <= self.canvas.winfo_height():
            return
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")


class SectionHeader(tk.Frame):
    def __init__(self, master: tk.Misc, title: str, subtitle: str = "", bg: str = BG_APP) -> None:
        super().__init__(master, bg=bg)
        left = tk.Frame(self, bg=bg)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text=title, bg=bg, fg=TEXT_PRIMARY, font=("Segoe UI", 17, "bold")).pack(anchor="w")
        if subtitle:
            tk.Label(left, text=subtitle, bg=bg, fg=TEXT_SECONDARY, font=FONT_SMALL).pack(anchor="w", pady=(1, 0))
        self.actions = tk.Frame(self, bg=bg)
        self.actions.pack(side="right")


def center_modal(win: tk.Toplevel, parent: tk.Misc, width: int, height: int) -> None:
    win.update_idletasks()
    px = parent.winfo_rootx()
    py = parent.winfo_rooty()
    pw = parent.winfo_width()
    ph = parent.winfo_height()
    x = max(20, px + (pw - width) // 2)
    y = max(20, py + (ph - height) // 2)
    win.geometry(f"{width}x{height}+{x}+{y}")
    win.transient(parent.winfo_toplevel())
    win.grab_set()
    win.focus_set()


def form_row(parent: tk.Misc, row: int, label: str, widget: tk.Widget, col_offset: int = 0) -> None:
    tk.Label(parent, text=label, bg=BG_CARD, fg=TEXT_SECONDARY, font=FONT_SMALL_BOLD).grid(
        row=row, column=col_offset, sticky="w", padx=(0, 8), pady=(6, 2)
    )
    widget.grid(row=row + 1, column=col_offset, sticky="ew", padx=(0, 12 if col_offset == 0 else 0), pady=(0, 6))


def show_inline_banner(parent: tk.Misc, text: str, kind: str = "warning") -> tk.Frame:
    colors = {
        "warning": (WARNING_LIGHT, "#92400E", WARNING, "⚠"),
        "danger": (DANGER_LIGHT, "#991B1B", DANGER, "✕"),
        "info": (PRIMARY_LIGHT, "#075985", PRIMARY, "ℹ"),
        "success": (SUCCESS_LIGHT, "#166534", SUCCESS, "✓"),
    }
    bg, fg, border_c, icon = colors.get(kind, colors["warning"])
    bar = tk.Frame(parent, bg=bg, highlightthickness=1, highlightbackground=border_c)
    tk.Frame(bar, bg=border_c, width=4).pack(side="left", fill="y")
    tk.Label(
        bar,
        text=f"{icon}  {text}",
        bg=bg,
        fg=fg,
        font=FONT_SMALL_BOLD,
        anchor="w",
        justify="left",
        wraplength=980,
    ).pack(side="left", fill="x", expand=True, padx=10, pady=7)
    return bar

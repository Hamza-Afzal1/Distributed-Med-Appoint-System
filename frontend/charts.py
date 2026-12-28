from __future__ import annotations

import math
import tkinter as tk
from typing import Dict, List, Tuple

from .theme import (
    BG_CARD,
    BORDER,
    EMERALD,
    FONT_SMALL,
    FONT_SMALL_BOLD,
    FONT_TINY,
    HOSPITAL_COLORS,
    PRIMARY,
    STATUS_COLORS,
    TEXT_MUTED,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    VIOLET,
)


class HospitalBarChart(tk.Canvas):
    def __init__(self, master: tk.Misc, height: int = 230, **kwargs) -> None:
        super().__init__(master, bg=BG_CARD, highlightthickness=0, height=height, **kwargs)
        self._data: List[Dict] = []
        self._hit_boxes: List[Tuple[float, float, float, float, str]] = []
        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", lambda _e: self.delete("tooltip"))

    def set_data(self, by_hospital: List[Dict]) -> None:
        self._data = by_hospital or []
        self.redraw()

    def _on_motion(self, event) -> None:
        self.delete("tooltip")
        for x1, y1, x2, y2, tip in self._hit_boxes:
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                tx = min(max(event.x + 12, 8), max(self.winfo_width() - 180, 8))
                ty = max(event.y - 30, 8)
                tid = self.create_text(tx + 8, ty + 11, text=tip, anchor="w", fill="#FFFFFF", font=FONT_TINY, tags="tooltip")
                bbox = self.bbox(tid)
                if bbox:
                    rect = self.create_rectangle(
                        bbox[0] - 8, bbox[1] - 5, bbox[2] + 8, bbox[3] + 5,
                        fill="#0F172A", outline="#334155", tags="tooltip",
                    )
                    self.tag_lower(rect, tid)
                break

    def redraw(self) -> None:
        self.delete("all")
        self._hit_boxes.clear()
        w = max(self.winfo_width(), 320)
        h = max(self.winfo_height(), 200)
        pad_l, pad_r, pad_t, pad_b = 42, 20, 34, 46
        chart_w = w - pad_l - pad_r
        chart_h = h - pad_t - pad_b

        if not self._data:
            self.create_text(w / 2, h / 2, text="No appointment data", fill=TEXT_MUTED, font=FONT_SMALL)
            return

        legend = [("Total", PRIMARY), ("Active", EMERALD), ("Completed", "#475569"), ("Cross-Hosp", "#F59E0B")]
        lx = pad_l
        for label, color in legend:
            self.create_oval(lx, 10, lx + 10, 20, fill=color, outline="")
            self.create_text(lx + 15, 15, text=label, anchor="w", fill=TEXT_SECONDARY, font=FONT_TINY)
            lx += 82

        max_val = max(max(d.get("total", 0) for d in self._data), 4)
        step = max(1, math.ceil(max_val / 4))
        top_val = step * 4

        for i in range(5):
            val = i * step
            y = pad_t + chart_h - (val / top_val) * chart_h
            self.create_line(pad_l, y, w - pad_r, y, fill=BORDER, dash=(3, 3) if i > 0 else ())
            self.create_text(pad_l - 8, y, text=str(val), anchor="e", fill=TEXT_MUTED, font=FONT_TINY)

        group_w = chart_w / max(len(self._data), 1)
        bar_w = min(24, max(12, (group_w - 30) / 4))
        keys = [
            ("total", "Total", PRIMARY),
            ("active", "Active", EMERALD),
            ("completed", "Completed", "#475569"),
            ("cross_hospital", "Cross-Hospital", "#F59E0B"),
        ]

        for idx, d in enumerate(self._data):
            gx = pad_l + idx * group_w + group_w / 2
            start_x = gx - (bar_w * 4 + 9) / 2
            for b_idx, (k, klabel, color) in enumerate(keys):
                val = int(d.get(k, 0))
                bh = (val / top_val) * chart_h if top_val else 0
                x1 = start_x + b_idx * (bar_w + 3)
                x2 = x1 + bar_w
                y1 = pad_t + chart_h - bh
                y2 = pad_t + chart_h
                if bh > 0:
                    self.create_rectangle(x1, y1, x2, y2, fill=color, outline="")
                    self.create_text((x1 + x2) / 2, y1 - 8, text=str(val), fill=TEXT_PRIMARY, font=FONT_TINY)
                else:
                    self.create_rectangle(x1, y2 - 2, x2, y2, fill=BORDER, outline="")
                self._hit_boxes.append((x1, min(y1, y2 - 12), x2, y2, f"{d.get('name', '')} • {klabel}: {val}"))

            label_color = HOSPITAL_COLORS.get(d.get("code", ""), TEXT_PRIMARY)
            self.create_text(gx, pad_t + chart_h + 16, text=d.get("name", ""), fill=label_color, font=FONT_SMALL_BOLD)
            self.create_text(gx, pad_t + chart_h + 32, text=f"Node {d.get('code', '')}", fill=TEXT_MUTED, font=FONT_TINY)


class StatusDonutChart(tk.Canvas):
    def __init__(self, master: tk.Misc, height: int = 230, **kwargs) -> None:
        super().__init__(master, bg=BG_CARD, highlightthickness=0, height=height, **kwargs)
        self._data: Dict[str, int] = {}
        self.bind("<Configure>", lambda _e: self.redraw())

    def set_data(self, by_status: Dict[str, int]) -> None:
        self._data = by_status or {}
        self.redraw()

    def redraw(self) -> None:
        self.delete("all")
        w = max(self.winfo_width(), 280)
        h = max(self.winfo_height(), 200)
        total = sum(int(v) for v in self._data.values())
        if total <= 0:
            self.create_text(w / 2, h / 2, text="No status data", fill=TEXT_MUTED, font=FONT_SMALL)
            return

        radius = min(h * 0.37, w * 0.23, 76)
        cx = radius + 28
        cy = h / 2 + 2

        palette = {
            "Confirmed": "#10B981",
            "Completed": "#0284C7",
            "Scheduled": "#6366F1",
            "Cancelled": "#EF4444",
            "No-Show": "#F59E0B",
        }
        items: List[Tuple[str, int]] = sorted(self._data.items(), key=lambda kv: -kv[1])

        start_angle = 90.0
        for label, count in items:
            if count <= 0:
                continue
            extent = -(count / total) * 360.0
            color = palette.get(label, STATUS_COLORS.get(label, (PRIMARY, ""))[0])
            if abs(extent) >= 359.9:
                self.create_oval(cx - radius, cy - radius, cx + radius, cy + radius, fill=color, outline=BG_CARD, width=2)
            else:
                self.create_arc(
                    cx - radius, cy - radius, cx + radius, cy + radius,
                    start=start_angle, extent=extent, fill=color, outline=BG_CARD, width=2, style="pieslice",
                )
            start_angle += extent

        inner = radius * 0.60
        self.create_oval(cx - inner, cy - inner, cx + inner, cy + inner, fill=BG_CARD, outline="")
        self.create_text(cx, cy - 7, text=str(total), fill=TEXT_PRIMARY, font=("Segoe UI", 17, "bold"))
        self.create_text(cx, cy + 12, text="APPTS", fill=TEXT_MUTED, font=FONT_TINY)

        lx = cx + radius + 26
        ly = max(24, cy - (len(items) * 26) / 2)
        for label, count in items:
            pct = round((count / total) * 100)
            color = palette.get(label, PRIMARY)
            self.create_oval(lx, ly + 3, lx + 10, ly + 13, fill=color, outline="")
            self.create_text(lx + 16, ly + 8, text=label, anchor="w", fill=TEXT_PRIMARY, font=FONT_SMALL)
            self.create_text(w - 14, ly + 8, text=f"{count} ({pct}%)", anchor="e", fill=TEXT_SECONDARY, font=FONT_SMALL_BOLD)
            ly += 26


class DepartmentBarChart(tk.Canvas):
    def __init__(self, master: tk.Misc, height: int = 190, **kwargs) -> None:
        super().__init__(master, bg=BG_CARD, highlightthickness=0, height=height, **kwargs)
        self._data: List[Dict] = []
        self.bind("<Configure>", lambda _e: self.redraw())

    def set_data(self, items: List[Dict]) -> None:
        self._data = items or []
        self.redraw()

    def redraw(self) -> None:
        self.delete("all")
        w = max(self.winfo_width(), 280)
        h = max(self.winfo_height(), 170)
        if not self._data:
            self.create_text(w / 2, h / 2, text="No department data", fill=TEXT_MUTED, font=FONT_SMALL)
            return

        label_w = 114
        right_pad = 40
        bar_area = max(60, w - label_w - right_pad)
        max_val = max(max(int(d.get("count", 0)) for d in self._data), 1)
        row_h = min(29, (h - 16) / max(len(self._data), 1))
        colors = [PRIMARY, EMERALD, VIOLET, "#4F46E5", "#F59E0B", "#EC4899"]

        y = 14
        for idx, d in enumerate(self._data[:6]):
            cnt = int(d.get("count", 0))
            bw = (cnt / max_val) * bar_area
            self.create_text(label_w - 10, y + 9, text=d.get("department", "")[:16], anchor="e", fill=TEXT_SECONDARY, font=FONT_SMALL)
            self.create_rectangle(label_w, y + 2, label_w + bar_area, y + 16, fill="#EEF2F7", outline="")
            if bw > 0:
                self.create_rectangle(label_w, y + 2, label_w + bw, y + 16, fill=colors[idx % len(colors)], outline="")
            self.create_text(label_w + bar_area + 8, y + 9, text=str(cnt), anchor="w", fill=TEXT_PRIMARY, font=FONT_SMALL_BOLD)
            y += row_h


class TrendLineChart(tk.Canvas):
    def __init__(self, master: tk.Misc, height: int = 190, **kwargs) -> None:
        super().__init__(master, bg=BG_CARD, highlightthickness=0, height=height, **kwargs)
        self._data: List[Dict] = []
        self._pts: List[Tuple[float, float, Dict]] = []
        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", lambda _e: self.delete("tooltip"))

    def set_data(self, trend_days: List[Dict]) -> None:
        self._data = trend_days or []
        self.redraw()

    def _on_motion(self, event) -> None:
        self.delete("tooltip")
        for x, y, d in self._pts:
            if abs(event.x - x) <= 18 and abs(event.y - y) <= 22:
                tip = f"{d.get('date', '')}: {d.get('count', 0)} visits"
                tx = min(max(x - 40, 8), max(self.winfo_width() - 150, 8))
                ty = max(y - 34, 4)
                tid = self.create_text(tx + 8, ty + 11, text=tip, anchor="w", fill="#FFFFFF", font=FONT_TINY, tags="tooltip")
                bbox = self.bbox(tid)
                if bbox:
                    rect = self.create_rectangle(
                        bbox[0] - 8, bbox[1] - 4, bbox[2] + 8, bbox[3] + 4,
                        fill="#0F172A", outline="#334155", tags="tooltip",
                    )
                    self.tag_lower(rect, tid)
                break

    def redraw(self) -> None:
        self.delete("all")
        self._pts.clear()
        w = max(self.winfo_width(), 280)
        h = max(self.winfo_height(), 170)
        if not self._data:
            self.create_text(w / 2, h / 2, text="No trend data", fill=TEXT_MUTED, font=FONT_SMALL)
            return

        pad_l, pad_r, pad_t, pad_b = 34, 24, 26, 36
        cw = w - pad_l - pad_r
        ch = h - pad_t - pad_b
        max_val = max(max(int(d.get("count", 0)) for d in self._data), 4)
        step = max(1, math.ceil(max_val / 3))
        top_val = step * 3

        for i in range(4):
            val = i * step
            y = pad_t + ch - (val / top_val) * ch
            self.create_line(pad_l, y, w - pad_r, y, fill=BORDER, dash=(3, 3) if i > 0 else ())
            self.create_text(pad_l - 8, y, text=str(val), anchor="e", fill=TEXT_MUTED, font=FONT_TINY)

        n = len(self._data)
        pts = []
        for i, d in enumerate(self._data):
            x = pad_l + (i / max(n - 1, 1)) * cw
            y = pad_t + ch - (int(d.get("count", 0)) / top_val) * ch
            pts.append((x, y, d))
        self._pts = pts

        poly = [(pts[0][0], pad_t + ch)] + [(x, y) for x, y, _ in pts] + [(pts[-1][0], pad_t + ch)]
        self.create_polygon([c for p in poly for c in p], fill="#DBEAFE", outline="")
        self.create_line([c for x, y, _ in pts for c in (x, y)], fill=PRIMARY, width=2.6)

        for x, y, d in pts:
            is_today = bool(d.get("is_today"))
            r = 5.5 if is_today else 4
            fill_c = EMERALD if is_today else PRIMARY
            if is_today:
                self.create_oval(x - 9, y - 9, x + 9, y + 9, fill="#D1FAE5", outline="")
            self.create_oval(x - r, y - r, x + r, y + r, fill=fill_c, outline=BG_CARD, width=2)
            self.create_text(x, y - 14, text=str(d.get("count", 0)), fill=TEXT_PRIMARY, font=FONT_TINY)
            lbl = "Today" if is_today else d.get("label", "")
            self.create_text(
                x, pad_t + ch + 17, text=lbl,
                fill=EMERALD if is_today else TEXT_MUTED,
                font=FONT_SMALL_BOLD if is_today else FONT_TINY,
            )

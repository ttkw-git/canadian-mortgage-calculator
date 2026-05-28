from __future__ import annotations

import customtkinter as ctk


def money(value: float) -> str:
    return f"${value:,.2f}"


def pct(value: float) -> str:
    return f"{value:.2f}%"


def parse_float(value: str, default: float = 0.0) -> float:
    try:
        cleaned = value.replace("$", "").replace(",", "").replace("%", "").strip()
        return float(cleaned)
    except (TypeError, ValueError):
        return default


def label(parent, text: str, row: int, column: int = 0, **kwargs):
    widget = ctk.CTkLabel(parent, text=text, anchor="w", **kwargs)
    widget.grid(row=row, column=column, padx=8, pady=(8, 2), sticky="ew")
    return widget


def entry(parent, variable: ctk.StringVar, row: int, column: int = 0):
    widget = ctk.CTkEntry(parent, textvariable=variable)
    widget.grid(row=row, column=column, padx=8, pady=(0, 8), sticky="ew")
    return widget


def section(parent, text: str, row: int):
    return label(parent, text, row, font=ctk.CTkFont(size=16, weight="bold"))


def divider(parent, row: int):
    line = ctk.CTkFrame(parent, height=1, fg_color="#D0D7DE")
    line.grid(row=row, column=0, columnspan=3, padx=8, pady=12, sticky="ew")
    return line


def ratio_colour(value: float, limit: float) -> str:
    if limit <= 0:
        return "#C62828"
    ratio = value / limit
    if ratio <= 0.85:
        return "#2E7D32"
    if ratio <= 1:
        return "#F57F17"
    return "#C62828"


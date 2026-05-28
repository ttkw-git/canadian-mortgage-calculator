from __future__ import annotations

from datetime import date

import customtkinter as ctk

from calculator import calc_amortization_schedule, calc_cmhc
from constants import (
    DEFAULT_INSPECTION,
    DEFAULT_LEGAL_FEES,
    DEFAULT_MOVING_COSTS,
    DEFAULT_OTHER_CLOSING,
    DEFAULT_TITLE_INSURANCE,
)
from ltt_rules import calc_ltt
from ui_helpers import entry, label, money, parse_float, section


class Tab3:
    def __init__(self, parent, state: dict, on_change_callback):
        self.parent = parent
        self.state = state
        self.on_change_callback = on_change_callback

        self.frame = ctk.CTkScrollableFrame(parent)
        self.frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.frame.grid_columnconfigure((0, 1), weight=1)

        self.left = ctk.CTkFrame(self.frame)
        self.right = ctk.CTkFrame(self.frame)
        self.left.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
        self.right.grid(row=0, column=1, padx=8, pady=8, sticky="nsew")
        self.left.grid_columnconfigure(0, weight=1)
        self.right.grid_columnconfigure(0, weight=1)

        self.legal_var = ctk.StringVar(value=str(int(DEFAULT_LEGAL_FEES)))
        self.inspection_var = ctk.StringVar(value=str(int(DEFAULT_INSPECTION)))
        self.title_var = ctk.StringVar(value=str(int(DEFAULT_TITLE_INSURANCE)))
        self.moving_var = ctk.StringVar(value=str(int(DEFAULT_MOVING_COSTS)))
        self.other_var = ctk.StringVar(value=str(int(DEFAULT_OTHER_CLOSING)))

        self._build_inputs()
        self._build_results()
        self._build_schedule()

        for var in (self.legal_var, self.inspection_var, self.title_var, self.moving_var, self.other_var):
            var.trace_add("write", self._on_input)

    def _build_inputs(self):
        row = 0
        section(self.left, "Closing Cost Inputs", row)
        row += 1
        self.province_label = label(self.left, "Province: Manitoba", row)
        row += 1
        self.fthb_label = label(self.left, "First-time buyer: Yes", row)
        row += 1
        self.city_label = label(self.left, "City: Not specified", row)
        row += 1
        self.ltt_label = label(self.left, "Land transfer tax: $0.00", row)
        row += 1
        self.ltt_notes_label = label(self.left, "", row, text_color="#555555")
        row += 1
        for text, var in (
            ("Legal or notary fees", self.legal_var),
            ("Home inspection", self.inspection_var),
            ("Title insurance", self.title_var),
            ("Moving costs", self.moving_var),
            ("Other closing costs", self.other_var),
        ):
            label(self.left, text, row)
            row += 1
            entry(self.left, var, row)
            row += 1

    def _build_results(self):
        section(self.right, "Total Cash Required on Closing Day", 0)
        self.rows = {}
        labels = [
            "Down payment",
            "Land transfer tax",
            "Less first-time buyer rebate",
            "Legal or notary fees",
            "Home inspection",
            "Title insurance",
            "Moving costs",
            "Other",
            "Total upfront cash required",
        ]
        for index, text in enumerate(labels, start=1):
            row = ctk.CTkFrame(self.right, fg_color="transparent")
            row.grid(row=index, column=0, padx=8, pady=3, sticky="ew")
            row.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(row, text=text, anchor="w").grid(row=0, column=0, sticky="ew")
            value = ctk.CTkLabel(row, text="$0.00", anchor="e")
            value.grid(row=0, column=1, sticky="e")
            self.rows[text] = value
        self.rows["Total upfront cash required"].configure(font=ctk.CTkFont(size=18, weight="bold"))
        label(
            self.right,
            "Land transfer tax and closing costs are usually paid in cash at closing.",
            len(labels) + 1,
            text_color="#555555",
        )

    def _build_schedule(self):
        schedule_outer = ctk.CTkFrame(self.frame)
        schedule_outer.grid(row=1, column=0, columnspan=2, padx=8, pady=8, sticky="nsew")
        schedule_outer.grid_columnconfigure(0, weight=1)
        section(schedule_outer, "Year-by-Year Amortization Schedule", 0)
        self.table = ctk.CTkScrollableFrame(schedule_outer, height=260)
        self.table.grid(row=1, column=0, padx=8, pady=8, sticky="nsew")
        self.summary_label = label(schedule_outer, "Mortgage-free date: Not available", 2)
        self.interest_label = label(schedule_outer, "Total interest paid: $0.00 (0.0% of purchase price)", 3)

    def _on_input(self, *_args):
        self.refresh()

    def refresh(self):
        price = self.state.get("price", 0.0)
        down = self.state.get("down", 0.0)
        cmhc = calc_cmhc(price, down)
        mortgage_amount = cmhc["insured_mortgage"]
        ltt = calc_ltt(
            price,
            self.state.get("province", ""),
            self.state.get("city", ""),
            self.state.get("is_fthb", False),
            mortgage_amount,
        )
        legal = parse_float(self.legal_var.get(), DEFAULT_LEGAL_FEES)
        inspection = parse_float(self.inspection_var.get(), DEFAULT_INSPECTION)
        title = parse_float(self.title_var.get(), DEFAULT_TITLE_INSURANCE)
        moving = parse_float(self.moving_var.get(), DEFAULT_MOVING_COSTS)
        other = parse_float(self.other_var.get(), DEFAULT_OTHER_CLOSING)
        total = down + ltt["net_ltt"] + legal + inspection + title + moving + other

        self.province_label.configure(text=f"Province: {self.state.get('province', 'Not specified')}")
        self.fthb_label.configure(text=f"First-time buyer: {'Yes' if self.state.get('is_fthb') else 'No'}")
        self.city_label.configure(text=f"City: {self.state.get('city') or 'Not specified'}")
        self.ltt_label.configure(text=f"Land transfer tax: {money(ltt['net_ltt'])}")
        self.ltt_notes_label.configure(text=ltt["notes"])

        values = {
            "Down payment": down,
            "Land transfer tax": ltt["net_ltt"],
            "Less first-time buyer rebate": -ltt["fthb_rebate"],
            "Legal or notary fees": legal,
            "Home inspection": inspection,
            "Title insurance": title,
            "Moving costs": moving,
            "Other": other,
            "Total upfront cash required": total,
        }
        for key, value in values.items():
            self.rows[key].configure(text=money(value))
            self.rows[key].configure(text_color="#2E7D32" if value < 0 else "#111111")

        schedule = calc_amortization_schedule(
            mortgage_amount,
            self.state.get("rate", 5.5),
            int(self.state.get("amort", 25)),
            self.state.get("frequency", "Monthly"),
        )
        self._render_schedule(schedule)
        if schedule:
            mortgage_free_year = date.today().year + schedule[-1]["year"]
            total_interest = schedule[-1]["cumulative_interest"]
            interest_pct = total_interest / price * 100 if price else 0.0
            self.summary_label.configure(text=f"Mortgage-free date: approximately {mortgage_free_year}")
            self.interest_label.configure(
                text=f"Total interest paid: {money(total_interest)} ({interest_pct:.1f}% of purchase price)"
            )

    def _render_schedule(self, schedule: list[dict]):
        for child in self.table.winfo_children():
            child.destroy()
        headings = [
            "Year",
            "Annual Payment",
            "Principal Paid",
            "Interest Paid",
            "Remaining Balance",
            "Cumulative Interest",
        ]
        for column, heading in enumerate(headings):
            self.table.grid_columnconfigure(column, weight=1)
            ctk.CTkLabel(self.table, text=heading, font=ctk.CTkFont(weight="bold")).grid(
                row=0, column=column, padx=4, pady=4, sticky="ew"
            )
        for row_index, row in enumerate(schedule, start=1):
            colour = "#F6F8FA" if row_index % 2 else "#FFFFFF"
            values = [
                str(row["year"]),
                money(row["annual_payment"]),
                money(row["principal_paid"]),
                money(row["interest_paid"]),
                money(row["balance"]),
                money(row["cumulative_interest"]),
            ]
            for column, value in enumerate(values):
                ctk.CTkLabel(self.table, text=value, fg_color=colour, corner_radius=0).grid(
                    row=row_index, column=column, padx=1, pady=1, sticky="ew"
                )

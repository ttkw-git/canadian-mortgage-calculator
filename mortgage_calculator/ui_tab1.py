from __future__ import annotations

import customtkinter as ctk

from calculator import calc_cmhc, calc_max_affordable, calc_stress_test
from constants import DEFAULT_HEATING, DEFAULT_PROPERTY_TAX, PROVINCES
from ui_helpers import divider, entry, label, money, parse_float, pct, ratio_colour, section


class Tab1:
    def __init__(self, parent, state: dict, on_change_callback):
        self.parent = parent
        self.state = state
        self.on_change_callback = on_change_callback
        self._updating = False

        self.frame = ctk.CTkScrollableFrame(parent)
        self.frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.frame.grid_columnconfigure((0, 1), weight=1)

        self.left = ctk.CTkFrame(self.frame)
        self.right = ctk.CTkFrame(self.frame)
        self.left.grid(row=0, column=0, padx=8, pady=8, sticky="nsew")
        self.right.grid(row=0, column=1, padx=8, pady=8, sticky="nsew")
        self.left.grid_columnconfigure(0, weight=1)
        self.right.grid_columnconfigure(0, weight=1)

        self.province_var = ctk.StringVar(value=state["province"])
        self.city_var = ctk.StringVar(value=state.get("city", ""))
        self.fthb_var = ctk.BooleanVar(value=state["is_fthb"])
        self.coborrower_on_var = ctk.BooleanVar(value=False)
        self.income_var = ctk.StringVar(value="")
        self.coborrower_var = ctk.StringVar(value="")
        self.debts_var = ctk.StringVar(value="0")
        self.heating_var = ctk.StringVar(value=str(int(DEFAULT_HEATING)))
        self.tax_var = ctk.StringVar(value=str(int(DEFAULT_PROPERTY_TAX)))
        self.condo_var = ctk.StringVar(value="0")
        self.credit_var = ctk.StringVar(value="680+")
        self.down_pct_var = ctk.StringVar(value="10")
        self.rate_var = ctk.StringVar(value="5.5")
        self.amort_var = ctk.StringVar(value="25")

        self._build_inputs()
        self._build_results()
        for var in (
            self.province_var,
            self.city_var,
            self.income_var,
            self.coborrower_var,
            self.debts_var,
            self.heating_var,
            self.tax_var,
            self.condo_var,
            self.down_pct_var,
            self.rate_var,
            self.amort_var,
        ):
            var.trace_add("write", self._on_input)
        self.fthb_var.trace_add("write", self._on_input)
        self.coborrower_on_var.trace_add("write", self._toggle_coborrower)

    def _build_inputs(self):
        row = 0
        section(self.left, "Your Profile", row)
        row += 1
        label(self.left, "Province", row)
        row += 1
        ctk.CTkOptionMenu(self.left, values=PROVINCES, variable=self.province_var).grid(
            row=row, column=0, padx=8, pady=(0, 8), sticky="ew"
        )
        row += 1
        label(self.left, "City", row)
        row += 1
        entry(self.left, self.city_var, row)
        row += 1
        ctk.CTkSwitch(self.left, text="First-time home buyer", variable=self.fthb_var).grid(
            row=row, column=0, padx=8, pady=8, sticky="w"
        )
        row += 1
        label(self.left, "Annual gross income", row)
        row += 1
        entry(self.left, self.income_var, row)
        row += 1
        ctk.CTkSwitch(self.left, text="Add co-borrower", variable=self.coborrower_on_var).grid(
            row=row, column=0, padx=8, pady=8, sticky="w"
        )
        row += 1
        self.coborrower_label = label(self.left, "Co-borrower income", row)
        row += 1
        self.coborrower_entry = entry(self.left, self.coborrower_var, row)
        row += 1
        for text, var in (
            ("Monthly debts", self.debts_var),
            ("Estimated monthly heating", self.heating_var),
            ("Estimated monthly property tax", self.tax_var),
            ("Monthly condo fee", self.condo_var),
        ):
            label(self.left, text, row)
            row += 1
            entry(self.left, var, row)
            row += 1
        label(self.left, "Credit score range", row)
        row += 1
        ctk.CTkOptionMenu(self.left, values=["< 600", "600-679", "680+"], variable=self.credit_var).grid(
            row=row, column=0, padx=8, pady=(0, 8), sticky="ew"
        )
        row += 1
        label(self.left, "Assumed down payment percentage", row)
        row += 1
        entry(self.left, self.down_pct_var, row)
        row += 1
        label(self.left, "Assumed interest rate percentage", row)
        row += 1
        entry(self.left, self.rate_var, row)
        row += 1
        label(self.left, "Amortization", row)
        row += 1
        self.amort_menu = ctk.CTkOptionMenu(self.left, values=["5", "10", "15", "20", "25", "30"], variable=self.amort_var)
        self.amort_menu.grid(row=row, column=0, padx=8, pady=(0, 8), sticky="ew")
        self._updating = True
        self._toggle_coborrower()
        self._updating = False

    def _build_results(self):
        section(self.right, "What You Can Afford", 0)
        self.max_price_label = ctk.CTkLabel(self.right, text="Max home price: $0.00", font=ctk.CTkFont(size=26, weight="bold"))
        self.max_price_label.grid(row=1, column=0, padx=8, pady=10, sticky="ew")
        self.max_mortgage_label = label(self.right, "Max mortgage: $0.00", 2)
        self.limiting_label = label(self.right, "Limiting factor: Income", 3)
        divider(self.right, 4)
        section(self.right, "Debt Service Ratios", 5)
        self.gds_bar = ctk.CTkProgressBar(self.right)
        self.gds_bar.grid(row=6, column=0, padx=8, pady=(8, 2), sticky="ew")
        self.gds_label = label(self.right, "GDS: 0.00% / 39.00% max", 7)
        self.tds_bar = ctk.CTkProgressBar(self.right)
        self.tds_bar.grid(row=8, column=0, padx=8, pady=(8, 2), sticky="ew")
        self.tds_label = label(self.right, "TDS: 0.00% / 44.00% max", 9)
        self.qualifying_label = label(self.right, "Qualifying rate: 0.00%", 10)
        self.verdict_box = ctk.CTkTextbox(self.right, height=120, wrap="word")
        self.verdict_box.grid(row=11, column=0, padx=8, pady=12, sticky="ew")
        self.verdict_box.configure(state="disabled")

    def _toggle_coborrower(self, *_args):
        visible = self.coborrower_on_var.get()
        if visible:
            self.coborrower_label.grid()
            self.coborrower_entry.grid()
        else:
            self.coborrower_label.grid_remove()
            self.coborrower_entry.grid_remove()
            self.coborrower_var.set("")
        if not self._updating:
            self._on_input()

    def _on_input(self, *_args):
        if self._updating:
            return
        self.state.update(
            {
                "province": self.province_var.get(),
                "city": self.city_var.get(),
                "is_fthb": self.fthb_var.get(),
                "income": parse_float(self.income_var.get()),
                "coborrower_income": parse_float(self.coborrower_var.get()) if self.coborrower_on_var.get() else 0.0,
                "monthly_debts": parse_float(self.debts_var.get()),
                "heating": parse_float(self.heating_var.get(), DEFAULT_HEATING),
                "property_tax": parse_float(self.tax_var.get(), DEFAULT_PROPERTY_TAX),
                "condo_fee": parse_float(self.condo_var.get()),
            }
        )
        try:
            amort = int(parse_float(self.amort_var.get(), 25))
        except ValueError:
            amort = 25
        self.state["amort"] = amort
        self.state["rate"] = parse_float(self.rate_var.get(), self.state.get("rate", 5.5))
        self.on_change_callback()

    def refresh(self):
        annual_income = self.state.get("income", 0.0) + self.state.get("coborrower_income", 0.0)
        down_pct = parse_float(self.down_pct_var.get(), 10.0)
        rate = parse_float(self.rate_var.get(), 5.5)
        amort = int(parse_float(self.amort_var.get(), 25))

        if annual_income <= 0:
            self._set_result_text("Please enter income to estimate affordability.")
            return

        result = calc_max_affordable(
            annual_income,
            self.state.get("monthly_debts", 0.0),
            self.state.get("property_tax", 0.0),
            self.state.get("heating", 0.0),
            self.state.get("condo_fee", 0.0),
            rate,
            amort,
            down_pct,
            self.state.get("is_fthb", False),
        )
        down = result["max_price"] * down_pct / 100
        cmhc = calc_cmhc(result["max_price"], down)
        stress = calc_stress_test(
            rate,
            result["max_mortgage"],
            amort,
            annual_income / 12,
            self.state.get("property_tax", 0.0),
            self.state.get("heating", 0.0),
            self.state.get("condo_fee", 0.0),
            self.state.get("monthly_debts", 0.0),
            cmhc["required"],
        )
        self.max_price_label.configure(text=f"Max home price: {money(result['max_price'])}")
        self.max_mortgage_label.configure(text=f"Max mortgage: {money(result['max_mortgage'])}")
        self.limiting_label.configure(text=f"Limiting factor: {result['limiting_ratio']}")
        self._update_ratio("GDS", self.gds_bar, self.gds_label, stress["gds"], stress["gds_limit"])
        self._update_ratio("TDS", self.tds_bar, self.tds_label, stress["tds"], stress["tds_limit"])
        self.qualifying_label.configure(text=f"Qualifying rate: {pct(stress['qualifying_rate'])}")
        verdict = (
            f"Based on {money(annual_income)} combined annual income with {down_pct:.1f}% down, "
            f"you may qualify for a home up to {money(result['max_price'])} in {self.state['province']}. "
            f"Your {result['limiting_ratio']} ratio is the binding constraint."
        )
        self._set_result_text(verdict)

    def _update_ratio(self, name, bar, text_label, value, limit):
        bar.set(0 if limit <= 0 else min(value / limit, 1))
        colour = ratio_colour(value, limit)
        bar.configure(progress_color=colour)
        text_label.configure(text=f"{name}: {pct(value * 100)} / {pct(limit * 100)} max", text_color=colour)

    def _set_result_text(self, text: str):
        self.verdict_box.configure(state="normal")
        self.verdict_box.delete("1.0", "end")
        self.verdict_box.insert("1.0", text)
        self.verdict_box.configure(state="disabled")

from __future__ import annotations

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

from calculator import calc_amortization_schedule, calc_cmhc, calc_min_down_payment, calc_payment, calc_stress_test
from charts import draw_amortization_area, draw_payment_pie
from constants import PAYMENT_FREQUENCIES
from ui_helpers import divider, entry, label, money, parse_float, pct, ratio_colour, section


class Tab2:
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

        self.price_var = ctk.StringVar(value=str(int(state["price"])))
        self.down_var = ctk.StringVar(value=str(int(state["down"])))
        self.down_pct_var = ctk.StringVar(value=f"{state['down'] / state['price'] * 100:.2f}")
        self.rate_var = ctk.StringVar(value=str(state["rate"]))
        self.amort_var = ctk.StringVar(value=str(state["amort"]))
        self.frequency_var = ctk.StringVar(value=state["frequency"])

        self._build_inputs()
        self._build_results()
        self._build_charts()

        for var in (self.price_var, self.down_var, self.rate_var, self.amort_var, self.frequency_var):
            var.trace_add("write", self._on_input)
        self.down_pct_var.trace_add("write", self._on_down_pct)

    def _build_inputs(self):
        row = 0
        section(self.left, "Property and Down Payment", row)
        row += 1
        label(self.left, "Property price", row)
        row += 1
        entry(self.left, self.price_var, row)
        row += 1
        self.min_down_label = label(self.left, "Minimum down payment: $0.00 (0.0%)", row)
        row += 1
        label(self.left, "Down payment amount", row)
        row += 1
        entry(self.left, self.down_var, row)
        row += 1
        label(self.left, "Down payment percentage", row)
        row += 1
        entry(self.left, self.down_pct_var, row)
        row += 1
        self.cmhc_status_label = label(self.left, "CMHC insurance: Not required", row)
        row += 1
        divider(self.left, row)
        row += 1
        section(self.left, "Mortgage Terms", row)
        row += 1
        label(self.left, "Contract interest rate percentage", row)
        row += 1
        entry(self.left, self.rate_var, row)
        row += 1
        label(self.left, "Amortization", row)
        row += 1
        self.amort_menu = ctk.CTkOptionMenu(self.left, values=["5", "10", "15", "20", "25", "30"], variable=self.amort_var)
        self.amort_menu.grid(row=row, column=0, padx=8, pady=(0, 8), sticky="ew")
        row += 1
        label(self.left, "Payment frequency", row)
        row += 1
        ctk.CTkOptionMenu(self.left, values=list(PAYMENT_FREQUENCIES), variable=self.frequency_var).grid(
            row=row, column=0, padx=8, pady=(0, 8), sticky="ew"
        )
        row += 1
        label(self.left, "Payments use Canadian semi-annual compounding.", row, text_color="#555555")

    def _build_results(self):
        self.cmhc_label = self._card(0, "CMHC Details")
        self.stress_label = self._card(1, "Stress Test Result")
        self.payment_label = self._card(2, "Your Payment")
        self.cost_label = self._card(3, "Cost Over Time")

    def _card(self, row: int, title: str):
        card = ctk.CTkFrame(self.right)
        card.grid(row=row, column=0, padx=8, pady=8, sticky="ew")
        card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=15, weight="bold"), anchor="w").grid(
            row=0, column=0, padx=10, pady=(10, 4), sticky="ew"
        )
        text = ctk.CTkLabel(card, text="", justify="left", anchor="w")
        text.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="ew")
        return text

    def _build_charts(self):
        chart_frame = ctk.CTkFrame(self.frame)
        chart_frame.grid(row=1, column=0, columnspan=2, padx=8, pady=8, sticky="nsew")
        self.fig, (self.ax_pie, self.ax_area) = plt.subplots(1, 2, figsize=(10, 3.5))
        self.fig.tight_layout()
        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)

    def _on_down_pct(self, *_args):
        if self._updating:
            return
        price = parse_float(self.price_var.get())
        pct_value = parse_float(self.down_pct_var.get())
        if price > 0:
            self._updating = True
            self.down_var.set(f"{price * pct_value / 100:.2f}")
            self._updating = False
        self._on_input()

    def _on_input(self, *_args):
        if self._updating:
            return
        price = parse_float(self.price_var.get())
        down = parse_float(self.down_var.get())
        if price > 0:
            current_pct = down / price * 100
            if abs(current_pct - parse_float(self.down_pct_var.get())) > 0.02:
                self._updating = True
                self.down_pct_var.set(f"{current_pct:.2f}")
                self._updating = False
        self.state.update(
            {
                "price": price,
                "down": down,
                "rate": parse_float(self.rate_var.get(), 5.5),
                "amort": int(parse_float(self.amort_var.get(), 25)),
                "frequency": self.frequency_var.get(),
            }
        )
        self.on_change_callback()

    def refresh(self):
        price = self.state.get("price", 0.0)
        down = self.state.get("down", 0.0)
        rate = self.state.get("rate", 5.5)
        amort = int(self.state.get("amort", 25))
        frequency = self.state.get("frequency", "Monthly")
        min_down = calc_min_down_payment(price)
        min_pct = min_down / price * 100 if price else 0
        cmhc = calc_cmhc(price, down)
        principal = cmhc["insured_mortgage"]
        payment = calc_payment(principal, rate, amort, frequency)
        monthly_pi = calc_payment(principal, rate, amort, "Monthly")["payment"]
        monthly_income = (self.state.get("income", 0.0) + self.state.get("coborrower_income", 0.0)) / 12
        stress = calc_stress_test(
            rate,
            principal,
            amort,
            monthly_income,
            self.state.get("property_tax", 0.0),
            self.state.get("heating", 0.0),
            self.state.get("condo_fee", 0.0),
            self.state.get("monthly_debts", 0.0),
            cmhc["required"],
        )
        schedule = calc_amortization_schedule(principal, rate, amort, frequency)
        first_interest = schedule[0]["interest_paid"] / 12 if schedule else 0.0
        first_principal = max(monthly_pi - first_interest, 0.0)
        cmhc_monthly = cmhc["premium_amount"] / max(amort * 12, 1) if cmhc["required"] else 0.0

        self.min_down_label.configure(text=f"Minimum down payment: {money(min_down)} ({min_pct:.1f}%)")
        status_colour = "#C62828" if cmhc["required"] else "#2E7D32"
        self.cmhc_status_label.configure(
            text=f"CMHC insurance: {'Required' if cmhc['required'] else 'Not required'}",
            text_color=status_colour,
        )
        self.cmhc_label.configure(
            text=(
                f"CMHC premium: {pct(cmhc['premium_rate'])} = {money(cmhc['premium_amount'])} added to mortgage\n"
                f"Insured mortgage amount: {money(principal)}"
            )
        )
        status = "PASS" if stress["pass"] else "FAIL"
        stress_colour = "#2E7D32" if stress["pass"] else "#C62828"
        self.stress_label.configure(
            text=(
                f"Qualifying rate used: {pct(stress['qualifying_rate'])}\n"
                f"Status: {status}\n"
                f"GDS: {pct(stress['gds'] * 100)} / {pct(stress['gds_limit'] * 100)}\n"
                f"TDS: {pct(stress['tds'] * 100)} / {pct(stress['tds_limit'] * 100)}"
            ),
            text_color=stress_colour,
        )
        self.payment_label.configure(
            text=(
                f"{frequency} payment: {money(payment['payment'])}\n"
                f"Monthly principal and interest: {money(monthly_pi)} + tax: "
                f"{money(self.state.get('property_tax', 0.0))} + heat: {money(self.state.get('heating', 0.0))}"
            )
        )
        interest_pct = payment["total_interest"] / price * 100 if price else 0.0
        self.cost_label.configure(
            text=(
                f"Total interest paid: {money(payment['total_interest'])}\n"
                f"Total amount paid: {money(payment['total_paid'])}\n"
                f"Interest as percentage of purchase price: {interest_pct:.1f}%"
            )
        )
        draw_payment_pie(
            self.ax_pie,
            first_principal,
            first_interest,
            self.state.get("property_tax", 0.0),
            self.state.get("heating", 0.0),
            cmhc_monthly,
        )
        draw_amortization_area(self.ax_area, schedule)
        self.fig.tight_layout()
        self.canvas.draw_idle()


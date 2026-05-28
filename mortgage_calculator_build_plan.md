# Canadian First-Time Buyer Mortgage Calculator - Build Plan

## Goal

Build a desktop GUI mortgage calculator for Canadian first-time home buyers.
The app should be written in Python with CustomTkinter, use light mode by
default, and update calculations in real time without requiring a "Calculate"
button.

Do not use emoji in code, tab labels, button labels, GUI text, or comments.

This is an educational planning tool, not financial advice. Add a short
disclaimer in the GUI footer or About section that final mortgage approval,
taxes, rebates, and fees must be confirmed with a lender, lawyer/notary, or
government source.

---

## Project Setup

### Directory structure

```text
mortgage_calculator/
|-- main.py              # Entry point; launches the app
|-- calculator.py        # Financial calculation logic; pure functions only
|-- ltt_rules.py         # Land transfer tax rules by province
|-- ui_tab1.py           # Tab 1: Buyer Profile and Affordability
|-- ui_tab2.py           # Tab 2: Mortgage Calculator
|-- ui_tab3.py           # Tab 3: Closing Costs and Schedule
|-- charts.py            # Matplotlib chart helpers
|-- constants.py         # Rates, province list, defaults
`-- pyproject.toml       # uv-managed dependencies
```

### Dependencies

```toml
[project]
name = "mortgage-calculator"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "customtkinter>=5.2.2",
    "matplotlib>=3.8.0",
    "pillow>=10.0.0",
]
```

### Install and run

```bash
uv venv
uv sync
uv run python main.py
```

---

## constants.py

```python
APP_TITLE = "Canadian Mortgage Calculator"
APP_WIDTH = 1200
APP_HEIGHT = 780

DEFAULT_PROVINCE = "Manitoba"
DEFAULT_HEATING = 150.0
DEFAULT_PROPERTY_TAX = 300.0
DEFAULT_LEGAL_FEES = 2000.0
DEFAULT_INSPECTION = 500.0
DEFAULT_TITLE_INSURANCE = 300.0
DEFAULT_MOVING_COSTS = 0.0
DEFAULT_OTHER_CLOSING = 0.0

# CMHC insurance premium rates by down payment percentage.
# Rates shown as premium percentage of the base mortgage amount.
CMHC_PREMIUMS = {
    (5.00, 9.99): 4.00,
    (10.00, 14.99): 3.10,
    (15.00, 19.99): 2.80,
}

PROVINCES = [
    "Alberta",
    "British Columbia",
    "Manitoba",
    "New Brunswick",
    "Newfoundland and Labrador",
    "Nova Scotia",
    "Ontario",
    "Prince Edward Island",
    "Quebec",
    "Saskatchewan",
]

PAYMENT_FREQUENCIES = {
    "Monthly": 12,
    "Bi-Weekly": 26,
    "Accelerated Bi-Weekly": 26,
    "Weekly": 52,
    "Accelerated Weekly": 52,
}

STRESS_TEST_FLOOR = 5.25
STRESS_TEST_BUFFER = 2.0

INSURED_PRICE_CAP = 1_500_000.0
CONVENTIONAL_DOWN_PAYMENT_PCT = 20.0
```

---

## calculator.py

All functions should be pure. They must not import GUI modules, mutate global
state, or perform file/network I/O. Each function returns either a scalar,
dictionary, or list of dictionaries.

### `calc_min_down_payment(price: float) -> float`

Rules:

- Price <= 500,000: 5% of price
- 500,000 < price < 1,500,000: 25,000 + 10% of the amount above 500,000
- Price >= 1,500,000: 20% of price because insured mortgage rules do not apply

### `calc_cmhc(price: float, down: float) -> dict`

Return shape:

```python
{
    "required": bool,
    "down_pct": float,
    "premium_rate": float,
    "premium_amount": float,
    "insured_mortgage": float,
}
```

Logic:

- If price <= 0, return zeros and `required = False`.
- Calculate `down_pct = down / price * 100`.
- If `down_pct >= 20` or `price >= 1_500_000`, CMHC insurance is not available
  or not required; return `required = False`, premium fields as zero, and
  `insured_mortgage = price - down`.
- Otherwise, find the matching premium bracket from `CMHC_PREMIUMS`.
- `premium_amount = premium_rate / 100 * (price - down)`.
- `insured_mortgage = (price - down) + premium_amount`.

### `calc_payment(principal: float, annual_rate: float, amort_years: int, frequency: str) -> dict`

Canadian fixed mortgage payments are commonly calculated using semi-annual
compounding converted to the selected payment frequency.

Formula:

```text
semi_annual_rate = annual_rate / 2 / 100
effective_annual = (1 + semi_annual_rate) ** 2 - 1
periods_per_year = PAYMENT_FREQUENCIES[frequency]
periodic_rate = (1 + effective_annual) ** (1 / periods_per_year) - 1
n_payments = amort_years * periods_per_year
payment = principal * periodic_rate / (1 - (1 + periodic_rate) ** -n_payments)
```

Accelerated payments:

- For "Accelerated Bi-Weekly", first calculate the normal monthly payment and
  divide it by 2.
- For "Accelerated Weekly", first calculate the normal monthly payment and
  divide it by 4.
- Simulate the balance payoff period to estimate the effective amortization and
  total interest for accelerated frequencies.

Return shape:

```python
{
    "payment": float,
    "total_paid": float,
    "total_interest": float,
    "effective_amort": float,
}
```

### `calc_stress_test(...) -> dict`

Signature:

```python
def calc_stress_test(
    contract_rate: float,
    principal: float,
    amort_years: int,
    monthly_income: float,
    monthly_tax: float,
    monthly_heat: float,
    monthly_condo: float,
    monthly_other_debts: float,
    insured: bool,
) -> dict:
```

Logic:

```text
qualifying_rate = max(contract_rate + 2.0, 5.25)
stress_payment = monthly payment at qualifying_rate
gds_numerator = stress_payment + monthly_tax + monthly_heat + 0.5 * monthly_condo
gds = gds_numerator / monthly_income
tds = (gds_numerator + monthly_other_debts) / monthly_income
gds_limit = 0.39 if insured else 0.32
tds_limit = 0.44 if insured else 0.40
```

Return shape:

```python
{
    "qualifying_rate": float,
    "stress_payment": float,
    "gds": float,
    "tds": float,
    "gds_limit": float,
    "tds_limit": float,
    "gds_pass": bool,
    "tds_pass": bool,
    "pass": bool,
}
```

If `monthly_income <= 0`, return a failure result with ratios set to zero and
include an `"error"` field.

### `calc_max_affordable(...) -> dict`

Signature:

```python
def calc_max_affordable(
    annual_income: float,
    monthly_debts: float,
    monthly_tax: float,
    monthly_heat: float,
    monthly_condo: float,
    annual_rate: float,
    amort_years: int,
    down_pct: float,
    is_fthb: bool,
) -> dict:
```

Use binary search to find the maximum property price where both GDS and TDS pass
under the stress test. Use the selected down payment percentage to estimate the
mortgage principal, then apply CMHC premium logic if applicable.

Return shape:

```python
{
    "max_price": float,
    "max_mortgage": float,
    "limiting_ratio": str,
}
```

Notes:

- Use 39% GDS and 44% TDS for insured estimates.
- Use 32% GDS and 40% TDS for uninsured estimates.
- `is_fthb` should affect available amortization options in the UI, not the debt
  service formula itself.

### `calc_amortization_schedule(...) -> list[dict]`

Signature:

```python
def calc_amortization_schedule(
    principal: float,
    annual_rate: float,
    amort_years: int,
    frequency: str = "Monthly",
) -> list[dict]:
```

Produce a year-by-year schedule. Use the same Canadian effective periodic rate
method as `calc_payment`, then aggregate rows by year.

Each row:

```python
{
    "year": int,
    "annual_payment": float,
    "principal_paid": float,
    "interest_paid": float,
    "balance": float,
    "cumulative_interest": float,
}
```

---

## ltt_rules.py

Implement:

```python
def calc_ltt(
    price: float,
    province: str,
    city: str,
    is_fthb: bool,
    mortgage_amount: float = 0.0,
) -> dict:
```

Return shape:

```python
{
    "provincial_ltt": float,
    "municipal_ltt": float,
    "fthb_rebate": float,
    "net_ltt": float,
    "notes": str,
}
```

Use a shared helper for marginal tax calculations:

```python
def calc_marginal_tax(amount: float, brackets: list[tuple[float, float]]) -> float:
    ...
```

Each bracket tuple should be `(upper_limit, rate_as_decimal)`, where
`upper_limit` is the top of the bracket and the final bracket can use
`float("inf")`.

### Province rules to implement

#### Ontario

Provincial marginal brackets:

- 0.5% on first 55,000
- 1.0% on 55,000.01 to 250,000
- 1.5% on 250,000.01 to 400,000
- 2.0% on 400,000.01 to 2,000,000
- 2.5% above 2,000,000

First-time buyer provincial rebate:

- `min(provincial_ltt, 4000)`

Toronto municipal LTT:

- Apply only when `city.strip().lower() == "toronto"`.
- Use the same bracket structure as Ontario provincial LTT.
- Toronto first-time buyer rebate: `min(toronto_ltt, 4475)`.

#### British Columbia

Property transfer tax brackets:

- 1% on first 200,000
- 2% on 200,000.01 to 2,000,000
- 3% above 2,000,000

First-time buyer exemption for eligible existing homes:

- Full exemption if price <= 500,000.
- For price > 500,000 and <= 835,000, apply an 8,000 exemption.
- For price > 835,000 and < 860,000, phase out the 8,000 exemption
  proportionally to zero.
- No first-time buyer exemption at price >= 860,000.

Keep this rule in one helper function so thresholds can be updated easily.

Newly built home exemptions are out of scope for version 1 unless a separate
`is_new_build` input is added.

#### Manitoba

Marginal brackets:

- 0% on first 30,000
- 0.5% on 30,000.01 to 90,000
- 1.0% on 90,000.01 to 150,000
- 1.5% on 150,000.01 to 200,000
- 2.0% above 200,000

No first-time buyer rebate.

#### Quebec

Use Montreal as the default Quebec rule in version 1.

Montreal welcome tax brackets:

- 0.5% on first 58,900
- 1.0% on 58,900.01 to 294,600
- 1.5% on 294,600.01 to 552,300
- 2.0% on 552,300.01 to 1,104,700
- 2.5% on 1,104,700.01 to 2,136,500
- 3.0% above 2,136,500

No first-time buyer rebate.

#### Nova Scotia

- Use 1.5% of purchase price as a default deed transfer tax estimate.
- Add a note that the rate varies by municipality.

#### New Brunswick

- 1.0% of purchase price.

#### Prince Edward Island

- 1.0% of purchase price.
- First-time buyer exemption: full exemption if price < 200,000 and the home is
  a primary residence. In version 1, assume primary residence when `is_fthb` is
  true.

#### Newfoundland and Labrador

- Use 0.4% of purchase price as a registration fee estimate.
- Add a note that this is a simplified estimate.

#### Alberta

No land transfer tax. Estimate title registration fees:

- Property portion: `50 + 2 * ceil(price / 5000)`
- Mortgage portion: `50 + 1.50 * ceil(mortgage_amount / 5000)`
- Return the combined amount as `provincial_ltt`.
- Notes: `"Alberta: title registration fee only."`

#### Saskatchewan

- 0.4% of purchase price.
- No first-time buyer rebate.

---

## main.py

```python
import customtkinter as ctk

from constants import APP_HEIGHT, APP_TITLE, APP_WIDTH
from ui_tab1 import Tab1
from ui_tab2 import Tab2
from ui_tab3 import Tab3


class MortgageApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry(f"{APP_WIDTH}x{APP_HEIGHT}")
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.state = {
            "province": "Manitoba",
            "city": "",
            "is_fthb": True,
            "is_new_build": False,
            "price": 500000.0,
            "down": 50000.0,
            "rate": 5.5,
            "amort": 25,
            "frequency": "Monthly",
            "income": 0.0,
            "coborrower_income": 0.0,
            "monthly_debts": 0.0,
            "heating": 150.0,
            "property_tax": 300.0,
            "condo_fee": 0.0,
        }

        self.tabview = ctk.CTkTabview(self, width=APP_WIDTH - 20, height=APP_HEIGHT - 60)
        self.tabview.pack(padx=10, pady=10, fill="both", expand=True)

        self.tabview.add("Buyer Profile")
        self.tabview.add("Mortgage")
        self.tabview.add("Costs and Schedule")

        self.tab1 = Tab1(
            self.tabview.tab("Buyer Profile"),
            self.state,
            self._on_state_change,
        )
        self.tab2 = Tab2(
            self.tabview.tab("Mortgage"),
            self.state,
            self._on_state_change,
        )
        self.tab3 = Tab3(
            self.tabview.tab("Costs and Schedule"),
            self.state,
            self._on_state_change,
        )

    def _on_state_change(self):
        self.tab1.refresh()
        self.tab2.refresh()
        self.tab3.refresh()


if __name__ == "__main__":
    app = MortgageApp()
    app.mainloop()
```

### Shared state pattern

- Each tab reads from and writes to the shared `self.state` dictionary.
- After a tab updates state, it calls `self.on_change_callback()`.
- `_on_state_change()` refreshes every tab so dependent values stay in sync.
- Guard against recursive refresh loops by only calling the callback from direct
  user input handlers, not from every programmatic widget update.

---

## Tab 1: Buyer Profile and Affordability

### Layout

Use a `CTkScrollableFrame` with two columns.

### Left column inputs

1. Section header: "Your Profile"
2. Province option menu from `PROVINCES`, default "Manitoba"
3. City entry, used for Toronto municipal LTT and Quebec/Montreal notes
4. Switch: "First-time home buyer"
5. Annual gross income entry
6. Switch: "Add co-borrower"
7. Co-borrower income entry, shown only when co-borrower switch is on
8. Monthly debts entry
9. Estimated monthly heating entry, default 150
10. Estimated monthly property tax entry, default 300
11. Monthly condo fee entry, default 0
12. Credit score range option menu:
    - "< 600"
    - "600-679"
    - "680+"
13. Assumed down payment percentage entry, default 10
14. Assumed interest rate percentage entry, default 5.5
15. Amortization option menu

### Right column results

1. Section header: "What You Can Afford"
2. Large label: "Max home price: $XXX,XXX"
3. Sub-label: "Max mortgage: $XXX,XXX"
4. Sub-label: "Limiting factor: GDS" or "Limiting factor: TDS"
5. Divider
6. Section header: "Debt Service Ratios"
7. GDS progress bar and label: `"34.2% / 39.0% max"`
8. TDS progress bar and label: `"41.5% / 44.0% max"`
9. Qualifying rate label: `"Qualifying rate: 7.50%"`
10. Read-only verdict textbox, for example:

```text
Based on $120,000 combined income with 10% down, you may qualify for a home up
to $680,000 in Manitoba. Your TDS ratio is the binding constraint. First-time
buyer: 30-year amortization may be available depending on lender and insurance
eligibility.
```

### Behaviour

- Bind input fields to one `_recalculate()` method.
- Use `trace_add("write")` for `StringVar` and switch variables.
- Validate numeric fields.
- Show a red border on invalid fields.
- Disable results and show `"Please fix input errors above."` when inputs are
  invalid.

---

## Tab 2: Mortgage Calculator

### Left column inputs

1. Section header: "Property and Down Payment"
2. Property price entry
3. Hint label: `"Minimum down payment: $XX,XXX (X.X%)"`
4. Down payment amount entry
5. Down payment percentage entry
6. Status label: `"CMHC insurance: Required"` or `"CMHC insurance: Not required"`
7. Divider
8. Section header: "Mortgage Terms"
9. Contract interest rate entry
10. Amortization option menu:
    - 5, 10, 15, 20, 25 years
    - 30 years only when the user is a first-time buyer or the property is a new
      build, subject to insured mortgage eligibility and lender rules
11. Payment frequency option menu
12. Note label: `"Payments use Canadian semi-annual compounding."`

### Right column result cards

Use cards for individual result groups only. Keep cards simple and avoid nested
cards.

Card 1: CMHC Details

- `"CMHC premium: 4.00% = $XX,XXX added to mortgage"`
- `"Insured mortgage amount: $XXX,XXX"`
- Hide or grey out this card when CMHC is not required.

Card 2: Stress Test Result

- `"Qualifying rate used: 7.50%"`
- Large status: `"PASS"` or `"FAIL"`
- `"GDS: 34.2% / 39.0%"`
- `"TDS: 40.1% / 44.0%"`

Card 3: Your Payment

- Primary label for selected frequency, such as `"Monthly payment: $X,XXX"`
- Sub-label: `"Principal and interest: $X,XXX + tax: $XXX + heat: $XXX"`
- If weekly or bi-weekly is selected, show the selected frequency prominently
  and the monthly equivalent as secondary text.

Card 4: Cost Over Time

- `"Total interest paid: $XXX,XXX"`
- `"Total amount paid: $XXX,XXX"`
- `"Interest as percentage of purchase price: XX.X%"`

### Charts section

Below both columns, use one full-width chart frame with two charts:

1. Payment composition pie chart:
   - Principal repayment
   - Interest
   - Property tax
   - Heating
   - CMHC premium estimate if applicable

2. Amortization area chart:
   - X-axis: year
   - Area 1: cumulative principal paid
   - Area 2: cumulative interest paid
   - Add a vertical marker at the first year where cumulative principal paid
     exceeds cumulative interest paid.

Charts should update in place using `fig.clear()` or `ax.clear()` plus
`canvas.draw()`. Do not create a new figure on every recalculation.

---

## Tab 3: Closing Costs and Schedule

### Top section: closing costs

Use two columns.

Left column inputs:

1. Section header: "Closing Cost Inputs"
2. Read-only province display
3. Read-only first-time buyer display
4. City entry or read-only city display from shared state
5. Read-only land transfer tax display
6. Legal or notary fees entry, default 2000
7. Home inspection entry, default 500
8. Title insurance entry, default 300
9. Moving costs entry, default 0
10. Other closing costs entry, default 0

Right column results:

1. Section header: "Total Cash Required on Closing Day"
2. Itemized labels:
   - Down payment
   - Land transfer tax
   - Less first-time buyer rebate
   - Legal or notary fees
   - Home inspection
   - Title insurance
   - Moving costs
   - Other
   - Total upfront cash required
3. Note label: `"Land transfer tax and closing costs are usually paid in cash at closing."`

### Bottom section: amortization schedule

1. Section header: "Year-by-Year Amortization Schedule"
2. Scrollable table using `CTkScrollableFrame`
3. Columns:
   - Year
   - Annual Payment
   - Principal Paid
   - Interest Paid
   - Remaining Balance
   - Cumulative Interest
4. Alternating row background colours for readability
5. Summary labels below table:
   - `"Mortgage-free date: Month Year"`
   - `"Total interest paid: $XXX,XXX (XX.X% of purchase price)"`

---

## charts.py

```python
def draw_payment_pie(ax, principal_payment, interest_payment, tax, heat, cmhc_monthly):
    """Draw a payment composition pie chart on the given Matplotlib axes."""
    # Clear ax, draw pie, add legend, and set title.
    # Colours:
    # principal = #2E86AB
    # interest = #E84855
    # tax = #3BB273
    # heat = #F18F01
    # cmhc = #A23B72


def draw_amortization_area(ax, schedule: list[dict]):
    """Draw cumulative principal and interest over time."""
    # X values are year numbers.
    # Y1 is cumulative principal paid.
    # Y2 is cumulative interest paid.
    # Use stackplot or fill_between.
    # Add a vertical line at the crossover year.
```

Embedding pattern:

```python
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

fig, (ax_pie, ax_area) = plt.subplots(1, 2, figsize=(10, 3.5))
canvas = FigureCanvasTkAgg(fig, master=chart_frame)
canvas.get_tk_widget().pack(fill="both", expand=True)


def update_charts():
    ax_pie.clear()
    ax_area.clear()
    draw_payment_pie(ax_pie, ...)
    draw_amortization_area(ax_area, schedule)
    canvas.draw()
```

---

## Formatting Conventions

Dollar amounts:

```python
f"${value:,.2f}"
```

Percentages:

```python
f"{value:.2f}%"
```

Ratio colours:

- Green `#2E7D32` when value is less than or equal to 85% of the limit
- Orange `#F57F17` when value is above 85% and less than or equal to 100% of the limit
- Red `#C62828` when value is above the limit

Do not use emoji or symbol-only status indicators. Use text labels such as
`PASS`, `CAUTION`, and `FAIL`.

---

## Validation Rules

| Input | Rule |
| --- | --- |
| Property price | Must be greater than 0. Warn if price is at or above 1,500,000 because insured mortgage rules do not apply. |
| Down payment amount | Must be at least the minimum down payment for the price. |
| Down payment percentage | Must be between minimum required percentage and 100%. |
| Interest rate | Must be between 0.01% and 25.00%. |
| Amortization | 5 to 25 years normally; 30 years only for eligible first-time buyers or new builds, subject to lender and insurance rules. |
| Income | Must be greater than 0 to show affordability results. |
| Monthly debts | Must be greater than or equal to 0. |
| Heating, tax, condo fees | Must be greater than or equal to 0. |

On invalid input:

- Show red border on the invalid `CTkEntry`.
- Disable affected result panels.
- Show `"Please fix input errors above."`.

---

## Canadian Mortgage Math Notes

Canadian fixed mortgage payments are commonly calculated with semi-annual
compounding converted to the selected payment period.

Correct effective periodic rate calculation:

```python
i_semi = annual_rate_pct / 100 / 2
i_eff = (1 + i_semi) ** 2 - 1
n = payments_per_year
i_period = (1 + i_eff) ** (1 / n) - 1
```

For the stress test, use the same formula but with the qualifying rate instead
of the contract rate. The stress test payment is used only for GDS/TDS checks.
The actual payment shown to the user must use the contract rate.

---

## Scope Limits

Do not implement these features in version 1:

- PDF export
- Dark mode toggle
- Data persistence or save files
- Live interest rate fetch from the internet
- French language support
- Renter, refinance, or HELOC scenarios
- Provincial income tax estimates
- Newly built home rebate/exemption calculations unless an explicit new-build
  flag and rules are added


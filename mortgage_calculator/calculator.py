from __future__ import annotations

from constants import (
    CMHC_PREMIUMS,
    INSURED_PRICE_CAP,
    PAYMENT_FREQUENCIES,
    STRESS_TEST_BUFFER,
    STRESS_TEST_FLOOR,
)


def calc_min_down_payment(price: float) -> float:
    if price <= 0:
        return 0.0
    if price <= 500_000:
        return price * 0.05
    if price < INSURED_PRICE_CAP:
        return 25_000 + (price - 500_000) * 0.10
    return price * 0.20


def calc_cmhc(price: float, down: float) -> dict:
    if price <= 0:
        return _cmhc_result(False, 0.0, 0.0, 0.0, 0.0)

    base_mortgage = max(price - down, 0.0)
    down_pct = down / price * 100
    if down_pct >= 20 or price >= INSURED_PRICE_CAP:
        return _cmhc_result(False, down_pct, 0.0, 0.0, base_mortgage)

    premium_rate = 0.0
    for (lower, upper), rate in CMHC_PREMIUMS.items():
        if lower <= down_pct <= upper:
            premium_rate = rate
            break

    if premium_rate <= 0:
        return _cmhc_result(False, down_pct, 0.0, 0.0, base_mortgage)

    premium_amount = premium_rate / 100 * base_mortgage
    return _cmhc_result(True, down_pct, premium_rate, premium_amount, base_mortgage + premium_amount)


def _cmhc_result(required: bool, down_pct: float, rate: float, amount: float, mortgage: float) -> dict:
    return {
        "required": required,
        "down_pct": down_pct,
        "premium_rate": rate,
        "premium_amount": amount,
        "insured_mortgage": mortgage,
    }


def periodic_rate(annual_rate: float, periods_per_year: int) -> float:
    if annual_rate <= 0:
        return 0.0
    semi_annual_rate = annual_rate / 2 / 100
    effective_annual = (1 + semi_annual_rate) ** 2 - 1
    return (1 + effective_annual) ** (1 / periods_per_year) - 1


def standard_payment(principal: float, annual_rate: float, amort_years: int, periods_per_year: int) -> float:
    if principal <= 0 or amort_years <= 0:
        return 0.0
    n_payments = amort_years * periods_per_year
    rate = periodic_rate(annual_rate, periods_per_year)
    if rate == 0:
        return principal / n_payments
    return principal * rate / (1 - (1 + rate) ** -n_payments)


def calc_payment(principal: float, annual_rate: float, amort_years: int, frequency: str) -> dict:
    periods = PAYMENT_FREQUENCIES.get(frequency, 12)
    if frequency == "Accelerated Bi-Weekly":
        payment = standard_payment(principal, annual_rate, amort_years, 12) / 2
    elif frequency == "Accelerated Weekly":
        payment = standard_payment(principal, annual_rate, amort_years, 12) / 4
    else:
        payment = standard_payment(principal, annual_rate, amort_years, periods)

    payoff = _simulate_payoff(principal, annual_rate, periods, payment, amort_years)
    return {
        "payment": payment,
        "total_paid": payoff["total_paid"],
        "total_interest": payoff["total_interest"],
        "effective_amort": payoff["payments"] / periods if periods else 0.0,
    }


def _simulate_payoff(principal: float, annual_rate: float, periods: int, payment: float, amort_years: int) -> dict:
    balance = max(principal, 0.0)
    rate = periodic_rate(annual_rate, periods)
    max_payments = max(amort_years * periods * 2, periods)
    total_interest = 0.0
    total_paid = 0.0
    payments = 0

    while balance > 0.005 and payments < max_payments:
        interest = balance * rate
        principal_paid = min(payment - interest, balance)
        if principal_paid <= 0:
            break
        actual_payment = principal_paid + interest
        balance -= principal_paid
        total_interest += interest
        total_paid += actual_payment
        payments += 1

    return {"total_paid": total_paid, "total_interest": total_interest, "payments": payments}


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
    qualifying_rate = max(contract_rate + STRESS_TEST_BUFFER, STRESS_TEST_FLOOR)
    gds_limit = 0.39 if insured else 0.32
    tds_limit = 0.44 if insured else 0.40

    if monthly_income <= 0:
        return {
            "qualifying_rate": qualifying_rate,
            "stress_payment": 0.0,
            "gds": 0.0,
            "tds": 0.0,
            "gds_limit": gds_limit,
            "tds_limit": tds_limit,
            "gds_pass": False,
            "tds_pass": False,
            "pass": False,
            "error": "Monthly income must be greater than zero.",
        }

    stress_payment = calc_payment(principal, qualifying_rate, amort_years, "Monthly")["payment"]
    gds_numerator = stress_payment + monthly_tax + monthly_heat + 0.5 * monthly_condo
    gds = gds_numerator / monthly_income
    tds = (gds_numerator + monthly_other_debts) / monthly_income
    return {
        "qualifying_rate": qualifying_rate,
        "stress_payment": stress_payment,
        "gds": gds,
        "tds": tds,
        "gds_limit": gds_limit,
        "tds_limit": tds_limit,
        "gds_pass": gds <= gds_limit,
        "tds_pass": tds <= tds_limit,
        "pass": gds <= gds_limit and tds <= tds_limit,
    }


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
    if annual_income <= 0 or down_pct <= 0:
        return {"max_price": 0.0, "max_mortgage": 0.0, "limiting_ratio": "Income"}

    monthly_income = annual_income / 12
    low = 0.0
    high = max(annual_income * 10, 250_000.0)
    best = {"price": 0.0, "mortgage": 0.0, "stress": None}

    for _ in range(8):
        down = high * down_pct / 100
        mortgage = calc_cmhc(high, down)["insured_mortgage"]
        insured = down_pct < 20 and high < INSURED_PRICE_CAP
        stress = calc_stress_test(
            annual_rate,
            mortgage,
            amort_years,
            monthly_income,
            monthly_tax,
            monthly_heat,
            monthly_condo,
            monthly_debts,
            insured,
        )
        if not stress["pass"]:
            break
        high *= 1.5

    for _ in range(70):
        mid = (low + high) / 2
        down = mid * down_pct / 100
        if down < calc_min_down_payment(mid):
            high = mid
            continue
        cmhc = calc_cmhc(mid, down)
        mortgage = cmhc["insured_mortgage"]
        insured = cmhc["required"]
        stress = calc_stress_test(
            annual_rate,
            mortgage,
            amort_years,
            monthly_income,
            monthly_tax,
            monthly_heat,
            monthly_condo,
            monthly_debts,
            insured,
        )
        if stress["pass"]:
            low = mid
            best = {"price": mid, "mortgage": mortgage, "stress": stress}
        else:
            high = mid

    stress = best["stress"]
    limiting = "GDS"
    if stress and stress["tds"] / stress["tds_limit"] >= stress["gds"] / stress["gds_limit"]:
        limiting = "TDS"
    return {"max_price": best["price"], "max_mortgage": best["mortgage"], "limiting_ratio": limiting}


def calc_amortization_schedule(
    principal: float,
    annual_rate: float,
    amort_years: int,
    frequency: str = "Monthly",
) -> list[dict]:
    periods = PAYMENT_FREQUENCIES.get(frequency, 12)
    payment = calc_payment(principal, annual_rate, amort_years, frequency)["payment"]
    rate = periodic_rate(annual_rate, periods)
    balance = max(principal, 0.0)
    cumulative_interest = 0.0
    rows = []

    for year in range(1, amort_years + 1):
        annual_payment = 0.0
        principal_paid_year = 0.0
        interest_paid_year = 0.0
        for _ in range(periods):
            if balance <= 0.005:
                break
            interest = balance * rate
            principal_paid = min(payment - interest, balance)
            if principal_paid <= 0:
                break
            actual_payment = principal_paid + interest
            balance -= principal_paid
            annual_payment += actual_payment
            principal_paid_year += principal_paid
            interest_paid_year += interest
            cumulative_interest += interest
        rows.append(
            {
                "year": year,
                "annual_payment": annual_payment,
                "principal_paid": principal_paid_year,
                "interest_paid": interest_paid_year,
                "balance": max(balance, 0.0),
                "cumulative_interest": cumulative_interest,
            }
        )
        if balance <= 0.005:
            break
    return rows


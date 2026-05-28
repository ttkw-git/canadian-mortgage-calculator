from __future__ import annotations

import math


def calc_marginal_tax(amount: float, brackets: list[tuple[float, float]]) -> float:
    tax = 0.0
    previous = 0.0
    for upper, rate in brackets:
        taxable = max(min(amount, upper) - previous, 0.0)
        tax += taxable * rate
        previous = upper
        if amount <= upper:
            break
    return tax


def calc_ltt(price: float, province: str, city: str, is_fthb: bool, mortgage_amount: float = 0.0) -> dict:
    price = max(price, 0.0)
    province_key = province.strip().lower()
    city_key = city.strip().lower()
    provincial = 0.0
    municipal = 0.0
    rebate = 0.0
    notes = ""

    if province_key == "ontario":
        provincial = calc_marginal_tax(price, _ONTARIO_BRACKETS)
        if is_fthb:
            rebate += min(provincial, 4000.0)
        if city_key == "toronto":
            municipal = calc_marginal_tax(price, _ONTARIO_BRACKETS)
            if is_fthb:
                rebate += min(municipal, 4475.0)
            notes = "Toronto municipal land transfer tax included."
    elif province_key == "british columbia":
        provincial = calc_marginal_tax(price, _BC_BRACKETS)
        if is_fthb:
            if price <= 835_000:
                rebate = provincial
            elif price < 860_000:
                rebate = provincial * (860_000 - price) / 25_000
    elif province_key == "manitoba":
        provincial = calc_marginal_tax(price, _MANITOBA_BRACKETS)
    elif province_key == "quebec":
        provincial = calc_marginal_tax(price, _MONTREAL_BRACKETS)
        notes = "Quebec estimate uses Montreal welcome tax brackets."
    elif province_key == "nova scotia":
        provincial = price * 0.015
        notes = "Nova Scotia deed transfer tax varies by municipality; 1.5% is used."
    elif province_key == "new brunswick":
        provincial = price * 0.01
    elif province_key == "prince edward island":
        provincial = price * 0.01
        if is_fthb and price < 200_000:
            rebate = provincial
    elif province_key == "newfoundland and labrador":
        provincial = price * 0.004
        notes = "Simplified registration fee estimate."
    elif province_key == "alberta":
        property_fee = 50 + 2 * math.ceil(price / 5000)
        mortgage_fee = 50 + 1.5 * math.ceil(max(mortgage_amount, 0.0) / 5000)
        provincial = property_fee + mortgage_fee
        notes = "Alberta: title registration fee only."
    elif province_key == "saskatchewan":
        provincial = price * 0.004
    else:
        notes = "Province not recognized."

    net = max(provincial + municipal - rebate, 0.0)
    return {
        "provincial_ltt": provincial,
        "municipal_ltt": municipal,
        "fthb_rebate": rebate,
        "net_ltt": net,
        "notes": notes,
    }


_ONTARIO_BRACKETS = [
    (55_000, 0.005),
    (250_000, 0.01),
    (400_000, 0.015),
    (2_000_000, 0.02),
    (float("inf"), 0.025),
]

_BC_BRACKETS = [
    (200_000, 0.01),
    (2_000_000, 0.02),
    (float("inf"), 0.03),
]

_MANITOBA_BRACKETS = [
    (30_000, 0.0),
    (90_000, 0.005),
    (150_000, 0.01),
    (200_000, 0.015),
    (float("inf"), 0.02),
]

_MONTREAL_BRACKETS = [
    (58_900, 0.005),
    (294_600, 0.01),
    (552_300, 0.015),
    (1_104_700, 0.02),
    (2_136_500, 0.025),
    (float("inf"), 0.03),
]


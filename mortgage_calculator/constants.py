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


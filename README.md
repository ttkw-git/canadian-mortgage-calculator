# Canadian Mortgage Calculator

A free, browser-based mortgage calculator for Canadian home buyers. Runs entirely in your browser — no account, no server, no data stored.

**[Open the calculator →](https://ttkw-git.github.io/canadian-mortgage-calculator/)**

---

## Features

- **Monthly payment** — with Canadian semi-annual compounding
- **CMHC mortgage insurance** — automatic premium calculation and insured mortgage total
- **Mortgage stress test** — GDS / TDS ratios against the qualifying rate (max of contract rate + 2% or 5.25%)
- **Affordability estimate** — maximum purchase price based on your income and debts
- **Land transfer tax** — all 10 provinces, with first-time buyer rebates where applicable
- **Closing costs summary** — down payment, LTT, legal fees, inspection, title insurance, moving costs
- **Amortization schedule** — year-by-year breakdown of principal, interest, and remaining balance
- **30-year amortization** — available for first-time buyers and new builds
- **Rules freshness banner** — shows when the calculator's rules were last reviewed and warns if they need updating

---

## Calculations covered

| Area | Details |
|---|---|
| Minimum down payment | 5% up to $500k · 10% on $500k–$1.5M · 20% on $1.5M+ |
| CMHC premiums | 4.00% / 3.10% / 2.80% based on down payment percentage |
| Insured price cap | $1,500,000 (updated December 2024) |
| Stress test floor | 5.25% or contract rate + 2.0%, whichever is higher |
| GDS / TDS limits | 39% / 44% (insured) · 32% / 40% (conventional) |
| Payment frequencies | Monthly · Bi-Weekly · Accelerated Bi-Weekly · Weekly · Accelerated Weekly |
| Land transfer tax | Alberta · BC · Manitoba · New Brunswick · Newfoundland · Nova Scotia · Ontario · PEI · Quebec · Saskatchewan |
| FTHB rebates | Ontario ($4,000) · Toronto municipal ($4,475) · BC (full exemption ≤ $835k) · PEI (≤ $200k) |

---

## Project structure

```
web/                        React + TypeScript web app (GitHub Pages)
  src/
    App.tsx                 UI — all three tabs (Buyer Profile, Mortgage, Costs)
    lib/
      calculations.ts       CMHC, payments, stress test, affordability, amortization
      lttRules.ts           Land transfer tax for all provinces
      format.ts             Currency and percentage formatting
  public/data/
    rules-manifest.json     Freshness metadata — last reviewed date and next review date

mortgage_calculator/        Python desktop app (CustomTkinter) — original version
  calculator.py
  constants.py
  ltt_rules.py
  charts.py
  ui_tab1.py · ui_tab2.py · ui_tab3.py

scripts/
  check-rules.mjs           Monthly AI-powered rules audit (see below)

.github/workflows/
  pages.yml                 Build and deploy to GitHub Pages on push to main
  rules-check.yml           Scheduled monthly rules check
```

---

## Running locally

### Web app

```bash
cd web
npm install
npm run dev        # opens http://127.0.0.1:5173
npm test           # run unit tests
npm run build      # production build → web/dist
```

### Python desktop app

```bash
cd mortgage_calculator
uv sync            # install dependencies into .venv
uv run python ui_tab1.py
```

---

## Automated rules maintenance

Mortgage rules in Canada change occasionally (CMHC premiums, stress test rate, provincial LTT brackets). The Montreal welcome tax brackets change every January.

A scheduled GitHub Actions workflow runs on the **1st of every month**:

1. Fetches 5 official government source pages (CMHC, Canada.ca, BC PTT, Ontario LTT, Montreal)
2. Sends the page content and current source code to the Claude AI API
3. Claude compares the two and identifies any discrepancies
4. **If no changes** — bumps the `lastReviewed` date in `rules-manifest.json` and commits to `main`. The green "Rules verified" banner stays green.
5. **If changes found** — applies them to the TypeScript source, opens a Pull Request for review

You review the PR, run the tests, and merge. The deploy to GitHub Pages happens automatically.

### Setup required

Add your Anthropic API key as a GitHub repository secret:

1. Go to **Settings → Secrets and variables → Actions**
2. **New repository secret** → name `ANTHROPIC_API_KEY`

You can also trigger the check manually from the **Actions** tab at any time.

---

## Disclaimer

This calculator provides **educational estimates only**. Numbers are not financial, legal, lending, or tax advice. Confirm all figures — including mortgage approval, land transfer tax, rebate eligibility, and closing costs — with a licensed mortgage broker, lender, lawyer/notary, or the relevant government authority before making any financial decision.

Rules are reviewed regularly but may not reflect the most recent changes. The freshness banner in the app indicates when rules were last verified.

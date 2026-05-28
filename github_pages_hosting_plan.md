# GitHub Pages Hosting Plan For Mortgage Calculator

## Summary

Convert the current desktop Python/CustomTkinter mortgage calculator into a public, mobile-friendly static web app hosted on GitHub Pages. Users will open it from a normal link on a laptop, phone, tablet, or any device with internet. Calculations run in the browser with no account, server, or saved personal data.

## Key Changes

- Add a separate `web/` Vite, React, and TypeScript app while keeping the existing Python desktop app unchanged.
- Port the mortgage math into pure TypeScript functions for down payment, CMHC/default insurance, payments, stress testing, affordability, amortization, and land transfer tax.
- Add a rules freshness manifest at `web/public/data/rules-manifest.json`.
- Warn users when rules cannot be verified or have passed their review date, but still allow educational calculations.
- Add a GitHub Actions workflow that builds the web app and deploys `web/dist` to GitHub Pages.

## Public Interfaces

- Web app entry: `/`
- Rules manifest: `/data/rules-manifest.json`
- Calculation module exports:
  - `calcMinDownPayment`
  - `calcCmhc`
  - `calcPayment`
  - `calcStressTest`
  - `calcMaxAffordable`
  - `calcAmortizationSchedule`
  - `calcLtt`

## Test Plan

- Run the web app locally with `npm run dev` from `web/`.
- Run calculation tests with `npm test` from `web/`.
- Verify desktop and mobile browser layouts.
- Verify the GitHub Pages workflow builds successfully after pushing to GitHub.
- Verify stale or unavailable freshness data shows a warning without blocking calculations.

## Assumptions

- The hosted calculator should be public to anyone with the link.
- GitHub Pages is the target host.
- Rule freshness warnings are enough for v1; automatic scraping or legal/tax rule rewriting is intentionally out of scope.
- The app remains an educational planning tool, not financial, legal, lending, or tax advice.

import { useEffect, useMemo, useState } from "react";
import type { AppState, PaymentFrequency, RulesManifest } from "./types";
import {
  calcAmortizationSchedule,
  calcCmhc,
  calcMaxAffordable,
  calcMinDownPayment,
  calcPayment,
  calcStressTest,
  paymentFrequencies,
  provinces,
} from "./lib/calculations";
import { calcLtt } from "./lib/lttRules";
import { money, pct, preciseMoney, ratioPct } from "./lib/format";

const defaultState: AppState = {
  province: "Manitoba",
  city: "",
  isFthb: true,
  isNewBuild: false,
  price: 500_000,
  down: 50_000,
  rate: 5.5,
  amort: 25,
  frequency: "Monthly",
  annualIncome: 120_000,
  coborrowerIncome: 0,
  monthlyDebts: 0,
  heating: 150,
  propertyTax: 300,
  condoFee: 0,
  legalFees: 2000,
  inspection: 500,
  titleInsurance: 300,
  movingCosts: 0,
  otherClosing: 0,
};

type TabKey = "buyer" | "mortgage" | "costs";

export function App() {
  const [state, setState] = useState<AppState>(defaultState);
  const [activeTab, setActiveTab] = useState<TabKey>("buyer");
  const [manifest, setManifest] = useState<RulesManifest | null>(null);
  const [manifestError, setManifestError] = useState<string | null>(null);

  useEffect(() => {
    fetch("./data/rules-manifest.json", { cache: "no-cache" })
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json() as Promise<RulesManifest>;
      })
      .then(setManifest)
      .catch((error: Error) => setManifestError(error.message));
  }, []);

  const results = useMemo(() => deriveResults(state), [state]);
  const stale = manifest ? new Date(manifest.reviewAfter) < new Date() : false;
  const freshnessTone = manifestError || stale ? "warning" : "fresh";

  return (
    <main className="app-shell">
      <header className="app-header">
        <div>
          <h1>Canadian Mortgage Calculator</h1>
          <p>Educational estimates for buyers, payments, affordability, and closing cash.</p>
        </div>
        <div className={`freshness ${freshnessTone}`}>
          <span className="status-dot" />
          <div>
            <strong>{freshnessTone === "fresh" ? "Rules verified" : "Rules need review"}</strong>
            <span>
              {manifest
                ? `Reviewed ${manifest.lastReviewed}; review after ${manifest.reviewAfter}`
                : manifestError
                  ? "Freshness file unavailable; estimates still enabled"
                  : "Checking freshness..."}
            </span>
          </div>
        </div>
      </header>

      <section className="summary-strip" aria-label="Key results">
        <Metric label="Monthly payment" value={money(results.payment.payment)} />
        <Metric label="Insured mortgage" value={money(results.cmhc.insuredMortgage)} />
        <Metric label="Stress test" value={results.stress.pass ? "PASS" : "FAIL"} tone={results.stress.pass ? "good" : "bad"} />
        <Metric label="Cash required" value={money(results.cashRequired)} />
      </section>

      {(manifestError || stale) && (
        <section className="notice" role="status">
          Rules could not be verified as current. Results are educational estimates; confirm rates, taxes,
          rebates, and fees with a lender, lawyer/notary, or government source.
        </section>
      )}

      <nav className="tabs" aria-label="Calculator tabs">
        <button className={activeTab === "buyer" ? "active" : ""} onClick={() => setActiveTab("buyer")}>
          Buyer Profile
        </button>
        <button className={activeTab === "mortgage" ? "active" : ""} onClick={() => setActiveTab("mortgage")}>
          Mortgage
        </button>
        <button className={activeTab === "costs" ? "active" : ""} onClick={() => setActiveTab("costs")}>
          Costs
        </button>
      </nav>

      {activeTab === "buyer" && <BuyerTab state={state} setState={setState} results={results} />}
      {activeTab === "mortgage" && <MortgageTab state={state} setState={setState} results={results} />}
      {activeTab === "costs" && <CostsTab state={state} setState={setState} results={results} />}

      <footer className="footer">
        Educational estimate only. Confirm approval, taxes, rebates, and fees with a lender,
        lawyer/notary, or government source.
      </footer>
    </main>
  );
}

function deriveResults(state: AppState) {
  const minDown = calcMinDownPayment(state.price);
  const safeDown = Math.max(state.down, minDown);
  const cmhc = calcCmhc(state.price, safeDown);
  const payment = calcPayment(cmhc.insuredMortgage, state.rate, state.amort, state.frequency);
  const monthlyIncome = (state.annualIncome + state.coborrowerIncome) / 12;
  const stress = calcStressTest({
    contractRate: state.rate,
    principal: cmhc.insuredMortgage,
    amortYears: state.amort,
    monthlyIncome,
    monthlyTax: state.propertyTax,
    monthlyHeat: state.heating,
    monthlyCondo: state.condoFee,
    monthlyOtherDebts: state.monthlyDebts,
    insured: cmhc.required,
  });
  const downPct = state.price > 0 ? (safeDown / state.price) * 100 : 0;
  const affordable = calcMaxAffordable({
    annualIncome: state.annualIncome + state.coborrowerIncome,
    monthlyDebts: state.monthlyDebts,
    monthlyTax: state.propertyTax,
    monthlyHeat: state.heating,
    monthlyCondo: state.condoFee,
    annualRate: state.rate,
    amortYears: state.amort,
    downPct: Math.max(downPct, 5),
  });
  const ltt = calcLtt(state.price, state.province, state.city, state.isFthb, cmhc.insuredMortgage);
  const cashRequired =
    safeDown +
    ltt.netLtt +
    state.legalFees +
    state.inspection +
    state.titleInsurance +
    state.movingCosts +
    state.otherClosing;
  const schedule = calcAmortizationSchedule(cmhc.insuredMortgage, state.rate, state.amort, state.frequency);

  return { minDown, safeDown, downPct, cmhc, payment, stress, affordable, ltt, cashRequired, schedule };
}

function BuyerTab({
  state,
  setState,
  results,
}: {
  state: AppState;
  setState: (next: AppState) => void;
  results: ReturnType<typeof deriveResults>;
}) {
  return (
    <section className="workspace">
      <div className="panel">
        <h2>Buyer Profile</h2>
        <SelectField label="Province" value={state.province} onChange={(province) => setState({ ...state, province })} options={[...provinces]} />
        <TextField label="City" value={state.city} onChange={(city) => setState({ ...state, city })} placeholder="Optional, e.g. Toronto" />
        <ToggleField label="First-time buyer" checked={state.isFthb} onChange={(isFthb) => setState({ ...state, isFthb })} />
        <ToggleField label="New build" checked={state.isNewBuild} onChange={(isNewBuild) => setState({ ...state, isNewBuild })} />
        <NumberField label="Annual income" value={state.annualIncome} onChange={(annualIncome) => setState({ ...state, annualIncome })} />
        <NumberField label="Co-borrower income" value={state.coborrowerIncome} onChange={(coborrowerIncome) => setState({ ...state, coborrowerIncome })} />
        <NumberField label="Monthly debts" value={state.monthlyDebts} onChange={(monthlyDebts) => setState({ ...state, monthlyDebts })} />
        <NumberField label="Monthly property tax" value={state.propertyTax} onChange={(propertyTax) => setState({ ...state, propertyTax })} />
        <NumberField label="Monthly heating" value={state.heating} onChange={(heating) => setState({ ...state, heating })} />
        <NumberField label="Monthly condo fee" value={state.condoFee} onChange={(condoFee) => setState({ ...state, condoFee })} />
      </div>
      <div className="results-grid">
        <ResultCard title="Affordability" value={money(results.affordable.maxPrice)} detail={`Binding ratio: ${results.affordable.limitingRatio}`} />
        <ResultCard title="Stress Test" value={results.stress.pass ? "PASS" : "FAIL"} detail={`GDS ${ratioPct(results.stress.gds)} / ${ratioPct(results.stress.gdsLimit)} | TDS ${ratioPct(results.stress.tds)} / ${ratioPct(results.stress.tdsLimit)}`} tone={results.stress.pass ? "good" : "bad"} />
        <ResultCard title="Qualifying Rate" value={pct(results.stress.qualifyingRate)} detail={`Stress payment ${money(results.stress.stressPayment)}/month`} />
        <ResultCard title="Income Used" value={money(state.annualIncome + state.coborrowerIncome)} detail="Combined annual income" />
      </div>
    </section>
  );
}

function MortgageTab({
  state,
  setState,
  results,
}: {
  state: AppState;
  setState: (next: AppState) => void;
  results: ReturnType<typeof deriveResults>;
}) {
  const amortOptions = state.isFthb || state.isNewBuild ? [5, 10, 15, 20, 25, 30] : [5, 10, 15, 20, 25];
  return (
    <section className="workspace">
      <div className="panel">
        <h2>Mortgage Inputs</h2>
        <NumberField label="Property price" value={state.price} onChange={(price) => setState({ ...state, price })} />
        <NumberField label="Down payment" value={state.down} onChange={(down) => setState({ ...state, down })} />
        <p className={state.down < results.minDown ? "field-hint error" : "field-hint"}>
          Minimum down payment: {money(results.minDown)} ({pct((results.minDown / Math.max(state.price, 1)) * 100, 1)})
        </p>
        <NumberField label="Contract interest rate" value={state.rate} onChange={(rate) => setState({ ...state, rate })} step="0.05" suffix="%" />
        <SelectField label="Amortization" value={String(state.amort)} onChange={(amort) => setState({ ...state, amort: Number(amort) })} options={amortOptions.map(String)} />
        <SelectField label="Payment frequency" value={state.frequency} onChange={(frequency) => setState({ ...state, frequency: frequency as PaymentFrequency })} options={Object.keys(paymentFrequencies)} />
      </div>
      <div className="results-grid">
        <ResultCard title="Payment" value={`${money(results.payment.payment)} / ${state.frequency.toLowerCase()}`} detail={`Effective amortization ${results.payment.effectiveAmort.toFixed(1)} years`} />
        <ResultCard title="CMHC Insurance" value={results.cmhc.required ? "Required" : "Not required"} detail={`${pct(results.cmhc.premiumRate)} premium = ${money(results.cmhc.premiumAmount)}`} />
        <ResultCard title="Total Interest" value={money(results.payment.totalInterest)} detail={`Total paid ${money(results.payment.totalPaid)}`} />
        <ResultCard title="Down Payment" value={money(results.safeDown)} detail={`${pct(results.downPct, 1)} of purchase price`} />
        <AmortizationChart schedule={results.schedule} />
      </div>
    </section>
  );
}

function CostsTab({
  state,
  setState,
  results,
}: {
  state: AppState;
  setState: (next: AppState) => void;
  results: ReturnType<typeof deriveResults>;
}) {
  return (
    <section className="workspace">
      <div className="panel">
        <h2>Closing Costs</h2>
        <NumberField label="Legal or notary fees" value={state.legalFees} onChange={(legalFees) => setState({ ...state, legalFees })} />
        <NumberField label="Home inspection" value={state.inspection} onChange={(inspection) => setState({ ...state, inspection })} />
        <NumberField label="Title insurance" value={state.titleInsurance} onChange={(titleInsurance) => setState({ ...state, titleInsurance })} />
        <NumberField label="Moving costs" value={state.movingCosts} onChange={(movingCosts) => setState({ ...state, movingCosts })} />
        <NumberField label="Other closing costs" value={state.otherClosing} onChange={(otherClosing) => setState({ ...state, otherClosing })} />
        <div className="ltt-note">
          Land transfer tax: <strong>{money(results.ltt.netLtt)}</strong>
          {results.ltt.notes && <span>{results.ltt.notes}</span>}
        </div>
      </div>
      <div className="schedule-panel">
        <ResultCard title="Total Cash Required" value={money(results.cashRequired)} detail={`Includes ${money(results.safeDown)} down payment`} />
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Year</th>
                <th>Payment</th>
                <th>Principal</th>
                <th>Interest</th>
                <th>Balance</th>
              </tr>
            </thead>
            <tbody>
              {results.schedule.slice(0, 12).map((row) => (
                <tr key={row.year}>
                  <td>{row.year}</td>
                  <td>{money(row.annualPayment)}</td>
                  <td>{money(row.principalPaid)}</td>
                  <td>{money(row.interestPaid)}</td>
                  <td>{money(row.balance)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function Metric({ label, value, tone }: { label: string; value: string; tone?: "good" | "bad" }) {
  return (
    <div className={`metric ${tone ?? ""}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function ResultCard({
  title,
  value,
  detail,
  tone,
}: {
  title: string;
  value: string;
  detail: string;
  tone?: "good" | "bad";
}) {
  return (
    <article className={`result-card ${tone ?? ""}`}>
      <span>{title}</span>
      <strong>{value}</strong>
      <p>{detail}</p>
    </article>
  );
}

function NumberField({
  label,
  value,
  onChange,
  step = "100",
  suffix,
}: {
  label: string;
  value: number;
  onChange: (value: number) => void;
  step?: string;
  suffix?: string;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <div className="input-shell">
        <input type="number" value={value} min="0" step={step} onChange={(event) => onChange(Number(event.target.value))} />
        {suffix && <small>{suffix}</small>}
      </div>
    </label>
  );
}

function TextField({
  label,
  value,
  onChange,
  placeholder,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <input type="text" value={value} placeholder={placeholder} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

function SelectField({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: string[];
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </label>
  );
}

function ToggleField({
  label,
  checked,
  onChange,
}: {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}) {
  return (
    <label className="toggle">
      <span>{label}</span>
      <input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} />
    </label>
  );
}

function AmortizationChart({ schedule }: { schedule: ReturnType<typeof calcAmortizationSchedule> }) {
  const maxValue = Math.max(...schedule.map((row) => row.principalPaid + row.cumulativeInterest), 1);
  const points = schedule
    .map((row, index) => {
      const x = schedule.length <= 1 ? 0 : (index / (schedule.length - 1)) * 100;
      const y = 100 - ((row.principalPaid + row.cumulativeInterest) / maxValue) * 90;
      return `${x},${y}`;
    })
    .join(" ");

  return (
    <article className="chart-card">
      <div>
        <span>Amortization Preview</span>
        <strong>{schedule.length ? `${schedule.length} years` : "No schedule"}</strong>
      </div>
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-label="Amortization chart">
        <polyline points={points} fill="none" stroke="#0f766e" strokeWidth="3" vectorEffect="non-scaling-stroke" />
      </svg>
    </article>
  );
}

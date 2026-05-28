import type { PaymentFrequency } from "../types";

export const provinces = [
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
] as const;

export const paymentFrequencies: Record<PaymentFrequency, number> = {
  Monthly: 12,
  "Bi-Weekly": 26,
  "Accelerated Bi-Weekly": 26,
  Weekly: 52,
  "Accelerated Weekly": 52,
};

export const stressTestFloor = 5.25;
export const stressTestBuffer = 2.0;
export const insuredPriceCap = 1_500_000;

const cmhcPremiums = [
  { lower: 5.0, upper: 9.99, rate: 4.0 },
  { lower: 10.0, upper: 14.99, rate: 3.1 },
  { lower: 15.0, upper: 19.99, rate: 2.8 },
];

export function calcMinDownPayment(price: number): number {
  if (price <= 0) return 0;
  if (price <= 500_000) return price * 0.05;
  if (price < insuredPriceCap) return 25_000 + (price - 500_000) * 0.1;
  return price * 0.2;
}

export function calcCmhc(price: number, down: number) {
  if (price <= 0) return cmhcResult(false, 0, 0, 0, 0);

  const baseMortgage = Math.max(price - down, 0);
  const downPct = (down / price) * 100;
  if (downPct >= 20 || price >= insuredPriceCap) {
    return cmhcResult(false, downPct, 0, 0, baseMortgage);
  }

  const bracket = cmhcPremiums.find((item) => item.lower <= downPct && downPct <= item.upper);
  if (!bracket) return cmhcResult(false, downPct, 0, 0, baseMortgage);

  const premiumAmount = (bracket.rate / 100) * baseMortgage;
  return cmhcResult(true, downPct, bracket.rate, premiumAmount, baseMortgage + premiumAmount);
}

function cmhcResult(
  required: boolean,
  downPct: number,
  premiumRate: number,
  premiumAmount: number,
  insuredMortgage: number,
) {
  return { required, downPct, premiumRate, premiumAmount, insuredMortgage };
}

export function periodicRate(annualRate: number, periodsPerYear: number): number {
  if (annualRate <= 0) return 0;
  const semiAnnualRate = annualRate / 2 / 100;
  const effectiveAnnual = (1 + semiAnnualRate) ** 2 - 1;
  return (1 + effectiveAnnual) ** (1 / periodsPerYear) - 1;
}

export function standardPayment(
  principal: number,
  annualRate: number,
  amortYears: number,
  periodsPerYear: number,
): number {
  if (principal <= 0 || amortYears <= 0) return 0;
  const nPayments = amortYears * periodsPerYear;
  const rate = periodicRate(annualRate, periodsPerYear);
  if (rate === 0) return principal / nPayments;
  return (principal * rate) / (1 - (1 + rate) ** -nPayments);
}

export function calcPayment(
  principal: number,
  annualRate: number,
  amortYears: number,
  frequency: PaymentFrequency,
) {
  const periods = paymentFrequencies[frequency] ?? 12;
  let payment = standardPayment(principal, annualRate, amortYears, periods);
  if (frequency === "Accelerated Bi-Weekly") {
    payment = standardPayment(principal, annualRate, amortYears, 12) / 2;
  }
  if (frequency === "Accelerated Weekly") {
    payment = standardPayment(principal, annualRate, amortYears, 12) / 4;
  }

  const payoff = simulatePayoff(principal, annualRate, periods, payment, amortYears);
  return {
    payment,
    totalPaid: payoff.totalPaid,
    totalInterest: payoff.totalInterest,
    effectiveAmort: periods ? payoff.payments / periods : 0,
  };
}

function simulatePayoff(
  principal: number,
  annualRate: number,
  periods: number,
  payment: number,
  amortYears: number,
) {
  let balance = Math.max(principal, 0);
  const rate = periodicRate(annualRate, periods);
  const maxPayments = Math.max(amortYears * periods * 2, periods);
  let totalInterest = 0;
  let totalPaid = 0;
  let payments = 0;

  while (balance > 0.005 && payments < maxPayments) {
    const interest = balance * rate;
    const principalPaid = Math.min(payment - interest, balance);
    if (principalPaid <= 0) break;
    const actualPayment = principalPaid + interest;
    balance -= principalPaid;
    totalInterest += interest;
    totalPaid += actualPayment;
    payments += 1;
  }

  return { totalPaid, totalInterest, payments };
}

export function calcStressTest(args: {
  contractRate: number;
  principal: number;
  amortYears: number;
  monthlyIncome: number;
  monthlyTax: number;
  monthlyHeat: number;
  monthlyCondo: number;
  monthlyOtherDebts: number;
  insured: boolean;
}) {
  const qualifyingRate = Math.max(args.contractRate + stressTestBuffer, stressTestFloor);
  const gdsLimit = args.insured ? 0.39 : 0.32;
  const tdsLimit = args.insured ? 0.44 : 0.4;

  if (args.monthlyIncome <= 0) {
    return {
      qualifyingRate,
      stressPayment: 0,
      gds: 0,
      tds: 0,
      gdsLimit,
      tdsLimit,
      gdsPass: false,
      tdsPass: false,
      pass: false,
      error: "Monthly income must be greater than zero.",
    };
  }

  const stressPayment = calcPayment(args.principal, qualifyingRate, args.amortYears, "Monthly").payment;
  const gdsNumerator = stressPayment + args.monthlyTax + args.monthlyHeat + 0.5 * args.monthlyCondo;
  const gds = gdsNumerator / args.monthlyIncome;
  const tds = (gdsNumerator + args.monthlyOtherDebts) / args.monthlyIncome;

  return {
    qualifyingRate,
    stressPayment,
    gds,
    tds,
    gdsLimit,
    tdsLimit,
    gdsPass: gds <= gdsLimit,
    tdsPass: tds <= tdsLimit,
    pass: gds <= gdsLimit && tds <= tdsLimit,
  };
}

export function calcMaxAffordable(args: {
  annualIncome: number;
  monthlyDebts: number;
  monthlyTax: number;
  monthlyHeat: number;
  monthlyCondo: number;
  annualRate: number;
  amortYears: number;
  downPct: number;
}) {
  if (args.annualIncome <= 0 || args.downPct <= 0) {
    return { maxPrice: 0, maxMortgage: 0, limitingRatio: "Income" };
  }

  const monthlyIncome = args.annualIncome / 12;
  let low = 0;
  let high = Math.max(args.annualIncome * 10, 250_000);
  let best = { price: 0, mortgage: 0, stress: null as ReturnType<typeof calcStressTest> | null };

  for (let index = 0; index < 8; index += 1) {
    const down = (high * args.downPct) / 100;
    const mortgage = calcCmhc(high, down).insuredMortgage;
    const insured = args.downPct < 20 && high < insuredPriceCap;
    const stress = calcStressTest({
      contractRate: args.annualRate,
      principal: mortgage,
      amortYears: args.amortYears,
      monthlyIncome,
      monthlyTax: args.monthlyTax,
      monthlyHeat: args.monthlyHeat,
      monthlyCondo: args.monthlyCondo,
      monthlyOtherDebts: args.monthlyDebts,
      insured,
    });
    if (!stress.pass) break;
    high *= 1.5;
  }

  for (let index = 0; index < 70; index += 1) {
    const mid = (low + high) / 2;
    const down = (mid * args.downPct) / 100;
    if (down < calcMinDownPayment(mid)) {
      high = mid;
      continue;
    }

    const cmhc = calcCmhc(mid, down);
    const stress = calcStressTest({
      contractRate: args.annualRate,
      principal: cmhc.insuredMortgage,
      amortYears: args.amortYears,
      monthlyIncome,
      monthlyTax: args.monthlyTax,
      monthlyHeat: args.monthlyHeat,
      monthlyCondo: args.monthlyCondo,
      monthlyOtherDebts: args.monthlyDebts,
      insured: cmhc.required,
    });
    if (stress.pass) {
      low = mid;
      best = { price: mid, mortgage: cmhc.insuredMortgage, stress };
    } else {
      high = mid;
    }
  }

  const stress = best.stress;
  const limitingRatio =
    stress && stress.tds / stress.tdsLimit >= stress.gds / stress.gdsLimit ? "TDS" : "GDS";
  return { maxPrice: best.price, maxMortgage: best.mortgage, limitingRatio };
}

export function calcAmortizationSchedule(
  principal: number,
  annualRate: number,
  amortYears: number,
  frequency: PaymentFrequency = "Monthly",
) {
  const periods = paymentFrequencies[frequency] ?? 12;
  const payment = calcPayment(principal, annualRate, amortYears, frequency).payment;
  const rate = periodicRate(annualRate, periods);
  let balance = Math.max(principal, 0);
  let cumulativeInterest = 0;
  const rows = [];

  for (let year = 1; year <= amortYears; year += 1) {
    let annualPayment = 0;
    let principalPaid = 0;
    let interestPaid = 0;

    for (let period = 0; period < periods; period += 1) {
      if (balance <= 0.005) break;
      const interest = balance * rate;
      const principalForPeriod = Math.min(payment - interest, balance);
      if (principalForPeriod <= 0) break;
      const actualPayment = principalForPeriod + interest;
      balance -= principalForPeriod;
      annualPayment += actualPayment;
      principalPaid += principalForPeriod;
      interestPaid += interest;
      cumulativeInterest += interest;
    }

    rows.push({
      year,
      annualPayment,
      principalPaid,
      interestPaid,
      balance: Math.max(balance, 0),
      cumulativeInterest,
    });
    if (balance <= 0.005) break;
  }

  return rows;
}

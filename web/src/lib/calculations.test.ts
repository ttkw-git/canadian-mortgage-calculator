import { describe, expect, it } from "vitest";
import { calcCmhc, calcMinDownPayment, calcPayment, calcStressTest } from "./calculations";
import { calcLtt } from "./lttRules";

describe("mortgage calculations", () => {
  it("calculates tiered minimum down payment", () => {
    expect(calcMinDownPayment(500_000)).toBe(25_000);
    expect(calcMinDownPayment(750_000)).toBe(50_000);
    expect(calcMinDownPayment(1_500_000)).toBe(300_000);
  });

  it("calculates CMHC premium for insured mortgage", () => {
    const result = calcCmhc(500_000, 50_000);
    expect(result.required).toBe(true);
    expect(result.premiumRate).toBe(3.1);
    expect(Math.round(result.premiumAmount)).toBe(13_950);
  });

  it("uses Canadian semi-annual compounding for payments", () => {
    const result = calcPayment(450_000, 5.5, 25, "Monthly");
    expect(Math.round(result.payment)).toBe(2747);
  });

  it("fails stress test when income is missing", () => {
    const result = calcStressTest({
      contractRate: 5.5,
      principal: 450_000,
      amortYears: 25,
      monthlyIncome: 0,
      monthlyTax: 300,
      monthlyHeat: 150,
      monthlyCondo: 0,
      monthlyOtherDebts: 0,
      insured: true,
    });
    expect(result.pass).toBe(false);
    expect(result.error).toBeDefined();
  });

  it("calculates Manitoba land transfer tax", () => {
    const result = calcLtt(500_000, "Manitoba", "", true);
    expect(result.netLtt).toBe(7650);
  });
});

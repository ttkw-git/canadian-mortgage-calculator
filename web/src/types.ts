export type PaymentFrequency =
  | "Monthly"
  | "Bi-Weekly"
  | "Accelerated Bi-Weekly"
  | "Weekly"
  | "Accelerated Weekly";

export type AppState = {
  province: string;
  city: string;
  isFthb: boolean;
  isNewBuild: boolean;
  price: number;
  down: number;
  rate: number;
  amort: number;
  frequency: PaymentFrequency;
  annualIncome: number;
  coborrowerIncome: number;
  monthlyDebts: number;
  heating: number;
  propertyTax: number;
  condoFee: number;
  legalFees: number;
  inspection: number;
  titleInsurance: number;
  movingCosts: number;
  otherClosing: number;
};

export type RulesManifest = {
  version: string;
  lastReviewed: string;
  reviewAfter: string;
  sources: Array<{ name: string; url: string }>;
  ruleGroups: Record<string, string>;
};

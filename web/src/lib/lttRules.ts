function calcMarginalTax(amount: number, brackets: Array<[number, number]>): number {
  let tax = 0;
  let previous = 0;
  for (const [upper, rate] of brackets) {
    const taxable = Math.max(Math.min(amount, upper) - previous, 0);
    tax += taxable * rate;
    previous = upper;
    if (amount <= upper) break;
  }
  return tax;
}

export function calcLtt(
  price: number,
  province: string,
  city: string,
  isFthb: boolean,
  mortgageAmount = 0,
) {
  const safePrice = Math.max(price, 0);
  const provinceKey = province.trim().toLowerCase();
  const cityKey = city.trim().toLowerCase();
  let provincial = 0;
  let municipal = 0;
  let rebate = 0;
  let notes = "";

  if (provinceKey === "ontario") {
    provincial = calcMarginalTax(safePrice, ontarioBrackets);
    if (isFthb) rebate += Math.min(provincial, 4000);
    if (cityKey === "toronto") {
      municipal = calcMarginalTax(safePrice, ontarioBrackets);
      if (isFthb) rebate += Math.min(municipal, 4475);
      notes = "Toronto municipal land transfer tax included.";
    }
  } else if (provinceKey === "british columbia") {
    provincial = calcMarginalTax(safePrice, bcBrackets);
    if (isFthb) {
      if (safePrice <= 835_000) {
        rebate = provincial;
      } else if (safePrice < 860_000) {
        rebate = provincial * (860_000 - safePrice) / 25_000;
      }
    }
  } else if (provinceKey === "manitoba") {
    provincial = calcMarginalTax(safePrice, manitobaBrackets);
  } else if (provinceKey === "quebec") {
    provincial = calcMarginalTax(safePrice, montrealBrackets);
    notes = "Quebec estimate uses Montreal welcome tax brackets.";
  } else if (provinceKey === "nova scotia") {
    provincial = safePrice * 0.015;
    notes = "Nova Scotia deed transfer tax varies by municipality; 1.5% is used.";
  } else if (provinceKey === "new brunswick") {
    provincial = safePrice * 0.01;
  } else if (provinceKey === "prince edward island") {
    provincial = safePrice * 0.01;
    if (isFthb && safePrice < 200_000) rebate = provincial;
  } else if (provinceKey === "newfoundland and labrador") {
    provincial = safePrice * 0.004;
    notes = "Simplified registration fee estimate.";
  } else if (provinceKey === "alberta") {
    const propertyFee = 50 + 2 * Math.ceil(safePrice / 5000);
    const mortgageFee = 50 + 1.5 * Math.ceil(Math.max(mortgageAmount, 0) / 5000);
    provincial = propertyFee + mortgageFee;
    notes = "Alberta: title registration fee only.";
  } else if (provinceKey === "saskatchewan") {
    provincial = safePrice * 0.004;
  } else {
    notes = "Province not recognized.";
  }

  return {
    provincialLtt: provincial,
    municipalLtt: municipal,
    fthbRebate: rebate,
    netLtt: Math.max(provincial + municipal - rebate, 0),
    notes,
  };
}


const ontarioBrackets: Array<[number, number]> = [
  [55_000, 0.005],
  [250_000, 0.01],
  [400_000, 0.015],
  [2_000_000, 0.02],
  [Number.POSITIVE_INFINITY, 0.025],
];

const bcBrackets: Array<[number, number]> = [
  [200_000, 0.01],
  [2_000_000, 0.02],
  [Number.POSITIVE_INFINITY, 0.03],
];

const manitobaBrackets: Array<[number, number]> = [
  [30_000, 0],
  [90_000, 0.005],
  [150_000, 0.01],
  [200_000, 0.015],
  [Number.POSITIVE_INFINITY, 0.02],
];

const montrealBrackets: Array<[number, number]> = [
  [58_900, 0.005],
  [294_600, 0.01],
  [552_300, 0.015],
  [1_104_700, 0.02],
  [2_136_500, 0.025],
  [Number.POSITIVE_INFINITY, 0.03],
];

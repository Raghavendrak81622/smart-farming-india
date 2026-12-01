// Exercise the actual frontend calculation functions without copying their logic.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");

const source = fs.readFileSync(path.join(__dirname, "../web/assets/app.js"), "utf8");
const functions = source.slice(source.indexOf("function quoteIsOld("), source.indexOf("function amountField("));
class TestDate extends Date {
  static now() {
    return new Date("2026-11-19T06:00:00Z").getTime();
  }
}
const context = { Date: TestDate };
vm.createContext(context);
vm.runInContext(functions, context);

const crop = {
  market: { verified: true, date: "2026-11-18", price: 2500 },
  estimated_cost: 40000,
  price_calculation_available: true,
  yield: { scenarios: {
    conservative: { quintals: 10, quintals_per_acre: 5 },
    average: { quintals: 20, quintals_per_acre: 10 },
    optimistic: { quintals: 30, quintals_per_acre: 15 },
  } },
};
let result = context.estimate(crop);
assert.equal(result.scenarios[1].revenue, 50000);
assert.equal(result.scenarios[1].profit, 10000);
assert.equal(result.scenarios[0].profit, -15000);

const unverified = structuredClone(crop);
unverified.market.verified = false;
assert.equal(context.estimate(unverified).scenarios[1].revenue, null);
unverified.market.verified = true;
unverified.market.date = "2025-01-01";
assert.equal(context.estimate(unverified).scenarios[1].revenue, null);
assert.equal(context.estimate(unverified, { price: 3000, total: 35000 }).scenarios[1].profit, 25000);

const unknownYield = structuredClone(crop);
for (const scenario of Object.values(unknownYield.yield.scenarios)) {
  scenario.quintals = null;
  scenario.quintals_per_acre = null;
}
result = context.estimate(unknownYield, { price: 5000, total: 35000 });
assert.equal(result.scenarios[1].revenue, null);
assert.equal(result.scenarios[1].profit, null);

const unknownCost = { ...crop, estimated_cost: null };
result = context.estimate(unknownCost, { items: { seed: 1000 }, use_items: false });
assert.equal(result.subtotal, 1000);
assert.equal(result.cost, null);
assert.equal(result.scenarios[1].profit, null);
assert.equal(context.estimate(unknownCost, { items: { seed: 1000 }, use_items: true }).cost, 1000);

const incompatible = { ...crop, price_calculation_available: false };
assert.equal(context.estimate(incompatible, { price: 5000 }).scenarios[1].revenue, null);
console.log("PASS frontend revenue, profit, losses, manual overrides, stale prices, unknown harvests, and partial budgets");

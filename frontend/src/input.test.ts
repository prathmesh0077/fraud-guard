import { test, expect } from "vitest";
import { inputs } from "./workflows";
import { pct } from "./api";
test("balance stays in the browser", () => {
  const row = { type: "TRANSFER", amount: "0.01" };
  expect(inputs.parse({ ...row, balance: "456" })).toEqual(row);
});
test("invalid amounts are rejected", () => {
  for (const amount of ["-1", "0.001", "1e9", "NaN", "1000000000"])
    expect(inputs.safeParse({ type: "DEBIT", amount }).success).toBe(false);
});
test("threshold is shown as a probability percentage", () =>
  expect(pct(0.1207986285651114)).toBe("12.08%"));

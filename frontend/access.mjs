import { chromium } from "playwright";
import AxeBuilder from "@axe-core/playwright";
const browser = await chromium.launch({ args: ["--no-sandbox"] });
const context = await browser.newContext();
const page = await context.newPage();
let failed = false;
for (const path of [
  "/",
  "/simulator",
  "/batch",
  "/transactions",
  "/model",
  "/about",
]) {
  await page.goto("http://fraudguard-web:5173" + path);
  await page.waitForLoadState("networkidle");
  for (const width of [1440, 820, 390]) {
    await page.setViewportSize({ width, height: 920 });
    await page.waitForTimeout(300);
    if (await page.evaluate(() => document.body.scrollWidth > innerWidth)) {
      console.log("overflow", path, width);
      failed = true;
    }
  }
  for (const width of [390, 820, 1440]) {
    await page.setViewportSize({ width, height: 920 });
    await page.waitForTimeout(200);
    const report = await new AxeBuilder({ page }).analyze();
    for (const v of report.violations) {
      console.log(path, v.id, v.impact, v.nodes[0].html.slice(0, 160));
      if (v.impact === "critical" || v.impact === "serious") failed = true;
    }
  }
}
await browser.close();
if (failed) process.exitCode = 1;

import { chromium } from "playwright";
const browser = await chromium.launch({ args: ["--no-sandbox"] });
const context = await browser.newContext({
  viewport: { width: 1360, height: 900 },
  recordVideo: { dir: "/tmp/record", size: { width: 1360, height: 900 } },
});
const page = await context.newPage();
const pause = (ms) => page.waitForTimeout(ms);
const click = async (text) => {
  const t = page.getByText(text, { exact: true }).first();
  await t.hover();
  await pause(500);
  await t.click();
};
await page.goto("http://fraudguard-web:5173");
await page.locator("a.row").first().waitFor();
await pause(5000);
await page.mouse.move(550, 450);
await pause(2200);
await page.mouse.move(730, 470);
await pause(2400);
await page.locator("header a").click();
await pause(3500);
await click("Small payment");
await click("Analyze transaction");
await pause(5500);
await click("Review example");
await click("Analyze transaction");
await pause(6000);
await page.getByText(/SHAP details/).click();
await pause(8000);
await click("Transactions");
await pause(5000);
await page.locator("a.row").first().click();
await pause(4000);
await click("Batch analysis");
await pause(3000);
await page
  .locator("input[type=file]")
  .setInputFiles("/web/public/template.csv");
await pause(3000);
await click("Analyze CSV");
await page.getByText("Batch results").waitFor();
await pause(5000);
await click("Overview");
await click("My session");
await pause(4500);
await click("Model performance");
await pause(6500);
await page.mouse.wheel(0, 590);
await pause(5000);
await page.getByRole("slider").focus();
await page.keyboard.press("Home");
await pause(2200);
await click("Reset threshold");
await pause(3500);
await page.mouse.wheel(0, 800);
await pause(4000);
await page.locator('aside a[href="/about"]').click();
await pause(4000);
await context.close();
await page.video().saveAs("/shots/walkthrough.webm");
await browser.close();

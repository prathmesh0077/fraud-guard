import { chromium } from "playwright";
const browser = await chromium.launch({ args: ["--no-sandbox"] });
const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
page.on("pageerror", (e) => {
  console.error(e);
  process.exitCode = 1;
});
page.on("response", (r) => {
  if (r.status() >= 400) {
    console.log(r.status(), r.url());
    process.exitCode = 1;
  }
});
page.setDefaultTimeout(8000);
const visit = async (path) => {
  await page.goto("http://fraudguard-web:5173" + path);
  await page.waitForLoadState("networkidle");
};
const shot = async (name) => {
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: "/shots/" + name + ".png", fullPage: true });
};
await visit("/");
await shot("overview");
await visit("/simulator");
await page.getByText("Review example").click();
await page.getByText("Analyze transaction").click();
await page.getByText(/SHAP details/).waitFor();
await shot("simulator");
await page.getByText(/SHAP details/).waitFor();
await visit("/batch");
await page
  .locator("input[type=file]")
  .setInputFiles("/web/public/template.csv");
await page.getByText("Analyze CSV").click();
await page.getByText("Batch results").waitFor();
await page.locator("a.row").first().waitFor();
await shot("batch");
const downloading = page.waitForEvent("download");
await page.getByText("Download results").click();
await downloading;
await visit("/transactions");
await page.locator("a.row").first().waitFor();
await shot("transactions");
await visit("/model");
await shot("model");
await page.getByRole("slider").press("Home");
await page.getByText("Reset threshold").click();
await visit("/");
await page.getByText("My session").click();
await page.locator("a.row").first().waitFor();
await page.getByText("Sample data").click();
await page.getByLabel("Toggle theme").click();
await shot("dark");
await page.getByLabel("Toggle theme").click();
await page.setViewportSize({ width: 390, height: 844 });
await page.waitForTimeout(500);
await shot("mobile");
await browser.close();

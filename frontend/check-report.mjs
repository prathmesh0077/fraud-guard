import { chromium } from "playwright";
import { preview } from "vite";
const server = await preview({
  build: { outDir: "space" },
  preview: { host: "127.0.0.1", port: 4190, strictPort: true },
});
const browser = await chromium.launch({ args: ["--no-sandbox"] });
try {
  const page = await browser.newPage();
  page.on("request", (r) => {
    if (r.url().includes("/api/")) throw Error("API request in static build");
  });
  await page.goto("http://127.0.0.1:4190");
  const slider = page.getByRole("slider");
  await slider.press("Home", { timeout: 8000 });
  if ((await slider.inputValue()) !== "0") throw Error("Slider failed");
  await page.getByText("Reset threshold").click();
  if ((await slider.inputValue()) === "0") throw Error("Reset failed");
  console.log("Static report verified without API calls");
} finally {
  await browser.close();
  server.httpServer.close();
}

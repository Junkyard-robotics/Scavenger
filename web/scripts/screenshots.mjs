// Screenshots at phone and desktop width in both themes, with a check that no page
// scrolls sideways or logs an error. Usage: node scripts/screenshots.mjs <base-url> <out-dir>
import puppeteer from "puppeteer-core";
import { mkdirSync } from "node:fs";

const [base = "http://127.0.0.1:4321/", out = "screenshots"] = process.argv.slice(2);
const chrome = process.env.CHROME_PATH || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const pages = {
  home: [""],
  wall: ["objects/"],
  object: ["objects/obj.structure.ikea_raskog/"],
  ports: ["objects/obj.wheel.inline_84mm/", async (p) => { await p.click("[data-ports]"); await p.$eval("[data-explode]", (e) => { e.value = 1; e.dispatchEvent(new Event("input")); }); }],
  transplant_wheel: ["transplant/obj.wheel.inline_84mm/", async (p) => p.$eval("#stage input", (e) => { e.value = 0.6; e.dispatchEvent(new Event("input")); })],
  transplant_cart: ["transplant/obj.structure.ikea_raskog/", async (p) => p.$eval("#stage input", (e) => { e.value = 1; e.dispatchEvent(new Event("input")); })],
  transplant_helmet: ["transplant/obj.shell.bicycle_helmet/", async (p) => p.$eval("#stage input", (e) => { e.value = 0.75; e.dispatchEvent(new Event("input")); })],
  find: ["find/?role=chassis_frame&payload=5"],
  roles: ["roles/"],
  graph: ["graph/"],
  wanted: ["wanted/"],
  docs: ["docs/agents/"],
};
mkdirSync(out, { recursive: true });
const browser = await puppeteer.launch({ executablePath: chrome, args: ["--no-sandbox", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
let bad = 0;
for (const [width, height] of [[375, 812], [1440, 900]]) {
  for (const theme of ["light", "dark"]) {
    const page = await browser.newPage();
    await page.setViewport({ width, height });
    await page.emulateMediaFeatures([{ name: "prefers-color-scheme", value: theme }]);
    const errors = [];
    page.on("pageerror", (e) => errors.push(String(e)));
    page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
    for (const [name, [path, act]] of Object.entries(pages)) {
      errors.length = 0;
      await page.goto(base + path, { waitUntil: "networkidle0" });
      if (act) await act(page);
      await wait(act ? 1500 : 300);
      const sideways = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      await page.screenshot({ path: `${out}/${name}-${width}-${theme}.png` });
      const ok = sideways <= 0 && !errors.length;
      if (!ok) bad++;
      console.log(`${ok ? "ok  " : "FAIL"} ${name} ${width} ${theme}${sideways > 0 ? ` sideways ${sideways}px` : ""} ${errors.join(" | ")}`);
    }
    await page.close();
  }
}
await browser.close();
process.exit(bad ? 1 : 0);

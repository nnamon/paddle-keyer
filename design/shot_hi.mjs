// node shot.mjs top.svg bot.svg out.png  -> one image, both sides rotated to landscape (USB-C on the right)
import { chromium } from "playwright";
import fs from "fs";
const [, , top, bot, out] = process.argv;
const img = (f, label, flip) => `<div style="font:15px sans-serif;margin:10px 0 4px">${label}</div>
<div style="width:1500px;height:390px;position:relative"><img src="data:image/svg+xml;base64,${fs.readFileSync(f).toString("base64")}"
 style="position:absolute;left:50%;top:50%;height:1500px;transform:translate(-50%,-50%) rotate(${flip ? 90 : -90}deg)"></div>`;
const html = `<html><body style="margin:0;background:#fff;padding:12px 20px">${img(top, "Top (rendered from the Gerbers)", false)}${img(bot, "Bottom (rendered from the Gerbers, seen from below)", true)}</body></html>`;
const b = await chromium.launch({ executablePath: "/opt/pw-browsers/chromium", args: ["--headless=new"] });
const p = await b.newPage({ viewport: { width: 1540, height: 800 }, deviceScaleFactor: 2.5 });
await p.setContent(html);
await p.screenshot({ path: out, fullPage: true });
await b.close();

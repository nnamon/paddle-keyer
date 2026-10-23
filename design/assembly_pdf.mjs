// Print an HTML page to PDF with the preinstalled Chromium. Usage: node assembly_pdf.mjs in.html out.pdf [landscape]
import { chromium } from "playwright";
const [, , inp, out, orient] = process.argv;
const b = await chromium.launch({ executablePath: process.env.CHROMIUM || "/opt/pw-browsers/chromium", args: ["--headless=new"] });
const p = await b.newPage();
await p.goto("file://" + (await import("path")).resolve(inp));
await p.pdf({ path: out, format: "A4", landscape: orient !== "portrait", printBackground: true, margin: { top: "10mm", bottom: "10mm", left: "10mm", right: "10mm" } });
await b.close();

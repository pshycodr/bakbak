import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";

const PLACEHOLDER = "<!--app-html-->";
const distDir = path.resolve(import.meta.dirname, "..", "dist");
const ssrEntryPath = path.resolve(import.meta.dirname, "..", "dist-ssr", "entryServer.js");
const htmlPath = path.join(distDir, "index.html");

const moduleUrl = pathToFileURL(ssrEntryPath).href;
const serverModule = await import(moduleUrl);
const appHtml = serverModule.renderPage();

const template = await readFile(htmlPath, "utf8");
if (!template.includes(PLACEHOLDER)) {
  throw new Error(`Missing ${PLACEHOLDER} placeholder in ${htmlPath}`);
}

const renderedHtml = template.replace(PLACEHOLDER, appHtml);
await writeFile(htmlPath, renderedHtml, "utf8");

#!/usr/bin/env node
import { readdirSync, readFileSync, statSync } from "node:fs";
import { extname, join, relative } from "node:path";
import process from "node:process";

const SOFT_LINE_LIMIT = 300;
const HARD_LINE_LIMIT = 350;
const COMPONENT_HARD_LINE_LIMIT = 500;
const DASH_CODE_POINTS = new Set([0x2014, 0x2013]);
const LENGTH_EXTENSIONS = new Set([".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"]);
const DASH_EXTENSIONS = new Set([...LENGTH_EXTENSIONS, ".md", ".json", ".css", ".html"]);
const SKIPPED_DIRECTORIES = new Set(["node_modules", "dist", "vendor", "review", ".vite"]);
const ROOTS = ["src", "scripts", "index.html", "README.md"];

function collectFiles(target, files) {
  let stats;
  try {
    stats = statSync(target);
  } catch {
    return;
  }
  if (stats.isDirectory()) {
    if (SKIPPED_DIRECTORIES.has(target.split("/").pop())) {
      return;
    }
    for (const entry of readdirSync(target)) {
      collectFiles(join(target, entry), files);
    }
    return;
  }
  files.push(target);
}

function countLines(content) {
  const lines = content.split("\n");
  return content.endsWith("\n") ? lines.length - 1 : lines.length;
}

function checkLines(filePath, content) {
  if (!LENGTH_EXTENSIONS.has(extname(filePath))) {
    return [];
  }
  const lineCount = countLines(content);
  const limit = extname(filePath) === ".tsx" ? COMPONENT_HARD_LINE_LIMIT : HARD_LINE_LIMIT;
  if (lineCount > limit) {
    return [{ level: "error", message: `${lineCount} lines exceeds the ${limit} line ceiling` }];
  }
  if (lineCount > SOFT_LINE_LIMIT) {
    return [
      {
        level: "warning",
        message: `${lineCount} lines exceeds the ${SOFT_LINE_LIMIT} line target`,
      },
    ];
  }
  return [];
}

function checkDashes(filePath, content) {
  if (!DASH_EXTENSIONS.has(extname(filePath))) {
    return [];
  }
  return content
    .split("\n")
    .map((text, line) => ({ text, line }))
    .filter(({ text }) =>
      [...text].some((character) => DASH_CODE_POINTS.has(character.codePointAt(0))),
    )
    .map(({ line }) => ({ level: "error", message: `em or en dash found on line ${line}` }));
}

const files = [];
for (const root of ROOTS) {
  collectFiles(root, files);
}

let hasErrors = false;
for (const filePath of files) {
  const content = readFileSync(filePath, "utf8");
  const findings = [...checkLines(filePath, content), ...checkDashes(filePath, content)];
  for (const finding of findings) {
    if (finding.level === "error") {
      hasErrors = true;
    }
    process.stdout.write(
      `${relative(process.cwd(), filePath)}: ${finding.level}: ${finding.message}\n`,
    );
  }
}
process.exit(hasErrors ? 1 : 0);

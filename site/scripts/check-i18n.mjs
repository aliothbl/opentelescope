// The three language files must have the same keys, all with text. Exits 1 otherwise.
import { readFileSync } from "node:fs";

const langs = ["pt-br", "es", "en"];
const texts = Object.fromEntries(
  langs.map((lang) => [
    lang,
    JSON.parse(readFileSync(new URL(`../src/i18n/${lang}.json`, import.meta.url), "utf8")),
  ]),
);
const keys = new Set(langs.flatMap((lang) => Object.keys(texts[lang])));
const problems = [];
for (const key of keys) {
  for (const lang of langs) {
    if (!texts[lang][key]?.trim()) problems.push(`${lang}.json: missing or empty "${key}"`);
  }
}
if (problems.length) {
  console.error(problems.join("\n"));
  process.exit(1);
}
console.log(`${keys.size} keys, the same in ${langs.join(", ")}`);

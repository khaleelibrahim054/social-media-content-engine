// Usage: node scripts/merge-messages.mjs <fragment.json>
// Merges a flat {"section.key": "text"} fragment into messages/en.json, keeping keys sorted.
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join, resolve } from "node:path";

const file = join(dirname(fileURLToPath(import.meta.url)), "..", "messages", "en.json");
const fragment = JSON.parse(readFileSync(resolve(process.argv[2]), "utf8"));
const merged = { ...JSON.parse(readFileSync(file, "utf8")), ...fragment };
const sorted = Object.fromEntries(Object.keys(merged).sort().map((k) => [k, merged[k]]));
writeFileSync(file, JSON.stringify(sorted, null, 2) + "\n");
console.log(`merged ${Object.keys(fragment).length} keys, total ${Object.keys(sorted).length}`);

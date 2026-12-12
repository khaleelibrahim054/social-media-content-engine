// Convention tests — the rules in CLAUDE.md, enforced. A red test is fixed in the code, never here.
// Only the "Project settings" block may change, and every change is logged in docs/decisions.md.
import { describe, expect, it } from "vitest";
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, sep } from "node:path";

// ---- Project settings ----------------------------------------------------
const ROOT = join(__dirname, "..");
const SRC = join(ROOT, "src");
const ALLOWED_TOP_LEVEL = ["src", "tests", "e2e", "messages", "public", "scripts"];
const SERVICES_DIR = "src/services";
const ENDPOINTS_FILE = "src/services/api-routes.ts";
const ENV_FILE = "src/config/environments.ts";
const CLOCK_FILE = "src/lib/clock.ts";
const KIT_DIRS = ["src/components/ui"];
const VIEW_DIRS = ["src/app", "src/features", "src/components"];
const MAX_VIEW_LINES = 150;
const MESSAGES_FILE = join(ROOT, "messages", "en.json");
const GLOBAL_STORES = [/^zustand/, /^redux/, /^@reduxjs\//, /^jotai/, /^@tanstack\/react-store/, /^mobx/, /^recoil/];
const BASELINE: Record<string, string[]> = {}; // new repo: must stay empty
// --------------------------------------------------------------------------

const walk = (dir: string): string[] =>
  !existsSync(dir)
    ? []
    : readdirSync(dir).flatMap((n) => {
        const p = join(dir, n);
        if (n === "node_modules" || n.startsWith(".")) return [];
        return statSync(p).isDirectory() ? walk(p) : [p];
      });
const rel = (p: string) => relative(ROOT, p).split(sep).join("/");
const under = (p: string, dir: string) => rel(p).startsWith(dir + "/");
const code = walk(SRC).filter((p) => /\.(ts|tsx)$/.test(p) && !/\.(test|spec)\.tsx?$/.test(p));
const cache = new Map<string, string>();
const read = (p: string) => cache.get(p) ?? (cache.set(p, readFileSync(p, "utf8")), cache.get(p)!);
const importsOf = (p: string) => [...read(p).matchAll(/(?:from|import)\s*\(?\s*["']([^"']+)["']/g)].map((m) => m[1]);
const views = code.filter((p) => p.endsWith(".tsx") && VIEW_DIRS.some((d) => under(p, d)));
const isKit = (p: string) => KIT_DIRS.some((d) => under(p, d));

const check = (rule: string, offenders: string[]) => {
  const base = BASELINE[rule] ?? [];
  const found = [...new Set(offenders)].sort();
  expect(found.filter((o) => !base.includes(o)), `new offenders — ${rule}`).toEqual([]);
  expect(base.filter((b) => !found.includes(b)), `fixed — remove from BASELINE["${rule}"]`).toEqual([]);
};

describe("data layer", () => {
  it("network calls only in services", () => {
    check("api only in services", code.filter((p) => !under(p, SERVICES_DIR) &&
      (importsOf(p).includes("axios") || /\bfetch\s*\(/.test(read(p)))).map(rel));
  });

  it("URLs only in the endpoints file", () => {
    check("URLs only in endpoints", code.filter((p) => rel(p) !== ENDPOINTS_FILE && rel(p) !== ENV_FILE &&
      /["'`]\/api\/|["'`]https?:\/\/(?!www\.w3\.org)/.test(read(p))).map(rel));
  });

  it("process.env only in the config file", () => {
    check("env only in config", code.filter((p) => rel(p) !== ENV_FILE && /process\.env\b/.test(read(p))).map(rel));
  });

  it("no global store", () => {
    check("no global store", code.filter((p) => importsOf(p).some((i) => GLOBAL_STORES.some((g) => g.test(i)))).map(rel));
  });

  it("never reads the system clock directly", () => {
    check("clock", code.filter((p) => rel(p) !== CLOCK_FILE && /new Date\(\s*\)|Date\.now\(/.test(read(p))).map(rel));
  });

  it("only known top-level folders", () => {
    const dirs = readdirSync(ROOT).filter((n) => !n.startsWith(".") && n !== "node_modules" &&
      !["coverage", "playwright-report", "test-results"].includes(n) && statSync(join(ROOT, n)).isDirectory());
    check("known folders", dirs.filter((d) => !ALLOWED_TOP_LEVEL.includes(d)));
  });
});

describe("ui", () => {
  it(`views stay under ${MAX_VIEW_LINES} lines`, () => {
    check("view size", views.filter((p) => !isKit(p) && read(p).split("\n").length > MAX_VIEW_LINES).map(rel));
  });

  it("no inline <svg> outside the kit", () => {
    check("inline svg", views.filter((p) => !isKit(p) && /<svg[\s>]/.test(read(p))).map(rel));
  });

  it("no hard-coded internal links", () => {
    check("internal links", views.filter((p) => /\bhref=["']\/(?!\/)/.test(read(p))).map(rel));
  });

  it("nothing loaded from the internet", () => {
    check("external assets", code.filter((p) =>
      /next\/font\/google|<script[^>]+src=["']https?:|<link[^>]+href=["']https?:|@import\s+url\(["']?https?:/.test(read(p))).map(rel));
  });
});

describe("locales", () => {
  const messages = JSON.parse(readFileSync(MESSAGES_FILE, "utf8")) as Record<string, string>;

  it("are sorted and never blank", () => {
    const keys = Object.keys(messages);
    expect(keys).toEqual([...keys].sort());
    check("locale blanks", keys.filter((k) => !String(messages[k]).trim()));
  });

  it("every key used in code exists", () => {
    const used = new Set(code.flatMap((p) =>
      [...read(p).matchAll(/\bt\(\s*["']([a-z0-9_]+\.[a-z0-9_.]+)["']/g)].map((m) => m[1])));
    check("locale keys exist", [...used].filter((k) => !(k in messages)));
  });
});

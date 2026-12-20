import { FlatCompat } from "@eslint/eslintrc";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";

const compat = new FlatCompat({ baseDirectory: dirname(fileURLToPath(import.meta.url)) });

const clockRules = [
  { selector: "NewExpression[callee.name='Date'][arguments.length=0]", message: "Read time through @/lib/clock." },
  { selector: "CallExpression[callee.object.name='Date'][callee.property.name='now']", message: "Read time through @/lib/clock." },
];

const eslintConfig = [
  { ignores: [".next/**", "node_modules/**", "next-env.d.ts", "coverage/**", "playwright-report/**", "test-results/**"] },
  ...compat.extends("next/core-web-vitals", "next/typescript"),
  { rules: { "no-restricted-syntax": ["error", ...clockRules] } },
  {
    files: ["src/**/*.{ts,tsx}"],
    ignores: ["src/services/**", "src/features/**/hooks/**"],
    rules: {
      "no-restricted-imports": ["error", {
        patterns: [{ group: ["@/services/api", "**/services/api"], message: "Use a feature hook; only src/services and src/features/**/hooks may import the apiClient." }],
      }],
    },
  },
  { files: ["src/lib/clock.ts", "tests/**"], rules: { "no-restricted-syntax": "off" } },
];

export default eslintConfig;

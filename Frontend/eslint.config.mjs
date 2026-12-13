import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";
import betterTailwindcss from "eslint-plugin-better-tailwindcss";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  {
    files: ["src/**/*.{js,jsx,ts,tsx}"],
    plugins: { "better-tailwindcss": betterTailwindcss },
    settings: {
      "better-tailwindcss": {
        // Resolve paths from this folder, also when the editor runs ESLint from the repo root.
        cwd: import.meta.dirname,
        entryPoint: "src/app/globals.css",
        // Class strings also live in plain constants (lib/styles.ts, `const headline = "…"`),
        // so lint every string variable, not just ones named className/classes/styles.
        selectors: {
          extends: [{ kind: "variable", name: "^.*$", match: [{ type: "strings" }] }],
        },
      },
    },
    rules: {
      // rootFontSize is left unset so px values are never rewritten to the rem-based scale.
      // collapse: false keeps pairs like `text-sm leading-relaxed` apart: the merged form
      // (`text-sm/relaxed`) builds different CSS (no --tw-leading for sm:text-* to reuse).
      // logical: false keeps physical utilities (pl-4 pr-4) from becoming logical ones (px-4).
      "better-tailwindcss/enforce-canonical-classes": ["error", { collapse: false, logical: false }],
    },
  },
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
  ]),
]);

export default eslintConfig;

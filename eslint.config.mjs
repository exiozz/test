import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

export default defineConfig([
  ...nextVitals,
  ...nextTs,
  // Le Studio a ses propres dépendances ; .next et next-env.d.ts sont générés.
  globalIgnores([".next/**", "out/**", "next-env.d.ts", "studio/**", "public/**"]),
  {
    rules: {
      // Les Server Actions reçoivent l'état précédent en premier argument,
      // qu'on n'utilise pas : le préfixe _ le signale.
      "@typescript-eslint/no-unused-vars": [
        "warn",
        { argsIgnorePattern: "^_", varsIgnorePattern: "^_" },
      ],
    },
  },
]);

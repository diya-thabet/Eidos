import next from "eslint-config-next/core-web-vitals";
import typescript from "eslint-config-next/typescript";
import security from "eslint-plugin-security";

const config = [
  { ignores: [".next/**", "src/lib/api-types.ts", "next-env.d.ts", "test-results/**", "playwright-report/**"] },
  ...next,
  ...typescript,
  security.configs.recommended,
  {
    rules: {
      // analysed repositories control much of what is shown: it must never be read as HTML
      "react/no-danger": "error",
    },
  },
];

export default config;

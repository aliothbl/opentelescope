import sitemap from "@astrojs/sitemap";
import { defineConfig } from "astro/config";

export default defineConfig({
  site: "https://opentelescope.click",
  trailingSlash: "always",
  integrations: [
    sitemap({
      i18n: { defaultLocale: "en", locales: { "pt-br": "pt-BR", es: "es", en: "en" } },
    }),
  ],
});

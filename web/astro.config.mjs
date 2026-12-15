import { defineConfig } from "astro/config";

// On a project preview host the site lives under a sub-path: set both variables there.
export default defineConfig({
  site: process.env.SCAVENGER_SITE_URL || undefined,
  base: process.env.SCAVENGER_BASE || "/",
  trailingSlash: "always",
  build: { format: "directory", inlineStylesheets: "always" },
  devToolbar: { enabled: false },
});

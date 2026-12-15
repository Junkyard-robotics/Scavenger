// Copy the library build into public/, so the site serves the files agents read.
import { cpSync, existsSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const dist = join(web, "..", "dist");
if (!existsSync(join(dist, "catalog.json"))) {
  console.error("dist/catalog.json not found: run `uv run scavenger build` in the repository root first");
  process.exit(1);
}
rmSync(join(web, "public"), { recursive: true, force: true });
cpSync(dist, join(web, "public"), { recursive: true });

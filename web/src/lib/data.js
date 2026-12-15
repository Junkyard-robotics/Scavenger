// Everything the pages show comes from the compiled library, read once at build time.
import { readFileSync } from "node:fs";
import { join } from "node:path";

const dist = join(process.cwd(), "..", "dist");
const read = (name) => JSON.parse(readFileSync(join(dist, name), "utf8"));

export const catalog = read("catalog.json");
export const objects = catalog.objects.map((o) => read(`api/v1/objects/${o.id}.json`));
export const roles = read("roles.json").roles;
export const transplants = read("transplants.json").transplants;
export const wanted = read("wanted.json").wanted;
export const vocabulary = read("vocabulary.json");
export const roleById = Object.fromEntries(roles.map((r) => [r.id, r]));
export const hash = catalog.catalog_hash.slice(0, 19);
export const PHRASE = "rendered from Scavenger geometry";

export const url = (path = "") => import.meta.env.BASE_URL.replace(/\/?$/, "/") + path;
export const words = (id) => String(id).replaceAll("_", " ");
export const LEVEL = { envelope: "shape and space only", light_structural: "light loads", structural: "load-bearing", not_allowed: "not allowed" };
export const PRICE = { under_10: "under 10", "10_to_30": "10 to 30", "30_to_100": "30 to 100", over_100: "over 100" };
export const isOpen = (basis) => !basis || basis === "inferred";
export const show = (v) => {
  if (v === null || v === undefined) return "unknown";
  const one = (n) => (typeof n === "number" ? String(+n.toFixed(3)) : String(n));
  return Array.isArray(v) ? (v[0] === v[1] ? one(v[0]) : `${one(v[0])} to ${one(v[1])}`) : one(v);
};
export const unit = (u) => (!u || u === "count" ? "" : u);
const UNITS = new Set(["mm", "kg", "g", "l", "n", "nm", "v", "w", "a", "ah", "rpm", "deg"]);
export const label = (path) => {
  const last = path.split(".").slice(path.startsWith("ports.") ? 1 : -1).join(" ");
  const parts = last.split(/[ _]/);
  if (parts.length > 1 && UNITS.has(parts.at(-1))) parts.pop();
  const text = parts.join(" ");
  return path.startsWith("envelope_mm") ? `overall size, ${text}` : text;
};
export const host = (link) => new URL(link).hostname.replace(/^www\./, "");

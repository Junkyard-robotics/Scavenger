import { label, objects, words } from "./data.js";
// One line per claim, with only what the form on /find needs.
export const rows = objects.flatMap((o) =>
  o.roles.map((c) => {
    const load = o.ratings.load_total_kg?.value ?? null;
    const numbers = o.features[c.component].numbers;
    return {
      id: o.id, name: o.name, component: c.component, role: c.role, status: c.status, level: c.allowed_use,
      band: o.price_band, load: Array.isArray(load) ? load[0] : load,
      numbers: Object.fromEntries(["footprint_l", "footprint_w", "diameter"].filter((k) => numbers[k]).map((k) => [k, [numbers[k].low, numbers[k].high]])),
      adapters: [...new Set(c.needs_adapter.map((a) => words(a.from_type)))],
      unknowns: c.unknowns.length, unknownWords: c.unknowns.slice(0, 4).map((u) => words(u)),
      missing: [...new Set(c.checks.filter((k) => k.required).flatMap((k) => k.missing).map(label))],
      thumb: o.views?.thumbnail ?? null,
    };
  }));

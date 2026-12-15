// The reverse query in the browser: the same rules and order as scavenger.query,
// for the constraints the form offers. tests/test_site_query.py compares the two.
export const LEVELS = ["not_allowed", "envelope", "light_structural", "structural"];
export const BANDS = ["under_10", "10_to_30", "30_to_100", "over_100"];

const round = (n) => String(+n.toPrecision(6));

function checks(row, want, derating) {
  const out = [];
  const add = (name, status, note) => out.push({ constraint: name, status, note });
  const n = row.numbers;
  if (want.footprint_min_mm) {
    const sides = [n.footprint_l, n.footprint_w];
    if (sides.some((s) => !s)) add("footprint", "not_evaluated", "footprint");
    else {
      const [short, long] = sides.map((s) => s[0]).sort((a, b) => a - b);
      const [a, b] = [...want.footprint_min_mm].sort((x, y) => x - y);
      add("footprint", short >= a && long >= b ? "pass" : "fail", `${round(long)} x ${round(short)} mm`);
    }
  }
  if (want.diameter_max_mm) {
    if (!n.diameter) add("diameter", "not_evaluated", "diameter");
    else add("diameter", n.diameter[1] <= want.diameter_max_mm ? "pass" : "fail", `${round(n.diameter[1])} mm`);
  }
  if (want.payload_kg_min) {
    if (row.load == null) add("load", "not_evaluated", "load rating");
    else add("load", row.load / derating >= want.payload_kg_min ? "pass" : "fail", `${round(row.load)} kg published, ÷ ${derating} (provisional) = ${round(row.load / derating)} kg`);
  }
  if (want.price_band_max) {
    if (!row.band) add("price", "not_evaluated", "price");
    else add("price", BANDS.indexOf(row.band) <= BANDS.indexOf(want.price_band_max) ? "pass" : "fail", "");
  }
  if (want.level_min) {
    if (!row.level) add("level", "not_evaluated", "allowed-use level");
    else add("level", LEVELS.indexOf(row.level) >= LEVELS.indexOf(want.level_min) ? "pass" : "fail", "");
  }
  return out;
}

const order = (a, b) => {
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1;
  return 0;
};

export function find(rows, role, want, derating, cheap = false) {
  const passing = [], pending = [];
  for (const row of rows) {
    if (row.role !== role || row.status === "fail") continue;
    const done = checks(row, want, derating);
    if (done.some((c) => c.status === "fail")) continue;
    const missing = [...new Set([...done.filter((c) => c.status === "not_evaluated").map((c) => c.note), ...row.missing])];
    (missing.length || row.status !== "pass" ? pending : passing).push({ ...row, checks: done, missing });
  }
  const price = (r) => (cheap ? (r.band ? BANDS.indexOf(r.band) : BANDS.length) : 0);
  passing.sort((a, b) => order([-LEVELS.indexOf(a.level), price(a), a.unknowns, a.id, a.component], [-LEVELS.indexOf(b.level), price(b), b.unknowns, b.id, b.component]));
  pending.sort((a, b) => order([a.missing.length, a.id, a.component], [b.missing.length, b.id, b.component]));
  return { passing, pending };
}

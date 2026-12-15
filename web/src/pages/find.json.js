import { rows } from "../lib/rows.js";
import { catalog, vocabulary } from "../lib/data.js";
export const GET = () => new Response(JSON.stringify({ catalog_hash: catalog.catalog_hash, derating: vocabulary.policy.dynamic_derating_factor, rows }));

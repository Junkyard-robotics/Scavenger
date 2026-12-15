import { readFileSync } from "node:fs";
import { join } from "node:path";
import { marked } from "marked";
import { catalog, url } from "./data.js";

const root = join(process.cwd(), "..");
const files = {
  agents: "docs/agents.md",
  "contributing-an-object": "docs/contributing-an-object.md",
  confidence: "docs/confidence.md",
  decisions: "docs/decisions/auto.md",
};
export const docs = Object.entries(files).map(([slug, path]) => {
  const text = readFileSync(join(root, path), "utf8");
  const title = text.match(/^# (.+)$/m)[1];
  // Links between the documents stay on the site; the rest go to the repository.
  const html = marked.parse(text).replace(/href="(?!https?:|#)([^"]+)"/g, (_, link) => {
    const known = Object.keys(files).find((s) => link.endsWith(files[s].split("/").at(-1)));
    return `href="${known ? url(`docs/${known}/`) : `${catalog.repository}/blob/main/${link.replace(/^(\.\.?\/)+/, "")}`}"`;
  });
  return { slug, title, html };
});

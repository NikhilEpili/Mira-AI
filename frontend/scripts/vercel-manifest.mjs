import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";

const root = path.resolve(import.meta.dirname, "..");
const out = path.resolve(
  import.meta.dirname,
  "../../../.cursor/projects/c-Users-Nikhil-Epili-Documents-GitHub-Mira-AI/agent-tools/vercel-file-manifest.json",
);

const entries = [];

function walk(dir) {
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const abs = path.join(dir, ent.name);
    if (ent.isDirectory()) {
      if (ent.name === "node_modules" || ent.name === ".next") continue;
      walk(abs);
      continue;
    }
    if (ent.name === ".env") continue;
    const rel = path.relative(root, abs).replaceAll("\\", "/");
    const buf = fs.readFileSync(abs);
    entries.push({
      file: rel,
      sha: crypto.createHash("sha1").update(buf).digest("hex"),
      size: buf.length,
    });
  }
}

walk(root);
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, JSON.stringify(entries, null, 2));
console.log(entries.length, out);
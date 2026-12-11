import fs from "node:fs";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");
const manifest = JSON.parse(
  fs.readFileSync(
    path.resolve(
      import.meta.dirname,
      "../../../.cursor/projects/c-Users-Nikhil-Epili-Documents-GitHub-Mira-AI/agent-tools/vercel-file-manifest.json",
    ),
    "utf8",
  ),
);

const outDir = path.resolve(
  import.meta.dirname,
  "../../../.cursor/projects/c-Users-Nikhil-Epili-Documents-GitHub-Mira-AI/agent-tools/vercel-uploads",
);
fs.mkdirSync(outDir, { recursive: true });

for (const { file, sha, size } of manifest) {
  const buf = fs.readFileSync(path.join(root, file));
  const payload = {
    teamId: "team_rTZoD4QbkKNWAZff6KRxKqjD",
    xVercelDigest: sha,
    contentLength: size,
    requestBody: buf.toString("base64"),
  };
  const safeName = file.replace(/[^a-zA-Z0-9._-]/g, "_");
  fs.writeFileSync(path.join(outDir, `${safeName}.json`), JSON.stringify(payload));
}

console.log(outDir, manifest.length);
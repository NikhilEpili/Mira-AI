import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";

const teamId = "team_rTZoD4QbkKNWAZff6KRxKqjD";
const token = process.env.VERCEL_TOKEN;
if (!token) {
  console.error("VERCEL_TOKEN is required");
  process.exit(1);
}

const root = path.resolve(import.meta.dirname, "..");
const manifestPath = path.resolve(
  import.meta.dirname,
  "../../../.cursor/projects/c-Users-Nikhil-Epili-Documents-GitHub-Mira-AI/agent-tools/vercel-file-manifest.json",
);
const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));

async function uploadOne({ file, sha, size }) {
  const abs = path.join(root, file);
  const buf = fs.readFileSync(abs);
  const digest = crypto.createHash("sha1").update(buf).digest("hex");
  if (digest !== sha) throw new Error(`sha mismatch ${file}`);

  const res = await fetch("https://api.vercel.com/v2/files?teamId=" + teamId, {
    method: "POST",
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/octet-stream",
      "x-vercel-digest": sha,
      "Content-Length": String(size),
    },
    body: buf,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`upload ${file}: ${res.status} ${text}`);
  }
}

for (const entry of manifest) {
  await uploadOne(entry);
  console.log("uploaded", entry.file);
}

const deployBody = {
  name: "mira",
  project: "mira",
  target: "production",
  files: manifest.map(({ file, sha, size }) => ({ file, sha, size })),
};

const deployRes = await fetch(
  "https://api.vercel.com/v13/deployments?teamId=" + teamId + "&skipAutoDetectionConfirmation=1",
  {
    method: "POST",
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(deployBody),
  },
);

const deployText = await deployRes.text();
if (!deployRes.ok) {
  console.error(deployText);
  process.exit(1);
}
console.log(deployText);
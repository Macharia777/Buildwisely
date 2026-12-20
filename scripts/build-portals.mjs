import { copyFileSync, mkdirSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const app = resolve(root, "../buildwise-preview");
const site = join(root, "buildwisely-site");
const deployment = join(root, "vercel/buildwisely");
const output = join(deployment, "public");
const roles = ["client", "architect", "manager", "admin"];

// Keep the hosted contact and consultation settings separate from local edits.
for (const file of ["components/Hero.tsx", "components/Navbar.tsx", "components/PortalShowcase.tsx",
  "components/ProjectTypeGallery.tsx", "pages/HowItWorks.tsx", "lib/env.ts", "vite-env.d.ts"]) {
  copyFileSync(join(root, "src", file), join(site, "src", file));
}
function build(cwd, toolkit, args) {
  execFileSync(process.execPath, [join(toolkit, "node_modules/vite/bin/vite.js"), "build", ...args], {
    cwd, stdio: "inherit", env: { ...process.env, VITE_API_URL: "", VITE_OLLAMA_URL: "", VITE_PORTFOLIO_ONLY: "false", VITE_MAX_UPLOAD_MB: "4" },
  });
}
execFileSync(process.execPath, [join(root, "node_modules/typescript/bin/tsc"), "-b"], { cwd: site, stdio: "inherit" });
build(site, root, ["--outDir", output, "--emptyOutDir"]);
for (const role of roles) {
  const cwd = join(app, "apps", role);
  build(cwd, cwd, ["--base", "/" + role + "/", "--outDir", join(output, role)]);
  const assets = join(output, role, "assets");
  for (const file of readdirSync(assets).filter(f => f.endsWith(".js"))) {
    const js = readFileSync(join(assets, file), "utf8");
    if (/Seed credentials|http:\/\/localhost:\d+|@buildwise\.co\.ke/i.test(js))
      throw new Error("Check for development-only content in " + role + "/" + file);
  }
}

// The hosted API runs the same accounts, permission and project code as the local one.
// These folders are generated: change the code in buildwise-preview, never here.
const backend = join(app, "backend/construction_management");
function copyPython(from, to) {
  mkdirSync(to, { recursive: true });
  for (const file of readdirSync(from).filter(f => f.endsWith(".py") && f !== "tests.py")) {
    copyFileSync(join(from, file), join(to, file));
  }
}
for (const folder of ["apps", "core"]) rmSync(join(deployment, folder), { recursive: true, force: true });
copyPython(join(backend, "core"), join(deployment, "core"));
copyPython(join(backend, "apps"), join(deployment, "apps"));
const modules = JSON.parse(readFileSync(join(deployment, "project_apps.json"), "utf8"));
for (const name of ["authentication", "notifications", ...modules]) {
  copyPython(join(backend, "apps", name), join(deployment, "apps", name));
  copyPython(join(backend, "apps", name, "migrations"), join(deployment, "apps", name, "migrations"));
}

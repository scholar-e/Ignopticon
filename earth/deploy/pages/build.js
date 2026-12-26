#!/usr/bin/env node
/**
 * Builds the web app as static files for GitHub Pages:  node build.js OUT_DIR [BASE]
 * BASE is the path the site is served under ("/Ignopticon", or "" for a domain of its own).
 *
 * Copies the files git tracks under earth/public, prefixes the site's absolute URLs with BASE, saves what dev-server.js
 * answers for /api/fires at every moment the date picker offers, and adds shim.js for the other server routes.
 */
"use strict";
const fs = require("fs"), path = require("path"), {execFileSync, spawn} = require("child_process");
const OUT = path.resolve(process.argv[2] || "dist"), BASE = (process.argv[3] ?? "/Ignopticon").replace(/\/$/, "");
const EARTH = path.resolve(__dirname, "../.."), REPO = path.dirname(EARTH), PUBLIC = path.join(EARTH, "public"), PORT = 18473;
const read = (f) => fs.readFileSync(f, "utf8"), readJson = (f) => JSON.parse(read(f));
const write = (f, text) => { fs.mkdirSync(path.dirname(path.join(OUT, f)), {recursive: true}); fs.writeFileSync(path.join(OUT, f), text); };
const swap = (text, from, to) => {  // fails the build if the page's code moved on
  if (!text.includes(from)) throw new Error("not found: " + from);
  return text.split(from).join(to);
};
const tracked = (dir) => execFileSync("git", ["ls-files", "-z", dir], {cwd: REPO, encoding: "utf8", maxBuffer: 1 << 28}).split("\0").filter(Boolean);

const server = read(path.join(EARTH, "dev-server.js"));
// The map services, from dev-server.js itself so there is one list.
const TILES = new Function(server.slice(server.indexOf("var USGS ="), server.indexOf("// Tiles are kept here")) + "return TILE_SOURCES;")();
const DEFAULT_TIME = /DEFAULT_TIME = "([^"]+)"/.exec(server)[1], DEMO_DAY = /DEMO_DAY = "([^"]+)"/.exec(read(path.join(PUBLIC, "ops/ops.js")))[1];
const VERSION = execFileSync("git", ["rev-parse", "--short", "HEAD"], {cwd: REPO, encoding: "utf8"}).trim();
const shim = `const BASE = ${JSON.stringify(BASE)}, TILES = ${JSON.stringify(TILES)};\n` +
  `const longroute = (() => { const module = {}, process = {env: {}};\n${read(path.join(EARTH, "longroute.js"))}\nreturn module.exports; })();\n` +
  read(path.join(__dirname, "shim.js"));

const URLS = /(["'`(])\/(?=(?:api|tiles|identify|data|ops|history|libs|styles|technical|globe|jp|about\.html|favicon\.ico|iphone-icon\.png|ipad-icon\.png|cover\.jpg|cf-gray\.jpg|natural-earth\.jpg)\b)/g;
const HOME = /(href=["'])\/(?=["'])/g;

function page(rel, text) {
  text = text.replace(URLS, `$1${BASE}/`);
  if (rel.endsWith(".html")) return text.replace(HOME, `$1${BASE}/`).replace(/<head[^>]*>/, (h) => `${h}\n<script src="${BASE}/pages-shim.js"></script>`);
  if (rel === "ops/ops.js") return swap(text, "const origin = location.origin;", `const origin = location.origin + "${BASE}";`);
  // Pages cannot send Service-Worker-Allowed, so the worker sits at the top of the site it controls.
  if (rel === "ops/offline.js") return swap(swap(text, 'new URL("sw.js", import.meta.url)', 'new URL("../sw.js", import.meta.url)'), 'scope: "/"', `scope: "${BASE}/"`);
  if (rel === "ops/sw.js") {
    text = swap(swap(text, '  "/", ', `  "${BASE}/", "${BASE}/pages-shim.js", `), 'p === "/"', `p === "${BASE}/"`);
    text = swap(text, `if (p.startsWith("${BASE}/ops/"))`, `if (p.startsWith("${BASE}/ops/") || p === "${BASE}/pages-shim.js")`);
    return `importScripts("${BASE}/pages-shim.js?${VERSION}");\n` + text.replace(/const VERSION = "(\w+)"/, `const VERSION = "$1-${VERSION}"`);
  }
  if (rel === "ops/manifest.webmanifest") return JSON.stringify({...JSON.parse(text), start_url: BASE + "/", scope: BASE + "/", icons: JSON.parse(text).icons}, null, 2);
  if (rel === "libs/earth/1.0.0/gpu.js") return swap(text, 'image.src = url.replace("{z}", z).replace("{x}", x).replace("{y}", y);', 'PAGES.image(image, url.replace("{z}", z).replace("{x}", x).replace("{y}", y));');
  if (rel === "libs/earth/1.0.0/micro.js") return swap(text, "d3.json(resource,", '(/\\/identify\\//.test(resource) ? PAGES.json : d3.json)(resource,');
  return text;
}

function copyFiles() {
  for (const f of tracked("earth/public")) {
    const rel = f.slice("earth/public/".length), src = path.join(REPO, f);
    if (/^(test|templates)\//.test(rel) || !fs.existsSync(src)) continue;
    // The front page is the ops map; the globe is globe.html, which Pages also serves at /globe.
    const to = rel === "index.html" ? "globe.html" : rel === "ops/sw.js" ? "sw.js" : rel;
    const code = /\.(html|js|css|webmanifest)$/.test(rel) && !/^ops\/vendor\//.test(rel) && !/^libs\/(?!earth\/)/.test(rel);
    if (code) write(to, page(rel, read(src)));
    else { fs.mkdirSync(path.dirname(path.join(OUT, to)), {recursive: true}); fs.copyFileSync(src, path.join(OUT, to)); }
  }
  fs.copyFileSync(path.join(OUT, "ops/index.html"), path.join(OUT, "index.html"));
  for (const f of tracked("data/samples/predictions")) {
    const to = path.join(OUT, "data/predictions", f.slice("data/samples/predictions/".length));
    fs.mkdirSync(path.dirname(to), {recursive: true}); fs.copyFileSync(path.join(REPO, f), to);
  }
  write("pages-shim.js", shim);
  write(".nojekyll", "");
}

async function saveApi() {
  const app = spawn(process.execPath, [path.join(EARTH, "dev-server.js"), String(PORT)], {cwd: EARTH, env: {...process.env, NODE_ENV: "production", WARM_MAX_JOBS: "0"}, stdio: "ignore"});
  try {
    const get = async (p) => { const r = await fetch(`http://127.0.0.1:${PORT}${p}`); if (!r.ok) throw new Error(`${p}: ${r.status}`); return r.json(); };
    for (let i = 0; ; i++) {
      try { await get("/api/fires"); break; } catch (e) { if (i > 60) throw e; await new Promise((r) => setTimeout(r, 500)); }
    }
    // Forecast files are large and repeat at every moment they are valid: a detail points at the file instead.
    const source = new Map();
    for (const dir of ["forecasts", "forecasts_bounds"]) for (const f of tracked(`earth/public/data/${dir}`)) {
      if (f.endsWith(".json")) source.set(JSON.stringify(readJson(path.join(REPO, f))), f.slice("earth/public".length));
    }
    const snapshots = readJson(path.join(PUBLIC, "data/fires/feds/index.json")).snapshots.map((s) => s + "Z");
    const times = [...new Set([...snapshots, DEFAULT_TIME, DEMO_DAY].map((t) => new Date(t).toISOString()))].sort();
    let details = 0;
    for (const t of times) {
      const dir = "data/api/" + t.replace(/[:.]/g, ""), list = await get("/api/fires?time=" + t);
      write(dir + "/fires.json", JSON.stringify(list));
      await Promise.all(list.fires.map(async ({id}) => {
        const d = await get(`/api/fires/${id}?time=${t}`);
        for (const k of ["forecast", "forecast_upper", "forecast_upper_tight", "forecast_physics"]) if (d[k]) {
          const f = source.get(JSON.stringify(d[k]));
          if (!f) throw new Error(`${t} fire ${id}: ${k} is not a tracked file`);
          d[k] = {$file: f};
        }
        write(`${dir}/${id}.json`, JSON.stringify(d)); details++;
      }));
    }
    write("data/api/index.json", JSON.stringify({times, fallback: DEFAULT_TIME}));
    console.log(`${times.length} moments, ${details} fire details`);
  } finally { app.kill(); }
}

if (fs.existsSync(OUT)) { console.error(`${OUT} exists; give a new directory`); process.exit(1); }
copyFiles();
saveApi().then(() => console.log("built " + OUT), (e) => { console.error(e); process.exit(1); });

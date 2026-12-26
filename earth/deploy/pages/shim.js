// GitHub Pages has no server: this stands in for the dev-server.js routes that are not files. build.js puts it in every page and
// in the service worker, after `const BASE` and `longroute` (longroute.js, wrapped). It patches fetch; the globe's Image and
// XHR loads go through PAGES.image / PAGES.json.
//   /api/fires[/ID]   files under /data/api/, written by build.js; forecasts are references to the files they came from
//   /tiles/SOURCE     fetched from the map service directly (same URLs as TILE_SOURCES, filled in by build.js)
//   /tiles/thermal, /identify/*, /api/longroute, /api/fires/ID/weather   worked out here
// Not available: /api/coverage (needs the SPLAT! program; nav.js keeps its estimate) and /api/history (daily export not in git).
const PAGES = (() => {
  const native = self.fetch.bind(self);
  const json = (body, status = 200) => new Response(JSON.stringify(body), {status, headers: {"Content-Type": "application/json"}});
  const none = () => new Response(null, {status: 404});
  const files = new Map();
  const file = (path) => {  // a site JSON file, parsed once
    if (!files.has(path)) files.set(path, native(BASE + path).then((r) => {
      if (!r.ok) throw new Error(path + " " + r.status);
      return r.json();
    }).catch((e) => { files.delete(path); throw e; }));
    return files.get(path);
  };

  // ---- fires ----
  /** The saved moment that answers ?time=: the same one, else the last before it (later than all of them: no forecast is running). */
  async function moment(query) {
    const {times, fallback} = await file("/data/api/index.json");
    const t = query === "now" ? new Date() : new Date(query ?? fallback);
    if (isNaN(t)) return {error: json({error: `Bad time '${query}': use ISO 8601, e.g. ${fallback}`}, 400)};
    const at = times.filter((x) => Date.parse(x) <= t).pop();
    if (!at) return {error: json({error: "No FEDS snapshot at or before " + t.toISOString()}, 404)};
    return {t, dir: `/data/api/${at.replace(/[:.]/g, "")}`, stale: at === times[times.length - 1] && Date.parse(at) < t};
  }
  const fresh = (m, fire) => m.stale ? {...fire, forecast: null} : fire;
  async function fires(url) {
    const m = await moment(url.searchParams.get("time") ?? undefined);
    if (m.error) return m.error;
    const list = await file(m.dir + "/fires.json");
    return json({...list, time: m.t.toISOString(), fires: list.fires.map((f) => fresh(m, f))});
  }
  async function fire(url, id) {
    const m = await moment(url.searchParams.get("time") ?? undefined);
    if (m.error) return m.error;
    const res = await native(`${BASE}${m.dir}/${id}.json`);
    if (res.status === 404) return json({error: `No fire ${id} at ${m.t.toISOString()}`}, 404);
    const d = await res.json();
    for (const k of Object.keys(d)) if (d[k]?.$file) d[k] = m.stale ? null : await file(d[k].$file);
    if (m.stale) Object.assign(d, {hotspots: null, observed_after: []});
    return json({...d, time: m.t.toISOString(), fire: fresh(m, d.fire)});
  }
  async function weather(url, id) {
    const m = await moment(url.searchParams.get("time") ?? undefined);
    if (m.error) return m.error;
    const f = (await file(m.dir + "/fires.json")).fires.find((x) => x.id === id);
    if (!f) return json({error: "Unknown fire"}, 404);
    const hour = m.t.toISOString().slice(0, 13) + ":00", date = hour.slice(0, 10), archived = Date.now() - m.t > 5 * 86400000;
    const q = new URLSearchParams({latitude: f.centroid[1], longitude: f.centroid[0], start_date: date, end_date: date, timezone: "GMT",
      temperature_unit: "fahrenheit", wind_speed_unit: "mph",
      hourly: "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,precipitation"});
    try {
      const r = await native(`${archived ? "https://archive-api.open-meteo.com/v1/archive" : "https://api.open-meteo.com/v1/forecast"}?${q}`, {signal: AbortSignal.timeout(8000)});
      const v = (await r.json()).hourly, i = v.time.indexOf(hour), at = (k) => Number.isFinite(v[k]?.[i]) ? v[k][i] : null;
      if (i < 0) return json({error: "No weather for this hour"}, 404);
      return json({time: hour + "Z", source: archived ? "Open-Meteo reanalysis" : "Open-Meteo forecast", wind_mph: at("wind_speed_10m"),
        wind_from: at("wind_direction_10m"), temp_f: at("temperature_2m"), humidity: at("relative_humidity_2m"), rain_mm: at("precipitation")});
    } catch (e) { return json({error: "Weather unavailable"}, 502); }
  }
  const drive = longroute();
  const route = (url) => new Promise((done) => drive({query: Object.fromEntries(url.searchParams)},
    {json: (a, b) => done(b === undefined ? json(a) : json(b, a))}));  // Express 3: json(body) or json(status, body)

  // ---- tiles ----
  const HALF = Math.PI * 6378137;
  async function tile(source, z, x, y, signal) {
    if (!TILES[source]) return none();
    const size = 2 * HALF / 2 ** z;
    const bbox = [-HALF + x * size, HALF - (y + 1) * size, -HALF + (x + 1) * size, HALF - y * size].join(",");
    const r = await native(TILES[source].replace("{z}", z).replace("{x}", x).replace("{y}", y).replace("{bbox}", bbox), {signal});
    if (!r.ok || !/^image\//.test(r.headers.get("content-type") || "")) return none();
    if (!/nationalmap/.test(TILES[source])) return r;
    const body = await r.blob();  // USGS answers 200 with this blank white JPEG where it has no imagery
    return body.size === 2419 ? none() : new Response(body, {headers: {"Content-Type": body.type}});
  }

  /** {width, height, pixels} of an 8-bit palette PNG's indices (dev-server.js paletteIndices), or null. */
  async function indices(buffer) {
    const b = new Uint8Array(buffer), v = new DataView(buffer), idat = [];
    for (let i = 8; i + 12 <= b.length; i += 12 + v.getUint32(i)) {
      if (String.fromCharCode(...b.subarray(i + 4, i + 8)) === "IDAT") idat.push(b.subarray(i + 8, i + 8 + v.getUint32(i)));
    }
    if (b[24] !== 8 || b[25] !== 3 || b[28] !== 0) return null;
    const width = v.getUint32(16), height = v.getUint32(20), pixels = new Uint8Array(width * height);
    const raw = new Uint8Array(await new Response(new Blob(idat).stream().pipeThrough(new DecompressionStream("deflate"))).arrayBuffer());
    for (let r = 0; r < height; r++) for (let c = 0, o = r * (width + 1), f = raw[o]; c < width; c++) {
      const k = r * width + c, left = c ? pixels[k - 1] : 0, up = r ? pixels[k - width] : 0, ul = c && r ? pixels[k - width - 1] : 0;
      const pa = Math.abs(up - ul), pb = Math.abs(left - ul), pc = Math.abs(left + up - 2 * ul);
      pixels[k] = raw[o + 1 + c] + [0, left, up, (left + up) >> 1, pa <= pb && pa <= pc ? left : pb <= pc ? up : ul][f];
    }
    return {width, height, pixels};
  }
  const kelvin = (i) => i ? 180 + (i - 0.5) * 160 / 255 : null;
  const satellites = (pass, date) => ["NOAA20", "SNPP"].map((s) =>
    (z, x, y) => native(`https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_${s}_Brightness_Temp_BandI5_${pass}/default/${date}/GoogleMapsCompatible_Level9/${z}/${y}/${x}.png`)
      .then((r) => r.ok ? r.arrayBuffer().then(indices) : null));
  const png = async (canvas) => new Response(await canvas.convertToBlob({type: "image/png"}), {headers: {"Content-Type": "image/png"}});
  async function thermal(pass, date, z, x, y) {  // NOAA-20's pixels, S-NPP's where it has none, colored by the scale
    const [a, b] = await Promise.all(satellites(pass, date).map((get) => get(z, x, y)));
    const top = a || b;
    if (!top) return none();
    const {stops} = await file("/data/thermal/brightness-temp-scale.json");
    const color = Array.from({length: 256}, (_, i) => {
      if (!i) return [0, 0, 0, 0];
      const k = kelvin(i), j = Math.max(1, stops.findIndex((s) => s[0] >= k)), p = stops[j - 1], q = stops[j];
      const t = Math.max(0, Math.min(1, (k - p[0]) / (q[0] - p[0])));
      return [1, 2, 3, 4].map((c) => Math.round((p[c] + t * (q[c] - p[c])) * (c === 4 ? 255 : 1)));
    });
    const img = new ImageData(top.width, top.height);
    top.pixels.forEach((i, k) => img.data.set(color[i || (b ? b.pixels[k] : 0)], k * 4));
    const canvas = new OffscreenCanvas(top.width, top.height);
    canvas.getContext("2d").putImageData(img, 0, 0);
    return png(canvas);
  }
  async function i4(dir, z, x, y) {  // zooms not in the repo: the closest coarser tile, enlarged
    for (let d = 0; d <= z && d <= 8; d++) {
      const r = await native(`${dir}/${z - d}/${x >> d}/${y >> d}.png`);
      if (!r.ok) continue;
      if (!d) return r;
      const bmp = await createImageBitmap(await r.blob()), k = 2 ** d, w = bmp.width / k, h = bmp.height / k;
      const canvas = new OffscreenCanvas(bmp.width, bmp.height), g = canvas.getContext("2d");
      g.imageSmoothingEnabled = false;
      g.drawImage(bmp, (x % k) * w, (y % k) * h, w, h, 0, 0, bmp.width, bmp.height);
      return png(canvas);
    }
    return none();
  }

  // ---- values under a click ----
  function pixel(lon, lat, z) {
    const n = 2 ** z, fx = (lon + 180) / 360 * n, fy = (1 - Math.log(Math.tan(Math.PI / 4 + lat * Math.PI / 360)) / Math.PI) / 2 * n;
    const x = Math.floor(fx), y = Math.floor(fy);
    return {x, y, index: (img) => img.pixels[Math.floor((fy - y) * img.height) * img.width + Math.floor((fx - x) * img.width)]};
  }
  async function identify(kind, q) {
    const lon = +q.get("lon"), lat = +q.get("lat"), date = q.get("date"), pass = q.get("pass");
    if (!q.get("lon") || !q.get("lat") || !isFinite(lon) || !(Math.abs(lat) <= 85)) return new Response(null, {status: 400});
    if (kind === "fuel") {
      const geometry = JSON.stringify({x: lon, y: lat, spatialReference: {wkid: 4326}});
      const r = await native(`${TILES.fuel.split("/exportImage")[0]}/identify?geometryType=esriGeometryPoint&returnGeometry=false&returnCatalogItems=false&f=json&geometry=${encodeURIComponent(geometry)}`);
      const value = parseInt((await r.json()).value, 10);
      return json({value: isFinite(value) ? value : null});
    }
    if (kind === "thermal") {
      const p = pixel(lon, lat, 9);
      for (const get of satellites(pass, date)) {
        const img = await get(9, p.x, p.y), i = img && p.index(img);
        if (i) return json({value: +kelvin(i).toFixed(1)});
      }
      return json({value: null});
    }
    const dir = `/data/thermal/i4/${date}/${pass}`, info = await file(dir + "/info.json").catch(() => null);
    for (let z = info ? info.max_zoom : -1; z >= 0; z--) {
      const p = pixel(lon, lat, z), r = await native(`${BASE}${dir}/${z}/${p.x}/${p.y}.png`);
      if (!r.ok) continue;
      const img = await indices(await r.arrayBuffer()), i = img && p.index(img);
      return json({value: i ? +(info.kelvin_min + (i - 0.5) * info.kelvin_step).toFixed(1) : null});
    }
    return json({value: null});
  }

  // ---- routing ----
  /** The answer for a dev-server route, or null when the URL is an ordinary file. */
  function answer(url, signal) {
    if (url.origin !== location.origin || !url.pathname.startsWith(BASE + "/")) return null;
    const p = url.pathname.slice(BASE.length);
    let m;
    if (p === "/api/fires") return fires(url);
    if ((m = /^\/api\/fires\/(\d+)$/.exec(p))) return fire(url, +m[1]);
    if ((m = /^\/api\/fires\/(\d+)\/weather$/.exec(p))) return weather(url, +m[1]);
    if (p === "/api/longroute") return route(url);
    if (p.startsWith("/api/")) return Promise.resolve(json({error: "Not available on the static site"}, 404));
    if ((m = /^\/identify\/(fuel|thermal|i4)$/.exec(p))) return identify(m[1], url.searchParams);
    if ((m = /^\/tiles\/thermal\/(Day|Night)\/([\d-]+)\/(\d+)\/(\d+)\/(\d+)$/.exec(p))) return thermal(m[1], m[2], +m[3], +m[4], +m[5]);
    if ((m = /^\/tiles\/(\w+)\/(\d+)\/(\d+)\/(\d+)$/.exec(p))) return tile(m[1], +m[2], +m[3], +m[4], signal);
    if ((m = /^(\/data\/thermal\/i4\/[\d-]+\/[\w-]+)\/(\d+)\/(\d+)\/(\d+)\.png$/.exec(p))) return i4(BASE + m[1], +m[2], +m[3], +m[4]);
    return null;
  }
  self.fetch = (input, init) => {
    const url = new URL(input instanceof Request ? input.url : input, location.href), signal = init?.signal || input.signal;
    // A page the service worker controls asks it for tiles and fires, so its offline copies are used.
    if (self.navigator?.serviceWorker?.controller && /\/(tiles|api)\//.test(url.pathname)) return native(input, init);
    const made = answer(url, signal);
    if (!made) return native(input, init);
    // Like the server: a failed lookup is a 502. A failed tile stays an error, which sw.js reads as being offline.
    return /\/(tiles|data)\//.test(url.pathname) ? made : made.catch((e) => json({error: "Unavailable: " + e.message}, 502));
  };
  return {
    /** image.src = url for the globe. */
    image(image, url) {
      if (!answerable(url)) { image.src = url; return; }
      self.fetch(url).then((r) => r.ok ? r.blob() : Promise.reject(r.status)).then((b) => {
        if (!image.onload) return;  // abandoned meanwhile
        const u = URL.createObjectURL(b), loaded = image.onload;
        image.onload = () => { loaded(); URL.revokeObjectURL(u); };
        image.src = u;
      }).catch(() => image.onerror && image.onerror());
    },
    /** d3.json(url, callback) for the globe. */
    json(url, callback) {
      self.fetch(url).then((r) => r.ok ? r.json() : Promise.reject({status: r.status, statusText: r.statusText}))
        .then((d) => callback(null, d), (e) => callback(e.status ? e : {status: 0}));
    },
  };
  function answerable(url) { return /\/(tiles|data\/thermal\/i4)\//.test(url); }
})();
self.PAGES = PAGES;

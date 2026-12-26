// Guided tour of the ops page: a modal <dialog> moved next to each control in turn, with a ring round the control.
// Opens by itself on the first visit; the "? Tour" button reopens it. A step whose control is absent or hidden is
// shown centred. Importing this module wires it up.
import {t} from "./i18n.js";
const SEEN = "ops.tourSeen";
// [selectors (first visible wins), title, text, open the key]
const STEPS = [
  [[], "Welcome to Ignopticon", "This map shows US wildfires and where our model expects them to spread. It is an experimental research forecast, not an official one: do not use it alone for safety decisions, and follow local officials."],
  [[".fires", "#home"], "Fire list and sorting", "The list shows each fire’s size, recent growth and, where reported, containment. Sort it by closest, largest, fastest growing, newest or name; the search box on the map filters it. With a fire open, “Home” or “Back” on the map brings the list back."],
  [["#detail .dsum"], "The selected fire", "For the open fire: its size now in acres, which day of the fire it is, growth over the past 12 hours and whether it was contained. “Forecast details” below holds the forecast numbers."],
  [["#timeline"], "Observed perimeters", "These are fire edges mapped from satellite detections (NASA FEDS), every 12 hours. The current one is red; earlier ones are dashed, brown to yellow. Pick a time to see one, or “Show all”."],
  [["#forecast"], "The prediction bar", "Shows where the fire may spread by +3, +6 or +12 hours after the forecast was issued, hatched so it never looks observed. “Off” hides it. “Compare actual” draws the perimeter really observed at that hour, when one was mapped. Firefighting is not modelled."],
  [["li.bnd", "#keybox"], "Most likely and worst cases", "“Most likely” is the single best estimate. Some fires also show two worst cases. “By fire size” (dashed) is sized from how big the fire is: much more area, misses less. “By recent growth” (dotted) is about 9 times the most-likely area, so it follows recent growth: usually much smaller, but larger for fast-growing fires, and it misses more on ordinary days. Neither is a guarantee.", true],
  [[".conditions"], "Conditions", "For the middle of the open fire: ground fuel type, wind 10 m above ground, temperature, humidity and rain at the time shown."],
  [["#keybox"], "Layers and key", "“Layers and key” (“Key” on phones) explains the colours, and each row turns its layer on or off; there are more under “More layers”. The Wind and Model menus in the side panel pick the wind height and the next-day prediction model.", true],
  [["#d-pick", "#home"], "Date and history", "In the all-fires list, the date button opens a fire history calendar: pick a month, then a day. “Today” jumps to the latest data. The History page (top bar) has the whole 2000–2026 record."],
  [["#viewtoggle"], "2D, 3D and labels", "Switch between a flat map and 3D terrain. “Labels” turns state, city and river names on or off. Wind particles pause in 3D."],
  [["[data-nav-open]"], "Navigate to this fire", "“Navigate to this fire” (on a fire’s card) plans a drive or walk towards it that stays away from the active edge. It is advisory only, from satellite data up to 12 hours old: follow your incident assignments and officials."],
  [[".app-actions"], "Offline and install", "Opening a fire saves its data and surrounding map on this device, so it still works without signal (see “Offline maps” in the navigation panel). “Refresh” reloads the latest; an “Install app” button appears here if your browser supports it."],
  [["#tour-open"], "That is the tour", "Reopen it with this button; the button beside it switches between English and Chinese. Remember: this is an experimental research forecast, not an official one."],
];

const dialog = Object.assign(document.createElement("dialog"), {className: "tour"});
dialog.setAttribute("aria-labelledby", "tour-h");
dialog.setAttribute("aria-describedby", "tour-p");
dialog.innerHTML = `<h2 id="tour-h"></h2><p id="tour-p"></p>
<div class="tour-row"><span class="tour-n"></span><button type="button" data-tour="skip">${t("Skip")}</button><button type="button" data-tour="back">${t("Previous")}</button><button type="button" data-tour="next"></button></div>`;
// The ring (which also dims the page) sits under the dialog: a modal dialog is in the top layer.
const ring = Object.assign(document.createElement("div"), {className: "tour-ring", hidden: true});
ring.setAttribute("aria-hidden", "true");
document.body.append(ring, dialog);
const $ = (s) => dialog.querySelector(s);
let step = 0, timer = null, keyWasOpen = false, returnTo = null;

const visible = (el) => el && el.checkVisibility() && el.getBoundingClientRect().width > 0;
const target = () => STEPS[step][0].map((s) => document.querySelector(s)).find(visible);
const clamp = (v, max) => Math.max(8, Math.min(v, max - 8));

function place() {
  const el = target(), W = dialog.offsetWidth, H = dialog.offsetHeight, vw = document.documentElement.clientWidth, vh = innerHeight;
  let x = (vw - W) / 2, y = (vh - H) / 2, box = {left: vw / 2, top: vh / 2, width: 0, height: 0};
  if (el) {
    const r = el.getBoundingClientRect();
    const left = Math.max(2, r.left - 4), top = Math.max(2, r.top - 4);
    box = {left, top, width: Math.min(vw - 2, r.right + 4) - left, height: Math.min(vh - 2, r.bottom + 4) - top};
    const cx = clamp(r.left + r.width / 2 - W / 2, vw - W), cy = clamp(r.top, vh - H);
    const spot = [[cx, r.bottom + 12], [cx, r.top - 12 - H], [r.right + 12, cy], [r.left - 12 - W, cy]]
      .find(([a, b]) => a >= 8 && b >= 8 && a + W <= vw - 8 && b + H <= vh - 8);
    // No side has room (a tall control on a phone): take the screen edge farther from the control's middle.
    [x, y] = spot || [cx, r.top + r.height / 2 > vh / 2 ? 8 : vh - H - 8];
  }
  Object.assign(dialog.style, {left: x + "px", top: Math.max(8, y) + "px"});
  Object.assign(ring.style, {left: box.left + "px", top: box.top + "px", width: box.width + "px", height: box.height + "px", outlineStyle: el ? "solid" : "none"});
}

function show(i) {
  step = i;
  const [, title, body, key] = STEPS[i], keybox = document.querySelector("#keybox");
  if (keybox) keybox.open = key || keyWasOpen;
  $("#tour-h").textContent = t(title).trim();
  $("#tour-p").textContent = t(body);
  $(".tour-n").textContent = `${i + 1} / ${STEPS.length}`;
  $('[data-tour="back"]').disabled = i === 0;
  $('[data-tour="next"]').textContent = t(i === STEPS.length - 1 ? "Done" : "Next");
  target()?.scrollIntoView({block: "nearest", inline: "nearest"});
  place();
}

function open() {
  if (dialog.open) return;
  try { localStorage.setItem(SEEN, "1"); } catch {}
  keyWasOpen = !!document.querySelector("#keybox")?.open;
  returnTo = document.activeElement;
  dialog.showModal();
  ring.hidden = false;
  show(0);
  $('[data-tour="next"]').focus();
  timer = setInterval(place, 300);  // the map and the fire card settle after their data arrives
}

dialog.addEventListener("close", () => {
  clearInterval(timer);
  ring.hidden = true;
  const keybox = document.querySelector("#keybox");
  if (keybox) keybox.open = keyWasOpen;
  returnTo?.focus?.();
});
dialog.addEventListener("click", (e) => {
  const action = e.target.closest("[data-tour]")?.dataset.tour;
  if (action === "skip" || (action === "next" && step === STEPS.length - 1)) dialog.close();
  else if (action) {
    show(step + (action === "next" ? 1 : -1));
    if (document.activeElement.disabled || document.activeElement === dialog) $('[data-tour="next"]').focus();
  }
});
// The page's own shortcuts (Esc closes the fire, arrows step the timeline) must not act while the tour is open.
dialog.addEventListener("keydown", (e) => {
  e.stopPropagation();
  if (e.key === "Escape") { e.preventDefault(); dialog.close(); }
});
addEventListener("resize", () => { if (dialog.open) place(); });
document.querySelector("#tour-open")?.addEventListener("click", open);

let seen = false;
try { seen = !!localStorage.getItem(SEEN); } catch {}
if (!seen) {  // wait (up to 4 s) for a fire card or the list, so the first steps have something to point at
  let tries = 0;
  const wait = setInterval(() => {
    if (++tries < 20 && !document.querySelector("#detail .fc, #detail .nofc, body:not(.selected) #list li")) return;
    clearInterval(wait);
    open();
  }, 200);
}

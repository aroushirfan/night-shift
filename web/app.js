import { makeGlobe } from "./globe.js";
import { FACES } from "./crew.js";
import { shiftNote } from "./note.js";
import { guidePage } from "./guide.js";
import { api, ONLINE } from "./api.js";

const $ = (id) => document.getElementById(id);
const WORDS = { wake: "Wake the human", watch: "Keep watching", "let go": "Let it go" };
const YOURS = { wake: "Needs action", watch: "Keep watching", "let go": "Let it go" };
const slug = (a) => a.replace(" ", "");
const safe = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const plural = (n, word) => `${n.toLocaleString("en")} ${word}${n === 1 ? "" : "s"}`;
const globe = makeGlobe($("globe"));
let night, fleet = null, now = 0, tab = "night", minute = -20, playing = !matchMedia("(prefers-reduced-motion: reduce)").matches;

function km(v) { return v < 10 ? v.toFixed(2) : Math.round(v).toLocaleString("en"); }

// The night is a saved moment, so the time left is worked out again on every look.
const left = (c) => night.saved_example ? c.hours : (new Date(c.tca) - Date.now()) / 36e5;
const past = (c) => left(c) < 0;
function when(c) {
  if (night.saved_example) return `${plural(c.hours, "hour")} later`;
  const h = left(c), n = Math.max(1, Math.round(Math.abs(h)));
  return h < 0 ? `already passed, about ${plural(n, "hour")} ago` : `in about ${plural(n, "hour")}`;
}

// A small ruler. Each step to the right is ten times further apart.
function ruler(c) {
  const x = (v) => 14 + (Math.log10(Math.min(200, Math.max(.01, v))) + 2) / 4.3 * 300, a = x(c.km), ticks = [.01, .1, 1, 10, 100];
  const own = c.own ? x(c.own.km) : null;
  const near = (p) => p > 220 ? "end" : "start", dx = (p) => p > 220 ? -9 : 9;
  return `<p class="hint">How far apart? Every step to the right is ten times further.</p><svg class="gap" viewBox="0 0 328 74" role="img" aria-label="List says ${km(c.km)} km${c.own ? `, our maths says ${km(c.own.km)} km` : ""}">
    <path d="M14 40H314" stroke="#37305a" stroke-width="2"/>
    ${ticks.map((t) => `<path d="M${x(t)} 36v8" stroke="#37305a" stroke-width="2"/><text x="${x(t)}" y="${own === null ? 60 : 72}" text-anchor="${t === .01 ? "start" : "middle"}">${t}${t === 100 ? " km" : ""}</text>`).join("")}
    <circle cx="${a}" cy="40" r="6" fill="#ff9d8e" stroke="#37305a" stroke-width="2"/><text x="${a + dx(a)}" y="22" text-anchor="${near(a)}">public list</text>
    ${own === null ? "" : `<rect x="${own - 5}" y="35" width="10" height="10" fill="#f6d77b" stroke="#37305a" stroke-width="2"/><text x="${own + dx(own)}" y="57" text-anchor="${near(own)}">our maths</text>`}</svg>`;
}

// Every dot is one try. It shows where the other one could really pass, seen from our satellite in the middle.
function cloud(c) {
  const t = c.tries; if (!t) return "";
  const far = t.dots.map(([x, y]) => Math.hypot(x, y)).sort((a, b) => a - b), edge = Math.max(2, far[Math.floor(far.length * .94)]), k = 92 / edge;
  const dots = t.dots.filter(([x, y]) => Math.abs(x) * k < 158 && Math.abs(y) * k < 96)
    .map(([x, y]) => `<circle cx="${(164 + x * k).toFixed(1)}" cy="${(100 - y * k).toFixed(1)}" r="2.6" fill="${Math.hypot(x, y) < 1 ? "#f08a7d" : "#b7abd9"}"/>`).join("");
  return `<h3>Where could it really pass?</h3>
    <svg class="cloud" viewBox="0 0 328 200" role="img" aria-label="${t.near} of ${t.times} tries came within 1 km">${dots}
      <circle cx="164" cy="100" r="${Math.max(9, k)}" fill="none" stroke="#37305a" stroke-width="2" stroke-dasharray="3 4"/>
      <g stroke="#37305a" stroke-width="1.500"><path d="M152 97h6v6h-6zM170 97h6v6h-6z" fill="#f6d77b"/><rect x="158" y="94" width="12" height="12" rx="3" fill="#fff8ea"/></g></svg>
    <p>Nobody knows the exact paths, so the Checker tested ${t.times.toLocaleString("en")} possible ones. Every dot is one of them, and our satellite is in the middle. In <b>${t.near.toLocaleString("en")}</b> of them the two came within 1 km, inside the dashed ring. The usual distance was ${t.usual} km.</p>`;
}

function argument(c) {
  const said = (who) => c.steps.filter((s) => s.who === who && s.ok).at(-1)?.what;
  if (!c.worry && !c.doubt) return "";
  const line = (who, text) => text ? `<div class="says ${who.toLowerCase()}">${FACES[who]}<p>${safe(text)}</p></div>` : "";
  return `<h3>What the crew said</h3>${line("Worrier", c.worry)}${line("Doubter", c.doubt)}${line("Boss", said("Boss"))}
    ${c.side ? `<p class="hint">The Boss agreed more with the ${c.side === "worrier" ? "Worrier" : "Doubter"}.</p>` : ""}`;
}

// The crew's notes are saved as they were. A few of them are too technical, so the page says them in plain words.
const CHECKS = { "past nights": "what happened on earlier nights", "how wrong could it be": "how wrong the data could be", "try many times": "many possible paths", "who can steer": "who can steer away" };
function plain(text) {
  const look = /^Looking up (.+)\.$/.exec(text);
  if (look) return `Wait, let me check ${look[1].split(", ").map((x) => CHECKS[x] || x).join(" and ")}.`;
  return String(text ?? "").replace(/^(Note|Reason) thrown away because it used a number that is not in the facts.*$/, "The code deleted this $1, because the AI used a number that was not in the facts.").replace("deleted this Note", "deleted this note").replace("deleted this Reason", "deleted this reason");
}

const MOVED = { closer: "It is closer than last time", further: "It is further away than last time", same: "Same as last time" };

function passPage(c) {
  const talk = c.steps.filter((s) => !(s.ok && ["Worrier", "Boss"].includes(s.who)) && !(s.ok && s.what === c.doubt)).map((s) => `<li>${FACES[s.who] || FACES.Lookup}<div><b>${s.who === "Lookup" ? "The code answers" : safe(s.who)}</b><p>${safe(plain(s.what))}</p></div></li>`).join("");
  return `<h2>${safe(c.sat)} meets ${safe(c.other)}</h2>
    <p>${safe(c.country)}’s satellite and ${/^[aeiou]/.test(c.other_kind) ? "an" : "a"} ${safe(c.other_kind)}.</p>
    <p><b>${new Date(c.tca).toLocaleString("en-GB", { weekday: "long", hour: "2-digit", minute: "2-digit" })}, ${when(c)}</b></p>
    <p class="big">${km(c.km)}<small>km apart</small></p>
    ${c.steps.some((x) => x.who === "Checker" && x.what.includes("out of date")) ? `<p><b>Newer data says ${km(c.own.km)} km, so this warning is probably out of date.</b></p>` : ""}
    <p>They pass at ${c.speed.toFixed(1)} km per second. Worst case, the chance of a crash is <b>${safe(c.chance_text)}</b>.</p>
    ${ruler(c)}
    ${c.moved ? `<p>${MOVED[c.moved.word]}. ${c.moved.points.map((v) => km(v)).join(" km, then ")} km.</p>` : ""}
    <div class="answer"><i class="shape ${slug(c.answer)}"></i>The crew says: ${WORDS[c.answer].toLowerCase()}</div>
    <p>${safe(c.why)}</p>
    <h3>What do you say?</h3>
    <div class="keys">${Object.entries(YOURS).map(([k, v]) => `<button type="button" class="${slug(k)}" data-choice="${k}" aria-pressed="${c.human === k}">${v}</button>`).join("")}</div>
    <p class="hint" id="hint">${c.human ? "Saved. The crew will remember this next time." : "You always have the last word."}</p>
    ${argument(c)}
    ${cloud(c)}
    <h3>Every step, one by one</h3><ol class="talk">${talk}</ol>`;
}
const same = (c, key) => c.sat_id === key[0] && c.other_id === key[1];
function nightPage() {
  const sum = night.summary, cap = sum.captain, all = night.cases.map((c, i) => ({ c, i }));
  const rank = { wake: 2, watch: 1, "let go": 0 };
  const order = [...all].sort((a, b) => rank[b.c.answer] - rank[a.c.answer] || (b.c.score ?? 0) - (a.c.score ?? 0));
  const top = cap ? cap.keys.map((k) => all.find(({ c }) => same(c, k))).filter(Boolean) : order.slice(0, 3);
  const rest = order.filter((x) => !top.includes(x));
  const ticket = ({ c, i }, n) => `<li><button type="button" class="ticket ${past(c) ? "gone" : ""}" data-open="${i}"><span class="no">${n + 1}</span>
      <span><b>${safe(c.sat)} and ${safe(c.other)}</b><span class="when">${when(c)}, ${km(c.km)} km apart</span>
      ${c.reasons?.length ? `<span class="because">${safe(c.reasons.join(", "))}</span>` : ""}</span><i class="shape ${slug(c.answer)}"></i></button></li>`;
  return `<div class="captain">${FACES.Captain}<h2>${safe(cap?.headline || (top.length ? "Look at these three first" : "A quiet night"))}</h2></div>
    ${cap?.note ? `<p>${safe(cap.note)}</p>` : ""}
    <ol class="top">${top.map(ticket).join("")}</ol>
    ${rest.length ? `<h3>The other ${rest.length} that matter</h3><ul class="rest">${rest.map(({ c, i }) => `<li><button type="button" class="${past(c) ? "gone" : ""}" data-open="${i}"><i class="shape ${slug(c.answer)}"></i><span>${safe(c.sat)} and ${safe(c.other)}</span><small>${km(c.km)} km</small></button></li>`).join("")}</ul>` : ""}
    <button type="button" class="copy" data-copy>Copy the note for the next person</button>
    <h3>About this night</h3>${sum.note.map((l) => `<p class="line">${safe(l)}</p>`).join("")}`;
}

function fleetPage() {
  if (!fleet) return "<p>Counting satellites.</p>";
  const on = fleet.satellites.filter((s) => s.on), off = fleet.satellites.filter((s) => !s.on), alarm = new Map();
  for (const c of night?.cases || []) alarm.set(c.sat_id, (alarm.get(c.sat_id) || 0) + 1);
  const row = (s) => `<li class="${globe.marked === s.id ? "on" : ""}"><button type="button" class="who" data-sat="${s.id}"><b>${safe(s.name)}</b><span>${safe([s.about, s.country].filter(Boolean).join(". "))}</span></button>
      ${alarm.get(s.id) ? `<small>${plural(alarm.get(s.id), "warning")}</small>` : "<small></small>"}
      ${fleet.can_change ? `<button type="button" class="flip" data-flip="${s.id}" aria-label="${s.on ? "Stop watching" : "Watch"} ${safe(s.name)}">${s.on ? "Remove" : "Watch"}</button>` : ""}</li>`;
  const places = new Set(on.map((s) => s.country).filter((x) => x && x !== "Europe")).size;
  return `<h2>${on.length} satellites, ${places} countries</h2><p>Click one to find it on the globe.</p>
    ${fleet.can_change ? `<form id="find"><label for="q">Add a satellite</label><input id="q" autocomplete="off" maxlength="40" placeholder="Name, for example ICEYE"><div id="found"></div></form>
    <p class="hint" id="fleet-says">Changes count from the next night.</p>` : ""}
    <ul class="fleet">${on.map(row).join("")}</ul>${off.length ? `<h3>Not watched</h3><ul class="fleet">${off.map(row).join("")}</ul>` : ""}`;
}
function logPage() {
  const s = night.cases.flatMap((c) => c.steps), sum = night.summary;
  const rows = [["Messages to the AI", sum.calls], ["Words in and out (tokens)", sum.tokens.toLocaleString("en")],
    ["Time spent thinking", `${Math.round(s.reduce((a, x) => a + x.ms, 0) / 1000)} s`],
    ["AI steps that failed or were thrown away", s.filter((x) => !x.ok).length], ["Answers changed by the Guard", night.cases.filter((c) => c.changed).length],
    ["Warnings the crew argued about", night.cases.filter((c) => c.deep ?? true).length], ["Warnings the rules decided alone", night.cases.filter((c) => c.deep === false).length],
    ["Lines in the list we could not read", sum.bad_lines], ["AI model", safe(sum.model)]];
  return `<h2>What the crew did</h2><p>Every step is saved, so you can see when the AI slips.</p>
    <table>${rows.map(([a, b]) => `<tr><th scope="row">${a}</th><td>${b}</td></tr>`).join("")}</table>
    <h3>Each warning</h3><table>${night.cases.map((c) => `<tr><th scope="row">${safe(c.sat)} and ${safe(c.other)}</th><td>${plural(c.steps.length, "step")}<br>${(c.steps.reduce((a, x) => a + x.ms, 0) / 1000).toFixed(1)} s</td></tr>`).join("")}</table>`;
}
function print(feed = true) {
  const p = $("paper");
  p.innerHTML = tab === "pass" ? (night.cases.length ? passPage(night.cases[now]) : "<h2>A quiet night</h2><p>No close passes for our satellites.</p>")
    : { night: nightPage, fleet: fleetPage, log: logPage, guide: guidePage }[tab]();
  globe.showLive = !!globe.live && (tab === "night" || tab === "fleet" || tab === "guide");
  $("deck").hidden = globe.showLive; $("live").hidden = !globe.showLive;
  for (const b of document.querySelectorAll(".bead")) b.ariaPressed = String(!globe.showLive && +b.dataset.i === now);
  p.setAttribute("aria-labelledby", `t-${tab}`);
  for (const b of document.querySelectorAll("[role=tab]")) { const on = b.id === `t-${tab}`; b.ariaSelected = String(on); b.tabIndex = on ? 0 : -1; }
  if (feed) { p.scrollTop = 0; p.classList.remove("feed"); void p.offsetWidth; p.classList.add("feed"); }
}

// Beads sit on a ring that goes once around for seven days. It starts at about two o'clock,
// where neighbours are above each other, so their names do not overlap.
function layout() {
  globe.resize();
  const R = globe.R * 1.27, { cx, cy } = globe, start = new Date(night.summary.started_at), names = innerWidth > 1020;
  const at = (hours, r = R) => { const a = hours / 168 * 2 * Math.PI + 0.85; return [cx + r * Math.sin(a), cy - r * Math.cos(a)]; };
  const since = night.saved_example ? 0 : (Date.now() - start) / 36e5;
  let svg = `<circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="#37305a" stroke-width="1.500" stroke-dasharray="1 6" stroke-linecap="round"/>`;
  for (let d = 0; d < 7; d++) {
    const [x, y] = at(d * 24, R - 21), [a, b] = at(d * 24, R - 5), [e, f] = at(d * 24, R + 5);
    svg += `<path d="M${a} ${b}L${e} ${f}" stroke="#37305a" stroke-width="2"/><text x="${x}" y="${y + 4}" text-anchor="middle">${d || since > 2 ? new Date(+start + d * 864e5).toLocaleDateString("en", { weekday: "short" }) : "now"}</text>`;
  }
  if (since > 2 && since < 168) {
    const [x, y] = at(since, R - 46), [a, b] = at(since, R - 26), [e, f] = at(since, R + 7);
    svg += `<path d="M${a} ${b}L${e} ${f}" stroke="#fff8ea" stroke-width="4" stroke-linecap="round"/><text x="${x}" y="${y + 4}" text-anchor="middle" style="fill:#fff8ea;font-weight:700">now</text>`;
  }
  $("ring").innerHTML = svg;
  const place = (c) => Math.min(166, Math.max(0, (new Date(c.tca) - start) / 36e5));
  const named = new Set(night.summary.captain ? night.cases.map((c, i) => ({ c, i })).sort((a, b) => (b.c.deep ?? false) - (a.c.deep ?? false) || b.c.score - a.c.score).slice(0, 8).map((x) => x.i) : night.cases.map((_, i) => i));
  const order = [...named].map((i) => ({ i, h: place(night.cases[i]) })).sort((a, b) => a.h - b.h);
  const dots = night.cases.map((c, i) => ({ c, i })).filter(({ i }) => !named.has(i)).map(({ c, i }) => {
    const [x, y] = at(place(c), R + 1);
    return `<button type="button" class="bead dot ${past(c) ? "past" : ""}" data-i="${i}" aria-pressed="false" title="${safe(c.sat)} and ${safe(c.other)}" aria-label="${safe(c.sat)} and ${safe(c.other)}, ${when(c)}. ${WORDS[c.answer]}." style="top:${y}px;left:${x - 12}px"><i class="shape ${slug(c.answer)}"></i></button>`;
  }).join("");
  const space = 40 / (2 * Math.PI * R) * 168;
  for (let k = 1; k < order.length; k++) order[k].h = Math.max(order[k].h, order[k - 1].h + space);
  for (let k = order.length - 1, max = 166; k >= 0; k--, max -= space) order[k].h = Math.min(order[k].h, max);
  $("beads").innerHTML = dots + order.map(({ i, h }) => {
    const c = night.cases[i], [x, y] = at(h), west = x < cx;
    return `<button type="button" class="bead ${west ? "left" : ""} ${past(c) ? "past" : ""}" data-i="${i}" aria-pressed="${i === now}" aria-label="${safe(c.sat)} and ${safe(c.other)}, ${when(c)}. ${WORDS[c.answer]}."
      style="top:${y}px;${west && names ? `right:${globe.canvasW() - x - 15}px` : `left:${x - 15}px`}"><i class="shape ${slug(c.answer)}"></i><span>${safe(c.sat)}</span></button>`;
  }).join("");
}
globe.canvasW = () => $("globe").clientWidth;

function choose(i, jump, stay) {
  now = i; minute = -20; if (!stay) tab = "pass";
  if (night.cases[i]) globe.show(night.cases[i].picture, jump);
  for (const b of document.querySelectorAll(".bead")) b.ariaPressed = String(+b.dataset.i === i);
  print();
}
function clock() {
  $("time").value = minute;
  const c = night?.cases[now]; if (!c) return;
  const m = Math.round(Math.abs(minute));
  $("clock").textContent = m === 0 ? "closest now" : `${m} min ${minute < 0 ? "before" : "after"}`;
}
let last = 0;
function frame(t) {
  const dt = Math.min(60, t - last); last = t;
  if (playing && night) { minute += dt / 1000 * 3; if (minute > 30) minute = -30; }
  globe.t = minute; globe.ease(); globe.draw(); clock();
  requestAnimationFrame(frame);
}
async function load() {
  const r = await api("/api/night");
  const got = await r.json();
  if (!r.ok) { $("paper").innerHTML = `<h2>Nothing here yet</h2><p>${safe(got.detail)}</p>`; $("run").hidden = false; return; }
  night = got;
  $("run").hidden = !night.can_run;
  const day = new Date(night.summary.started_at).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" });
  const gone = night.cases.filter(past).length, time = new Date(night.summary.started_at).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  $("when").textContent = `${night.saved_example ? "Saved example from " : ""}${day}${night.saved_example ? "" : ` at ${time}`}. ${night.summary.total.toLocaleString("en")} close passes were listed for the next seven days.`
    + (gone ? ` ${gone} of these ${night.cases.length} already happened, so a new night is a good idea.` : "");
  const best = night.summary.captain?.keys.map((k) => night.cases.findIndex((c) => same(c, k))).find((i) => i >= 0 && !past(night.cases[i]));
  tab = "night"; globe.alarm = new Set(night.cases.filter((c) => c.answer === "wake" && !past(c)).map((c) => c.sat_id));
  layout(); choose(best ?? Math.max(0, night.cases.findIndex((c) => !past(c))), true, true);
  await Promise.all([loadSky(), loadFleet()]); print(false);
}
async function loadSky() {
  try {
    const sky = await (await api("/api/sky")).json();
    globe.live = sky.satellites.length ? { ...sky, start: +new Date(sky.start) } : null;
    const n = sky.satellites.length;
    $("live").textContent = `${ONLINE ? "Saved from that night." : "Right now, live."} ${plural(n, "satellite")} on their way, half of them behind the Earth. The red ones have a serious warning.`;
  } catch { globe.live = null; }
}
async function loadFleet() { try { fleet = await (await api("/api/fleet")).json(); } catch { fleet = null; } }
setInterval(async () => { if (night) { await loadSky(); layout(); } }, 45 * 6e4);
globe.onpick = (id) => { globe.lookAt(id); tab = "fleet"; print(false); document.querySelector(".fleet .on")?.scrollIntoView({ block: "center" }); };

async function follow() {
  const b = $("run"); b.disabled = true;
  for (;;) {
    const j = await (await api("/api/run")).json();
    b.textContent = j.busy ? `Working on ${j.line}` : "Start a new night";
    if (!j.busy) { b.disabled = false; if (j.error) { $("say").textContent = j.error; b.textContent = j.error; } else await load(); return; }
    await new Promise((r) => setTimeout(r, 1500));
  }
}

$("beads").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) choose(+b.dataset.i); });
document.querySelector("nav").addEventListener("click", (e) => { if (night && e.target.id) { tab = e.target.id.slice(2); print(); } });
document.querySelector("nav").addEventListener("keydown", (e) => {
  const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!step || !night) return;
  const all = ["night", "pass", "fleet", "log", "guide"]; tab = all[(all.indexOf(tab) + step + all.length) % all.length]; print(); $(`t-${tab}`).focus();
});
$("paper").addEventListener("input", async (e) => {
  if (e.target.id !== "q") return;
  const q = e.target.value.trim(), box = $("found");
  if (q.length < 2) { box.innerHTML = ""; return; }
  const got = await (await api(`/api/find?q=${encodeURIComponent(q)}`)).json();
  if ($("q")?.value.trim() !== q) return;
  const have = new Set(fleet.satellites.filter((s) => s.on).map((s) => s.id));
  box.innerHTML = got.found.length ? got.found.map((f) => `<button type="button" data-flip="${f.id}" data-on="1" ${have.has(f.id) ? "disabled" : ""}>${safe(f.name)}<small>${have.has(f.id) ? "already watched" : "Watch"}</small></button>`).join("") : "<p>Nothing with that name in today's list.</p>";
});
$("paper").addEventListener("submit", (e) => e.preventDefault());
$("paper").addEventListener("click", async (e) => {
  const open = e.target.closest("[data-open]"), sat = e.target.closest("[data-sat]"), flip = e.target.closest("[data-flip]");
  if (open) { choose(+open.dataset.open); $("t-pass").focus({ preventScroll: true }); return; }
  if (sat) { globe.lookAt(+sat.dataset.sat); for (const li of document.querySelectorAll(".fleet li")) li.classList.toggle("on", li.contains(sat)); return; }
  if (flip) {
    const id = +flip.dataset.flip, on = !!flip.dataset.on || !fleet.satellites.find((s) => s.id === id)?.on;
    const r = await api("/api/fleet", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id, on }) });
    const text = r.ok ? (on ? "Added. The crew will watch it from the next night." : "Removed. You can add it again any time.") : (await r.json()).detail;
    const at = $("paper").scrollTop; await Promise.all([loadFleet(), loadSky()]); print(false); $("paper").scrollTop = at;
    $("fleet-says").textContent = text; $("say").textContent = text; return;
  }
  const copy = e.target.closest("[data-copy]");
  if (copy) {
    try { await navigator.clipboard.writeText(shiftNote(night)); copy.textContent = "Copied. Paste it in an email or a chat"; } catch { copy.textContent = "Copying did not work in this browser"; }
    $("say").textContent = copy.textContent; return;
  }
  const choice = e.target.dataset?.choice; if (!choice) return;
  const c = night.cases[now];
  try {
    const r = await api(`/api/cases/${c.id}/decision`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ choice }) });
    if (!r.ok) throw 0;
    c.human = choice; print(false);
    if (!(await r.json()).saved) $("hint").textContent = "This is a saved example, so your answer is not stored.";
    document.querySelector(`[data-choice="${choice}"]`).focus();
  } catch { $("hint").textContent = "That did not save. Please try again."; }
  $("say").textContent = $("hint").textContent;
});
$("help").addEventListener("click", () => { if (night) go("guide"); });
$("paper").addEventListener("click", (e) => { const b = e.target.closest("[data-go]"); if (b) go(b.dataset.go); });
function go(page) { tab = page; print(); $(`t-${page}`).focus({ preventScroll: true }); if (innerWidth <= 820) document.querySelector(".printer").scrollIntoView({ block: "start" }); }
$("play").addEventListener("click", () => { playing = !playing; showPlay(); });
$("time").addEventListener("input", (e) => { playing = false; minute = +e.target.value; showPlay(); });
function showPlay() { $("play").textContent = playing ? "Pause" : "Play"; $("play").ariaPressed = String(playing); }
$("run").addEventListener("click", async () => { const r = await api("/api/run", { method: "POST" }); if (r.ok || r.status === 409) follow(); });
addEventListener("resize", () => night && layout());

showPlay(); globe.resize(); requestAnimationFrame(frame);
load().catch(() => { $("paper").innerHTML = "<h2>The crew is not answering</h2><p>" + (ONLINE ? "Reload the page." : "Check that the app is still running, then reload.") + "</p>"; });

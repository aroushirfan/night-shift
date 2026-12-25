import { makeGlobe } from "./globe.js";
import { FACES } from "./crew.js";

const $ = (id) => document.getElementById(id);
const WORDS = { wake: "Wake the human", watch: "Keep watching", "let go": "Let it go" };
const YOURS = { wake: "Needs action", watch: "Keep watching", "let go": "Let it go" };
const slug = (a) => a.replace(" ", "");
const safe = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const plural = (n, word) => `${n.toLocaleString("en")} ${word}${n === 1 ? "" : "s"}`;
const globe = makeGlobe($("globe"));
let night, now = 0, tab = "pass", minute = -20, playing = !matchMedia("(prefers-reduced-motion: reduce)").matches;

function km(v) { return v < 10 ? v.toFixed(2) : Math.round(v).toLocaleString("en"); }

// The night is a saved moment, so the time left is worked out again on every look.
const left = (c) => night.saved_example ? c.hours : (new Date(c.tca) - Date.now()) / 36e5;
const past = (c) => left(c) < 0;
function when(c) {
  if (night.saved_example) return `in ${plural(c.hours, "hour")}`;
  const h = left(c), n = Math.max(1, Math.round(Math.abs(h)));
  return h < 0 ? `already passed, about ${plural(n, "hour")} ago` : `in about ${plural(n, "hour")}`;
}

// A small ruler. Each step to the right is ten times further apart.
function ruler(c) {
  const x = (v) => 14 + (Math.log10(Math.min(200, Math.max(.01, v))) + 2) / 4.3 * 300, a = x(c.km), ticks = [.01, .1, 1, 10, 100];
  const own = c.own ? x(c.own.km) : null;
  const near = (p) => p > 220 ? "end" : "start", dx = (p) => p > 220 ? -9 : 9;
  return `<svg class="gap" viewBox="0 0 328 74" role="img" aria-label="List says ${km(c.km)} km${c.own ? `, our maths says ${km(c.own.km)} km` : ""}">
    <path d="M14 40H314" stroke="#37305a" stroke-width="2"/>
    ${ticks.map((t) => `<path d="M${x(t)} 36v8" stroke="#37305a" stroke-width="2"/><text x="${x(t)}" y="${own === null ? 60 : 72}" text-anchor="${t === .01 ? "start" : "middle"}">${t}${t === 100 ? " km" : ""}</text>`).join("")}
    <circle cx="${a}" cy="40" r="6" fill="#ff9d8e" stroke="#37305a" stroke-width="2"/><text x="${a + dx(a)}" y="22" text-anchor="${near(a)}">list</text>
    ${own === null ? "" : `<rect x="${own - 5}" y="35" width="10" height="10" fill="#f6d77b" stroke="#37305a" stroke-width="2"/><text x="${own + dx(own)}" y="57" text-anchor="${near(own)}">ours</text>`}</svg>`;
}

function passPage(c) {
  const talk = c.steps.map((s) => `<li>${FACES[s.who] || FACES.Lookup}<div><b>${s.who === "Lookup" ? "Looked up" : safe(s.who)}</b><p>${safe(s.what)}</p></div></li>`).join("");
  return `<h2>${safe(c.sat)} meets ${safe(c.other)}</h2>
    <p>${safe(c.country)}’s satellite and ${/^[aeiou]/.test(c.other_kind) ? "an" : "a"} ${safe(c.other_kind)}.</p>
    <p><b>${new Date(c.tca).toLocaleString("en-GB", { weekday: "long", hour: "2-digit", minute: "2-digit" })}, ${when(c)}</b></p>
    <p class="big">${km(c.km)}<small>km apart</small></p>
    ${c.steps.some((x) => x.who === "Checker" && x.what.includes("out of date")) ? `<p><b>Newer data says ${km(c.own.km)} km, so this warning is probably out of date.</b></p>` : ""}
    <p>They pass at ${c.speed.toFixed(1)} km per second. Worst case, the chance of a crash is <b>${safe(c.chance_text)}</b>.</p>
    ${ruler(c)}
    <div class="answer"><i class="shape ${slug(c.answer)}"></i>The crew says: ${WORDS[c.answer].toLowerCase()}</div>
    <p>${safe(c.why)}</p>
    <h3>What do you say?</h3>
    <div class="keys">${Object.entries(YOURS).map(([k, v]) => `<button type="button" class="${slug(k)}" data-choice="${k}" aria-pressed="${c.human === k}">${v}</button>`).join("")}</div>
    <p class="hint" id="hint">${c.human ? "Saved. The crew will remember this next time." : "You always have the last word."}</p>
    <h3>How the crew got there</h3><ol class="talk">${talk}</ol>`;
}
function notePage() {
  return `<div class="note">${FACES.Boss.replace("<svg", '<svg width="92"')}<h2>Morning note</h2>${night.summary.note.map((l) => `<p>${safe(l)}</p>`).join("")}</div>`;
}
function logPage() {
  const s = night.cases.flatMap((c) => c.steps), sum = night.summary;
  const rows = [["Messages to the AI", sum.calls], ["Words in and out (tokens)", sum.tokens.toLocaleString("en")],
    ["Time spent thinking", `${Math.round(s.reduce((a, x) => a + x.ms, 0) / 1000)} s`],
    ["AI steps that failed or were thrown away", s.filter((x) => !x.ok).length], ["Answers changed by the Guard", night.cases.filter((c) => c.changed).length],
    ["Lines in the list we could not read", sum.bad_lines], ["AI model", safe(sum.model)]];
  return `<h2>What the crew did</h2><p>Every step is saved, so you can see when the AI slips.</p>
    <table>${rows.map(([a, b]) => `<tr><th scope="row">${a}</th><td>${b}</td></tr>`).join("")}</table>
    <h3>Each warning</h3><table>${night.cases.map((c) => `<tr><th scope="row">${safe(c.sat)} and ${safe(c.other)}</th><td>${plural(c.steps.length, "step")}<br>${(c.steps.reduce((a, x) => a + x.ms, 0) / 1000).toFixed(1)} s</td></tr>`).join("")}</table>`;
}
function print(feed = true) {
  const p = $("paper");
  p.innerHTML = tab === "pass" ? (night.cases.length ? passPage(night.cases[now]) : "<h2>A quiet night</h2><p>No close passes for our satellites.</p>") : tab === "note" ? notePage() : logPage();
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
  const order = night.cases.map((c, i) => ({ i, h: Math.min(166, (new Date(c.tca) - start) / 36e5) })).sort((a, b) => a.h - b.h);
  const space = 40 / (2 * Math.PI * R) * 168;
  for (let k = 1; k < order.length; k++) order[k].h = Math.max(order[k].h, order[k - 1].h + space);
  for (let k = order.length - 1, max = 166; k >= 0; k--, max -= space) order[k].h = Math.min(order[k].h, max);
  $("beads").innerHTML = order.map(({ i, h }) => {
    const c = night.cases[i], [x, y] = at(h), west = x < cx;
    return `<button type="button" class="bead ${west ? "left" : ""} ${past(c) ? "past" : ""}" data-i="${i}" aria-pressed="${i === now}" aria-label="${safe(c.sat)} and ${safe(c.other)}, ${when(c)}. ${WORDS[c.answer]}."
      style="top:${y}px;${west && names ? `right:${globe.canvasW() - x - 15}px` : `left:${x - 15}px`}"><i class="shape ${slug(c.answer)}"></i><span>${safe(c.sat)}</span></button>`;
  }).join("");
}
globe.canvasW = () => $("globe").clientWidth;

function choose(i, jump) {
  now = i; minute = -20; tab = "pass";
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
  const r = await fetch("/api/night");
  const got = await r.json();
  if (!r.ok) { $("paper").innerHTML = `<h2>Nothing here yet</h2><p>${safe(got.detail)}</p>`; $("run").hidden = false; return; }
  night = got;
  $("run").hidden = !night.can_run;
  const day = new Date(night.summary.started_at).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" });
  const gone = night.cases.filter(past).length, time = new Date(night.summary.started_at).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  $("when").textContent = `${night.saved_example ? "Saved example from " : ""}${day}${night.saved_example ? "" : ` at ${time}`}. ${night.summary.total.toLocaleString("en")} close passes were listed for the next seven days.`
    + (gone ? ` ${gone} of these ${night.cases.length} already happened, so a new night is a good idea.` : "");
  layout(); choose(Math.max(0, night.cases.findIndex((c) => !past(c))), true);
}
async function follow() {
  const b = $("run"); b.disabled = true;
  for (;;) {
    const j = await (await fetch("/api/run")).json();
    b.textContent = j.busy ? `Working on ${j.line}` : "Start a new night";
    if (!j.busy) { b.disabled = false; if (j.error) { $("say").textContent = j.error; b.textContent = j.error; } else { await load(); tab = "note"; print(); } return; }
    await new Promise((r) => setTimeout(r, 1500));
  }
}

$("beads").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) choose(+b.dataset.i); });
document.querySelector("nav").addEventListener("click", (e) => { if (night && e.target.id) { tab = e.target.id.slice(2); print(); } });
document.querySelector("nav").addEventListener("keydown", (e) => {
  const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!step || !night) return;
  const all = ["pass", "note", "log"]; tab = all[(all.indexOf(tab) + step + 3) % 3]; print(); $(`t-${tab}`).focus();
});
$("paper").addEventListener("click", async (e) => {
  const choice = e.target.dataset?.choice; if (!choice) return;
  const c = night.cases[now];
  try {
    const r = await fetch(`/api/cases/${c.id}/decision`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ choice }) });
    if (!r.ok) throw 0;
    c.human = choice; print(false);
    if (!(await r.json()).saved) $("hint").textContent = "This is a saved example, so your answer is not stored.";
    document.querySelector(`[data-choice="${choice}"]`).focus();
  } catch { $("hint").textContent = "That did not save. Please try again."; }
  $("say").textContent = $("hint").textContent;
});
$("play").addEventListener("click", () => { playing = !playing; showPlay(); });
$("time").addEventListener("input", (e) => { playing = false; minute = +e.target.value; showPlay(); });
function showPlay() { $("play").textContent = playing ? "Pause" : "Play"; $("play").ariaPressed = String(playing); }
$("run").addEventListener("click", async () => { const r = await fetch("/api/run", { method: "POST" }); if (r.ok || r.status === 409) follow(); });
addEventListener("resize", () => night && layout());

showPlay(); globe.resize(); requestAnimationFrame(frame);
load().catch(() => { $("paper").innerHTML = "<h2>The crew is not answering</h2><p>Check that the app is still running, then reload.</p>"; });

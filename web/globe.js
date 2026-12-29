// A dotted Earth drawn on a canvas. No 3D library needed.
const RAD = Math.PI / 180;
const css = { sea: "#8d9bd8", seaEdge: "#7482c4", day: "#fff3d6", night: "#b9b4e2", mine: "#ffe27a", theirs: "#ff9d8e", ink: "#37305a" };

async function landDots() {
  const geo = await (await fetch(new URL("assets/land.geojson", import.meta.url))).json();
  const W = 720, H = 360, c = new OffscreenCanvas(W, H), g = c.getContext("2d", { willReadFrequently: true });
  for (const f of geo.features) {
    const polys = f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates;
    for (const p of polys) {
      g.beginPath();
      for (const ring of p) ring.forEach(([lon, lat], i) => g[i ? "lineTo" : "moveTo"]((lon + 180) * 2, (90 - lat) * 2));
      g.fill("evenodd");
    }
  }
  const px = g.getImageData(0, 0, W, H).data, out = [];
  for (let lat = -84; lat <= 84; lat += 2.1) {
    const n = Math.round(171 * Math.cos(lat * RAD));
    for (let i = 0; i < n; i++) {
      const lon = -180 + (i + 0.5) * 360 / n;
      if (px[(Math.floor((90 - lat) * 2) * W + Math.floor((lon + 180) * 2)) * 4 + 3] > 127) out.push(vec(lon, lat));
    }
  }
  return out;
}
const vec = (lon, lat, r = 1) => [r * Math.cos(lat * RAD) * Math.cos(lon * RAD), r * Math.cos(lat * RAD) * Math.sin(lon * RAD), r * Math.sin(lat * RAD)];

export function makeGlobe(canvas) {
  const g = canvas.getContext("2d");
  const s = { lon: 20, lat: 30, toLon: 20, toLat: 30, R: 100, cx: 0, cy: 0, pic: null, live: null, showLive: false, marked: null, alarm: new Set(), onpick: null, t: 0, dots: [], stars: [] };
  let dpr = 1, w = 0, h = 0;

  s.resize = () => {
    dpr = Math.min(devicePixelRatio || 1, 2); w = canvas.clientWidth; h = canvas.clientHeight;
    canvas.width = w * dpr; canvas.height = h * dpr;
    s.R = Math.min(w * 0.31, h * 0.335); s.cx = w / 2; s.cy = h / 2 + 8;
    let n = 7; const rnd = () => (n = (n * 16807) % 2147483647) / 2147483647;
    s.stars = Array.from({ length: 90 }, () => [rnd() * w, rnd() * h, rnd() > 0.85 ? 3.4 : 1.3]);
  };
  // Turns a point on Earth into screen x, y and depth (above 0 is the near side).
  const flat = ([x, y, z]) => {
    const a = s.lon * RAD, b = s.lat * RAD;
    const f = x * Math.cos(a) + y * Math.sin(a), e = y * Math.cos(a) - x * Math.sin(a);
    return [s.cx + e * s.R, s.cy - (z * Math.cos(b) - f * Math.sin(b)) * s.R, f * Math.cos(b) + z * Math.sin(b)];
  };
  const up = ([lon, lat, km]) => vec(lon, lat, 1.03 + km / 6371 * 1.5);
  const hidden = (p) => p[2] < 0 && Math.hypot(p[0] - s.cx, p[1] - s.cy) < s.R;

  s.at = (track, min) => {
    const i = Math.max(0, Math.min(track.length - 1.001, min + (track.length - 1) / 2)), k = Math.floor(i), f = i - k;
    const a = up(track[k]), b = up(track[k + 1]);
    return a.map((v, j) => v + (b[j] - v) * f);
  };
  function trail(track, colour) {
    const pts = track.map((p) => flat(up(p)));
    for (const back of [true, false]) {
      g.beginPath();
      pts.forEach((p, i) => { if (i && hidden(p) === back && hidden(pts[i - 1]) === back) { g.moveTo(pts[i - 1][0], pts[i - 1][1]); g.lineTo(p[0], p[1]); } });
      g.globalAlpha = back ? 0 : 1; g.lineWidth = 2.5; g.strokeStyle = colour; g.stroke();
    }
    g.globalAlpha = 1;
  }
  function craft(p, colour, mine) {
    const q = flat(p); if (hidden(q)) return;
    g.save(); g.translate(q[0], q[1]); g.rotate(mine ? -0.35 : 0.45); g.lineWidth = 2; g.strokeStyle = css.ink; g.fillStyle = colour;
    if (mine) { for (const x of [-19, 9]) { g.beginPath(); g.rect(x, -5, 10, 10); g.fill(); g.stroke(); } }
    g.beginPath(); g.roundRect(-8, -8, 16, 16, mine ? 4 : 8); g.fillStyle = mine ? "#fff8ea" : colour; g.fill(); g.stroke();
    g.fillStyle = css.ink; for (const x of [-3, 3]) { g.beginPath(); g.arc(x, 0, 1.6, 0, 7); g.fill(); }
    g.restore();
  }
  // Everybody at this very moment. The server sends one point per minute.
  const spot = (track) => {
    const i = Math.max(0, Math.min(track.length - 1.001, (Date.now() - s.live.start) / 6e4)), k = Math.floor(i), a = up(track[k]), b = up(track[k + 1]);
    return a.map((v, j) => v + (b[j] - v) * (i - k));
  };
  function everybody() {
    const seen = [];
    for (const x of s.live.satellites) { const q = flat(spot(x.track)); if (!hidden(q)) seen.push([x, q]); }
    seen.sort((a, b) => (a[0].id === s.marked) - (b[0].id === s.marked) || a[1][2] - b[1][2]);
    const chosen = s.live.satellites.find((x) => x.id === s.marked);
    if (chosen) trail(chosen.track, css.mine);
    for (const [x, q] of seen) {
      const on = x.id === s.marked, z = on ? 1.45 : 1;
      g.save(); g.translate(q[0], q[1]); g.rotate(-0.5); g.scale(z, z); g.lineWidth = 1.5; g.strokeStyle = css.ink; g.fillStyle = s.alarm.has(x.id) ? css.theirs : css.mine;
      g.beginPath(); g.rect(-12, -3, 6, 6); g.rect(6, -3, 6, 6); g.fill(); g.stroke();
      g.beginPath(); g.roundRect(-5, -5, 10, 10, 3); g.fillStyle = "#fff8ea"; g.fill(); g.stroke();
      g.fillStyle = css.ink; for (const e of [-2, 2]) { g.beginPath(); g.arc(e, 0, 1, 0, 7); g.fill(); }
      g.restore();
      if (on) {
        g.font = "600 14px Onest,sans-serif"; const wide = g.measureText(x.name).width + 16, left = q[0] + wide + 24 > w ? q[0] - wide - 18 : q[0] + 18;
        g.beginPath(); g.roundRect(left, q[1] - 13, wide, 26, 13); g.fillStyle = "#fff8ea"; g.fill();
        g.fillStyle = css.ink; g.textBaseline = "middle"; g.fillText(x.name, left + 8, q[1] + 1);
      }
    }
    s.near = (px, py) => { const best = seen.map(([x, q]) => [Math.hypot(q[0] - px, q[1] - py), x.id]).sort((a, b) => a[0] - b[0])[0]; return best && best[0] < 22 ? best[1] : null; };
  }
  s.lookAt = (id) => {
    s.marked = id; const x = s.live?.satellites.find((v) => v.id === id); if (!x) return;
    const p = x.track[Math.max(0, Math.min(x.track.length - 1, Math.floor((Date.now() - s.live.start) / 6e4)))];
    s.toLon = p[0]; s.toLat = Math.max(-55, Math.min(55, p[1] * .75));
  };
  s.draw = () => {
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
    g.fillStyle = "#fff8ea";
    for (const [x, y, r] of s.stars) {
      if (r < 2) { g.fillRect(x, y, r, r); continue; }
      g.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, q = i % 2 ? r * .35 : r * 1.5; g.lineTo(x + q * Math.sin(a), y - q * Math.cos(a)); } g.fill();
    }
    const sea = g.createRadialGradient(s.cx - s.R * .3, s.cy - s.R * .4, s.R * .1, s.cx, s.cy, s.R);
    sea.addColorStop(0, "#a3b1e6"); sea.addColorStop(.75, css.sea); sea.addColorStop(1, css.seaEdge);
    g.beginPath(); g.arc(s.cx, s.cy, s.R, 0, 7); g.fillStyle = sea; g.fill();
    const live = s.showLive && s.live, sun = live ? vec(...s.live.sun) : s.pic ? vec(...s.pic.sun) : [1, 0, 0], size = Math.max(1.1, s.R / 118);
    for (const d of s.dots) {
      const p = flat(d); if (p[2] < 0.02) continue;
      g.fillStyle = d[0] * sun[0] + d[1] * sun[1] + d[2] * sun[2] > -0.05 ? css.day : css.night;
      g.beginPath(); g.arc(p[0], p[1], size * (0.45 + 0.75 * p[2]), 0, 7); g.fill();
    }
    g.beginPath(); g.arc(s.cx, s.cy, s.R, 0, 7); g.lineWidth = 2; g.strokeStyle = css.ink; g.stroke();
    if (live) { everybody(); return; }
    if (!s.pic) return;
    const { mine, theirs } = s.pic;
    if (theirs.length) trail(theirs, css.theirs);
    if (mine.length) trail(mine, css.mine);
    const any = mine.length ? mine : theirs;
    if (any.length) {
      const m = flat(s.at(any, 0));
      if (!hidden(m)) { g.beginPath(); g.arc(m[0], m[1], 20, 0, 7); g.setLineDash([3, 4]); g.lineWidth = 2; g.strokeStyle = "#fff8ea"; g.stroke(); g.setLineDash([]); }
    }
    if (theirs.length) craft(s.at(theirs, s.t), css.theirs, false);
    if (mine.length) craft(s.at(mine, s.t), css.mine, true);
  };
  s.show = (pic, jump) => {
    s.pic = pic;
    const t = pic.mine.length ? pic.mine : pic.theirs;
    if (t.length) { const m = t[(t.length - 1) / 2]; s.toLon = m[0] - 18; s.toLat = Math.max(-55, Math.min(55, m[1] * .75)); }
    if (jump) { s.lon = s.toLon; s.lat = s.toLat; }
  };
  s.ease = () => {
    const d = ((s.toLon - s.lon + 540) % 360) - 180;
    s.lon += d * .09; s.lat += (s.toLat - s.lat) * .09;
  };
  let grab = null;
  canvas.addEventListener("pointerdown", (e) => { grab = [e.clientX, e.clientY, s.lon, s.lat]; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", (e) => {
    if (!grab) return;
    s.lon = s.toLon = grab[2] - (e.clientX - grab[0]) / s.R * 57;
    s.lat = s.toLat = Math.max(-80, Math.min(80, grab[3] + (e.clientY - grab[1]) / s.R * 57));
  });
  for (const n of ["pointerup", "pointercancel"]) canvas.addEventListener(n, (e) => {
    if (n === "pointerup" && grab && s.showLive && s.near && Math.hypot(e.clientX - grab[0], e.clientY - grab[1]) < 5) {
      const r = canvas.getBoundingClientRect(), id = s.near(e.clientX - r.left, e.clientY - r.top); if (id) s.onpick?.(id);
    }
    grab = null;
  });
  landDots().then((d) => { s.dots = d; s.draw(); });
  return s;
}

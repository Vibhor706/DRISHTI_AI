import {
  $,
  ctx,
  fmt,
  esc,
  show,
  bind,
  badge,
  api,
  go,
  job,
  say,
  modal,
} from "./app.js";
const state = (s) =>
  s === "WARN"
    ? '<span class="state WARN">△ WARN</span>'
    : s === "UNCERTAIN"
      ? '<span class="state UNCERTAIN">? UNCERTAIN</span>'
      : s === "NO_ALERT"
        ? '<span class="state">− No alert (not a safety claim)</span>'
        : '<span class="state">Detection only</span>';
const stat = (k, v) =>
  "<div class=stat><small>" + k + "</small><b class=metric>" + v + "</b></div>";
const colors = { rider: "#54e1ff", pedestrian: "#dfaaff", bus: "#ffc16b" };
const at = (a, t) => {
  let l = 0,
    h = a.length;
  while (l < h) {
    const m = (l + h) >> 1;
    if (a[m] <= t + 0.0001) l = m + 1;
    else h = m;
  }
  return Math.max(0, l - 1);
};
const line = (g, points, col, width = 3, dash = []) => {
  if (!points.length) return;
  g.beginPath();
  points.forEach(([x, y], j) => (j ? g.lineTo(x, y) : g.moveTo(x, y)));
  g.lineWidth = width;
  g.strokeStyle = col;
  g.setLineDash(dash);
  g.stroke();
  g.setLineDash([]);
};
const polygon = (g, a, c) => {
  line(g, [...a, a[0]], c);
  g.fillStyle = c + "35";
  g.fill();
};
const label = (g, t, x, y, c = "#fff", size = 18) => {
  g.fillStyle = c;
  g.font = "600 " + size + "px Segoe UI,Arial";
  g.fillText(t, x, y);
};
function twin(canvas, layout, row, shift = 0) {
  const g = canvas.getContext("2d"),
    w = canvas.width,
    h = canvas.height;
  g.fillStyle = "#091523";
  g.fillRect(0, 0, w, h);
  if (!layout) {
    label(g, "No road mapping", 28, 75);
    label(g, "Calibrate this view to see paths.", 28, 112, "#bdd5e8");
    return;
  }
  const a = layout.stop.map(([x, y]) => [x, y + shift]),
    points = [...layout.lane, ...a, ...layout.stop, [0, 0]];
  const xs = points.map((q) => q[0]),
    ys = points.map((q) => q[1]),
    xmin = Math.min(...xs) - 1,
    xmax = Math.max(...xs) + 1,
    ymin = Math.min(...ys) - 2,
    ymax = Math.max(...ys) + 2;
  const scale = Math.min((w - 82) / (ymax - ymin), (h - 56) / (xmax - xmin));
  const uv = ([x, y]) => [
    w - 44 - (y - ymin) * scale,
    h / 2 + (x - (xmax + xmin) / 2) * scale,
  ];
  for (let j = 0; j <= 10; j++) {
    line(
      g,
      [
        [(w * j) / 10, 0],
        [(w * j) / 10, h],
      ],
      "#172b40",
      1,
    );
    line(
      g,
      [
        [0, (h * j) / 10],
        [w, (h * j) / 10],
      ],
      "#172b40",
      1,
    );
  }
  polygon(g, layout.lane.map(uv), "#547494");
  polygon(g, a.map(uv), colors.bus);
  line(g, [uv([xmin, 0]), uv([xmax, 0])], "#d9e5f4", 3, [5, 8]);
  const [bx, by] = uv(a[0]);
  label(g, "BUS", Math.min(w - 56, bx - 48), Math.max(23, by - 6), colors.bus);
  if (row?.r && row?.p) {
    line(
      g,
      [uv(row.r), uv(row.p)],
      row.blocked ? "#ffc16b" : "#d3e4f3",
      4,
      [7, 5],
    );
    for (const [q, name] of [
      [row.r, "rider"],
      [row.p, "pedestrian"],
    ]) {
      const [x, y] = uv(q);
      g.fillStyle = colors[name];
      g.beginPath();
      g.arc(x, y, 9, 0, Math.PI * 2);
      g.fill();
      label(g, name, x > w - 126 ? x - 110 : x + 13, y + 6, colors[name]);
    }
  } else label(g, "Pair unavailable", 22, 34);
  const meters = Math.max(1, Math.floor((w * 0.18) / scale));
  line(
    g,
    [
      [20, h - 18],
      [20 + meters * scale, h - 18],
    ],
    "#cad9ea",
    3,
  );
  label(g, meters + " m", 30 + meters * scale, h - 12);
}
function loader(key, s) {
  const parts = new Map();
  return async (i) => {
    const n = Math.floor(i / s.block);
    if (!parts.has(n)) {
      if (parts.size > 4) parts.delete(parts.keys().next().value);
      parts.set(n, api(key + "/results/" + n));
    }
    const data = await parts.get(n);
    return Object.fromEntries(
      Object.entries(data).map(([k, v]) => [k, v[i % s.block]]),
    );
  };
}
function timeline(s, i, c = $("timeline")) {
  const g = c.getContext("2d"),
    pos = (t) => 132 + ((c.width - 144) * t) / (s.times.at(-1) || 1);
  g.fillStyle = "#0a1523";
  g.fillRect(0, 0, c.width, c.height);
  for (const [j, n] of ["rider", "pedestrian", "bus", "events"].entries()) {
    label(g, n, 10, 23 + 30 * j, "#dae9ff", 19);
  }
  const n = s.times.length,
    step = Math.max(1, Math.floor(n / c.width));
  for (let k = 0; k < n; k += step) {
    for (let j = 0; j < 3; j++)
      if (s.lanes[k] & (1 << j)) {
        g.fillStyle = Object.values(colors)[j];
        g.fillRect(
          pos(s.times[k]),
          10 + 30 * j,
          Math.max(
            2,
            pos(s.times[Math.min(n - 1, k + step)]) - pos(s.times[k]) + 0.5,
          ),
          12,
        );
      }
  }
  for (let [k, v] of s.events)
    label(
      g,
      v === "WARN" ? "▲" : "?",
      pos(s.times[k]) - 6,
      114,
      v === "WARN" ? "#ffc16b" : "#d8b8ff",
      21,
    );
  if (i < 0) return;
  const x = pos(s.times[i]);
  line(
    g,
    [
      [x, 0],
      [x, 132],
    ],
    "white",
    3,
  );
}
function explanation(r, i, s) {
  const target = $("why");
  if (!r.state) {
    target.textContent =
      "Detection only. No distances, arrival predictions or warnings without calibration.";
    return;
  }
  if (r.state === "UNCERTAIN") {
    target.textContent =
      "Decision withheld. " + (r.reason || "Tracking unavailable") + ".";
    return;
  }
  let lead = s.lead[i];
  target.innerHTML =
    "<p>Bus blocks the view? <b>" +
    (r.blocked ? "Yes" : "No") +
    "</b> &nbsp; Timing overlaps? <b>" +
    (r.hit ? "Yes" : "No") +
    "</b></p><div class=data>" +
    stat("Rider arrival", r.eta >= 0 ? fmt(r.eta, " s") : "Passed") +
    stat(
      "Pedestrian in lane",
      r.interval.map((x) => fmt(x, "", 2)).join(" to ") + " s",
    ) +
    stat("Time padding", fmt(r.margin, " s")) +
    stat("Processing time", fmt(r.latency * 1000, " ms", 2)) +
    stat("Modelled lead", fmt(lead, " s")) +
    '</div><canvas class=bar id=barTime width=900 height=90 aria-label="Pedestrian time window and rider arrival, in seconds" role=img></canvas><small>Relative to this frame. Negative times are past. Lead subtracts processing delay from time until the view opens. A negative lead means late. A dash means unavailable.</small>';
  const g = $("barTime").getContext("2d"),
    [a, b] = r.interval,
    m = r.margin,
    lo = Math.min(0, a - m, r.eta),
    hi = Math.max(0, b + m, r.eta),
    x = (v) => 175 + (700 * (v - lo)) / (hi - lo);
  g.fillStyle = "#091523";
  g.fillRect(0, 0, 900, 90);
  label(g, "In lane", 12, 30);
  label(g, "Arrival", 12, 70);
  line(
    g,
    [
      [x(a - m), 23],
      [x(b + m), 23],
    ],
    "#805f9e",
    22,
  );
  line(
    g,
    [
      [x(a), 23],
      [x(b), 23],
    ],
    colors.pedestrian,
    22,
  );
  line(
    g,
    [
      [x(r.eta), 6],
      [x(r.eta), 80],
    ],
    colors.rider,
    5,
  );
}
export function review() {
  const s = ctx.summary,
    m = ctx.meta,
    read = loader(ctx.key, s),
    times = s.times;
  show(`<div class="between paneltitle"><div class=row>${badge()}<b>${esc(m.name)}</b></div><div class=row><span aria-live=polite id=decision></span><button class=primary id=next>${s.layout ? "Test a new stop" : "See evidence"}</button></div></div>
 <div class="grid review"><article class=card><div class=between><b>${ctx.key === "demo" ? "Simulated encounter" : "Recorded video"}</b><label><input type=checkbox id=privacy> Privacy view</label></div>
 <div class=viewer id=viewer style="aspect-ratio:${m.width}/${m.height};max-width:min(100%,${Math.round((414 * m.width) / m.height)}px)"><video muted playsinline preload=auto aria-label="Crossing video" id=film src="/api/${ctx.key}/media/video.mp4"></video><canvas id=overlay role=img aria-label="Tracked objects" width="${m.width}" height="${m.height}"></canvas></div>
 <div class=row><button id=play>Play</button><button aria-label="Previous frame" id=prev>−1</button><button aria-label="Next frame" id=step>+1</button><input type=range id=seek min=0 max="${times.length - 1}" value=0 aria-label="Video frame"><span id=clock></span><select aria-label="Playback speed" id=rate>${[0.25, 0.5, 1, 1.5, 2].map((x) => '<option value="' + x + '" ' + (x === 1 ? "selected" : "") + ' value="' + x + '">' + x + "×</option>").join("")}</select></div>
 <div class=row>${["Boxes", "IDs", "Paths", "Footprint", "Sight line"].map((x, i) => '<label><input id="layer' + i + '" type=checkbox checked>' + x + "</label>").join("")}</div></article>
 <article class=card><div class=between><h2>Road plan</h2><span class=muted>Top view</span></div><canvas id=twin width=560 height=300 class=twin role=img aria-label="Plan view"></canvas><div id=sign class=signal>Sign off</div><p id=desc></p><div class=row><button id=backEvent>Previous event</button><button id=nextEvent>Next event</button></div><small>Arrow keys step frames. J / K jump between events.</small></article></div>
 <article class=card style="margin-top:16px"><canvas role=img aria-label="Track timeline. Use the frame slider or event controls to seek." id=timeline width=1250 height=132 class=timeline></canvas><h2>Why this decision?</h2><div id=why></div></article>`);
  const v = $("film"),
    canvas = $("overlay"),
    g = canvas.getContext("2d");
  let current = -1,
    seq = 0,
    disposed = false,
    cb;
  async function draw(i, force = false) {
    if (disposed || (i === current && !force)) return;
    const j = ++seq;
    current = i;
    ctx.frame = i;
    const r = await read(i);
    if (j !== seq || disposed) return;
    const active = (n) => $("layer" + n).checked;
    g.clearRect(0, 0, m.width, m.height);
    if (s.layout && active(3)) polygon(g, s.layout.pixels, colors.bus);
    const feet = {};
    const history = active(2)
      ? await Promise.all(
          Array.from({ length: Math.min(i + 1, 16) }, (_, k) => read(i - k)),
        )
      : [];
    if (j !== seq || disposed) return;
    for (let [kind, id, box] of r.items) {
      let [x, y, u, z] = box,
        c = colors[kind] || "#fff",
        size = Math.max(13, Math.round(m.width / 49));
      feet[kind] = [(x + u) / 2, z];
      const pts = history
        .map((h) => h.items.find((q) => q[1] === id)?.[2])
        .filter(Boolean)
        .map((b) => [(b[0] + b[2]) / 2, b[3]]);
      line(g, pts, c, 3);
      if (active(0)) {
        g.strokeStyle = c;
        g.lineWidth = 2;
        g.strokeRect(x, y, u - x, z - y);
      }
      if (active(1)) {
        let text = kind + " " + id.slice(0, 4);
        g.fillStyle = "#081421";
        g.fillRect(
          x,
          Math.max(0, y - size - 6),
          text.length * size * 0.61,
          size + 5,
        );
        label(g, text, x, Math.max(size, y - 4), c, size);
      }
    }
    if (active(4) && r.blocked != null && feet.rider && feet.pedestrian)
      line(
        g,
        [feet.rider, feet.pedestrian],
        r.blocked ? colors.bus : "#fff",
        3,
        [8, 5],
      );
    $("clock").textContent = fmt(r.t, " s");
    $("seek").value = i;
    if ($("decision").dataset.current !== String(r.state)) {
      $("decision").innerHTML = state(r.state);
      $("decision").dataset.current = String(r.state);
    }
    $("sign").classList.toggle("on", r.state === "WARN");
    $("sign").textContent =
      r.state === "WARN"
        ? "SLOW DOWN"
        : r.state === "UNCERTAIN"
          ? "Decision withheld"
          : "Sign off";
    $("desc").textContent = !s.layout
      ? "Detection only. No calibrated road distances or warnings."
      : r.reason ||
        "Sight line " +
          (r.blocked ? "blocked" : "open") +
          ". " +
          (r.hit
            ? "Arrival overlaps the crossing interval."
            : "No predicted timing overlap.");
    canvas.setAttribute(
      "aria-label",
      r.items.map((a) => a[0] + " " + a[1].slice(0, 4)).join(", ") ||
        "No tracked objects",
    );
    $("twin").setAttribute("aria-label", $("desc").textContent);
    timeline(s, i);
    twin($("twin"), s.layout, r);
    explanation(r, i, s);
  }
  const jump = (i) => {
    v.pause();
    i = Math.max(0, Math.min(times.length - 1, i));
    v.currentTime = times[i];
    draw(i, true);
  };
  const event = (dir) => {
    const list = s.events.map((x) => x[0]);
    jump(
      (dir === 1
        ? list.find((x) => x > current)
        : list.reverse().find((x) => x < current)) ??
        list[0] ??
        0,
    );
  };
  const toggle = () =>
    v.paused
      ? v
          .play()
          .catch(() =>
            say("Playback failed. Open this page in Chrome or Edge."),
          )
      : v.pause();
  bind("play", toggle);
  v.onplay = () => ($("play").textContent = "Pause");
  v.onpause = () => {
    if (!disposed) $("play").textContent = "Play";
  };
  v.onerror = () => say("Cannot play this H.264 preview. Try Chrome or Edge.");
  const loop = (_, info) => {
    if (disposed) return;
    draw(at(times, info?.mediaTime ?? v.currentTime));
    cb = v.requestVideoFrameCallback
      ? v.requestVideoFrameCallback(loop)
      : requestAnimationFrame(loop);
  };
  v.onloadedmetadata = () => {
    draw(0, true);
    loop();
  };
  if (v.readyState) v.onloadedmetadata();
  $("seek").oninput = (e) => jump(+e.target.value);
  $("rate").onchange = (e) => (v.playbackRate = +e.target.value);
  bind("prev", () => jump(current - 1));
  bind("step", () => jump(current + 1));
  bind("backEvent", () => event(-1));
  bind("nextEvent", () => event(1));
  for (const n of ["backEvent", "nextEvent"]) $(n).disabled = !s.events.length;
  bind("next", () => go(s.layout ? 4 : 5));
  $("privacy").onchange = (e) =>
    $("viewer").classList.toggle("private", e.target.checked);
  for (let n = 0; n < 5; n++)
    $("layer" + n).onchange = () => draw(Math.max(current, 0), true);
  $("timeline").onclick = (e) =>
    jump(
      at(
        times,
        Math.max(0, ((e.offsetX / e.target.clientWidth) * 1250 - 132) / 1106) *
          times.at(-1),
      ),
    );
  const key = (e) => {
    if (e.target.matches("input,select,button") || $("modal").open) return;
    const act = {
      ArrowLeft: () => jump(current - 1),
      ArrowRight: () => jump(current + 1),
      j: () => event(-1),
      k: () => event(1),
      " ": toggle,
    }[e.key];
    if (act) {
      e.preventDefault();
      act();
    }
  };
  document.addEventListener("keydown", key);
  ctx.clean = () => {
    disposed = true;
    v.pause();
    document.removeEventListener("keydown", key);
    if (v.cancelVideoFrameCallback) v.cancelVideoFrameCallback(cb);
    else cancelAnimationFrame(cb);
  };
}
export function compare() {
  return import("./panels.js").then((m) =>
    m.compare({ loader, twin, stat, line, label }),
  );
}
export function evidence() {
  return import("./panels.js").then((m) => m.evidence({ stat, timeline }));
}

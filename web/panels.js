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
function save(name, type, text) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
export async function compare({ loader, twin, stat, line, label }) {
  const s = ctx.summary,
    key = ctx.key,
    m = ctx.meta,
    read = loader(key, s);
  show(
    `<div class="between paneltitle"><div class=row>${badge()}<h1>Move the bus stop</h1></div><button id=ev class=primary>View evidence</button></div><p>Illustrative calculation. This does not establish a stopping distance.</p><div id=body role=status>Calculating visibility…</div>`,
  );
  bind("ev", () => go(5));
  if (!s.layout) {
    $("body").innerHTML =
      "<p>Calibrate and analyse a measured crossing before comparing layouts.</p><button id=cal>Calibrate</button>";
    bind("cal", () => go(1));
    return;
  }
  let active = true,
    tm,
    seq = 0;
  ctx.clean = () => {
    active = false;
    clearInterval(tm);
  };
  const options = s.events
    .filter((e) => e[1] === "WARN")
    .map(
      ([i]) =>
        '<option value="' +
        i +
        '">WARN · ' +
        fmt(s.times[i], " s") +
        "</option>",
    )
    .join("");
  $("body").innerHTML =
    `<label>Encounter <select id=enc><option value=-1>Whole clip</option>${options}</select></label><div id=compare class=stack style="margin-top:16px"></div>`;
  async function load() {
    clearInterval(tm);
    const id = ++seq;
    $("compare").textContent = "Comparing recorded paths…";
    const r = await api(key + "/sweep?event=" + $("enc").value);
    if (!active || id !== seq) return;
    if (!r.curve) {
      $("compare").textContent =
        "No continuous pair to replay. Inspect tracking and camera coverage.";
      return;
    }
    $("compare").innerHTML =
      `<div class=card><div class=between><label for=offset>Proposed setback <b class=accent id=metres></b></label><span>Current stop ${fmt(r.base, " m")}</span></div><div style="position:relative"><input aria-label="Proposed bus setback" id=offset type=range min=0 max=${r.curve.length - 1} value=12><span style="pointer-events:none;position:absolute;top:0;height:30px;left:${Math.max(0, Math.min(100, (100 * r.base) / (r.curve.length - 1)))}%;border-left:3px solid var(--amber)"></span></div><div class=between><small>0 m</small><small>${r.curve.length - 1} m</small></div></div>
  <div class=two>${["Current", "Proposed"].map((n, i) => "<article class=card><h2>" + n + '</h2><canvas id="plan' + i + '" class=twin role=img aria-label="' + n + ' bus layout and unchanged trajectories" width=560 height=255></canvas><div id="vals' + i + '" class=row></div></article>').join("")}</div>
  <div class=row><button id=animate>Play paths</button><input aria-label="Path replay frame" id=sample type=range min=0 max=1 value=0><output id=pos></output></div>
  <div class=split><section class=card><h2>Visibility time by setback</h2><canvas id=curve class=chart width=720 height=235 role=img aria-label="Visibility time in seconds by setback in metres. Exact values in CSV."></canvas><div class=row><button id=png>Export PNG</button><button id=csv>Export CSV</button></div></section><article class=card><div id=diff></div><p>Engineer review needed for the change in walking distance.</p><small>Median across usable segments. Distance uses average approach speed and time from final sight clearance to the last approach sample. Missing observations stay blank. Paths remain fixed.</small></article></div>`;
    const indices = r.ranges.flatMap(([a, b]) =>
      Array.from({ length: b - a + 1 }, (_, j) => j + a),
    );
    $("sample").max = indices.length - 1;
    let frame = 0;
    async function draw() {
      const fid = ++frame,
        k = +$("sample").value,
        j = indices[k],
        row = await read(j);
      if (!active || fid !== frame || seq !== id) return;
      $("pos").textContent = fmt(row.t, " s");
      const b = +$("offset").value;
      twin($("plan0"), s.layout, row);
      const mask = r.occlusion?.[b];
      twin(
        $("plan1"),
        s.layout,
        { ...row, blocked: mask ? mask[k] === "1" : null },
        b - r.base,
      );
    }
    const delta = (n) =>
      Number.isFinite(n) ? (n > 0 ? "+" : "") + fmt(n) : "—";
    function update() {
      let b = +$("offset").value,
        alt = r.curve[b];
      $("metres").textContent = b + " m";
      [r.current, alt].forEach(
        ([d, t], j) =>
          ($("vals" + j).innerHTML =
            stat("Visibility distance", fmt(d, " m")) +
            stat("Visibility time", fmt(t, " s"))),
      );
      $("diff").innerHTML =
        stat(
          "Change in visibility",
          r.current[1] != null && alt[1] != null
            ? delta(alt[1] - r.current[1]) + " s"
            : "—",
        ) + stat("Direct walk change", delta(b - r.base) + " m");
      const g = $("curve").getContext("2d"),
        max = Math.max(0.001, ...r.curve.map((z) => z[1] || 0)),
        xy = (z, i) => [
          68 + (616 * i) / (r.curve.length - 1),
          193 - (155 * z) / max,
        ];
      g.fillStyle = "#0a1523";
      g.fillRect(0, 0, 720, 235);
      label(g, "Seconds in view", 68, 25);
      label(g, "Setback (m)", 322, 225);
      label(g, fmt(max, "", 1), 8, 43);
      line(
        g,
        [
          [65, 35],
          [65, 194],
          [692, 194],
        ],
        "#889fbc",
        2,
      );
      r.curve.forEach((z, i) => {
        if (i && z[1] != null && r.curve[i - 1][1] != null)
          line(g, [xy(r.curve[i - 1][1], i - 1), xy(z[1], i)], "#62dafe", 4);
        if (!(i % 5)) label(g, i, xy(0, i)[0] - 6, 215, "#cedbec", 15);
      });
      if (alt[1] != null) line(g, [xy(0, b), xy(alt[1], b)], "#ffbd54", 5);
      draw();
    }
    $("offset").oninput = update;
    $("sample").oninput = draw;
    let playing = false;
    bind("animate", () => {
      playing = !playing;
      $("animate").textContent = playing ? "Pause" : "Play paths";
      if (!playing) {
        clearInterval(tm);
        return;
      }
      let last = performance.now();
      tm = setInterval(() => {
        let current = +$("sample").value,
          next = (current + 1) % indices.length;
        if (
          performance.now() - last >=
            1000 * (s.times[indices[next]] - s.times[indices[current]]) ||
          indices[next] !== indices[current] + 1
        ) {
          $("sample").value = next;
          last = performance.now();
          draw();
        }
      }, 16);
    });
    bind("png", () => {
      $("curve").toBlob((blob) => save("setbacks.png", "image/png", blob));
    });
    bind("csv", () =>
      save(
        "setbacks.csv",
        "text/csv",
        "source,setback_m,distance_m,visibility_s,walk_change_m\n" +
          r.curve
            .map(([d, t], i) => [s.kind, i, d, t, i - r.base].join(","))
            .join("\n"),
      ),
    );
    update();
  }
  $("enc").onchange = load;
  await load();
}
function table(md) {
  const rows = md
    .split("\n")
    .filter((x) => x.includes("|") && !x.startsWith("---"));
  return (
    '<div class=scroll tabindex=0 role=region aria-label="Evaluation results"><table>' +
    rows
      .map(
        (line, i) =>
          "<tr>" +
          line
            .split("|")
            .map((c) =>
              i ? "<td>" + esc(c) + "</td>" : "<th>" + esc(c) + "</th>",
            )
            .join("") +
          "</tr>",
      )
      .join("") +
    "</table></div>"
  );
}
export async function evidence({ stat, timeline }) {
  const s = ctx.summary,
    key = ctx.key,
    md = s.benchmark || (await api("labels")).table;
  const counts = Object.entries(s.counts)
    .map(([k, v]) => stat(esc(k), v))
    .join("");
  show(`<div class="between paneltitle"><div class=row>${badge()}<h1>Evidence</h1></div><button id=report class=primary>Export HTML report</button></div>
 <section id=reportBody class=stack><article class=card><h2>${esc(ctx.meta.name)} · ${s.kind}</h2><p>Distinct track IDs by class. A change in identity can inflate counts.</p><div class=data>${counts || "No tracked objects."}</div><hr>
 <div class=data>${stat("Frames", s.times.length)}${s.layout ? stat("Warning episodes", s.events.filter((e) => e[1] === "WARN").length) + stat("Uncertain frames", s.uncertain) + stat("Median approach speed", fmt(s.speed, " m/s")) : "<p>Detection only. Road metrics are unavailable.</p>"}${s.fps ? stat("Processing rate", fmt(s.fps, " fps", 1)) : ""}</div></article>
 <article class=card><h2>${s.benchmark ? "Synthetic benchmark" : md ? "Reviewed recordings · all held-out encounters" : "Independent review needed"}</h2>${md ? (s.benchmark ? "<p>" + esc(md.split("\n")[2]) + "</p>" : "<p>One reviewed encounter per recording. Test days only. Review label quality and near duplicates independently.</p>") + table(md) + "<p>95% intervals use Wilson for recall and bootstrap for rates and lead. Negative lead means a late alert.</p>" : "<p>No eligible test labels. Counts describe processing and cannot establish detection or warning quality.</p>"}
 ${s.benchmark ? "" : "<button id=label>Add reviewer labels</button>"}</article>
 <p>NO_ALERT is not a safety claim. Single-pair, fixed-camera research prototype. Calibration, occlusion, changing speeds and missing tracks can invalidate predictions. Never use this to direct traffic.</p></section>
 <div class=row><a class=btn href="/api/${key}/export/csv" download>events.csv</a><a class=btn href="/api/${key}/export/json" download>results.json</a><button id=blur>Export blurred video</button><a id=privateLink href="/api/${key}/media/privacy.mp4" download="privacy.mp4" hidden>Save video</a></div><p>Privacy export removes audio and strongly blurs the whole background. Inspect it before sharing.</p>`);
  bind("label", () =>
    window.open("/assets/label.html#" + key, "_blank", "noopener"),
  );
  bind("blur", () => job(key + "/privacy"));
  bind("report", () => {
    const node = $("reportBody").cloneNode(true);
    node.querySelector("button")?.remove();
    const canvas = document.createElement("canvas");
    canvas.width = 1250;
    canvas.height = 132;
    timeline(s, -1, canvas);
    const img = new Image();
    img.src = canvas.toDataURL();
    img.alt = "Presence of tracked classes over time and event markers";
    img.style.width = "100%";
    node.firstElementChild.append(img);
    save(
      "drishti-report.html",
      "text/html",
      "<!doctype html><html lang=en><meta charset=utf-8><title>Drishti evidence</title><style>body{font:16px/1.5 system-ui;color:#123;margin:4%}td,th{border-bottom:1px solid #aaa;padding:6px;text-align:left}table{width:100%;font-size:13px}.data{display:flex;flex-wrap:wrap;gap:22px}small{display:block}.metric{font-size:24px}@page{size:landscape;margin:12mm}tr{break-inside:avoid}</style><h1>Drishti / Crossing evidence</h1>" +
        node.innerHTML +
        "</html>",
    );
  });
}

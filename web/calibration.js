import { $, ctx, fmt, esc, show, bind, badge, api, go, say } from "./app.js";
export function render() {
  const m = ctx.meta,
    o = m.original,
    key = ctx.key;
  show(`<div class="between paneltitle"><div class=row>${badge()}<b>${esc(m.name)}</b></div><button id=blind>Independent review</button><button id=skip>Skip • detection only</button></div>
 <div class=grid><section class=card><div class="between"><h2>Measure the crossing</h2><button id=reuse>Reuse camera setup</button></div>
 <div class="viewer calib" style="aspect-ratio:${m.width}/${m.height};max-width:min(100%,${Math.round((420 * m.width) / m.height)}px)"><video id=film muted playsinline src="/api/${key}/media/video.mp4"></video><canvas role=img tabindex=0 aria-label="Select a point with arrows and Enter. Shift moves faster." id=mark width=${m.width} height=${m.height}></canvas></div>
 <label>Choose a clear frame <output id=stamp></output><input type=range min=0 step=0.01 value=0 max="${m.duration}" id=seek></label><small>${o.width} × ${o.height} · ${esc(o.codec)} · ${fmt(o.fps, " fps")} · ${fmt(m.duration, " s")} · ${m.size.toLocaleString()} bytes</small><p>Preview and analysis up to ${m.width} × ${m.height}. Your original stays untouched.</p></section>
 <article class="card stack"><h2 id=title></h2><p id=hint></p><div class=two><label>Width (m)<input id=w type=text inputmode=decimal autocomplete=off></label><label>Length (m)<input id=l type=text inputmode=decimal autocomplete=off></label></div>
 <div class=row><button id=undo>Undo</button><button id=restart>Start over</button></div><div id=fit role=status></div><button class=primary id=advance>Next polygon</button>
 <details><summary>Details and keyboard controls</summary><p>Use ground points. The x axis follows the crossing. Positive y points upstream, towards approaching riders. Four points can fit exactly even with incorrect dimensions. Verify the grid against other known distances. Inspect alignment before reusing a setup.</p><p>Tab to the canvas. Move with arrow keys, hold Shift for larger steps and press Enter to mark.</p></details></article></div>`);
  const v = $("film"),
    c = $("mark"),
    g = c.getContext("2d"),
    names = ["points", "lane", "stop", "approach", "walk"],
    hints = [
      "Start at the near left corner. Click across the measured width, then upstream along the length, then the remaining corner.",
      "Outline the rider lane from upstream through the crossing.",
      "Mark the ground footprint of a bus at its current stop.",
      "Outline the approach area that must show the rider, outside the bus footprint.",
      "Outline the approach area that must show the pedestrian, outside the bus footprint.",
    ];
  let a = 0,
    body = Object.fromEntries(names.map((k) => [k, []])),
    cursor = [m.width / 2, m.height / 2],
    matrix,
    seq = 0;
  const pts = () => body[names[a]];
  function plot() {
    g.clearRect(0, 0, c.width, c.height);
    const line = (u, z, col) => {
      g.strokeStyle = col;
      g.lineWidth = 3;
      g.beginPath();
      g.moveTo(...u);
      g.lineTo(...z);
      g.stroke();
    };
    if (matrix) {
      const uv = (x, y) => {
        const [u, v, w] = matrix.map((b) => b[0] * x + b[1] * y + b[2]);
        return [u / w, v / w];
      };
      for (let i = 0; i <= 10; i++) {
        const x = (i * body.width) / 10,
          y = (i * body.length) / 10;
        line(uv(x, 0), uv(x, body.length), "#68ecff9a");
        line(uv(0, y), uv(body.width, y), "#68ecff9a");
      }
    }
    names.forEach((k, n) => {
      const q = body[k],
        col = ["#64efff", "#ffffff", "#ffca72", "#d9bcff", "#ffb4c8"][n];
      q.forEach(([x, y], j) => {
        if (j) line(q[j - 1], [x, y], col);
        g.fillStyle = col;
        g.beginPath();
        g.arc(x, y, 6, 0, Math.PI * 2);
        g.fill();
        g.font = "bold 22px Arial";
        g.fillText(j + 1, x + 8, y - 4);
      });
      if (q.length === 4) line(q[3], q[0], col);
    });
    if (document.activeElement === c) {
      const [x, y] = cursor;
      line([x - 15, y], [x + 15, y], "#fff");
      line([x, y - 15], [x, y + 15], "#fff");
    }
  }
  async function refresh() {
    const id = ++seq;
    matrix = null;
    plot();
    $("title").textContent =
      [
        "Road rectangle",
        "Rider lane",
        "Bus footprint",
        "Rider approach",
        "Pedestrian approach",
      ][a] +
      " · " +
      pts().length +
      " / 4";
    $("hint").textContent = hints[a];
    $("advance").disabled = true;
    $("advance").textContent = a === 4 ? "Save calibration" : "Continue";
    $("fit").textContent = "";
    body.width = +$("w").value;
    body.length = +$("l").value;
    if (body.points.length < 4) return;
    if (!(body.width > 0 && body.length > 0)) {
      $("fit").textContent = "Enter both measured dimensions.";
      return;
    }
    try {
      const r = await api(key + "/calibrate", { ...body, grid: true });
      if (id !== seq) return;
      matrix = r.matrix;
      plot();
      $("fit").textContent =
        "Fit error " +
        fmt(r.error, " m", 3) +
        " · grid spacing " +
        fmt(body.width / 10, " m") +
        " × " +
        fmt(body.length / 10, " m") +
        ". Check scale independently.";
      $("advance").disabled = pts().length !== 4;
    } catch (e) {
      if (id === seq) $("fit").textContent = e.message;
    }
  }
  const add = () => {
    if (pts().length < 4) pts().push([...cursor]);
    refresh();
  };
  c.onclick = (e) => {
    cursor = [
      (e.offsetX * c.width) / c.clientWidth,
      (e.offsetY * c.height) / c.clientHeight,
    ];
    add();
  };
  c.onfocus = c.onblur = plot;
  c.onkeydown = (e) => {
    if (e.key === "Enter") {
      add();
      return;
    }
    if (!e.key.startsWith("Arrow")) return;
    e.preventDefault();
    let i = /Left|Right/.test(e.key) ? 0 : 1;
    cursor[i] = Math.max(
      0,
      Math.min(
        i ? c.height : c.width,
        cursor[i] + (e.shiftKey ? 15 : 1) * (/Left|Up/.test(e.key) ? -1 : 1),
      ),
    );
    plot();
  };
  $("seek").oninput = (e) => {
    v.currentTime = +e.target.value;
    $("stamp").textContent = fmt(v.currentTime, " s");
  };
  $("w").oninput = $("l").oninput = refresh;
  bind("undo", () => {
    if (!pts().length && a) a--;
    pts().pop();
    refresh();
  });
  bind("restart", () => render());
  bind("reuse", async () => {
    const prev = await api("camera");
    if (!prev || prev.size[0] !== m.width || prev.size[1] !== m.height)
      return say("No matching setup. Measure this view first.");
    if (
      !confirm(
        "Same fixed camera, lens and framing? Check every outline before saving.",
      )
    )
      return;
    body = prev;
    a = 4;
    $("w").value = prev.width;
    $("l").value = prev.length;
    refresh();
  });
  bind("advance", async () => {
    if (a < 4) {
      a++;
      return refresh();
    }
    await api(key + "/calibrate", body);
    sessionStorage.removeItem("skip");
    ctx.skip = false;
    go(2);
  });
  bind("blind", () =>
    window.open("/assets/label.html#" + key, "_blank", "noopener"),
  );
  bind("skip", () => {
    sessionStorage.skip = key;
    ctx.skip = true;
    go(2);
  });
  refresh();
}

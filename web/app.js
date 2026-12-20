import { review, compare, evidence } from "./review.js";
export const $ = (id) => document.getElementById(id),
  esc = (x) =>
    String(x ?? "").replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
export const fmt = (v, u = "", d = 2) =>
  Number.isFinite(v) ? v.toFixed(d) + u : "—";
export const bind = (id, fn) => {
  if ($(id)) $(id).onclick = fn;
};
export const say = (s) => ($("message").textContent = s);
export async function api(path, body) {
  const r = await fetch(
    "/api/" + path,
    body === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Drishti": "local" },
          body: JSON.stringify(body),
        },
  );
  if (!r.ok) {
    const m = await r.json().catch(() => ({}));
    throw Error(
      typeof m.detail === "string"
        ? m.detail
        : "Could not complete this step. Check the recording and try again.",
    );
  }
  return r.json();
}
export const ctx = { page: 0, key: "", info: {}, clean: () => {} };
const names = [
  "Upload",
  "Calibrate",
  "Analyse",
  "Review",
  "What-if",
  "Evidence",
];
export const modal = (title, html) => {
  $("modalTitle").textContent = title;
  $("inside").innerHTML = html;
  $("modal").showModal();
};
bind("close", () => $("modal").close());
bind("limits", () =>
  modal(
    "What Drishti can measure",
    "<p>A bus can block a rider’s view of a pedestrian. A warning also requires overlapping arrival times. A visible conflict can still be dangerous.</p><p>The road model needs a flat measured crossing, one approaching rider, one pedestrian and one bus in the marked stop. Tracking loss, rain, glare or a moved camera can prevent a decision. All margins need engineering review.</p><p>Uncalibrated recordings show detections only. Synthetic cases test logic. No field outcome has been established.</p><p>Use only authorised footage. The preview and anonymous results stay on this computer. A privacy filter is not certified anonymisation.</p>",
  ),
);
function theme(light) {
  document.documentElement.classList.toggle("light", light);
  $("theme").textContent = light ? "Dark theme" : "Light theme";
  localStorage.theme = light ? "light" : "dark";
}
theme(localStorage.theme === "light");
bind("theme", () => theme(localStorage.theme !== "light"));
bind("present", () => {
  document.documentElement.classList.toggle("present");
  $("present").textContent = document.documentElement.classList.contains(
    "present",
  )
    ? "Exit (P)"
    : "Present (P)";
});
document.addEventListener("keydown", (e) => {
  if (
    e.key.toLowerCase() === "p" &&
    !e.ctrlKey &&
    !e.metaKey &&
    !e.altKey &&
    !e.target.matches("input,textarea,select")
  )
    $("present").click();
});
bind("diag", async () => {
  const { task, stage, status, frames } = ctx.info.job || {};
  const text = JSON.stringify({
    task,
    stage,
    status,
    frames,
    page: names[ctx.page],
    error: $("message").textContent,
    browser: navigator.userAgent,
  });
  try {
    await navigator.clipboard.writeText(text);
    $("diag").textContent = "Copied";
  } catch {
    modal("Diagnostics", esc(text));
  }
});
bind("clear", async () => {
  if (
    confirm(
      "Delete all recordings, results and calibration in this dashboard? Originals and detector weights are untouched.",
    )
  ) {
    await api("clear", {});
    localStorage.clear();
    sessionStorage.clear();
    location.replace("/");
  }
});
bind("quit", async () => {
  if (confirm("Quit Drishti and stop processing?")) {
    ctx.clean();
    await api("quit", {});
    document.body.innerHTML =
      "<main><h1>Drishti closed</h1>You can close this tab.</main>";
  }
});
export function nav(i) {
  ctx.page = i;
  $("steps").innerHTML = names
    .map(
      (n, j) =>
        "<button " +
        (i === j ? 'aria-current="step" ' : "") +
        (ctx.working ||
        (j > 0 &&
          (!ctx.key ||
            (ctx.key === "demo" && j < 3) ||
            (j >= 3 && !ctx.summary)))
          ? "disabled"
          : "") +
        "><i>" +
        (j + 1) +
        "</i>" +
        n +
        "</button>",
    )
    .join("");
  [...$("steps").children].forEach(
    (b, j) =>
      (b.onclick = () => {
        tour.stop?.();
        go(j);
      }),
  );
}
export function show(html) {
  $("main").innerHTML = html;
  $("main").focus({ preventScroll: true });
  scrollTo(0, 0);
}
export async function go(i, key = ctx.key) {
  ctx.clean();
  ctx.clean = () => {};
  say("");
  ctx.working = false;
  if (i === 0) key = "";
  ctx.key = key;
  ctx.skip = !!key && sessionStorage.skip === key;
  ctx.info = await api("info");
  if (ctx.info.job.status === "running") return watch();
  Object.assign(
    ctx,
    key ? await api(key + "/meta") : { meta: null, site: null, summary: null },
  );
  if (key && !ctx.meta) return go(0);
  if (i >= 3 && !ctx.summary) i = 1;
  nav(i);
  sessionStorage.step = JSON.stringify([i, key]);
  await [home, calibrate, analyse, review, compare, evidence][i]();
}
export const badge = () =>
  "<span class=tag>" +
  (ctx.key === "demo" ? "SYNTHETIC" : "REAL-VIDEO") +
  "</span>";
function home() {
  const a = ctx.info;
  show(`<div class=intro><h1>Who’s hidden behind the bus?</h1><p>See when a pedestrian comes into view. Test how moving the stop changes visibility.</p></div>
 <div class="grid showcase"><div class=drop id=drop><div><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M12 16V3m-5 5 5-5 5 5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/></svg><h2>Drop a recorded video here</h2><p>MP4, MOV, M4V, AVI, MKV or WebM · Up to ${a.limit / 1048576} MB</p><input hidden type=file id=file accept=".mp4,.mov,.m4v,.avi,.mkv,.webm"><button class=primary id=pick>Choose video from this computer</button></div></div>
 <article class=card><svg class=scene viewBox="0 0 400 150" role=img aria-label="Plan sketch of a bus blocking a rider’s view of a pedestrian"><defs><pattern id=z width=11 height=12 patternUnits=userSpaceOnUse><rect width=7 height=12 fill="#b5c5d5"/></pattern></defs><path stroke="#263d54" stroke-width=116 d="M0 76H400"/><path stroke="#829ab4" stroke-dasharray="18 12" d="M0 75H400"/><rect x=293 y=19 width=41 height=114 fill="url(#z)"/><path fill="#ffa93e44" d="M240 19H400V38L240 69Z"/><path stroke="#64dcff" stroke-dasharray="6 3" d="M54 109L314 36"/><rect x=115 y=26 width=128 height=42 rx=8 fill="#ffbf59"/><rect x=122 y=30 width=113 height=34 rx=4 fill="#77532d"/><rect x=131 y=32 width=92 height=30 rx=4 fill="#ffcc72"/><g fill="#64dcff"><ellipse cx=54 cy=109 rx=17 ry="7"/><circle cx=314 cy=36 r=9 fill="#cbadff"/></g><circle cx=54 cy=109 r=6 fill="white"/></svg><h2>Try the hidden crossing</h2><p>Explore a simulated encounter without installing a detector.</p><div class=row><button id=demo>Run built-in demo (SYNTHETIC)</button><button class=flat id=guide>Watch the 90-second tour</button></div></article></div>
 <p class=help>Use permitted, pre-redacted footage only. Confirm retention rules first. Quit removes working video copies by default. Select the same file again to reopen its analysis.</p>
 <label><input id=keep type=checkbox> Keep this local preview after Quit (expires on startup after ${a.days*24} hours)</label>
 <h2>Recent analyses</h2><div class=recent>${a.recent.map((m, i) => '<button id="recent' + i + '">' + (m.key === "demo" ? "SYNTHETIC · " : '<img alt="" src="/api/' + m.key + '/media/cover.jpg">') + esc(m.name) + "</button>").join("") || "<p>No recordings yet. Run the demo or choose a file.</p>"}</div><details><summary>Advanced</summary><h3>Live camera (beta)</h3><p>For a local webcam or trusted RTSP source, use the Python CLI described in README. This dashboard processes recorded video only.</p></details>${/Chrome|Edg/.test(navigator.userAgent) ? "" : "<p>Use Chrome or Edge for supported playback.</p>"}`);
  bind("pick", () => $("file").click());
  $("file").onchange = (e) => upload(e.target.files[0]);
  const d = $("drop");
  d.ondragover = (e) => {
    e.preventDefault();
    d.classList.add("over");
  };
  d.ondragleave = () => d.classList.remove("over");
  d.ondrop = (e) => {
    e.preventDefault();
    d.classList.remove("over");
    upload(e.dataTransfer.files[0]);
  };
  bind("demo", () => job("demo"));
  bind("guide", () => {
    tour.pending = true;
    job("demo");
  });
  a.recent.forEach((m, i) => bind("recent" + i, () => go(3, m.key)));
}
function upload(file) {
  if (!file || ctx.working) return;
  if (
    !file.size ||
    file.size > ctx.info.limit ||
    !/\.(mp4|mov|m4v|avi|mkv|webm)$/i.test(file.name)
  ) {
    say("Choose a nonempty supported video under the displayed size limit.");
    $("file").value = "";
    return;
  }
  const keep = $("keep").checked;
  ctx.working = true;
  nav(0);
  const x = new XMLHttpRequest();
  show(
    '<div class="card stack"><h1>Copying recording locally</h1><progress id=bar aria-label="Bytes uploaded"></progress><div id=bytes role=status></div><button id=cancel>Cancel</button></div>',
  );
  bind("cancel", () => x.abort());
  x.open("POST", "/api/upload");
  x.setRequestHeader("X-Name", encodeURIComponent(file.name));
  if (keep) x.setRequestHeader("X-Keep-Preview","yes");
  x.setRequestHeader("X-Drishti", "local");
  x.upload.onprogress = (e) => {
    if ($("bar")) {
      $("bar").max = file.size;
      $("bar").value = e.loaded;
      $("bytes").textContent =
        e.loaded.toLocaleString() +
        " / " +
        file.size.toLocaleString() +
        " bytes";
    }
  };
  x.onabort = () => setTimeout(() => go(0), 250);
  x.onerror = () => fail("Upload interrupted. Retry locally.");
  x.onload = () =>
    x.status === 200
      ? watch()
      : fail("Could not upload. Check the file and whether a job is running.");
  x.send(file);
}
function fail(msg) {
  ctx.working = false;
  nav(ctx.page);
  show(
    "<article class=card><h1>Processing stopped</h1><p>" +
      esc(msg) +
      "</p><button id=back>Back to workspace</button></article>",
  );
  bind("back", () => go(0));
}
export async function job(path, body = {}) {
  if (ctx.working) return;
  ctx.working = true;
  try {
    await api(path, body);
    watch();
  } catch (e) {
    ctx.working = false;
    fail(e.message);
  }
}
function watch() {
  ctx.working = true;
  nav(2);
  show(
    '<article class="card stack"><h1 id=stage>Starting…</h1><progress aria-label="Job progress" id=bar></progress><p role=status id=detail></p><img hidden id=preview alt="Last processed frame with tracked objects"><button id=cancel>Cancel</button></article>',
  );
  const stream = new EventSource("/api/progress");
  ctx.clean = () => stream.close();
  bind("cancel", async () => {
    $("cancel").disabled = true;
    $("cancel").textContent = "Cancelling…";
    await api("cancel", {});
  });
  stream.onmessage = async (e) => {
    const s = JSON.parse(e.data);
    ctx.info.job = s;
    $("stage").textContent = s.stage;
    if (s.total) {
      $("bar").max = s.total;
      $("bar").value = s.received || s.frames;
    }
    $("detail").textContent = s.received
      ? s.received + " bytes"
      : s.frames
        ? s.frames +
          " / " +
          s.total +
          " frames · " +
          fmt(s.fps, " fps", 1) +
          " · about " +
          fmt((s.total - s.frames) / s.fps, " s remaining", 0)
        : "Processing on this computer";
    if (s.thumb) {
      $("preview").hidden = false;
      $("preview").src = "data:image/jpeg;base64," + s.thumb;
    }
    if (s.status === "running") return;
    stream.close();
    ctx.working = false;
    if (s.status !== "done") {
      tour.pending = false;
      return fail(s.stage);
    }
    if (s.task === "model") return go(2, sessionStorage.clip);
    if (s.task === "privacy") {
      await go(5, s.key);
      $("privateLink")?.click();
      return;
    }
    if (s.task === "preview")
      return go((await api(s.key + "/meta")).summary ? 3 : 1, s.key);
    await go(3, s.key);
    if (tour.pending) startTour();
  };
  stream.onerror = () => {
    stream.close();
    fail("Lost the local connection. Reload to resume.");
  };
}
function analyse() {
  const m = ctx.meta;
  sessionStorage.clip = ctx.key;
  show(
    `<h1>Analyse recorded video</h1><div class=grid><article class="card stack">${badge()}<h2>${esc(m.name)}</h2><p>${ctx.site && !ctx.skip ? "Measured road mapping enabled. Camera checks may still withhold alerts." : "Detection only. Without calibration there are no road distances, arrival times or warnings."}</p><label>Processing preset <select id=preset><option value=Fast>Fast preview</option><option selected>Balanced</option><option value=Full>Full quality</option></select></label><p id=estimate></p><button class=primary id=run>${ctx.info.model ? "Start analysis" : "Download detector"}</button>${ctx.info.model ? "" : "<p>One-time connection to the official YOLOX release. Offline option: copy the verified yolox_tiny.onnx into the project folder. See README.</p>"}</article><img src="/api/${ctx.key}/media/cover.jpg" alt="Recording thumbnail"></div>`,
  );
  const estimate = () => {
    $("estimate").textContent =
      "Longest analysis edge up to " +
      ctx.info.presets[$("preset").value] +
      " px. " +
      (ctx.summary?.fps && ctx.summary.preset === $("preset").value
        ? "Prior run suggests " + fmt(m.frames / ctx.summary.fps, " s", 0)
        : "Time estimate appears after processing begins.");
  };
  $("preset").onchange = estimate;
  estimate();
  bind("run", () =>
    ctx.info.model
      ? job(ctx.key + "/start", { preset: $("preset").value, skip: ctx.skip })
      : job("model"),
  );
}
const tour = { pending: false };
function startTour() {
  tour.pending = false;
  let t = 0,
    paused = false;
  $("tour").hidden = false;
  $("tour").innerHTML =
    "<div class=between><b id=caption></b><div class=row><button id=pauseTour>Pause tour</button><button id=endTour>End tour</button></div></div>";
  const stop = () => {
    clearInterval(timer);
    $("tour").hidden = true;
    const v = $("film");
    if (v) v.loop = false;
  };
  tour.stop = stop;
  bind("endTour", stop);
  bind("pauseTour", () => {
    paused = !paused;
    $("pauseTour").textContent = paused ? "Resume tour" : "Pause tour";
    if ($("film")) paused ? $("film").pause() : $("film").play();
  });
  const advance = async () => {
    if (paused) return;
    if (t >= 90) return stop();
    if (t === 0 && $("film")) {
      $("film").loop = true;
      $("film").play();
    }
    if (t === 32) await go(4);
    if (t === 62) await go(5);
    $("caption").textContent = [
      "The bus blocks the sight line. Watch the sign change as the view opens.",
      "Compare rider arrival with the pedestrian’s time in the lane.",
      "Move the stop and replay both views. The paths stay fixed.",
      "A longer walk also matters. Review access before moving a stop.",
      "Compare hidden misses and false alerts in the synthetic cases.",
      "Noise and lost tracks change the result. Field performance remains unknown.",
    ][t < 16 ? 0 : t < 32 ? 1 : t < 47 ? 2 : t < 62 ? 3 : t < 76 ? 4 : 5];
    t++;
  };
  const timer = setInterval(advance, 1000);
  advance();
}
window.addEventListener("unhandledrejection", (e) => {
  e.preventDefault();
  say(e.reason?.message || "Unable to complete this step.");
});
async function calibrate() {
  return (await import("./calibration.js")).render();
}
queueMicrotask(() => go(...JSON.parse(sessionStorage.step || '[0,""]')));

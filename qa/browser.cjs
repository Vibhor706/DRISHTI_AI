const { chromium } = require("playwright"),
  assert = require("node:assert"),
  fs = require("fs");
(async () => {
  const b = await chromium.launch({
    executablePath: process.env.CHROME || "/tmp/browser",
    args: ["--no-sandbox"],
  });
  const c = await b.newContext({
      viewport: { width: 1366, height: 768 },
      acceptDownloads: true,
    }),
    p = await c.newPage(),
    issues = [];
  let scans = 0;
  const url = "http://127.0.0.1:8517";
  p.on("console", (m) => {
    if (m.type() === "error") issues.push(m.text());
  });
  p.on("pageerror", (e) => issues.push(e.message));
  c.on("request", (r) => {
    if (!r.url().startsWith(url) && !r.url().startsWith("data:"))
      issues.push(r.url());
  });
  p.setDefaultTimeout(30000);
  const click = (id) => p.click("#" + id),
    wait = (id) => p.waitForSelector("#" + id),
    pause = (ms) => p.waitForTimeout(ms);
  async function shot(id) {
    await pause(350);
    await p.screenshot({ path: "docs/screens/" + id + ".png", fullPage: true });
    let check = await p.evaluate(() => [
      document.documentElement.scrollWidth - innerWidth,
      /\b(undefined|NaN|null)\b/.test(document.body.innerText),
    ]);
    if (check[0] > 1 || check[1]) issues.push(id + JSON.stringify(check));
    const a = await p.evaluate(async () =>
      window.axe
        ? (await axe.run()).violations
            .filter((i) => ["critical", "serious"].includes(i.impact))
            .map((i) => [i.id, i.nodes.map((n) => n.target).slice(0, 5)])
        : "no axe",
    );
    if (a.length) issues.push([id, a]);
    scans++;
    console.log(id, JSON.stringify(a));
  }
  const home = async () => {
    await p.locator("nav button").first().click();
    await wait("pick");
  };
  const choose = async (f) => {
    const [picker] = await Promise.all([
      p.waitForEvent("filechooser"),
      click("pick"),
    ]);
    await picker.setFiles("/tmp/drclips/" + f);
  };
  async function play() {
    await p.waitForFunction(
      () => document.querySelector("video")?.readyState >= 2,
    );
    const vv = await p.evaluate(async () => {
      let v = document.querySelector("video");
      await v.play();
      return [v.videoWidth, v.videoHeight, v.duration];
    });
    await pause(250);
    assert(
      await p.evaluate(() => document.querySelector("video").currentTime > 0),
    );
    console.log("played", vv);
  }
  try {
    await c.addInitScript({ path: process.env.AXE || "/tmp/axe.js" });
    await p.goto(url + "/styleguide");
    await shot("guide");
    await p.goto(url);
    await wait("pick");
    if (process.env.RESET === "yes") {
      p.once("dialog", (d) => d.accept());
      await click("clear");
      await pause(800);
      await wait("pick");
    }
    await shot("home");
    await p.focus("#demo");
    await p.keyboard.press("Enter");
    await wait("play");
    await play();
    await click("play");
    await click("step");
    await shot("review");
    await p.focus("#main");
    await p.keyboard.press("ArrowRight");
    await pause(100);
    await p.setViewportSize({ width: 768, height: 1024 });
    await shot("tablet-review");
    await p.setViewportSize({ width: 1366, height: 768 });
    await p.focus("#next");
    await p.keyboard.press("Enter");
    await wait("curve");
    await click("animate");
    await shot("whatif");
    await click("animate");
    await p.focus("#offset");
    await p.keyboard.press("ArrowRight");
    assert.equal(await p.inputValue("#offset"), "13");
    for (let id of ["csv", "png"]) {
      let [f] = await Promise.all([p.waitForEvent("download"), click(id)]);
      await f.saveAs("/tmp/" + f.suggestedFilename());
    }
    await p.focus("#ev");
    await p.keyboard.press("Enter");
    await wait("report");
    await shot("evidence");
    for (const id of ["report", "blur"]) {
      const [dl] = await Promise.all([p.waitForEvent("download"), click(id)]);
      await dl.saveAs("/tmp/" + dl.suggestedFilename());
      console.log("export", dl.suggestedFilename());
    }
    assert(
      fs
        .readFileSync("/tmp/drishti-report.html", "utf8")
        .includes("data:image/png"),
    );
    await p.evaluate(async () => {
      let v = document.createElement("video");
      v.src = "/api/demo/media/privacy.mp4";
      v.muted = true;
      document.body.append(v);
      await v.play();
      await new Promise((resolve) => (v.ontimeupdate = resolve));
      if (!v.currentTime) throw Error("export playback");
      v.remove();
    });
    console.log("privacy playback passed");
    await home();
    for (const n of [
      "empty.mp4",
      "bad.mp4",
      "portrait.mov",
      "phone.mkv",
      "rotated.mp4",
      "odd.avi",
      "रास्ता 1.mp4",
    ]) {
      await choose(n);
      if (n === "empty.mp4") {
        await p.waitForFunction(
          () => document.querySelector("#message").textContent.length > 0,
        );
        continue;
      }
      if (n === "bad.mp4") {
        await click("back");
        continue;
      }
      await wait("mark");
      await play();
      if (n === "rotated.mp4")
        assert(
          await p.evaluate(
            () =>
              document.querySelector("video").videoHeight >
              document.querySelector("video").videoWidth,
          ),
        );
      if (n === "portrait.mov") {
        await click("skip");
        await click("run");
        await wait("play");
        await shot("no-detections");
      }
      if (n !== "रास्ता 1.mp4") await home();
    }
    await p.locator("#film").evaluate((v) => v.pause());
    await pause(200);
    await p.fill("#w", "6");
    assert.equal(await p.inputValue("#w"), "6");
    await p.fill("#l", "2");
    assert.equal(await p.inputValue("#l"), "2");
    const bb = await p.locator("#mark").boundingBox();
    for (const [x, y, u, v] of [
      [0.2, 0.85, 0.8, 0.7],
      [0.51, 0.9, 0.7, 0.15],
      [0.18, 0.64, 0.4, 0.26],
      [0.5, 0.42, 0.64, 0.18],
      [0.08, 0.83, 0.18, 0.73],
    ]) {
      for (const [i, j] of [
        [x, y],
        [u, y],
        [u, v],
        [x, v],
      ])
        await p.mouse.click(bb.x + i * bb.width, bb.y + j * bb.height);
      console.log(
        "dimensions",
        await p.inputValue("#w"),
        await p.inputValue("#l"),
        await p.innerText("#title"),
      );
      await p.waitForSelector("#advance:enabled");
      if (x === 0.18) await shot("calibrate");
      await click("advance");
    }
    await wait("run");
    await shot("analyse");
    await click("run");
    await wait("cancel");
    await p.reload();
    await wait("play");
    await shot("calibrated");
    await home();
    await choose("odd.avi");
    await click("skip");
    await click("run");
    await click("cancel");
    await wait("back");
    await click("back");
    await wait("pick");
    const p2 = await c.newPage();
    await p2.goto(url);
    await p2.waitForSelector("#pick");
    await p2.close();
    for (let [width, height] of [
      [1920, 1080],
      [1280, 720],
      [768, 1024],
      [683, 384],
    ]) {
      await p.setViewportSize({ width, height });
      await shot("upload-" + width);
    }
    await click("theme");
    await shot("projector");
    await p.setViewportSize({ width: 1366, height: 768 });
    await click("theme");
    await click("guide");
    await wait("pauseTour");
    await click("pauseTour");
    await click("endTour");
    await p.keyboard.press("p");
    await shot("present");
    assert.deepEqual(issues, []);
    console.log("scans", scans, "issues", JSON.stringify(issues));
  } catch (e) {
    console.log(e, JSON.stringify(issues).slice(0, 500));
    console.log((await p.innerText("body")).slice(-700));
    process.exitCode = 1;
  } finally {
    await b.close();
  }
})();

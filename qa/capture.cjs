// Only use a clean clone. Never record a list of private recent files.
const { chromium } = require("playwright"),
  fs = require("fs"),
  assert = require("node:assert");
(async () => {
  const b = await chromium.launch({
    executablePath: process.env.CHROME || "/tmp/browser",
    args: ["--no-sandbox"],
  });
  try {
    const p = await b.newPage({
      viewport: { width: 1366, height: 780 },
      reducedMotion: "reduce",
    });
    const base = "http://127.0.0.1:8517",
      errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    p.on("console", (e) => {
      if (e.type() === "error") errors.push(e.text());
    });
    const state = await (await p.request.get(base + "/api/info")).json();
    assert(
      state.recent.every((x) => x.key === "demo"),
      "Use a fresh workspace",
    );
    fs.mkdirSync("out/tour", { recursive: true });
    const snap = async (name) => {
      await p.evaluate(
        () =>
          new Promise((ok) =>
            requestAnimationFrame(() => requestAnimationFrame(ok)),
          ),
      );
      await p.screenshot({
        path: "out/tour/" + name + ".png",
        animations: "disabled",
      });
    };
    const top = async (y) => p.evaluate((y) => scrollTo(0, y), y);
    const adjust = async (id, i) =>
      p.locator("#" + id).evaluate((el, i) => {
        el.value = i;
        el.dispatchEvent(new Event("input"));
      }, i);
    await p.goto(base);
    await p.waitForSelector("#demo");
    await snap("home");
    await p.click("#demo");
    await p.waitForFunction(
      () =>
        document.querySelector("#film")?.readyState >= 2 &&
        document.querySelector("#decision").innerText.includes("WARN"),
    );
    await top(148);
    const max =
      Number(await p.inputValue("#seek")) +
      Number(await p.getAttribute("#seek", "max"));
    for (let i = 0; i <= max; i++) {
      await adjust("seek", i);
      await p.waitForFunction(() => !document.querySelector("#film").seeking);
      await snap("r" + i);
    }
    await adjust("seek", 5);
    await top(9999);
    await snap("why");
    await p.click("#next");
    await p.waitForSelector("#curve");
    await top(190);
    for (let i = 2; i <= 12; i++) {
      await adjust("offset", i);
      await snap("s" + i);
    }
    for (
      let i = 0;
      i <= Number(await p.getAttribute("#sample", "max"));
      i += 2
    ) {
      await adjust("sample", i);
      await snap("t" + i);
    }
    await top(9999);
    await snap("trade");
    await p.click("#ev");
    await p.waitForSelector("#report");
    await top(260);
    await snap("proof");
    await p.click("#limits");
    await snap("end");
    assert.deepEqual(errors, []);
    console.log(
      "Captured synthetic walkthrough",
      fs.readdirSync("out/tour").length,
      "screens",
    );
  } finally {
    await b.close();
  }
})();

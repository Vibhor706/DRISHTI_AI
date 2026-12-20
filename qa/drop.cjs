const { chromium } = require("playwright"),
  fs = require("fs"),
  assert = require("node:assert");
(async () => {
  const b = await chromium.launch({
    executablePath: process.env.CHROME || "/tmp/browser",
    args: ["--no-sandbox"],
  });
  try {
    const p = await b.newPage(),
      errors = [],
      base = "http://127.0.0.1:8517";
    p.on("pageerror", (e) => errors.push(e.message));
    p.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });
    await p.goto(base);
    await p.waitForSelector("#drop");
    const dt = await p.evaluateHandle(
      (bytes) => {
        const d = new DataTransfer();
        d.items.add(
          new File([Uint8Array.from(bytes)], "drop fixture.m4v", {
            type: "video/mp4",
          }),
        );
        return d;
      },
      Array.from(fs.readFileSync("/tmp/drclips/portrait.mov")),
    );
    await p.dispatchEvent("#drop", "drop", { dataTransfer: dt });
    await p.waitForSelector("#mark");
    const [review] = await Promise.all([
      p.context().waitForEvent("page"),
      p.click("#blind"),
    ]);
    await review.waitForSelector("#truth");
    assert(!(await review.innerText("body")).includes("WARN"));
    await review.fill("#day", "2026-12-20");
    await review.selectOption("#truth", "none");
    await review.selectOption("#split", "test");
    await review.click("form .primary");
    await review.waitForFunction(() =>
      document.querySelector("#status").textContent.includes("Saved"),
    );
    await review.close();
    await p.click("#skip");
    await p.waitForSelector("#run");
    assert.equal(await p.innerText("#run"), "Download detector");
    assert.deepEqual(errors, []);
    console.log("Drop, blind label and explicit model gate passed");
  } finally {
    await b.close();
  }
})();

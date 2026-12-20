const { chromium } = require("playwright"),
  assert = require("node:assert");
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME || "/tmp/browser",
    args: ["--no-sandbox"],
  });
  try {
    const p = await browser.newPage(),
      issues = [];
    p.on("pageerror", (e) => issues.push(e.message));
    p.on("console", (m) => {
      if (m.type() === "error") issues.push(m.text());
    });
    await p.goto(process.argv[2]);
    await p.waitForSelector("#demo");
    for (
      let i = 0;
      i < 22 && !(await p.evaluate(() => document.activeElement.id === "demo"));
      i++
    )
      await p.keyboard.press("Tab");
    assert.equal(await p.evaluate(() => document.activeElement.id), "demo");
    await p.keyboard.press("Enter");
    await p.waitForSelector("#play");
    await p.waitForFunction(() =>
      document.querySelector("#decision").innerText.includes("WARN"),
    );
    await p.focus("#play");
    await p.keyboard.press("Enter");
    await p.waitForFunction(
      () => document.querySelector("video").currentTime > 0.2,
    );
    await p.focus("#next");
    await p.keyboard.press("Enter");
    await p.waitForSelector("#curve");
    await p.focus("#ev");
    await p.keyboard.press("Enter");
    await p.waitForSelector("#report");
    await p.reload();
    await p.waitForSelector("#report");
    assert.deepEqual(issues, []);
    p.once("dialog", (d) => d.accept());
    await p.click("#quit");
    await p.getByText("Drishti closed").waitFor();
    console.log(
      "Keyboard demo, playback, What-if, Evidence, reload and Quit passed",
    );
  } finally {
    await browser.close();
  }
})();

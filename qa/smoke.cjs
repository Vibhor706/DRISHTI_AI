const { chromium } = require("playwright");
(async () => {
  let b = await chromium.launch({
    executablePath: process.env.CHROME || "/tmp/browser",
    args: ["--no-sandbox"],
  });
  try {
    let p = await b.newPage({ viewport: { width: 1366, height: 768 } });
    p.on("console", (m) => {
      if (m.type() === "error") console.log(m.text());
    });
    p.on("pageerror", (e) => console.log(e.message));
    p.setDefaultTimeout(13000);
    await p.goto("http://127.0.0.1:8517");
    await p.waitForSelector("#demo");
    await p.screenshot({ path: "docs/screens/first.png" });
    await p.click("#demo");
    await p.waitForSelector("#play");
    await p.click("#play");
    await p.waitForTimeout(720);
    console.log(
      await p.evaluate(() => [
        film.currentTime,
        film.videoWidth,
        document.body.innerText.slice(0, 520),
      ]),
    );
    await p.screenshot({
      path: "docs/screens/first-review.png",
      fullPage: true,
    });
  } finally {
    await b.close();
  }
})();

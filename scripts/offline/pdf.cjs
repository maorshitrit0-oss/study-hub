const { chromium } = require("playwright");
(async () => {
  const [inp, out] = process.argv.slice(2);
  const b = await chromium.launch({ args: ["--allow-file-access-from-files"] });
  const p = await b.newPage();
  await p.goto("file://" + inp, { waitUntil: "load", timeout: 300000 });
  await p.evaluate(() => document.fonts.ready);
  await p.pdf({ path: out, format: "A4", printBackground: true, margin: { top: "14mm", bottom: "16mm", left: "13mm", right: "13mm" },
    displayHeaderFooter: true, headerTemplate: "<span></span>",
    footerTemplate: '<div style="font-size:8px;width:100%;text-align:center;color:#888"><span class="pageNumber"></span> / <span class="totalPages"></span></div>' });
  await b.close();
})();

// Asks an installed Chrome for its answer to each case. `node judge_chrome.cjs PLAYWRIGHT_CORE CHROME IN.json OUT.json`
const { chromium } = require(process.argv[2]);
const fs = require('fs');
(async () => {
  const b = await chromium.launch({ executablePath: process.argv[3] });
  const p = await b.newPage();
  const cases = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
  const out = await p.evaluate(cs => cs.map(c => { try { const u = c.base ? new URL(c.input, c.base) : new URL(c.input); return { input: c.input, base: c.base, hostname: u.hostname, protocol: u.protocol }; } catch { return { input: c.input, base: c.base, failure: true }; } }), cases);
  console.log(b.version());
  fs.writeFileSync(process.argv[5], JSON.stringify(out));
  await b.close();
})();

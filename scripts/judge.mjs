// Adds the answer of Node's URL class to each case. `node judge.mjs IN.json OUT.json`
import fs from 'node:fs';
const cases = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
for (const c of cases) {
  try { const u = c.base ? new URL(c.input, c.base) : new URL(c.input); c.hostname = u.hostname; c.protocol = u.protocol; }
  catch { c.failure = true; }
}
fs.writeFileSync(process.argv[3], JSON.stringify(cases));

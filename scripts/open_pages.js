// Opens every official page in knowledge/core/sources.md in a normal browser and saves its text.
//   node scripts/open_pages.js <folder> [CODE ...]
// Needs Playwright with Chromium (ready in Claude's cloud sessions). Without it, use WebFetch or the browser.
// It never signs in and does not get around a site that refuses automated readers: that page is NOT OPENED.
const fs = require('fs'), path = require('path');
const [out, ...only] = process.argv.slice(2);
if (!out) { console.log('Give a folder to save to.'); process.exit(1); }
const { chromium } = require('playwright');
const src = fs.readFileSync(path.join(__dirname, '../knowledge/core/sources.md'), 'utf8');
const rows = [...src.matchAll(/^\| ([A-Z]+(?:\d+|-NEWS)) \| (https\S+) \|/gm)].map(m => [m[1], m[2]]).filter(([c]) => !only.length || only.includes(c));
fs.mkdirSync(out, { recursive: true });
(async () => {
  const browser = await chromium.launch();
  const queue = [...rows], bad = [];
  await Promise.all(Array.from({ length: 4 }, async () => {
    const page = await browser.newPage({ locale: 'en-US' });
    for (let r; (r = queue.shift());) {
      const [code, url] = r; let text = '', note = '';
      try {
        const res = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
        for (let i = 0; i < 12 && text.length < 1500; i++) { await page.waitForTimeout(1000); text = await page.evaluate(() => document.body.innerText); }
        if (!res || res.status() >= 400) note = 'refused, HTTP ' + (res && res.status());
        else if (text.length < 300) {  // the words may be in the page source
          text = (await res.text().catch(() => '')).replace(/<(script|style)[\s\S]*?<\/\1>/g, ' ').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
          if (text.length < 1500) note = 'opened but empty';
        }
      } catch (e) { note = String(e).split('\n')[0].slice(0, 90); }
      if (!note) text += '\n\nALL TEXT, closed sections included:\n' + await page.evaluate(() => {
        const b = document.body.cloneNode(true); b.querySelectorAll('script,style,noscript,svg').forEach(e => e.remove());
        return b.textContent.replace(/\s+/g, ' ');
      }).catch(() => '');
      if (note) bad.push(code); else fs.writeFileSync(path.join(out, code + '.txt'), `${page.url()}\n\n${text}`);
      console.log(note ? 'NOT OPENED' : 'opened    ', code, url, note);
    }
  }));
  await browser.close();
  console.log(`\n${rows.length - bad.length} of ${rows.length} opened.${bad.length ? ' Not opened: ' + bad.join(' ') : ''}`);
})();

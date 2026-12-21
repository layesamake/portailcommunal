import { chromium } from 'playwright';
import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { resolve, extname, join, sep } from 'node:path';

const root = resolve('output/municipal-release');
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml' };
const server = createServer(async (req, res) => {
  try {
    let file = resolve(root, '.' + decodeURIComponent(new URL(req.url, 'http://localhost').pathname));
    if (file !== root && !file.startsWith(root + sep)) { res.writeHead(403).end(); return; }
    if ((await stat(file)).isDirectory()) file = join(file, 'index.html');
    res.setHeader('Content-Type', types[extname(file)] || 'application/octet-stream');
    res.end(await readFile(file));
  } catch { res.writeHead(404).end(); }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
let browser;
try {
  browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const violations = [];
  await page.exposeFunction('reportCsp', value => violations.push(value));
  await page.addInitScript(() => document.addEventListener('securitypolicyviolation',
    event => window.reportCsp(event.violatedDirective + ': ' + event.blockedURI)));
  const base = 'http://127.0.0.1:' + server.address().port;
  for (const path of ['/', '/recherche/', '/publications/']) {
    const response = await page.goto(base + path, { waitUntil: 'domcontentloaded' });
    if (response.status() !== 200) throw new Error('Page indisponible : ' + path);
    if (path === '/recherche/') {
      await page.locator('#portal-search-input').fill('mairie');
      await page.locator('#portal-search-form').evaluate(form => form.requestSubmit());
      await page.waitForTimeout(200);
      const status = await page.locator('#portal-search-status').innerText();
      if (status.includes('Saisissez un mot-clé')) throw new Error('Recherche inactive');
    }
  }
  if (violations.length) throw new Error(violations.join('\n'));
  console.log('Pages et recherche vérifiées sans violation CSP.');
} finally {
  if (browser) await browser.close();
  server.close();
}

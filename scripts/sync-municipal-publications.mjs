import { writeFile, rename, mkdir } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const endpoint = process.env.MUNICIPAL_FEED_URL;
if (!endpoint) throw new Error('MUNICIPAL_FEED_URL requis');
const url = new URL(endpoint);
if (url.protocol !== 'https:' && !(process.env.MUNICIPAL_LOCAL_DEV === 'true' && url.hostname === '127.0.0.1' && url.protocol === 'http:')) {
  throw new Error('HTTPS requis pour le flux municipal');
}
const response = await fetch(url, { signal: AbortSignal.timeout(15000), redirect: 'error' });
if (!response.ok) throw new Error(`Flux municipal HTTP ${response.status}`);
const reader = response.body.getReader();
const chunks = [];
let size = 0;
for (;;) {
  const { done, value } = await reader.read();
  if (done) break;
  size += value.byteLength;
  if (size > 10_000_000) { await reader.cancel(); throw new Error('Flux trop volumineux'); }
  chunks.push(Buffer.from(value));
}
const data = JSON.parse(Buffer.concat(chunks).toString('utf8'));
const sections = new Set(['mairie', 'services', 'projets', 'transparence', 'vie-communale', 'participation']);
if (!Array.isArray(data.publications)) throw new Error('Flux invalide');
const seen = new Set();
const items = data.publications.map(item => {
  if (!sections.has(item.section) || !/^[a-z0-9]+(?:[-_][a-z0-9]+)*$/.test(item.slug)
    || item.slug.length > 180 || typeof item.title !== 'string' || item.title.length > 200
    || typeof item.summary !== 'string' || item.summary.length > 400
    || typeof item.body !== 'string' || item.body.length > 30000
    || typeof item.published_at !== 'string' || Number.isNaN(Date.parse(item.published_at))) {
    throw new Error('Publication invalide');
  }
  const key = `${item.section}/${item.slug}`;
  if (seen.has(key)) throw new Error('Publication dupliquée');
  seen.add(key);
  return { section: item.section, slug: item.slug, title: item.title, summary: item.summary, body: item.body, published_at: item.published_at };
});
const dir = join(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'data');
await mkdir(dir, { recursive: true });
const target = join(dir, 'municipal-publications.json');
await writeFile(target + '.tmp', JSON.stringify(items, null, 2) + '\n', 'utf8');
await rename(target + '.tmp', target);
console.log(`${items.length} publications synchronisées.`);

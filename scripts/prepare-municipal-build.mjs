import { readdir, readFile, writeFile, rm, realpath } from 'node:fs/promises';
import { resolve, join, relative, sep } from 'node:path';
import { createHash } from 'node:crypto';

const outputRoot = await realpath(resolve('output'));
const target = await realpath(resolve(process.argv[2] || 'output/municipal-release'));
if (!target.startsWith(outputRoot + sep) || relative(outputRoot, target).includes('..')) {
  throw new Error('Le nettoyage doit cibler un répertoire de compilation dans output.');
}
await rm(join(target, 'villages'), { recursive: true, force: true });
async function visit(dir) {
  for (const entry of await readdir(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) await visit(path);
    else if (entry.isFile() && entry.name.endsWith('.html')) {
      let html = await readFile(path, 'utf8');
      html = html.replace(/<li>(?:(?!<\/li>)[\s\S])*href="\/villages\/"(?:(?!<\/li>)[\s\S])*<\/li>/g, '');
      html = html.replace(/<div><strong>\d+<\/strong><span>villages et zones<\/span><\/div>/g, '');
      html = html.replace('<a href="/villages/">villages</a>', 'territoire');
      html = html.replace('<option value="Village ou zone">Village ou zone</option>', '');
      html = html.replace(/const entries = (\[[\s\S]*?\]);/, (_match, json) => {
        const entries = JSON.parse(json).filter(item => item.href !== '/villages/' && item.type !== 'Village ou zone');
        return 'const entries = ' + JSON.stringify(entries).replaceAll('<', String.fromCharCode(92) + 'u003c') + ';';
      });
      if (html.includes('/villages/')) throw new Error('Lien villages restant dans ' + path);
      const hashes = [];
      for (const match of html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)) {
        if (!/\bsrc\s*=/i.test(match[1]) && match[2]) {
          const content = match[2].replace(/\r\n?/g, '\n');
          hashes.push("'sha256-" + createHash('sha256').update(content).digest('base64') + "'");
        }
      }
      const policy = "default-src 'self'; script-src 'self' " + hashes.join(' ')
        + "; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; img-src 'self' https: data:; font-src 'self' https://fonts.gstatic.com data:; "
        + "connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'";
      html = html.replace('<head>', '<head><meta http-equiv="Content-Security-Policy" content="' + policy + '">');
      await writeFile(path, html, 'utf8');
    }
  }
}
await visit(target);
console.log('Version municipale préparée sans le module villages.');

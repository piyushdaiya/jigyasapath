import { readFileSync, writeFileSync, readdirSync, mkdirSync, copyFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
const root = 'dist';
const paths = ['/', '/index.html', '/mark.svg', '/manifest.webmanifest', '/icon-192.png', '/icon-512.png', '/welcome.html', '/landing.css', ...readdirSync(join(root, 'assets')).filter(x => /^[a-zA-Z0-9_.-]+\.(js|css|woff2|woff)$/.test(x)).sort().map(x => '/assets/' + x)];
const hash = createHash('sha256');
for (const path of paths) {
    hash.update(path);
    hash.update(readFileSync(join(root, path === '/' ? 'index.html' : path.slice(1))));
}
// Cache identity includes service-worker behavior as well as shell content.
hash.update(readFileSync(join(root, 'sw.js')));
writeFileSync(join(root, 'offline-manifest.js'), `self.JP_STATIC = ${JSON.stringify({ version: hash.digest('hex').slice(0, 24), paths })};\n`);
mkdirSync(join(root, 'licenses'), { recursive: true });
for (const name of ['inter', 'noto-sans'])
    copyFileSync(join('node_modules', '@fontsource-variable', name, 'LICENSE'), join(root, 'licenses', name + '.txt'));

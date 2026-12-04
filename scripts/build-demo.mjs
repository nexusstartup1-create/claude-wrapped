#!/usr/bin/env node
// Builds the live demo page (docs/demo/index.html) from the template with made-up sample data.
// No personal history is read. GitHub Pages serves it from /docs.
//
//   node scripts/build-demo.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dir = path.join(ROOT, 'assets', 'mascots');
const mascots = Object.fromEntries((fs.existsSync(dir) ? fs.readdirSync(dir) : []).filter(f => f.endsWith('.webp'))
  .map(f => [f.replace('.webp', ''), 'data:image/webp;base64,' + fs.readFileSync(path.join(dir, f)).toString('base64')]));
const html = fs.readFileSync(path.join(ROOT, 'assets', 'template.html'), 'utf8').replace('/*__MASCOTS__*/{}', JSON.stringify(mascots));
const out = path.join(ROOT, 'docs', 'demo', 'index.html');
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, html);
console.log(out);

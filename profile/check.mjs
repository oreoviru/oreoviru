import { execFileSync } from 'node:child_process';
import { readdir, readFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const CARDS_DIR = resolve(__dirname, 'cards');
const README_PATH = resolve(__dirname, '..', 'README.md');

async function validateSvg(file) {
  const fullPath = resolve(CARDS_DIR, file);
  const svg = await readFile(fullPath, 'utf8');
  const errors = [];

  if (!svg.trimStart().startsWith('<svg ')) errors.push('must start with <svg');
  if (!svg.trimEnd().endsWith('</svg>')) errors.push('must end with </svg>');
  if (!/xmlns="http:\/\/www\.w3\.org\/2000\/svg"/.test(svg)) {
    errors.push('missing SVG xmlns');
  }
  if (/<script\b/i.test(svg)) errors.push('contains <script> tag');
  if (/\son[a-z]+\s*=/i.test(svg)) errors.push('contains inline event handler');
  if (/:hover\b/i.test(svg)) errors.push('contains :hover selector');
  if (/<foreignObject\b/i.test(svg)) errors.push('contains <foreignObject>');
  if (!/@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)/i.test(svg)) {
    errors.push('missing prefers-reduced-motion rule');
  }
  if (!/@keyframes\b/.test(svg)) errors.push('missing CSS @keyframes');
  if (!/data:font\/woff2;base64,[A-Za-z0-9+/=]+/.test(svg)) {
    errors.push('missing embedded base64 JetBrains Mono WOFF2 font');
  }

  // Reject any external http(s) URLs outside the SVG XML namespace
  const withoutXmlns = svg.replace(
    /xmlns="http:\/\/www\.w3\.org\/2000\/svg"/g,
    '',
  );
  if (/https?:\/\//i.test(withoutXmlns)) {
    errors.push('contains external http(s) reference');
  }
  if (/url\(\s*['"]?(?!data:|#)[^)'"]+/i.test(withoutXmlns)) {
    errors.push('contains external CSS url() reference');
  }

  // Strict XML well-formedness check via python3 xml.etree or xmllint
  try {
    execFileSync(
      'python3',
      [
        '-c',
        'import sys, xml.etree.ElementTree as ET; ET.parse(sys.argv[1])',
        fullPath,
      ],
      { stdio: 'pipe' },
    );
  } catch (err) {
    errors.push(`XML parse error: ${err.stderr?.toString().trim() || err.message}`);
  }

  return { file, bytes: Buffer.byteLength(svg, 'utf8'), errors };
}

async function main() {
  const entries = (await readdir(CARDS_DIR))
    .filter((f) => f.endsWith('.svg'))
    .sort();
  if (entries.length === 0) {
    throw new Error('No SVG files found in profile/cards/. Run render.mjs first.');
  }

  let failed = 0;
  let totalBytes = 0;
  for (const file of entries) {
    const res = await validateSvg(file);
    totalBytes += res.bytes;
    if (res.errors.length > 0) {
      failed++;
      console.error(`FAIL ${res.file}: ${res.errors.join('; ')}`);
    } else {
      console.log(`OK   ${res.file} (${(res.bytes / 1024).toFixed(1)} KB)`);
    }
  }

  // Verify every card referenced in README.md exists and has alt text
  const readme = await readFile(README_PATH, 'utf8');
  const refs = [...readme.matchAll(/profile\/cards\/([a-z0-9-]+\.svg)/gi)].map(
    (m) => m[1],
  );
  const missing = [...new Set(refs)].filter((r) => !entries.includes(r));
  if (missing.length) {
    failed++;
    console.error(`FAIL README.md references missing SVGs: ${missing.join(', ')}`);
  }
  const imgs = [...readme.matchAll(/<img\b[^>]*>/gi)].map((m) => m[0]);
  const imgsWithoutAlt = imgs.filter((tag) => !/\balt="[^"]+"/.test(tag));
  if (imgsWithoutAlt.length) {
    failed++;
    console.error(`FAIL README.md has ${imgsWithoutAlt.length} <img> tag(s) without alt text`);
  }

  console.log(
    `\nChecked ${entries.length} SVGs (${(totalBytes / 1024).toFixed(1)} KB total), ${imgs.length} README images.`,
  );
  if (failed > 0) {
    process.exit(1);
  }
  console.log('All checks passed.');
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});

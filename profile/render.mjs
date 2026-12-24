import { createHash } from 'node:crypto';
import { existsSync } from 'node:fs';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';
import * as simpleIcons from 'simple-icons';
import subsetFont from 'subset-font';

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, '..');
const CONFIG_PATH = resolve(__dirname, 'config.json');
const DATA_PATH = resolve(__dirname, 'data', 'github.json');
const CARDS_DIR = resolve(__dirname, 'cards');
const README_PATH = resolve(ROOT, 'README.md');

const FONT_REGULAR_PATH = resolve(
  ROOT,
  'node_modules/@fontsource/jetbrains-mono/files/jetbrains-mono-latin-400-normal.woff2',
);
const FONT_BOLD_PATH = resolve(
  ROOT,
  'node_modules/@fontsource/jetbrains-mono/files/jetbrains-mono-latin-700-normal.woff2',
);

const FULL_W = 1280;
const HALF_W = 630;
const LINK_W = 305;

// Deterministic PRNG for decorative header noise and sample data
function mulberry32(seed) {
  let a = seed >>> 0;
  return function next() {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function escapeXml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}

function fmt(n) {
  return Number(n.toFixed(2));
}

function wrapText(text, maxChars, maxLines = 3) {
  const words = String(text).trim().split(/\s+/).filter(Boolean);
  const lines = [];
  let line = '';
  let i = 0;
  for (; i < words.length; i++) {
    const word = words[i];
    const candidate = line ? `${line} ${word}` : word;
    if (candidate.length <= maxChars) {
      line = candidate;
    } else if (lines.length < maxLines - 1) {
      if (line) lines.push(line);
      line = word.length > maxChars ? word.slice(0, maxChars - 1) + '…' : word;
    } else {
      break;
    }
  }
  if (line) lines.push(line);
  if (i < words.length && lines.length > 0) {
    const last = lines[lines.length - 1].replace(/…$/, '');
    lines[lines.length - 1] =
      last.length >= maxChars ? last.slice(0, maxChars - 1) + '…' : last + '…';
  }
  return lines;
}

function truncateText(text, maxChars) {
  const s = String(text).trim();
  if (s.length <= maxChars) return s;
  return s.slice(0, Math.max(1, maxChars - 1)) + '…';
}

function shortHash(text) {
  return createHash('sha1').update(text).digest('hex').slice(0, 7);
}

function formatShortDate(isoDate) {
  if (!isoDate) return '';
  const d = new Date(isoDate + 'T00:00:00Z');
  if (Number.isNaN(d.getTime())) return isoDate;
  return d.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    timeZone: 'UTC',
  });
}

function formatMonthDay(isoDate) {
  if (!isoDate) return '';
  const d = new Date(isoDate + 'T00:00:00Z');
  if (Number.isNaN(d.getTime())) return isoDate;
  return d.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    timeZone: 'UTC',
  });
}

// ---------- 5x7 Pixel Font ----------
const FONT_5X7 = {
  A: ['01110', '10001', '10001', '11111', '10001', '10001', '10001'],
  B: ['11110', '10001', '10001', '11110', '10001', '10001', '11110'],
  C: ['01111', '10000', '10000', '10000', '10000', '10000', '01111'],
  D: ['11110', '10001', '10001', '10001', '10001', '10001', '11110'],
  E: ['11111', '10000', '10000', '11110', '10000', '10000', '11111'],
  F: ['11111', '10000', '10000', '11110', '10000', '10000', '10000'],
  G: ['01111', '10000', '10000', '10111', '10001', '10001', '01110'],
  H: ['10001', '10001', '10001', '11111', '10001', '10001', '10001'],
  I: ['11111', '00100', '00100', '00100', '00100', '00100', '11111'],
  J: ['00111', '00010', '00010', '00010', '10010', '10010', '01100'],
  K: ['10001', '10010', '10100', '11000', '10100', '10010', '10001'],
  L: ['10000', '10000', '10000', '10000', '10000', '10000', '11111'],
  M: ['10001', '11011', '10101', '10101', '10001', '10001', '10001'],
  N: ['10001', '11001', '10101', '10011', '10001', '10001', '10001'],
  O: ['01110', '10001', '10001', '10001', '10001', '10001', '01110'],
  P: ['11110', '10001', '10001', '11110', '10000', '10000', '10000'],
  Q: ['01110', '10001', '10001', '10001', '10101', '10010', '01101'],
  R: ['11110', '10001', '10001', '11110', '10100', '10010', '10001'],
  S: ['01111', '10000', '10000', '01110', '00001', '00001', '11110'],
  T: ['11111', '00100', '00100', '00100', '00100', '00100', '00100'],
  U: ['10001', '10001', '10001', '10001', '10001', '10001', '01110'],
  V: ['10001', '10001', '10001', '10001', '10001', '01010', '00100'],
  W: ['10001', '10001', '10001', '10101', '10101', '11011', '10001'],
  X: ['10001', '10001', '01010', '00100', '01010', '10001', '10001'],
  Y: ['10001', '10001', '01010', '00100', '00100', '00100', '00100'],
  Z: ['11111', '00001', '00010', '00100', '01000', '10000', '11111'],
  0: ['01110', '10001', '10011', '10101', '11001', '10001', '01110'],
  1: ['00100', '01100', '00100', '00100', '00100', '00100', '01110'],
  2: ['01110', '10001', '00001', '00110', '01000', '10000', '11111'],
  3: ['11110', '00001', '00001', '01110', '00001', '00001', '11110'],
  4: ['00010', '00110', '01010', '10010', '11111', '00010', '00010'],
  5: ['11111', '10000', '11110', '00001', '00001', '10001', '01110'],
  6: ['01110', '10000', '10000', '11110', '10001', '10001', '01110'],
  7: ['11111', '00001', '00010', '00100', '01000', '01000', '01000'],
  8: ['01110', '10001', '10001', '01110', '10001', '10001', '01110'],
  9: ['01110', '10001', '10001', '01111', '00001', '00001', '01110'],
  '-': ['00000', '00000', '00000', '11111', '00000', '00000', '00000'],
  '.': ['00000', '00000', '00000', '00000', '00000', '01100', '01100'],
  '_': ['00000', '00000', '00000', '00000', '00000', '00000', '11111'],
  ' ': ['00', '00', '00', '00', '00', '00', '00'],
};

function renderPixelNameBitmap(text) {
  const chars = String(text || 'DEV')
    .toUpperCase()
    .slice(0, 8)
    .split('');
  const rows = Array.from({ length: 7 }, () => []);
  chars.forEach((ch, idx) => {
    const glyph = FONT_5X7[ch] || FONT_5X7['-'];
    for (let r = 0; r < 7; r++) {
      for (const bit of glyph[r]) rows[r].push(bit === '1');
      if (idx < chars.length - 1) rows[r].push(false);
    }
  });
  return { width: rows[0].length, height: 7, rows };
}

// ---------- Icons (simple-icons + crisp line fallbacks) ----------
const CUSTOM_ICONS = {
  linkedin: {
    viewBox: '0 0 24 24',
    type: 'stroke',
    body: '<rect x="3" y="3" width="18" height="18" rx="3.5" fill="none" stroke="CURRENT" stroke-width="1.9"/><line x1="8" y1="10.2" x2="8" y2="16.5" stroke="CURRENT" stroke-width="1.9" stroke-linecap="round"/><circle cx="8" cy="7.4" r="1.15" fill="CURRENT"/><path d="M12 16.5v-3.5a2.1 2.1 0 0 1 4.2 0v3.5" fill="none" stroke="CURRENT" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/><line x1="12" y1="10.2" x2="12" y2="16.5" stroke="CURRENT" stroke-width="1.9" stroke-linecap="round"/>',
  },
  mail: {
    viewBox: '0 0 24 24',
    type: 'stroke',
    body: '<rect x="3" y="5.5" width="18" height="13" rx="2.5" fill="none" stroke="CURRENT" stroke-width="1.9"/><path d="M4.2 7l7.8 5.6L19.8 7" fill="none" stroke="CURRENT" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>',
  },
  code: {
    viewBox: '0 0 24 24',
    type: 'stroke',
    body: '<path d="M8.5 8l-4 4 4 4M15.5 8l4 4-4 4M13.2 6l-2.4 12" fill="none" stroke="CURRENT" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>',
  },
};

function getSimpleIconBySlug(slug) {
  const key =
    'si' + slug.charAt(0).toUpperCase() + slug.slice(1).toLowerCase();
  if (simpleIcons[key]) return simpleIcons[key];
  const lower = slug.toLowerCase();
  for (const val of Object.values(simpleIcons)) {
    if (val && typeof val === 'object' && val.slug === lower) return val;
  }
  return null;
}

function renderIconMarkup(slug, x, y, size, color) {
  if (CUSTOM_ICONS[slug]) {
    const ic = CUSTOM_ICONS[slug];
    return `<svg x="${fmt(x)}" y="${fmt(y)}" width="${fmt(size)}" height="${fmt(size)}" viewBox="${ic.viewBox}">${ic.body.replaceAll('CURRENT', color)}</svg>`;
  }
  const si = getSimpleIconBySlug(slug);
  if (si) {
    return `<svg x="${fmt(x)}" y="${fmt(y)}" width="${fmt(size)}" height="${fmt(size)}" viewBox="0 0 24 24"><path d="${si.path}" fill="${color}"/></svg>`;
  }
  const fb = CUSTOM_ICONS.code;
  return `<svg x="${fmt(x)}" y="${fmt(y)}" width="${fmt(size)}" height="${fmt(size)}" viewBox="${fb.viewBox}">${fb.body.replaceAll('CURRENT', color)}</svg>`;
}

// ---------- Font Subsetter ----------
function createFontManager(regularBuf, boldBuf) {
  const cache = new Map();
  return {
    async buildFontFaceCss(regularChars, boldChars) {
      const regSet = [...new Set((' ' + regularChars).split(''))]
        .sort()
        .join('');
      const boldSet = [...new Set((' ' + boldChars).split(''))]
        .sort()
        .join('');

      const getB64 = async (weight, chars) => {
        const key = `${weight}:${chars}`;
        if (cache.has(key)) return cache.get(key);
        const src = weight === 700 ? boldBuf : regularBuf;
        const out = await subsetFont(src, chars, { targetFormat: 'woff2' });
        const b64 = Buffer.from(out).toString('base64');
        cache.set(key, b64);
        return b64;
      };

      const rules = [];
      if (regularChars.length > 0) {
        const b64 = await getB64(400, regSet);
        rules.push(
          `@font-face{font-family:'JBM';font-style:normal;font-weight:400;src:url(data:font/woff2;base64,${b64}) format('woff2')}`,
        );
      }
      if (boldChars.length > 0) {
        const b64 = await getB64(700, boldSet);
        rules.push(
          `@font-face{font-family:'JBM';font-style:normal;font-weight:700;src:url(data:font/woff2;base64,${b64}) format('woff2')}`,
        );
      }
      return rules.join('');
    },
  };
}

// ---------- Portrait 40x40 Pixel Grid ----------
async function buildPortraitGrid(avatarPath, cropCfg = {}) {
  const GRID = 40;
  const PROC = 120; // 3x per cell for clean background flood-fill & antialiasing

  const meta = await sharp(avatarPath).rotate().metadata();
  const imgW = meta.width;
  const imgH = meta.height;

  const cropRatio = cropCfg.size ?? 0.72;
  const side = Math.max(
    1,
    Math.min(Math.round(Math.min(imgW, imgH) * cropRatio), imgW, imgH),
  );
  const left = Math.max(
    0,
    Math.min(imgW - side, Math.round(imgW * (cropCfg.x ?? 0.14))),
  );
  const top = Math.max(
    0,
    Math.min(imgH - side, Math.round(imgH * (cropCfg.y ?? 0.02))),
  );

  const { data } = await sharp(avatarPath)
    .rotate()
    .extract({ left, top, width: side, height: side })
    .resize(PROC, PROC, { fit: 'cover' })
    .removeAlpha()
    .raw()
    .toBuffer({ resolveWithObject: true });

  // Sample uniform backdrop color from top + upper-left + upper-right border
  const sampleR = [];
  const sampleG = [];
  const sampleB = [];
  const margin = Math.max(2, cropCfg.bgSeedMargin ?? 4);
  for (let x = 0; x < PROC; x++) {
    for (let y = 0; y < margin; y++) {
      const i = (y * PROC + x) * 3;
      sampleR.push(data[i]);
      sampleG.push(data[i + 1]);
      sampleB.push(data[i + 2]);
    }
  }
  for (let y = 0; y < Math.round(PROC * 0.72); y++) {
    for (let m = 0; m < margin; m++) {
      const il = (y * PROC + m) * 3;
      const ir = (y * PROC + (PROC - 1 - m)) * 3;
      sampleR.push(data[il], data[ir]);
      sampleG.push(data[il + 1], data[ir + 1]);
      sampleB.push(data[il + 2], data[ir + 2]);
    }
  }
  const median = (arr) => {
    const s = [...arr].sort((a, b) => a - b);
    return s[Math.floor(s.length / 2)];
  };
  const bgR = median(sampleR);
  const bgG = median(sampleG);
  const bgB = median(sampleB);

  const threshold = cropCfg.bgThreshold ?? 44;
  const distBg = (idx) => {
    const dr = data[idx] - bgR;
    const dg = data[idx + 1] - bgG;
    const db = data[idx + 2] - bgB;
    return Math.sqrt(dr * dr * 0.9 + dg * dg * 1.15 + db * db * 0.95);
  };

  // Flood-fill background from top and upper-side borders
  const isBg = new Uint8Array(PROC * PROC);
  const queue = new Int32Array(PROC * PROC);
  let head = 0;
  let tail = 0;

  const trySeed = (x, y) => {
    const p = y * PROC + x;
    if (isBg[p]) return;
    const d = distBg(p * 3);
    if (d <= threshold) {
      isBg[p] = 1;
      queue[tail++] = p;
    }
  };

  for (let x = 0; x < PROC; x++) trySeed(x, 0);
  for (let y = 0; y < Math.round(PROC * 0.86); y++) {
    trySeed(0, y);
    trySeed(PROC - 1, y);
  }

  const dirs = [
    [-1, 0],
    [1, 0],
    [0, -1],
    [0, 1],
  ];
  while (head < tail) {
    const p = queue[head++];
    const x = p % PROC;
    const y = (p - x) / PROC;
    for (const [dx, dy] of dirs) {
      const nx = x + dx;
      const ny = y + dy;
      if (nx < 0 || nx >= PROC || ny < 0 || ny >= PROC) continue;
      const np = ny * PROC + nx;
      if (isBg[np]) continue;
      if (distBg(np * 3) <= threshold) {
        isBg[np] = 1;
        queue[tail++] = np;
      }
    }
  }

  // Downsample 120x120 -> 40x40 grid with foreground ratio + luminance
  const cells = [];
  const fgLums = [];
  const step = PROC / GRID;
  for (let gy = 0; gy < GRID; gy++) {
    for (let gx = 0; gx < GRID; gx++) {
      let fgCount = 0;
      let lumSum = 0;
      let total = 0;
      for (let sy = gy * step; sy < (gy + 1) * step; sy++) {
        for (let sx = gx * step; sx < (gx + 1) * step; sx++) {
          const p = sy * PROC + sx;
          total++;
          if (!isBg[p]) {
            const i = p * 3;
            const lum =
              0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2];
            lumSum += lum;
            fgCount++;
          }
        }
      }
      const isFg = fgCount >= total * 0.55;
      const lum = isFg ? lumSum / fgCount : null;
      if (isFg) fgLums.push(lum);
      cells.push({ gx, gy, isFg, lum });
    }
  }

  fgLums.sort((a, b) => a - b);
  const lo = fgLums[Math.floor(fgLums.length * 0.05)] ?? 10;
  const hi = fgLums[Math.floor(fgLums.length * 0.96)] ?? 240;
  const span = Math.max(1, hi - lo);

  // Assign shade index 0..6 (0 = lightest feature, 6 = darkest feature)
  return cells.map(({ gx, gy, isFg, lum }) => {
    if (!isFg) return { gx, gy, shade: -1 };
    const norm = Math.max(0, Math.min(1, (lum - lo) / span));
    // Gamma curve gently opens midtones (face skin vs eyebrows/eyes/hair)
    const tuned = Math.pow(norm, 0.92);
    const shade = Math.min(6, Math.max(0, Math.round((1 - tuned) * 6)));
    return { gx, gy, shade };
  });
}

// ---------- Streak Computation ----------
function computeStreaks(weeks) {
  const days = [];
  for (const w of weeks || []) {
    for (const d of w) days.push(d);
  }
  days.sort((a, b) => a.date.localeCompare(b.date));

  let longest = 0;
  let longestStart = null;
  let longestEnd = null;
  let run = 0;
  let runStart = null;

  for (const d of days) {
    if (d.count > 0) {
      if (run === 0) runStart = d.date;
      run++;
      if (run > longest) {
        longest = run;
        longestStart = runStart;
        longestEnd = d.date;
      }
    } else {
      run = 0;
      runStart = null;
    }
  }

  // Current streak (allow today to be 0 if yesterday was active)
  let current = 0;
  let currentStart = null;
  let currentEnd = null;
  let idx = days.length - 1;
  if (idx >= 0 && days[idx].count === 0) idx--;
  while (idx >= 0 && days[idx].count > 0) {
    if (current === 0) currentEnd = days[idx].date;
    currentStart = days[idx].date;
    current++;
    idx--;
  }

  const longestDates = new Map();
  if (longest > 0 && longestStart && longestEnd) {
    let order = 0;
    for (const d of days) {
      if (d.date >= longestStart && d.date <= longestEnd) {
        longestDates.set(d.date, order++);
      }
    }
  }

  return {
    days,
    firstDate: days[0]?.date ?? null,
    lastDate: days[days.length - 1]?.date ?? null,
    longest: { count: longest, start: longestStart, end: longestEnd },
    current: { count: current, start: currentStart, end: currentEnd },
    longestDates,
  };
}

// ---------- Sample Data (only used when profile/data/github.json is absent) ----------
function buildSampleData(username) {
  const rng = mulberry32(20261224);
  const end = new Date('2026-12-24T00:00:00Z');
  const start = new Date(end);
  start.setUTCDate(start.getUTCDate() - 364);
  // Align to Sunday start so calendar columns match GitHub's layout
  start.setUTCDate(start.getUTCDate() - start.getUTCDay());

  const weeks = [];
  let week = [];
  let total = 0;
  const cur = new Date(start);
  let dayIdx = 0;
  while (cur <= end) {
    const iso = cur.toISOString().slice(0, 10);
    // Inject an obvious 16-day longest streak in October and a 5-day current streak
    const inLongest = dayIdx >= 286 && dayIdx <= 301;
    const inCurrent = cur.getTime() >= end.getTime() - 4 * 86400000;
    let count = 0;
    if (inLongest) {
      count = 3 + Math.floor(rng() * 7);
    } else if (inCurrent) {
      count = 2 + Math.floor(rng() * 5);
    } else {
      const p = rng();
      if (p > 0.62) count = 1 + Math.floor(rng() * 2);
      if (p > 0.80) count = 3 + Math.floor(rng() * 4);
      if (p > 0.93) count = 7 + Math.floor(rng() * 6);
    }
    const level =
      count === 0 ? 0 : count <= 2 ? 1 : count <= 4 ? 2 : count <= 7 ? 3 : 4;
    total += count;
    week.push({ date: iso, count, level });
    if (week.length === 7) {
      weeks.push(week);
      week = [];
    }
    cur.setUTCDate(cur.getUTCDate() + 1);
    dayIdx++;
  }
  if (week.length) weeks.push(week);

  return {
    source: 'sample',
    username,
    stats: {
      commits: 248,
      commitsLastYear: 248,
      prs: 19,
      issues: 12,
      stars: 14,
      repos: 9,
      followers: 11,
    },
    languages: [
      { name: 'TypeScript', size: 420000, percent: 42 },
      { name: 'Python', size: 270000, percent: 27 },
      { name: 'JavaScript', size: 170000, percent: 17 },
      { name: 'CSS', size: 80000, percent: 8 },
      { name: 'HTML', size: 60000, percent: 6 },
    ],
    calendar: {
      totalContributions: total,
      weeks,
    },
  };
}

// ---------- SVG Shell Helper ----------
function svgDocument({ width, height, title, css, body }) {
  return [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeXml(title)}">`,
    `<title>${escapeXml(title)}</title>`,
    `<style>${css}</style>`,
    body,
    `</svg>`,
  ].join('\n');
}

function cardFrame(w, h, palette, rx = 18) {
  return `<rect x="0.75" y="0.75" width="${fmt(w - 1.5)}" height="${fmt(h - 1.5)}" rx="${rx}" fill="${palette.card}" stroke="${palette.border}" stroke-width="1.5"/>`;
}

function sampleBadge(rightX, y, palette) {
  const bw = 96;
  const bh = 22;
  const x = rightX - bw;
  return [
    `<rect x="${fmt(x)}" y="${fmt(y)}" width="${bw}" height="${bh}" rx="6" fill="${palette.squares[0]}" stroke="${palette.border}" stroke-width="1"/>`,
    `<rect x="${fmt(x + 8)}" y="${fmt(y + 8)}" width="6" height="6" rx="1.5" fill="${palette.squares[3]}"/>`,
    `<text x="${fmt(x + 19)}" y="${fmt(y + 15)}" class="m" font-size="10.5" fill="${palette.muted}">Sample data</text>`,
  ].join('');
}

function baseCss(fontCss, palette) {
  return [
    fontCss,
    `text{font-family:'JBM',monospace;font-weight:400}`,
    `.b{font-weight:700}`,
    `.m{font-weight:400}`,
    `.t{fill:${palette.text}}`,
    `.s{fill:${palette.muted}}`,
    `.origin{transform-box:fill-box;transform-origin:center}`,
    `@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}`,
  ].join('');
}

// ---------- Card 1: Header (1280 x 420) ----------
async function renderHeaderCard(config, palette, theme, fonts, portraitCells) {
  const W = FULL_W;
  const H = 420;
  const dur = 14;
  const dark = theme === 'dark';

  const handle = `@${config.username}`;
  const roleLines = wrapText(config.role, 50, 2);
  const location = config.location;
  const metaRight = 'README.md';

  const regularChars = handle + roleLines.join('') + location + metaRight;
  const boldChars = '';
  const fontCss = await fonts.buildFontFaceCss(regularChars, boldChars);

  // Portrait geometry (40x40 rounded squares on the left)
  const pCols = 40;
  const pStride = 8.8;
  const pSize = 7.2;
  const pOriginX = 35;
  const pOriginY = (H - (pCols * pStride - (pStride - pSize))) / 2;

  // 7-shade mapping:
  // light mode: shade 6 (dark feature) -> darkest ink palette.portrait[6]
  // dark mode: flipped index so bright skin/shirt -> brightest palette.portrait[6], dark hair -> deep palette.portrait[0]
  const pRamp = dark ? [...palette.portrait] : [...palette.portrait];
  const getPortraitColor = (shade) => {
    if (shade < 0) return palette.squares[0];
    return dark ? pRamp[6 - shade] : pRamp[shade];
  };

  // Portrait ripple buckets (0..23)
  const P_BUCKETS = 24;
  const portraitRects = [];
  for (const cell of portraitCells) {
    const x = pOriginX + cell.gx * pStride;
    const y = pOriginY + cell.gy * pStride;
    const bucket = Math.min(
      P_BUCKETS - 1,
      Math.floor(((cell.gx + cell.gy) / (pCols * 2 - 2)) * P_BUCKETS),
    );
    const fillClass = cell.shade < 0 ? 'pe' : `ps${cell.shade}`;
    portraitRects.push(
      `<rect class="p ${fillClass} pb${bucket}" x="${fmt(x)}" y="${fmt(y)}" width="${fmt(pSize)}" height="${fmt(pSize)}" rx="1.6"/>`,
    );
  }

  // Name 5x7 pixel grid on the right
  const bitmap = renderPixelNameBitmap(config.shortName || config.username);
  const padX = Math.max(4, Math.floor((39 - bitmap.width) / 2));
  const nCols = bitmap.width + padX * 2;
  const nRows = 11; // 2 rows top + 7 glyph + 2 rows bottom
  const nAreaX = 446;
  const nAreaW = 796;
  const nStride = Math.min(20, nAreaW / nCols);
  const nGap = Math.max(2.5, nStride * 0.18);
  const nSize = nStride - nGap;
  const gridW = nCols * nStride - nGap;
  const gridH = nRows * nStride - nGap;
  const nOriginX = nAreaX + (nAreaW - gridW) / 2;
  const nOriginY = roleLines.length > 1 ? 66 : 78;

  const rng = mulberry32(424242);
  const nameKeyframes = [];
  const bgKeyframes = [];

  // Bucket columns for compact CSS while keeping smooth left-to-right name reveal & soft shimmer sweep
  const nameRects = [];
  const nameColCount = Math.max(1, nCols - 1);
  const bgBucketSet = new Set();
  const nameColSet = new Set();

  for (let r = 0; r < nRows; r++) {
    for (let c = 0; c < nCols; c++) {
      const gx = c - padX;
      const gy = r - 2;
      const isName =
        gy >= 0 && gy < bitmap.height && gx >= 0 && gx < bitmap.width
          ? bitmap.rows[gy][gx]
          : false;
      const randLevel = Math.floor(Math.pow(rng(), 1.35) * 4) + 1;
      const x = nOriginX + c * nStride;
      const y = nOriginY + r * nStride;

      if (isName) {
        const colBucket = Math.min(18, Math.floor((c / nameColCount) * 18));
        nameColSet.add(colBucket);
        nameRects.push(
          `<rect class="nm nc${colBucket}" x="${fmt(x)}" y="${fmt(y)}" width="${fmt(nSize)}" height="${fmt(nSize)}" rx="${fmt(nSize * 0.22)}"/>`,
        );
      } else {
        const b = Math.min(11, Math.floor(((c * 0.7 + r * 0.9) / (nCols * 0.7 + nRows * 0.9)) * 12));
        bgBucketSet.add(`${randLevel}_${b}`);
        nameRects.push(
          `<rect class="ng ng${randLevel}_${b}" x="${fmt(x)}" y="${fmt(y)}" width="${fmt(nSize)}" height="${fmt(nSize)}" rx="${fmt(nSize * 0.22)}"/>`,
        );
      }
    }
  }

  // Portrait keyframes (build 0%->20%, hold 20%->89%, clear 89%->96%)
  const pCss = [];
  pCss.push(`.pe{fill:${palette.squares[0]}}`);
  for (let s = 0; s <= 6; s++) {
    pCss.push(`.ps${s}{fill:${getPortraitColor(s)}}`);
  }
  pCss.push(`.p{transform-box:fill-box;transform-origin:center;animation-duration:${dur}s;animation-iteration-count:infinite;animation-timing-function:cubic-bezier(0.22,1,0.36,1)}`);
  for (let b = 0; b < P_BUCKETS; b++) {
    const t0 = 0.5 + (b / (P_BUCKETS - 1)) * 12;
    const t1 = t0 + 4.5;
    const c0 = 88.5 + (b / (P_BUCKETS - 1)) * 5.2;
    const c1 = c0 + 2.5;
    pCss.push(
      `@keyframes pk${b}{0%,${fmt(t0)}%{opacity:0;transform:scale(0.3)}${fmt(t1)}%,${fmt(c0)}%{opacity:1;transform:scale(1)}${fmt(c1)}%,100%{opacity:0;transform:scale(0.3)}}.pb${b}{animation-name:pk${b}}`,
    );
  }

  // Name tile keyframes: starts as bright random graph, lights up left->right, soft light sweep across hold, clears
  const nameIdle = dark ? palette.squares[3] : palette.squares[3];
  const namePeak = dark ? '#FFD2D0' : '#FF6C66';
  const nameDeep = dark ? palette.squares[4] : palette.squares[4];

  nameKeyframes.push(
    `.nm{fill:${nameIdle};transform-box:fill-box;transform-origin:center;animation-duration:${dur}s;animation-iteration-count:infinite;animation-timing-function:ease-in-out}`,
  );
  for (const col of nameColSet) {
    const frac = col / 18;
    const popIn0 = 1 + frac * 4;
    const popIn1 = popIn0 + 2.8;
    const lit0 = 12 + frac * 9;
    const lit1 = lit0 + 3.5;
    // Soft light sweep 1 & 2
    const sw1a = 33 + frac * 11;
    const sw1m = sw1a + 2.8;
    const sw1b = sw1m + 3.5;
    const sw2a = 60 + frac * 11;
    const sw2m = sw2a + 2.8;
    const sw2b = sw2m + 3.5;
    const clr0 = 89 + frac * 5;
    const clr1 = clr0 + 2.5;
    const rndColor = palette.squares[1 + (col % 3)];
    nameKeyframes.push(
      `@keyframes nk${col}{` +
        `0%,${fmt(popIn0)}%{opacity:0;transform:scale(0.35);fill:${rndColor}}` +
        `${fmt(popIn1)}%,${fmt(lit0)}%{opacity:1;transform:scale(1);fill:${rndColor}}` +
        `${fmt(lit1)}%,${fmt(sw1a)}%{opacity:1;transform:scale(1.03);fill:${nameIdle}}` +
        `${fmt(sw1m)}%{opacity:1;transform:scale(1.06);fill:${namePeak}}` +
        `${fmt(sw1b)}%,${fmt(sw2a)}%{opacity:1;transform:scale(1);fill:${nameIdle}}` +
        `${fmt(sw2m)}%{opacity:1;transform:scale(1.06);fill:${namePeak}}` +
        `${fmt(sw2b)}%,${fmt(clr0)}%{opacity:1;transform:scale(1);fill:${nameDeep}}` +
        `${fmt(clr1)}%,100%{opacity:0;transform:scale(0.35);fill:${nameIdle}}` +
        `}.nc${col}{animation-name:nk${col}}`,
    );
  }

  // Non-name background squares: pop in as random graph, fade quietly back to empty square[0]
  bgKeyframes.push(
    `.ng{fill:${palette.squares[0]};transform-box:fill-box;transform-origin:center;animation-duration:${dur}s;animation-iteration-count:infinite;animation-timing-function:ease-in-out}`,
  );
  for (const key of bgBucketSet) {
    const [lvlStr, bStr] = key.split('_');
    const lvl = Number(lvlStr);
    const b = Number(bStr);
    const frac = b / 11;
    const pop0 = 0.5 + frac * 4.5;
    const pop1 = pop0 + 2.8;
    const dim0 = 11 + frac * 9;
    const dim1 = dim0 + 4.5;
    const clr0 = 88.5 + frac * 4.8;
    const clr1 = clr0 + 2.5;
    bgKeyframes.push(
      `@keyframes bk${key}{` +
        `0%,${fmt(pop0)}%{opacity:0;transform:scale(0.35);fill:${palette.squares[lvl]}}` +
        `${fmt(pop1)}%,${fmt(dim0)}%{opacity:1;transform:scale(1);fill:${palette.squares[lvl]}}` +
        `${fmt(dim1)}%,${fmt(clr0)}%{opacity:0.75;transform:scale(1);fill:${palette.squares[0]}}` +
        `${fmt(clr1)}%,100%{opacity:0;transform:scale(0.35);fill:${palette.squares[0]}}` +
        `}.ng${key}{animation-name:bk${key}}`,
    );
  }

  const textAnimCss =
    `@keyframes tfade{0%,16%{opacity:0;transform:translateY(6px)}24%,89%{opacity:1;transform:translateY(0)}94%,100%{opacity:0;transform:translateY(-4px)}}` +
    `.tf{animation:tfade ${dur}s ease-in-out infinite}`;

  const css = [
    baseCss(fontCss, palette),
    pCss.join(''),
    nameKeyframes.join(''),
    bgKeyframes.join(''),
    textAnimCss,
  ].join('');

  const roleYBase = roleLines.length > 1 ? 316 : 330;
  const roleSvg = roleLines
    .map(
      (ln, idx) =>
        `<text x="${nAreaX}" y="${roleYBase + idx * 24}" class="m t tf" font-size="16.5">${escapeXml(ln)}</text>`,
    )
    .join('');

  const locY = roleYBase + roleLines.length * 24 + 14;
  const pinSvg = `<rect x="${nAreaX}" y="${locY - 11}" width="10" height="10" rx="2.5" fill="${palette.squares[3]}" class="tf"/><rect x="${nAreaX + 3}" y="${locY - 8}" width="4" height="4" rx="1" fill="${palette.card}" class="tf"/>`;

  const body = [
    cardFrame(W, H, palette),
    // Subtle vertical pixel divider between portrait and name
    `<line x1="416" y1="36" x2="416" y2="${H - 36}" stroke="${palette.border}" stroke-width="1.25" stroke-dasharray="4 6"/>`,
    portraitRects.join(''),
    // Top meta row inside right column
    `<rect x="${nAreaX}" y="38" width="8" height="8" rx="2" fill="${palette.squares[3]}" class="tf"/>`,
    `<text x="${nAreaX + 16}" y="46.5" class="m s tf" font-size="13">${escapeXml(handle)}</text>`,
    `<text x="${nAreaX + nAreaW}" y="46.5" class="m s tf" font-size="12" text-anchor="end">${escapeXml(metaRight)}</text>`,
    // Pixel name grid
    nameRects.join(''),
    // Role + location
    roleSvg,
    pinSvg,
    `<text x="${nAreaX + 18}" y="${locY}" class="m s tf" font-size="13.5">${escapeXml(location)}</text>`,
  ].join('\n');

  return svgDocument({
    width: W,
    height: H,
    title: `${config.shortName} — ${config.role} (${config.location})`,
    css,
    body,
  });
}

// ---------- Card 2: About (git log --graph) ----------
async function renderAboutCard(config, palette, _theme, fonts) {
  const W = FULL_W;
  const commits = config.about || [];
  const rowH = 52;
  const startY = 96;
  const H = Math.max(240, startY + commits.length * rowH + 22);
  const dur = 12;

  const entries = commits.map((c, idx) => ({
    ...c,
    hash: shortHash(`${c.date}:${c.message}`),
    isHead: idx === 0,
    dateLabel: c.date,
  }));

  const headerLeft = 'git log --graph --oneline';
  const headerRight = `${entries.length} commits`;
  const headTag = '(HEAD -> main)';

  const regularChars =
    headerLeft +
    headerRight +
    entries.map((e) => e.hash + e.message + e.dateLabel).join('');
  const boldChars = headTag;
  const fontCss = await fonts.buildFontFaceCss(regularChars, boldChars);

  const rowCss = [];
  const rowsSvg = [];
  const nodeX = 52;

  entries.forEach((e, idx) => {
    const cy = startY + idx * rowH + 14;
    const t0 = 4 + idx * 4.5;
    const t1 = t0 + 4;
    const c0 = 88.5 + idx * 1.1;
    const c1 = Math.min(98, c0 + 2.5);

    rowCss.push(
      `@keyframes gl${idx}{0%,${fmt(t0)}%{opacity:0;transform:translateX(-10px)}${fmt(t1)}%,${fmt(c0)}%{opacity:1;transform:translateX(0)}${fmt(c1)}%,100%{opacity:0;transform:translateX(-8px)}}.gl${idx}{animation:gl${idx} ${dur}s cubic-bezier(0.22,1,0.36,1) infinite}`,
    );

    // Branch vertical segment connecting to next commit
    if (idx < entries.length - 1) {
      const segY = cy + 9;
      const segH = rowH - 18;
      const lt0 = t0 + 1.5;
      const lt1 = lt0 + 4;
      rowCss.push(
        `@keyframes br${idx}{0%,${fmt(lt0)}%{transform:scaleY(0);opacity:0}${fmt(lt1)}%,${fmt(c0)}%{transform:scaleY(1);opacity:1}${fmt(c1)}%,100%{transform:scaleY(0);opacity:0}}` +
          `.br${idx}{transform-box:fill-box;transform-origin:top center;animation:br${idx} ${dur}s ease-out infinite}`,
      );
      rowsSvg.push(
        `<rect x="${nodeX - 1.5}" y="${segY}" width="3" height="${segH}" rx="1.5" fill="${palette.squares[2]}" class="br${idx}"/>`,
      );
    }

    const nodeColor = e.isHead ? palette.squares[3] : palette.squares[2];
    const nodeRing = e.isHead
      ? `<rect x="${nodeX - 10}" y="${cy - 10}" width="20" height="20" rx="5" fill="${palette.squares[0]}" stroke="${palette.squares[3]}" stroke-width="1.5" class="gl${idx}"/>`
      : '';
    const nodeSq = `<rect x="${nodeX - 5.5}" y="${cy - 5.5}" width="11" height="11" rx="2.5" fill="${nodeColor}" class="gl${idx}"/>`;

    const hashX = 88;
    const afterHashX = hashX + 74;
    const msgX = e.isHead ? afterHashX + 122 : afterHashX;
    const msgMaxChars = e.isHead ? 68 : 82;
    const msgText = truncateText(e.message, msgMaxChars);

    rowsSvg.push(
      nodeRing,
      nodeSq,
      `<text x="${hashX}" y="${cy + 5}" class="m gl${idx}" font-size="13.5" fill="${palette.squares[3]}">${escapeXml(e.hash)}</text>`,
      e.isHead
        ? `<text x="${afterHashX}" y="${cy + 5}" class="b gl${idx}" font-size="12.5" fill="${palette.squares[4]}">${escapeXml(headTag)}</text>`
        : '',
      `<text x="${msgX}" y="${cy + 5}" class="m t gl${idx}" font-size="14">${escapeXml(msgText)}</text>`,
      `<text x="${W - 38}" y="${cy + 5}" class="m s gl${idx}" font-size="12.5" text-anchor="end">${escapeXml(e.dateLabel)}</text>`,
    );
  });

  // Subtle decorative progress dots in card header
  const css = [baseCss(fontCss, palette), rowCss.join('')].join('');

  const body = [
    cardFrame(W, H, palette),
    // Header chrome
    `<rect x="36" y="31" width="10" height="10" rx="2.5" fill="${palette.squares[3]}"/>`,
    `<text x="56" y="40.5" class="m t" font-size="14">${escapeXml(headerLeft)}</text>`,
    `<text x="${W - 38}" y="40.5" class="m s" font-size="12.5" text-anchor="end">${escapeXml(headerRight)}</text>`,
    `<line x1="34" y1="60" x2="${W - 34}" y2="60" stroke="${palette.border}" stroke-width="1.25"/>`,
    rowsSvg.join('\n'),
  ].join('\n');

  return svgDocument({
    width: W,
    height: H,
    title: `About ${config.shortName} — git log`,
    css,
    body,
  });
}

// ---------- Card 3: Stack (8 square tiles per row, flip in) ----------
async function renderStackCard(config, palette, _theme, fonts) {
  const W = FULL_W;
  const tools = config.stack || [];
  const cols = 8;
  const rows = Math.max(1, Math.ceil(tools.length / cols));
  const padX = 34;
  const gap = 14;
  const tileSize = Math.floor((W - padX * 2 - gap * (cols - 1)) / cols); // 139
  const gridW = cols * tileSize + (cols - 1) * gap;
  const startX = (W - gridW) / 2;
  const startY = 74;
  const H = startY + rows * tileSize + (rows - 1) * gap + 34;
  const dur = 12;

  const heading = 'STACK';
  const countLabel = `${tools.length} tools`;
  const regularChars = tools.map((t) => truncateText(t.name, 12)).join('') + countLabel;
  const boldChars = heading;
  const fontCss = await fonts.buildFontFaceCss(regularChars, boldChars);

  const tilesCss = [];
  const tilesSvg = [];

  tools.forEach((tool, idx) => {
    const r = Math.floor(idx / cols);
    const c = idx % cols;
    const x = startX + c * (tileSize + gap);
    const y = startY + r * (tileSize + gap);
    const label = truncateText(tool.name, 12);

    const t0 = 1.5 + idx * 1.15;
    const t1 = t0 + 4.2;
    const c0 = 88.5 + idx * 0.35;
    const c1 = Math.min(98.5, c0 + 2.8);

    tilesCss.push(
      `@keyframes fl${idx}{` +
        `0%,${fmt(t0)}%{opacity:0;transform:scaleX(0.05)}` +
        `${fmt(t0 + 1.8)}%{opacity:0.9;transform:scaleX(1.04)}` +
        `${fmt(t1)}%,${fmt(c0)}%{opacity:1;transform:scaleX(1)}` +
        `${fmt(c1)}%,100%{opacity:0;transform:scaleX(0.05)}` +
        `}.fl${idx}{transform-box:fill-box;transform-origin:center;animation:fl${idx} ${dur}s cubic-bezier(0.22,1,0.36,1) infinite}`,
    );

    const iconSize = 40;
    const ix = x + (tileSize - iconSize) / 2;
    const iy = y + 32;
    const accentDotColor =
      idx % 4 === 0
        ? palette.squares[3]
        : idx % 2 === 0
          ? palette.squares[2]
          : palette.squares[1];

    tilesSvg.push(
      `<g class="fl${idx}">` +
        `<rect x="${x}" y="${y}" width="${tileSize}" height="${tileSize}" rx="12" fill="${palette.squares[0]}" stroke="${palette.border}" stroke-width="1.25"/>` +
        `<rect x="${x + 12}" y="${y + 12}" width="6" height="6" rx="1.5" fill="${accentDotColor}"/>` +
        renderIconMarkup(tool.icon, ix, iy, iconSize, palette.text) +
        `<text x="${fmt(x + tileSize / 2)}" y="${y + tileSize - 24}" class="m t" font-size="13" text-anchor="middle">${escapeXml(label)}</text>` +
        `</g>`,
    );
  });

  const css = [baseCss(fontCss, palette), tilesCss.join('')].join('');
  const body = [
    cardFrame(W, H, palette),
    `<rect x="34" y="29" width="12" height="12" rx="3" fill="${palette.squares[3]}"/>`,
    `<text x="56" y="40" class="b t" font-size="16" letter-spacing="1">${heading}</text>`,
    `<text x="${W - 34}" y="40" class="m s" font-size="12.5" text-anchor="end">${escapeXml(countLabel)}</text>`,
    `<line x1="34" y1="54" x2="${W - 34}" y2="54" stroke="${palette.border}" stroke-width="1.25"/>`,
    tilesSvg.join('\n'),
  ].join('\n');

  return svgDocument({
    width: W,
    height: H,
    title: `Tech stack — ${tools.map((t) => t.name).join(', ')}`,
    css,
    body,
  });
}

// ---------- Card 4: Stats (630 x 380, half width, log-scale block towers) ----------
async function renderStatsCard(data, isSample, palette, _theme, fonts) {
  const W = HALF_W;
  const H = 380;
  const dur = 11;
  const stats = data.stats;

  const metrics = [
    { label: 'Commits', value: stats.commits ?? 0 },
    { label: 'PRs', value: stats.prs ?? 0 },
    { label: 'Issues', value: stats.issues ?? 0 },
    { label: 'Stars', value: stats.stars ?? 0 },
    { label: 'Repos', value: stats.repos ?? 0 },
  ];

  const MAX_BLOCKS = 12;
  const maxRef = Math.max(10, ...metrics.map((m) => m.value));
  const towers = metrics.map((m) => ({
    ...m,
    displayValue: m.value.toLocaleString('en-US'),
    blocks:
      m.value <= 0
        ? 0
        : Math.min(
            MAX_BLOCKS,
            Math.max(
              1,
              Math.round(
                (MAX_BLOCKS * Math.log10(m.value + 1)) /
                  Math.log10(maxRef + 1),
              ),
            ),
          ),
  }));

  const heading = 'STATS';
  const footerText = `log scale · ${stats.followers ?? 0} followers`;
  const regularChars =
    metrics.map((m) => m.label).join('') +
    footerText +
    (isSample ? 'Sample data' : '');
  const boldChars = heading + towers.map((t) => t.displayValue).join('');
  const fontCss = await fonts.buildFontFaceCss(regularChars, boldChars);

  const blockW = 54;
  const blockH = 12;
  const blockGap = 4.5;
  const slotStep = blockH + blockGap;
  const baseBottomY = 304;
  const colStep = (W - 76) / towers.length;

  const cssRules = [];
  const towerSvgs = [];

  towers.forEach((tower, colIdx) => {
    const cx = 38 + colStep * colIdx + colStep / 2;
    const bx = cx - blockW / 2;

    // Ghost background slots
    for (let b = 0; b < MAX_BLOCKS; b++) {
      const by = baseBottomY - (b + 1) * slotStep + blockGap;
      towerSvgs.push(
        `<rect x="${fmt(bx)}" y="${fmt(by)}" width="${blockW}" height="${blockH}" rx="3" fill="${palette.squares[0]}" opacity="0.55"/>`,
      );
    }

    // Active dropping blocks
    for (let b = 0; b < tower.blocks; b++) {
      const by = baseBottomY - (b + 1) * slotStep + blockGap;
      const shadeIdx =
        tower.blocks === 1
          ? 3
          : Math.min(
              4,
              1 + Math.floor((b / Math.max(1, tower.blocks - 1)) * 3.4),
            );
      const t0 = 1.5 + colIdx * 1.4 + b * 0.9;
      const t1 = t0 + 3.2;
      const c0 = 88.5 + colIdx * 0.8 + b * 0.15;
      const c1 = Math.min(98.5, c0 + 2.5);
      const cls = `sb_${colIdx}_${b}`;
      cssRules.push(
        `@keyframes ${cls}{` +
          `0%,${fmt(t0)}%{opacity:0;transform:translateY(-28px)}` +
          `${fmt(t0 + 2)}%{opacity:1;transform:translateY(2px)}` +
          `${fmt(t1)}%,${fmt(c0)}%{opacity:1;transform:translateY(0)}` +
          `${fmt(c1)}%,100%{opacity:0;transform:translateY(10px)}` +
          `}.${cls}{animation:${cls} ${dur}s cubic-bezier(0.22,1,0.36,1) infinite}`,
      );
      towerSvgs.push(
        `<rect class="${cls}" x="${fmt(bx)}" y="${fmt(by)}" width="${blockW}" height="${blockH}" rx="3" fill="${palette.squares[shadeIdx]}"/>`,
      );
    }

    // Value label on top of tower
    const topY = baseBottomY - tower.blocks * slotStep - 10;
    const nt0 = 2.5 + colIdx * 1.4 + tower.blocks * 0.9;
    const nt1 = nt0 + 3.2;
    const nc0 = 88.5 + colIdx * 0.8;
    const nc1 = Math.min(98.5, nc0 + 2.5);
    cssRules.push(
      `@keyframes nv${colIdx}{0%,${fmt(nt0)}%{opacity:0;transform:translateY(-6px)}${fmt(nt1)}%,${fmt(nc0)}%{opacity:1;transform:translateY(0)}${fmt(nc1)}%,100%{opacity:0;transform:translateY(0)}}.nv${colIdx}{animation:nv${colIdx} ${dur}s ease-out infinite}`,
    );

    towerSvgs.push(
      `<text x="${fmt(cx)}" y="${fmt(topY)}" class="b t nv${colIdx}" font-size="16.5" text-anchor="middle">${escapeXml(tower.displayValue)}</text>`,
      `<text x="${fmt(cx)}" y="${baseBottomY + 24}" class="m s" font-size="12.5" text-anchor="middle">${escapeXml(tower.label)}</text>`,
    );
  });

  const css = [baseCss(fontCss, palette), cssRules.join('')].join('');
  const body = [
    cardFrame(W, H, palette),
    `<rect x="28" y="28" width="12" height="12" rx="3" fill="${palette.squares[3]}"/>`,
    `<text x="50" y="39" class="b t" font-size="16" letter-spacing="1">${heading}</text>`,
    isSample ? sampleBadge(W - 26, 22, palette) : '',
    `<line x1="28" y1="54" x2="${W - 28}" y2="54" stroke="${palette.border}" stroke-width="1.25"/>`,
    towerSvgs.join('\n'),
    `<line x1="38" y1="${baseBottomY + 4}" x2="${W - 38}" y2="${baseBottomY + 4}" stroke="${palette.border}" stroke-width="1.5"/>`,
    `<text x="28" y="${H - 20}" class="m s" font-size="11.5">${escapeXml(footerText)}</text>`,
  ].join('\n');

  return svgDocument({
    width: W,
    height: H,
    title: `GitHub stats${isSample ? ' (sample data)' : ''} — ${towers.map((t) => `${t.label}: ${t.displayValue}`).join(', ')}`,
    css,
    body,
  });
}

// ---------- Card 5: Languages (630 x 380, half width, 10x10 1% grid) ----------
function allocateHundred(langs) {
  const valid = (langs || []).filter((l) => l.size > 0 || l.percent > 0);
  if (valid.length === 0) return [];
  const top = valid.slice(0, 5);
  const rest = valid.slice(5);
  const combined = [...top];
  if (rest.length > 0) {
    const restPct = rest.reduce((s, l) => s + (l.percent || 0), 0);
    if (restPct > 0.2) {
      combined.push({ name: 'Other', percent: restPct });
    }
  }
  const sum = combined.reduce((s, l) => s + (l.percent || 0), 0) || 1;
  const normalized = combined.map((l) => ({
    ...l,
    pct: ((l.percent || 0) / sum) * 100,
  }));
  const floors = normalized.map((l) => Math.floor(l.pct));
  let remainder = 100 - floors.reduce((s, n) => s + n, 0);
  const order = normalized
    .map((l, i) => ({ i, frac: l.pct - floors[i] }))
    .sort((a, b) => b.frac - a.frac);
  for (let k = 0; k < order.length && remainder > 0; k++) {
    floors[order[k].i]++;
    remainder--;
  }
  return normalized.map((l, i) => ({
    name: l.name,
    pct: l.pct,
    cells: floors[i],
  }));
}

async function renderLanguagesCard(data, isSample, palette, _theme, fonts) {
  const W = HALF_W;
  const H = 380;
  const dur = 12;

  const alloc = allocateHundred(data.languages);
  const langColors = palette.languages;

  const cellAssignments = [];
  alloc.forEach((item, idx) => {
    for (let k = 0; k < item.cells; k++) {
      cellAssignments.push({ colorIdx: idx % langColors.length, groupIdx: idx });
    }
  });
  while (cellAssignments.length < 100) {
    cellAssignments.push({ colorIdx: -1, groupIdx: -1 });
  }

  const heading = 'LANGUAGES';
  const footerText = '1 square = 1%';
  const pctLabels = alloc.map((a) => `${a.cells}%`);
  const nameLabels = alloc.map((a) => truncateText(a.name, 13));

  const regularChars =
    nameLabels.join('') + footerText + (isSample ? 'Sample data' : '');
  const boldChars = heading + pctLabels.join('');
  const fontCss = await fonts.buildFontFaceCss(regularChars, boldChars);

  const sq = 22;
  const gap = 3.5;
  const step = sq + gap;
  const gridX = 32;
  const gridY = 82;

  // Bucket 100 cells into 25 smooth wave steps
  const BUCKETS = 25;
  const cssRules = [];
  for (let b = 0; b < BUCKETS; b++) {
    const t0 = 1 + (b / (BUCKETS - 1)) * 18;
    const t1 = t0 + 3.2;
    const c0 = 88.5 + (b / (BUCKETS - 1)) * 5.2;
    const c1 = Math.min(98.5, c0 + 2.4);
    cssRules.push(
      `@keyframes lq${b}{0%,${fmt(t0)}%{opacity:0;transform:scale(0.25)}${fmt(t1)}%,${fmt(c0)}%{opacity:1;transform:scale(1)}${fmt(c1)}%,100%{opacity:0;transform:scale(0.25)}}.lq${b}{transform-box:fill-box;transform-origin:center;animation:lq${b} ${dur}s cubic-bezier(0.22,1,0.36,1) infinite}`,
    );
  }

  const gridRects = [];
  for (let i = 0; i < 100; i++) {
    const r = Math.floor(i / 10);
    const c = i % 10;
    const x = gridX + c * step;
    const y = gridY + r * step;
    const assign = cellAssignments[i];
    const fill =
      assign.colorIdx < 0 ? palette.squares[0] : langColors[assign.colorIdx];
    const b = Math.min(BUCKETS - 1, Math.floor((i / 99) * BUCKETS));
    gridRects.push(
      `<rect class="lq${b}" x="${fmt(x)}" y="${fmt(y)}" width="${sq}" height="${sq}" rx="4" fill="${fill}"/>`,
    );
  }

  // Legend right side
  const legX = 322;
  const legRowH = 38;
  const legStartY = 98 + Math.max(0, (6 - alloc.length) * 14);
  const legSvg = alloc
    .map((item, idx) => {
      const y = legStartY + idx * legRowH;
      const color = langColors[idx % langColors.length];
      const t0 = 4 + idx * 2.5;
      const t1 = t0 + 3.5;
      cssRules.push(
        `@keyframes ll${idx}{0%,${fmt(t0)}%{opacity:0;transform:translateX(6px)}${fmt(t1)}%,89%{opacity:1;transform:translateX(0)}94%,100%{opacity:0;transform:translateX(0)}}.ll${idx}{animation:ll${idx} ${dur}s ease-out infinite}`,
      );
      return (
        `<g class="ll${idx}">` +
        `<rect x="${legX}" y="${y - 12}" width="15" height="15" rx="3.5" fill="${color}"/>` +
        `<text x="${legX + 26}" y="${y}" class="m t" font-size="14">${escapeXml(nameLabels[idx])}</text>` +
        `<text x="${W - 32}" y="${y}" class="b t" font-size="14" text-anchor="end">${escapeXml(pctLabels[idx])}</text>` +
        `<line x1="${legX}" y1="${y + 13}" x2="${W - 32}" y2="${y + 13}" stroke="${palette.border}" stroke-width="0.9"/>` +
        `</g>`
      );
    })
    .join('\n');

  const css = [baseCss(fontCss, palette), cssRules.join('')].join('');
  const body = [
    cardFrame(W, H, palette),
    `<rect x="28" y="28" width="12" height="12" rx="3" fill="${palette.squares[3]}"/>`,
    `<text x="50" y="39" class="b t" font-size="16" letter-spacing="1">${heading}</text>`,
    isSample ? sampleBadge(W - 26, 22, palette) : '',
    `<line x1="28" y1="54" x2="${W - 28}" y2="54" stroke="${palette.border}" stroke-width="1.25"/>`,
    gridRects.join(''),
    legSvg,
    `<text x="32" y="${H - 20}" class="m s" font-size="11.5">${escapeXml(footerText)}</text>`,
  ].join('\n');

  return svgDocument({
    width: W,
    height: H,
    title: `Languages${isSample ? ' (sample data)' : ''} — ${alloc.map((a) => `${a.name} ${a.cells}%`).join(', ')}`,
    css,
    body,
  });
}

// ---------- Card 6: Streak (1280 x 300, full year graph + longest streak highlight) ----------
async function renderStreakCard(data, isSample, palette, theme, fonts) {
  const W = FULL_W;
  const H = 300;
  const dur = 14;
  const dark = theme === 'dark';

  const weeks = data.calendar?.weeks || [];
  const totalContrib = data.calendar?.totalContributions ?? 0;
  const streak = computeStreaks(weeks);

  const heading = 'STREAK & CONTRIBUTIONS';
  const totalVal = totalContrib.toLocaleString('en-US');
  const currentVal = `${streak.current.count} ${streak.current.count === 1 ? 'day' : 'days'}`;
  const longestVal = `${streak.longest.count} ${streak.longest.count === 1 ? 'day' : 'days'}`;

  const totalRange =
    streak.firstDate && streak.lastDate
      ? `${formatShortDate(streak.firstDate)} – ${formatShortDate(streak.lastDate)}`
      : '';
  const currentRange =
    streak.current.count > 0
      ? `${formatMonthDay(streak.current.start)} – ${formatMonthDay(streak.current.end)}`
      : 'No active streak';
  const longestRange =
    streak.longest.count > 0
      ? `${formatMonthDay(streak.longest.start)} – ${formatMonthDay(streak.longest.end)}`
      : '—';

  const MONTHS = [
    'Jan',
    'Feb',
    'Mar',
    'Apr',
    'May',
    'Jun',
    'Jul',
    'Aug',
    'Sep',
    'Oct',
    'Nov',
    'Dec',
  ];

  // Collect month header markers
  const monthMarkers = [];
  let prevMonth = -1;
  weeks.forEach((week, wi) => {
    const first = week[0];
    if (!first) return;
    const m = Number(first.date.slice(5, 7)) - 1;
    if (m !== prevMonth && wi < weeks.length - 1) {
      monthMarkers.push({ wi, label: MONTHS[m] });
      prevMonth = m;
    }
  });

  const dayLabels = ['Mon', 'Wed', 'Fri'];
  const kpiLabels = ['Total contributions', 'Current streak', 'Longest streak'];
  const legendLabels = ['Less', 'More', 'Longest streak highlighted'];

  const regularChars =
    monthMarkers.map((m) => m.label).join('') +
    dayLabels.join('') +
    kpiLabels.join('') +
    totalRange +
    currentRange +
    longestRange +
    legendLabels.join('') +
    (isSample ? 'Sample data' : '');
  const boldChars = heading + totalVal + currentVal + longestVal;
  const fontCss = await fonts.buildFontFaceCss(regularChars, boldChars);

  const sq = 12.2;
  const gap = 3;
  const step = sq + gap;
  const gridX = 68;
  const gridY = 104;

  const colCount = Math.max(1, weeks.length);
  const cssRules = [];
  const COL_BUCKETS = 20;
  for (let b = 0; b < COL_BUCKETS; b++) {
    const t0 = 0.5 + (b / (COL_BUCKETS - 1)) * 11;
    const t1 = t0 + 3.2;
    const c0 = 88.5 + (b / (COL_BUCKETS - 1)) * 5.2;
    const c1 = Math.min(98.5, c0 + 2.4);
    cssRules.push(
      `@keyframes wk${b}{0%,${fmt(t0)}%{opacity:0;transform:scale(0.3)}${fmt(t1)}%,${fmt(c0)}%{opacity:1;transform:scale(1)}${fmt(c1)}%,100%{opacity:0;transform:scale(0.3)}}.wk${b}{transform-box:fill-box;transform-origin:center;animation:wk${b} ${dur}s cubic-bezier(0.22,1,0.36,1) infinite}`,
    );
  }

  // Highlight ring stroke for longest streak
  const streakStroke = dark ? '#FFF4EE' : '#1E0B0C';
  const streakPeakFill = dark ? '#FFD2D0' : '#E1141A';

  const longestCount = Math.max(1, streak.longest.count);
  const longestSteps = new Set();
  const rectSvgs = [];

  weeks.forEach((week, wi) => {
    week.forEach((day, di) => {
      const x = gridX + wi * step;
      const y = gridY + di * step;
      const b = Math.min(COL_BUCKETS - 1, Math.floor((wi / (colCount - 1 || 1)) * COL_BUCKETS));
      const baseFill = palette.squares[day.level] ?? palette.squares[0];
      const streakOrder = streak.longestDates.get(day.date);

      if (streakOrder !== undefined) {
        const sBucket = Math.min(
          24,
          Math.floor((streakOrder / Math.max(1, longestCount - 1)) * 24),
        );
        longestSteps.add(sBucket);
        rectSvgs.push(
          `<rect class="wk${b}" x="${fmt(x)}" y="${fmt(y)}" width="${sq}" height="${sq}" rx="2.6" fill="${baseFill}"/>`,
          `<rect class="ls${sBucket}" x="${fmt(x - 0.6)}" y="${fmt(y - 0.6)}" width="${fmt(sq + 1.2)}" height="${fmt(sq + 1.2)}" rx="3" fill="${palette.squares[4]}" stroke="${streakStroke}" stroke-width="1.35"/>`,
        );
      } else {
        rectSvgs.push(
          `<rect class="wk${b}" x="${fmt(x)}" y="${fmt(y)}" width="${sq}" height="${sq}" rx="2.6" fill="${baseFill}"/>`,
        );
      }
    });
  });

  // Longest streak lights up one day at a time AFTER the year graph finishes popping in
  for (const sb of longestSteps) {
    const t0 = 16 + (sb / 24) * 16;
    const tPeak = t0 + 1.8;
    const tSettle = tPeak + 2.2;
    const c0 = 89 + (sb / 24) * 3.5;
    const c1 = Math.min(98.5, c0 + 2.4);
    cssRules.push(
      `@keyframes lsk${sb}{` +
        `0%,${fmt(t0)}%{opacity:0;transform:scale(0.4);fill:${palette.squares[4]}}` +
        `${fmt(tPeak)}%{opacity:1;transform:scale(1.22);fill:${streakPeakFill}}` +
        `${fmt(tSettle)}%,${fmt(c0)}%{opacity:1;transform:scale(1);fill:${palette.squares[4]}}` +
        `${fmt(c1)}%,100%{opacity:0;transform:scale(0.4);fill:${palette.squares[4]}}` +
        `}.ls${sb}{transform-box:fill-box;transform-origin:center;animation:lsk${sb} ${dur}s cubic-bezier(0.22,1,0.36,1) infinite}`,
    );
  }

  // Month & day labels (drop leading partial-month stub if next month starts within 3 weeks)
  const trimmedMonths =
    monthMarkers.length > 1 && monthMarkers[1].wi - monthMarkers[0].wi < 3
      ? monthMarkers.slice(1)
      : monthMarkers;
  const monthSvg = trimmedMonths
    .filter((m, idx, arr) => idx === 0 || m.wi - arr[idx - 1].wi >= 3)
    .map(
      (m) =>
        `<text x="${fmt(gridX + m.wi * step)}" y="${gridY - 10}" class="m s" font-size="11">${m.label}</text>`,
    )
    .join('');

  const daySvg = [1, 3, 5]
    .map(
      (row, idx) =>
        `<text x="${gridX - 10}" y="${fmt(gridY + row * step + 10)}" class="m s" font-size="10.5" text-anchor="end">${dayLabels[idx]}</text>`,
    )
    .join('');

  // Legend underneath graph
  const legY = gridY + 7 * step + 22;
  const legendSwatches = [0, 1, 2, 3, 4]
    .map(
      (lvl, i) =>
        `<rect x="${gridX + 38 + i * 16}" y="${legY - 10}" width="11.5" height="11.5" rx="2.5" fill="${palette.squares[lvl]}"/>`,
    )
    .join('');

  // Right KPI panel
  const kpiX = 918;
  const kpis = [
    { label: 'Total contributions', value: totalVal, range: totalRange, accent: false },
    { label: 'Current streak', value: currentVal, range: currentRange, accent: false },
    { label: 'Longest streak', value: longestVal, range: longestRange, accent: true },
  ];
  const kpiSvg = kpis
    .map((k, idx) => {
      const y = 96 + idx * 66;
      const t0 = 6 + idx * 3;
      const t1 = t0 + 4;
      cssRules.push(
        `@keyframes kp${idx}{0%,${fmt(t0)}%{opacity:0;transform:translateX(8px)}${fmt(t1)}%,89%{opacity:1;transform:translateX(0)}94%,100%{opacity:0;transform:translateX(0)}}.kp${idx}{animation:kp${idx} ${dur}s ease-out infinite}`,
      );
      return (
        `<g class="kp${idx}">` +
        `<text x="${kpiX}" y="${y}" class="m s" font-size="11.5">${escapeXml(k.label)}</text>` +
        `<text x="${kpiX}" y="${y + 26}" class="b" font-size="24" fill="${k.accent ? palette.squares[3] : palette.text}">${escapeXml(k.value)}</text>` +
        `<text x="${W - 32}" y="${y + 24}" class="m s" font-size="10.5" text-anchor="end">${escapeXml(k.range)}</text>` +
        (idx < 2
          ? `<line x1="${kpiX}" y1="${y + 42}" x2="${W - 32}" y2="${y + 42}" stroke="${palette.border}" stroke-width="1"/>`
          : '') +
        `</g>`
      );
    })
    .join('\n');

  const css = [baseCss(fontCss, palette), cssRules.join('')].join('');
  const body = [
    cardFrame(W, H, palette),
    `<rect x="34" y="28" width="12" height="12" rx="3" fill="${palette.squares[3]}"/>`,
    `<text x="56" y="39" class="b t" font-size="16" letter-spacing="1">${escapeXml(heading)}</text>`,
    isSample ? sampleBadge(W - 32, 22, palette) : '',
    `<line x1="34" y1="54" x2="${W - 34}" y2="54" stroke="${palette.border}" stroke-width="1.25"/>`,
    `<line x1="892" y1="74" x2="892" y2="${H - 28}" stroke="${palette.border}" stroke-width="1.25" stroke-dasharray="4 6"/>`,
    monthSvg,
    daySvg,
    rectSvgs.join(''),
    // Legend
    `<text x="${gridX}" y="${legY}" class="m s" font-size="11">Less</text>`,
    legendSwatches,
    `<text x="${gridX + 124}" y="${legY}" class="m s" font-size="11">More</text>`,
    `<rect x="${gridX + 200}" y="${legY - 10}" width="11.5" height="11.5" rx="2.5" fill="${palette.squares[4]}" stroke="${streakStroke}" stroke-width="1.25"/>`,
    `<text x="${gridX + 220}" y="${legY}" class="m s" font-size="11">Longest streak highlighted</text>`,
    kpiSvg,
  ].join('\n');

  return svgDocument({
    width: W,
    height: H,
    title: `Contribution streak${isSample ? ' (sample data)' : ''} — Total: ${totalVal}, Current: ${currentVal}, Longest: ${longestVal}`,
    css,
    body,
  });
}

// ---------- Card 7a: Projects Heading (1280 x 72) ----------
async function renderProjectsHeading(config, palette, _theme, fonts) {
  const W = FULL_W;
  const H = 72;
  const dur = 10;
  const heading = 'PROJECTS';
  const count = `${(config.projects || []).length} featured repositories`;
  const fontCss = await fonts.buildFontFaceCss(count, heading);

  const cssRules = [];
  const dots = [];
  for (let i = 0; i < 8; i++) {
    const t0 = 1 + i * 2;
    const t1 = t0 + 3;
    const c0 = 88 + i * 0.7;
    const c1 = Math.min(98.5, c0 + 2.5);
    const fill = palette.squares[Math.min(4, 1 + Math.floor(i / 2))];
    cssRules.push(
      `@keyframes pd${i}{0%,${fmt(t0)}%{opacity:0;transform:scale(0.3)}${fmt(t1)}%,${fmt(c0)}%{opacity:1;transform:scale(1)}${fmt(c1)}%,100%{opacity:0;transform:scale(0.3)}}.pd${i}{transform-box:fill-box;transform-origin:center;animation:pd${i} ${dur}s ease-out infinite}`,
    );
    dots.push(
      `<rect class="pd${i}" x="${W - 34 - (8 - i) * 16}" y="30" width="11" height="11" rx="2.5" fill="${fill}"/>`,
    );
  }

  const css = [baseCss(fontCss, palette), cssRules.join('')].join('');
  const body = [
    cardFrame(W, H, palette, 16),
    `<rect x="34" y="29" width="13" height="13" rx="3" fill="${palette.squares[3]}"/>`,
    `<text x="58" y="41.5" class="b t" font-size="17" letter-spacing="1.2">${heading}</text>`,
    `<text x="${W - 180}" y="40.5" class="m s" font-size="12.5" text-anchor="end">${escapeXml(count)}</text>`,
    dots.join(''),
  ].join('\n');

  return svgDocument({
    width: W,
    height: H,
    title: 'Projects section heading',
    css,
    body,
  });
}

// ---------- Card 7b: Project Card (630 x 214, half width) ----------
async function renderProjectCard(proj, idx, palette, _theme, fonts) {
  const W = HALF_W;
  const H = 214;
  const dur = 11;

  const descLines = wrapText(proj.description, 52, 3);
  const tags = (proj.tags || []).slice(0, 3);
  const langName = proj.language || 'Code';
  const arrow = '↗';

  const regularChars = descLines.join('') + langName + tags.join('') + arrow;
  const boldChars = proj.name;
  const fontCss = await fonts.buildFontFaceCss(regularChars, boldChars);

  const cssRules = [];
  // Subtle top strip of 14 squares rippling across
  const stripRects = [];
  for (let i = 0; i < 14; i++) {
    const t0 = 0.8 + idx * 0.8 + i * 0.9;
    const t1 = t0 + 2.8;
    const c0 = 88.5 + i * 0.35;
    const c1 = Math.min(98.5, c0 + 2.5);
    const fill =
      i < 4
        ? palette.squares[3]
        : i < 8
          ? palette.squares[2]
          : i < 11
            ? palette.squares[1]
            : palette.squares[0];
    cssRules.push(
      `@keyframes ps${i}{0%,${fmt(t0)}%{opacity:0;transform:scale(0.3)}${fmt(t1)}%,${fmt(c0)}%{opacity:1;transform:scale(1)}${fmt(c1)}%,100%{opacity:0;transform:scale(0.3)}}.ps${i}{transform-box:fill-box;transform-origin:center;animation:ps${i} ${dur}s ease-out infinite}`,
    );
    stripRects.push(
      `<rect class="ps${i}" x="${28 + i * 13}" y="18" width="9" height="4.5" rx="1.5" fill="${fill}"/>`,
    );
  }

  cssRules.push(
    `@keyframes pfade{0%,${fmt(3 + idx * 0.8)}%{opacity:0;transform:translateY(6px)}${fmt(9 + idx * 0.8)}%,89%{opacity:1;transform:translateY(0)}94%,100%{opacity:0;transform:translateY(-4px)}}.pf{animation:pfade ${dur}s ease-out infinite}`,
  );

  // Measure tags from right edge
  let tagCursor = W - 28;
  const tagSvgs = [];
  for (let t = tags.length - 1; t >= 0; t--) {
    const label = tags[t];
    const tw = Math.max(48, label.length * 7.4 + 22);
    tagCursor -= tw;
    tagSvgs.push(
      `<rect x="${fmt(tagCursor)}" y="${H - 47}" width="${fmt(tw)}" height="24" rx="6" fill="${palette.squares[0]}" stroke="${palette.border}" stroke-width="1"/>`,
      `<text x="${fmt(tagCursor + tw / 2)}" y="${H - 31}" class="m s" font-size="11" text-anchor="middle">${escapeXml(label)}</text>`,
    );
    tagCursor -= 8;
  }

  const descSvg = descLines
    .map(
      (ln, li) =>
        `<text x="28" y="${96 + li * 21}" class="m s" font-size="13.5">${escapeXml(ln)}</text>`,
    )
    .join('');

  const css = [baseCss(fontCss, palette), cssRules.join('')].join('');
  const body = [
    cardFrame(W, H, palette, 16),
    stripRects.join(''),
    `<g class="pf">`,
    `<rect x="28" y="46" width="12" height="12" rx="3" fill="${palette.squares[3]}"/>`,
    `<text x="48" y="58" class="b t" font-size="19">${escapeXml(proj.name)}</text>`,
    `<text x="${W - 28}" y="58" class="m s" font-size="18" text-anchor="end">${arrow}</text>`,
    descSvg,
    `<line x1="28" y1="${H - 60}" x2="${W - 28}" y2="${H - 60}" stroke="${palette.border}" stroke-width="1"/>`,
    `<rect x="28" y="${H - 40}" width="10" height="10" rx="2.5" fill="${palette.languages[idx % palette.languages.length]}"/>`,
    `<text x="45" y="${H - 31}" class="m t" font-size="12.5">${escapeXml(langName)}</text>`,
    tagSvgs.join(''),
    `</g>`,
  ].join('\n');

  return svgDocument({
    width: W,
    height: H,
    title: `${proj.name} — ${proj.description}`,
    css,
    body,
  });
}

// ---------- Card 8: Link Button (305 x 84, displayed at 23%) ----------
async function renderLinkCard(link, idx, palette, _theme, fonts) {
  const W = LINK_W;
  const H = 84;
  const dur = 10;

  const handle = truncateText(link.handle || '', 23);
  const regularChars = handle;
  const boldChars = link.label;
  const fontCss = await fonts.buildFontFaceCss(regularChars, boldChars);

  const cssRules = [
    `@keyframes lkpop{0%,${fmt(1 + idx * 1.5)}%{opacity:0;transform:scale(0.86)}${fmt(7 + idx * 1.5)}%,89%{opacity:1;transform:scale(1)}94%,100%{opacity:0;transform:scale(0.92)}}.lkp{transform-box:fill-box;transform-origin:center;animation:lkpop ${dur}s cubic-bezier(0.22,1,0.36,1) infinite}`,
    `@keyframes lkbar{0%,${fmt(2 + idx * 1.5)}%{transform:scaleX(0);opacity:0}${fmt(10 + idx * 1.5)}%,89%{transform:scaleX(1);opacity:1}94%,100%{transform:scaleX(0);opacity:0}}.lkb{transform-box:fill-box;transform-origin:left center;animation:lkbar ${dur}s ease-out infinite}`,
  ];

  const css = [baseCss(fontCss, palette), cssRules.join('')].join('');
  const body = [
    cardFrame(W, H, palette, 14),
    `<g class="lkp">`,
    `<rect x="18" y="18" width="48" height="48" rx="11" fill="${palette.squares[0]}" stroke="${palette.border}" stroke-width="1.2"/>`,
    renderIconMarkup(link.icon, 30, 30, 24, palette.text),
    `<text x="80" y="39" class="b t" font-size="16">${escapeXml(link.label)}</text>`,
    `<text x="80" y="59" class="m s" font-size="11.2">${escapeXml(handle)}</text>`,
    `</g>`,
    `<rect class="lkb" x="18" y="${H - 5}" width="${W - 36}" height="3" rx="1.5" fill="${palette.squares[3]}"/>`,
  ].join('\n');

  return svgDocument({
    width: W,
    height: H,
    title: `${link.label} — ${link.handle}`,
    css,
    body,
  });
}

// ---------- Card 9: Footer (1280 x 92) ----------
async function renderFooterCard(_config, palette, _theme, fonts) {
  const W = FULL_W;
  const H = 92;
  const dur = 10;

  const cmd = '$ git push origin main';
  const done = 'Everything up-to-date';
  const fontCss = await fonts.buildFontFaceCss(cmd, done);

  const BLOCKS = 32;
  const sq = 13;
  const gap = 5;
  const barX = 336;
  const barY = 39.5;
  const cssRules = [];
  const barRects = [];

  for (let i = 0; i < BLOCKS; i++) {
    const t0 = 7 + (i / (BLOCKS - 1)) * 22;
    const t1 = t0 + 2.5;
    const c0 = 89 + (i / (BLOCKS - 1)) * 4;
    const c1 = Math.min(98.5, c0 + 2.2);
    const shadeIdx = Math.min(4, 1 + Math.floor((i / (BLOCKS - 1)) * 3.2));
    const x = barX + i * (sq + gap);

    barRects.push(
      `<rect x="${x}" y="${barY}" width="${sq}" height="${sq}" rx="3" fill="${palette.squares[0]}"/>`,
      `<rect class="fp${i}" x="${x}" y="${barY}" width="${sq}" height="${sq}" rx="3" fill="${palette.squares[shadeIdx]}"/>`,
    );
    cssRules.push(
      `@keyframes fpk${i}{0%,${fmt(t0)}%{opacity:0;transform:scale(0.3)}${fmt(t1)}%,${fmt(c0)}%{opacity:1;transform:scale(1)}${fmt(c1)}%,100%{opacity:0;transform:scale(0.3)}}.fp${i}{transform-box:fill-box;transform-origin:center;animation:fpk${i} ${dur}s ease-out infinite}`,
    );
  }

  cssRules.push(
    `@keyframes fcmd{0%,2%{opacity:0;transform:translateX(-6px)}7%,89%{opacity:1;transform:translateX(0)}94%,100%{opacity:0;transform:translateX(0)}}.fcmd{animation:fcmd ${dur}s ease-out infinite}`,
    `@keyframes fdone{0%,30%{opacity:0;transform:translateY(5px)}36%,89%{opacity:1;transform:translateY(0)}94%,100%{opacity:0;transform:translateY(0)}}.fdone{animation:fdone ${dur}s ease-out infinite}`,
  );

  const css = [baseCss(fontCss, palette), cssRules.join('')].join('');
  const body = [
    cardFrame(W, H, palette, 16),
    `<g class="fcmd">`,
    `<rect x="34" y="40" width="11" height="11" rx="2.5" fill="${palette.squares[3]}"/>`,
    `<text x="55" y="51" class="m t" font-size="14.5">${escapeXml(cmd)}</text>`,
    `</g>`,
    barRects.join(''),
    `<g class="fdone">`,
    `<rect x="${W - 252}" y="39" width="14" height="14" rx="3.5" fill="${palette.squares[3]}"/>`,
    `<path d="M${W - 249} 46l2.5 2.5 4.8-5" fill="none" stroke="${palette.card}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>`,
    `<text x="${W - 36}" y="51" class="b" font-size="14.5" text-anchor="end" fill="${palette.squares[3]}">${escapeXml(done)}</text>`,
    `</g>`,
  ].join('\n');

  return svgDocument({
    width: W,
    height: H,
    title: 'git push origin main — Everything up-to-date',
    css,
    body,
  });
}

// ---------- README.md Generator ----------
function pictureTag(name, alt, width) {
  return [
    `<picture>`,
    `  <source media="(prefers-color-scheme: dark)" srcset="profile/cards/${name}-dark.svg" />`,
    `  <source media="(prefers-color-scheme: light)" srcset="profile/cards/${name}-light.svg" />`,
    `  <img alt="${escapeXml(alt)}" src="profile/cards/${name}-light.svg" width="${width}" />`,
    `</picture>`,
  ].join('\n');
}

function generateReadme(config, isSample) {
  const sampleNote = isSample ? ' (sample data)' : '';
  const projects = (config.projects || []).slice(0, 4);
  const links = (config.links || []).slice(0, 4);

  const projectRows = [];
  for (let i = 0; i < projects.length; i += 2) {
    const pair = projects.slice(i, i + 2).map((p, off) => {
      const idx = i + off;
      return `<a href="${escapeXml(p.url)}">\n${pictureTag(`project-${idx}`, `${p.name}: ${p.description}`, '49%')}\n</a>`;
    });
    projectRows.push(`<p align="center">\n${pair.join('\n')}\n</p>`);
  }

  const linkItems = links.map(
    (l) =>
      `<a href="${escapeXml(l.url)}">\n${pictureTag(`link-${l.id}`, `${l.label}: ${l.handle}`, '23%')}\n</a>`,
  );

  return [
    `<p align="center">`,
    pictureTag('header', `${config.shortName} — ${config.role}, ${config.location}`, '100%'),
    `</p>`,
    ``,
    `<p align="center">`,
    pictureTag('about', `About ${config.shortName} as a git log graph`, '100%'),
    `</p>`,
    ``,
    `<p align="center">`,
    pictureTag('stack', `Tech stack: ${(config.stack || []).map((t) => t.name).join(', ')}`, '100%'),
    `</p>`,
    ``,
    `<p align="center">`,
    pictureTag('stats', `GitHub statistics${sampleNote}`, '49%'),
    pictureTag('languages', `Most used languages${sampleNote}`, '49%'),
    `</p>`,
    ``,
    `<p align="center">`,
    pictureTag('streak', `Yearly contribution graph and streak${sampleNote}`, '100%'),
    `</p>`,
    ``,
    `<p align="center">`,
    pictureTag('projects-heading', 'Projects', '100%'),
    `</p>`,
    ``,
    ...projectRows.flatMap((row) => [row, '']),
    `<p align="center">`,
    linkItems.join('\n'),
    `</p>`,
    ``,
    `<p align="center">`,
    pictureTag('footer', 'git push origin main — Everything up-to-date', '100%'),
    `</p>`,
    ``,
  ].join('\n');
}

// ---------- Main ----------
async function main() {
  const config = JSON.parse(await readFile(CONFIG_PATH, 'utf8'));
  let data;
  let isSample = false;

  if (existsSync(DATA_PATH)) {
    data = JSON.parse(await readFile(DATA_PATH, 'utf8'));
    isSample = data.source === 'sample';
  } else {
    console.log(
      'profile/data/github.json not found — rendering Stats, Languages, and Streak with sample data (labeled "Sample data").',
    );
    data = buildSampleData(config.username);
    isSample = true;
  }

  const avatarPath = resolve(ROOT, config.avatar || 'avatar.jpg');
  if (!existsSync(avatarPath)) {
    throw new Error(`Avatar image not found at ${avatarPath}`);
  }

  const [regularBuf, boldBuf, portraitCells] = await Promise.all([
    readFile(FONT_REGULAR_PATH),
    readFile(FONT_BOLD_PATH),
    buildPortraitGrid(avatarPath, config.avatarCrop),
  ]);

  const fonts = createFontManager(regularBuf, boldBuf);
  await mkdir(CARDS_DIR, { recursive: true });

  const jobs = [
    { name: 'header', fn: (p, t) => renderHeaderCard(config, p, t, fonts, portraitCells) },
    { name: 'about', fn: (p, t) => renderAboutCard(config, p, t, fonts) },
    { name: 'stack', fn: (p, t) => renderStackCard(config, p, t, fonts) },
    { name: 'stats', fn: (p, t) => renderStatsCard(data, isSample, p, t, fonts) },
    { name: 'languages', fn: (p, t) => renderLanguagesCard(data, isSample, p, t, fonts) },
    { name: 'streak', fn: (p, t) => renderStreakCard(data, isSample, p, t, fonts) },
    { name: 'projects-heading', fn: (p, t) => renderProjectsHeading(config, p, t, fonts) },
    ...(config.projects || []).slice(0, 4).map((proj, idx) => ({
      name: `project-${idx}`,
      fn: (p, t) => renderProjectCard(proj, idx, p, t, fonts),
    })),
    ...(config.links || []).slice(0, 4).map((link, idx) => ({
      name: `link-${link.id}`,
      fn: (p, t) => renderLinkCard(link, idx, p, t, fonts),
    })),
    { name: 'footer', fn: (p, t) => renderFooterCard(config, p, t, fonts) },
  ];

  let totalBytes = 0;
  for (const job of jobs) {
    for (const theme of ['light', 'dark']) {
      const svg = await job.fn(config.colors[theme], theme);
      const outPath = resolve(CARDS_DIR, `${job.name}-${theme}.svg`);
      await writeFile(outPath, svg, 'utf8');
      totalBytes += Buffer.byteLength(svg, 'utf8');
    }
  }

  const readme = generateReadme(config, isSample);
  await writeFile(README_PATH, readme, 'utf8');

  console.log(
    `Rendered ${jobs.length * 2} SVGs (${(totalBytes / 1024).toFixed(1)} KB total) to profile/cards/ and updated README.md (sample=${isSample}).`,
  );
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});

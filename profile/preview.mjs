import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { dirname, extname, normalize, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, '..');
const CARDS_DIR = resolve(__dirname, 'cards');
const CONFIG_PATH = resolve(__dirname, 'config.json');
const PORT = Number(process.env.PORT || 4173);

const MIME = {
  '.svg': 'image/svg+xml; charset=utf-8',
  '.html': 'text/html; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
};

function esc(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function renderColumn(config, theme) {
  const projects = (config.projects || []).slice(0, 4);
  const links = (config.links || []).slice(0, 4);
  const img = (name, alt, width) =>
    `<img src="/profile/cards/${name}-${theme}.svg" alt="${esc(alt)}" style="width:${width};height:auto;display:inline-block;vertical-align:top;">`;

  const projRows = [];
  for (let i = 0; i < projects.length; i += 2) {
    const pair = projects.slice(i, i + 2).map((p, off) => {
      const idx = i + off;
      return `<a href="${esc(p.url)}" target="_blank" rel="noreferrer" style="width:49%;display:inline-block;">${img(`project-${idx}`, p.name, '100%')}</a>`;
    });
    projRows.push(`<div class="row pair">${pair.join('')}</div>`);
  }

  const linkRow = links
    .map(
      (l) =>
        `<a href="${esc(l.url)}" target="_blank" rel="noreferrer" style="width:23.6%;display:inline-block;">${img(`link-${l.id}`, l.label, '100%')}</a>`,
    )
    .join('');

  return `
    <div class="gh-readme ${theme}">
      <div class="gh-bar">
        <span>${esc(config.username)} / README.md</span>
        <span class="badge">${theme === 'light' ? 'Light theme' : 'Dark theme'} · 890px</span>
      </div>
      <div class="stack">
        <div class="row">${img('header', config.shortName, '100%')}</div>
        <div class="row">${img('about', 'About', '100%')}</div>
        <div class="row">${img('stack', 'Stack', '100%')}</div>
        <div class="row pair">${img('stats', 'Stats', '49%')}${img('languages', 'Languages', '49%')}</div>
        <div class="row">${img('streak', 'Streak', '100%')}</div>
        <div class="row">${img('projects-heading', 'Projects', '100%')}</div>
        ${projRows.join('\n')}
        <div class="row links">${linkRow}</div>
        <div class="row">${img('footer', 'Footer', '100%')}</div>
      </div>
    </div>
  `;
}

async function buildHtml() {
  const config = JSON.parse(await readFile(CONFIG_PATH, 'utf8'));
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>${esc(config.username)} — GitHub Profile Cards Preview</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0;
    padding: 28px 20px 60px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    background: #1c1917;
    color: #f5f5f4;
  }
  header {
    max-width: 1840px;
    margin: 0 auto 24px;
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    align-items: center;
    justify-content: space-between;
  }
  h1 { font-size: 16px; margin: 0; font-weight: 600; letter-spacing: 0.02em; }
  .controls { display: flex; gap: 8px; flex-wrap: wrap; }
  button {
    font: inherit;
    font-size: 12px;
    padding: 7px 13px;
    border-radius: 7px;
    border: 1px solid #44403c;
    background: #292524;
    color: #e7e5e4;
    cursor: pointer;
  }
  button.active { background: #e1141a; border-color: #e1141a; color: #fff; }
  .grid {
    max-width: 1840px;
    margin: 0 auto;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(890px, 1fr));
    gap: 28px;
    align-items: start;
  }
  body.mode-light .grid, body.mode-dark .grid {
    max-width: 930px;
    grid-template-columns: 1fr;
  }
  body.mode-light .gh-readme.dark { display: none; }
  body.mode-dark .gh-readme.light { display: none; }
  .gh-readme {
    width: 100%;
    max-width: 922px;
    margin: 0 auto;
    padding: 16px;
    border-radius: 12px;
    border: 1px solid #30363d;
  }
  .gh-readme.light {
    background: #ffffff;
    border-color: #d0d7de;
    color: #1f2328;
  }
  .gh-readme.dark {
    background: #0d1117;
    border-color: #30363d;
    color: #e6edf3;
  }
  .gh-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 12px;
    margin-bottom: 14px;
    padding-bottom: 10px;
    border-bottom: 1px solid currentColor;
    opacity: 0.72;
  }
  .stack {
    max-width: 890px;
    margin: 0 auto;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .row { width: 100%; line-height: 0; }
  .row.pair { display: flex; justify-content: space-between; align-items: flex-start; gap: 2%; }
  .row.links { display: flex; justify-content: space-between; align-items: flex-start; gap: 1.8%; }
  .row a { text-decoration: none; }
  .badge { font-size: 11px; opacity: 0.9; }
</style>
</head>
<body class="mode-both">
  <header>
    <h1>@${esc(config.username)} — GitHub Profile README Preview</h1>
    <div class="controls">
      <button data-mode="both" class="active">Side by side</button>
      <button data-mode="light">Light only</button>
      <button data-mode="dark">Dark only</button>
      <button id="replay">Replay animations</button>
    </div>
  </header>
  <main class="grid">
    ${renderColumn(config, 'light')}
    ${renderColumn(config, 'dark')}
  </main>
  <script>
    const buttons = document.querySelectorAll('button[data-mode]');
    buttons.forEach((btn) => {
      btn.addEventListener('click', () => {
        buttons.forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        document.body.className = 'mode-' + btn.dataset.mode;
      });
    });
    document.getElementById('replay').addEventListener('click', () => {
      const bust = Date.now();
      document.querySelectorAll('img').forEach((img) => {
        const base = img.getAttribute('src').split('?')[0];
        img.setAttribute('src', base + '?t=' + bust);
      });
    });
  </script>
</body>
</html>`;
}

const server = createServer(async (req, res) => {
  try {
    const urlPath = (req.url || '/').split('?')[0];
    if (urlPath === '/favicon.ico') {
      res.writeHead(204);
      res.end();
      return;
    }
    if (urlPath === '/' || urlPath === '/preview.html') {
      const html = await buildHtml();
      res.writeHead(200, {
        'Content-Type': 'text/html; charset=utf-8',
        'Cache-Control': 'no-store',
      });
      res.end(html);
      return;
    }

    if (urlPath.startsWith('/profile/cards/')) {
      const safe = normalize(urlPath).replace(/^(\.\.(\/|\\|$))+/, '');
      const fullPath = resolve(ROOT, safe.slice(1));
      if (!fullPath.startsWith(CARDS_DIR)) {
        res.writeHead(403);
        res.end('Forbidden');
        return;
      }
      const data = await readFile(fullPath);
      res.writeHead(200, {
        'Content-Type': MIME[extname(fullPath)] || 'application/octet-stream',
        'Cache-Control': 'no-store',
      });
      res.end(data);
      return;
    }

    res.writeHead(404);
    res.end('Not found');
  } catch (err) {
    res.writeHead(500);
    res.end(String(err.message || err));
  }
});

server.listen(PORT, '127.0.0.1', () => {
  console.log(`Preview server running at http://127.0.0.1:${PORT}/`);
});

// Builds the competition kit PDFs: 5-minute pitch (16:9) and A0 poster.
// Usage: node kit/build.js   (put kit/img/qr.png first to print the app's QR code)
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const K = __dirname;
const OUT = path.join(K, 'out');
fs.mkdirSync(OUT, { recursive: true });
const qr = fs.existsSync(path.join(K, 'img/qr.png'));
const url = fs.existsSync(path.join(K, 'app_url.txt')) ? fs.readFileSync(path.join(K, 'app_url.txt'), 'utf8').trim() : '';

const inline = (html, base) => html.replace(/src="([^"]+\.png)"/g, (m, f) =>
  `src="data:image/png;base64,${fs.readFileSync(path.resolve(base, f)).toString('base64')}"`);

const qrBlock = (size, font) => qr
  ? `<div style="display:flex;gap:${size / 6}px;align-items:center"><img src="${path.join(K, 'img/qr.png')}" style="width:${size}px;height:${size}px;border:none;flex:none" alt="QR code de l’application"><p style="font-size:${font}px;margin:0"><b>Essayez l’application</b><br>${url}</p></div>`
  : `<p style="font-size:${font}px;margin:0;border:3px dashed #8A91A6;padding:${size / 10}px"><b>Démonstration en direct</b> sur le portable, au stand.</p>`;

(async () => {
  const b = await chromium.launch();

  // Pitch deck
  const css = fs.readFileSync(path.join(K, 'pitch/deck.css'), 'utf8');
  let slides = fs.readFileSync(path.join(K, 'pitch/slides.html'), 'utf8').replace('<div id="qr"></div>', qrBlock(220, 28));
  slides = inline(slides, path.join(K, 'pitch'));
  const deck = `<html><head><meta charset="utf-8"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&family=Inter:wght@400;600&display=swap"><style>@page{size:1920px 1080px;margin:0}body{margin:0}section{width:1920px;height:1080px;box-sizing:border-box;position:relative;overflow:hidden;page-break-after:always}${css}</style></head><body>${slides}</body></html>`;
  let p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.setContent(deck.replace(/src="\/[^"]*qr\.png"/, `src="data:image/png;base64,${qr ? fs.readFileSync(path.join(K, 'img/qr.png')).toString('base64') : ''}"`), { waitUntil: 'networkidle' });
  await p.evaluate(() => document.fonts.ready);
  const over = await p.evaluate(() => [...document.querySelectorAll('section')].map(s => {
    const r = s.getBoundingClientRect(); let worst = 0;
    s.querySelectorAll('*').forEach(e => { const q = e.getBoundingClientRect(); if (q.width) worst = Math.max(worst, q.bottom - r.bottom + 64, q.right - r.right + 64); });
    return s.id + ':' + Math.round(worst);
  }));
  console.log('pitch overflow (>0 is bad, margin 64px):', over.join(' '));
  await p.pdf({ path: path.join(OUT, 'Pitch_5min_Cadmium-Fate_AI.pdf'), width: '1920px', height: '1080px', printBackground: true });
  const n = await p.evaluate(() => document.querySelectorAll('section').length);
  for (let i = 0; i < n; i++) {
    await p.evaluate(i => window.scrollTo(0, i * 1080), i);
    await p.screenshot({ path: path.join(OUT, `pitch_${i + 1}.png`), clip: { x: 0, y: i * 1080, width: 1920, height: 1080 }, fullPage: true });
  }
  await p.close();

  // Poster A0
  p = await b.newPage({ viewport: { width: 3179, height: 4494 } });
  await p.goto('file://' + path.join(K, 'poster/poster.html'), { waitUntil: 'networkidle' });
  await p.evaluate((h) => { const q = document.getElementById('qr'); if (q) q.outerHTML = h; }, qrBlock(450, 40).replace(/(\d+)px/g, (m, v) => `${(v * 0.265).toFixed(1)}mm`).replace(/src="[^"]*"/, `src="file://${path.join(K, 'img/qr.png')}"`));
  await p.evaluate(() => document.fonts.ready);
  const fit = await p.evaluate(() => ({ body: document.body.scrollHeight, page: Math.round(1189 * 96 / 25.4) }));
  console.log('poster height px:', fit);
  await p.pdf({ path: path.join(OUT, 'Poster_A0_Cadmium-Fate_AI.pdf'), width: '841mm', height: '1189mm', printBackground: true });
  await p.screenshot({ path: path.join(OUT, 'poster_preview.png'), fullPage: true, scale: 'css' });
  await b.close();
})();

// Builds the bilingual (FR + AR) user guide of the app: kit/out/Guide_application_FR_AR.pdf
// Screens + element positions come from shots/ (made by a Playwright capture of the running app).
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const DIR = __dirname, OUT = path.join(DIR, '..', 'out');
const S = require('./content.js'); const BX = JSON.parse(fs.readFileSync(path.join(DIR, 'shots/boxes.json'), 'utf8'));
const URL_APP = 'ocp-cadmium-ai.streamlit.app';
const css = `
*{box-sizing:border-box}body{margin:0;font-family:Inter,'Noto Naskh Arabic',sans-serif;color:#0F1424}
.slide{width:1920px;height:1080px;position:relative;overflow:hidden;background:#F4F3EF;page-break-after:always}
.hd{position:absolute;left:0;right:0;top:0;height:112px;background:#0F1424;color:#fff;display:flex;align-items:center;padding:0 40px;gap:24px}
.hd .n{background:#E8590C;color:#fff;font-weight:700;font-size:19px;padding:8px 14px;border-radius:8px;white-space:nowrap}
.hd .fr{font-size:36px;font-weight:700;flex:1}.hd .ar{font-family:'Noto Naskh Arabic';font-size:38px;font-weight:700;direction:rtl}
.pg{position:absolute;right:40px;bottom:16px;font-size:15px;color:#7A8194}
.shot{position:absolute;left:40px;top:140px}.shot img{display:block;border-radius:10px;box-shadow:0 6px 24px rgba(15,20,36,.18);border:1px solid #D9DCE4}
.hl{position:absolute;border:4px solid #E8590C;border-radius:8px;box-shadow:0 0 0 4px rgba(232,89,12,.18)}
.bd{position:absolute;width:46px;height:46px;border-radius:50%;background:#E8590C;color:#fff;font-weight:800;font-size:24px;display:flex;align-items:center;justify-content:center;border:3px solid #fff;box-shadow:0 3px 10px rgba(0,0,0,.3);z-index:3}
svg.ar{position:absolute;left:0;top:0;overflow:visible;z-index:2;pointer-events:none}
.panel{position:absolute;left:1290px;top:140px;width:590px;bottom:46px;display:flex;flex-direction:column;gap:10px}
.st{display:flex;gap:14px;background:#fff;border-radius:12px;padding:11px 14px;border:1px solid #E1E4EC}
.st .k{flex:none;width:38px;height:38px;border-radius:50%;background:#E8590C;color:#fff;font-weight:800;font-size:19px;display:flex;align-items:center;justify-content:center}
.st .t{flex:1;min-width:0}.st b{font-size:18px}.st .f{font-size:16px;line-height:1.35;color:#2A3149}
.st .a{font-family:'Noto Naskh Arabic';direction:rtl;text-align:right;font-size:18px;line-height:1.55;color:#1240E0;margin-top:2px}
.intro{display:flex;justify-content:space-between;font-size:19px;color:#2A3149}.intro .a{font-family:'Noto Naskh Arabic';direction:rtl;font-size:21px}
.grid{position:absolute;left:40px;right:40px;display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px}
.big .st{padding:14px 18px}.big .st b{font-size:25px}.big .st .f{font-size:21px}.big .st .a{font-size:23px}.big .st .k{width:48px;height:48px;font-size:24px}
.cover{background:#0F1424;color:#fff}.cover h1{font-size:76px;margin:0;line-height:1.05}.cover .arh{font-family:'Noto Naskh Arabic';font-size:72px;direction:rtl;font-weight:700}
`;
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
function arrowSvg(x1, y1, x2, y2) {
  const a = Math.atan2(y2 - y1, x2 - x1), h = 16;
  const p = (ang) => `${x2 - h * Math.cos(a + ang)},${y2 - h * Math.sin(a + ang)}`;
  return `<line x1="${x1}" y1="${y1}" x2="${x2 - 8 * Math.cos(a)}" y2="${y2 - 8 * Math.sin(a)}" stroke="#E8590C" stroke-width="5" stroke-linecap="round"/>
<polygon points="${x2},${y2} ${p(0.45)} ${p(-0.45)}" fill="#E8590C"/>`;
}
function stepHtml(i, st) {
  return `<div class="st"><div class="k">${i + 1}</div><div class="t"><b>${esc(st[1])}</b><div class="f">${esc(st[2])}</div><div class="a">${esc(st[3])}</div></div></div>`;
}
function slideShot(sl, idx, total) {
  const bx = BX[sl.shot]; const [, , cw, ch] = bx.clip;
  const maxW = sl.wide ? 1840 : 1220, maxH = sl.wide ? 340 : 890;
  const s = Math.min(maxW / cw, maxH / ch); const W = cw * s, H = ch * s;
  let ov = '', arrows = '';
  sl.steps.forEach((st, i) => {
    const m = bx.marks[i]; if (!m) return;
    const pad = 5; let [x, y, w, h] = [m[0] * s - pad, m[1] * s - pad, m[2] * s + 2 * pad, m[3] * s + 2 * pad];
    ov += `<div class="hl" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px"></div>`;
    const D = 74, pos = st[0]; let bx_, by_, tx, ty;
    if (pos === 'l') { tx = x; ty = y + h / 2; bx_ = x - D; by_ = ty; }
    else if (pos === 'r') { tx = x + w; ty = y + h / 2; bx_ = x + w + D; by_ = ty; }
    else if (pos === 'B') { tx = x + Math.min(70, w / 2); ty = y + h; bx_ = tx + 30; by_ = H + 40; }
    else if (pos === 'b') { tx = x + Math.min(70, w / 2); ty = y + h; bx_ = tx + 30; by_ = y + h + D - 8; }
    else { tx = x + Math.min(70, w / 2); ty = y; bx_ = tx + 30; by_ = y - D + 8; }
    bx_ = Math.max(-16, Math.min(W + (sl.wide ? 20 : 40), bx_)); by_ = Math.max(-18, by_);
    arrows += arrowSvg(bx_, by_, tx, ty);
    ov += `<div class="bd" style="left:${bx_ - 23}px;top:${by_ - 23}px">${i + 1}</div>`;
  });
  const img = `<div class="shot" style="width:${W}px;height:${H}px"><img src="shots/${sl.shot}.png" style="width:${W}px;height:${H}px">
<svg class="ar" width="${W}" height="${H}">${arrows}</svg>${ov}</div>`;
  const intro = sl.intro ? `<div class="intro"><span>${esc(sl.intro[0])}</span><span class="a">${esc(sl.intro[1])}</span></div>` : '';
  const steps = sl.wide
    ? `<div class="grid" style="top:${140 + H + 130}px">${sl.steps.map((st, i) => stepHtml(i, st)).join('')}</div>
       <div style="position:absolute;left:40px;right:40px;top:${140 + H + 80}px">${intro}</div>`
    : `<div class="panel">${intro}${sl.steps.map((st, i) => stepHtml(i, st)).join('')}</div>`;
  return `<section class="slide"><div class="hd"><span class="n">${esc(sl.n)}</span><span class="fr">${esc(sl.fr)}</span><span class="ar">${esc(sl.ar)}</span></div>
${img}${steps}<div class="pg">Cadmium-Fate AI · ${URL_APP} · ${idx}/${total}</div></section>`;
}
const total = S.length + 2;
const cover = `<section class="slide cover">
<div style="position:absolute;left:110px;top:120px;right:110px">
<div style="color:#E8590C;font-weight:700;font-size:26px;letter-spacing:.08em">CADMIUM-FATE AI · AI VENTURE 2026</div>
<h1 style="margin-top:28px">Guide d’utilisation<br>de l’application</h1>
<div class="arh" style="margin-top:30px">دليل استعمال التطبيق، خطوة بخطوة</div>
<p style="font-size:28px;color:#C9CFDC;max-width:1100px;line-height:1.45;margin-top:34px">Chaque page de l’application, avec des flèches numérotées : quoi regarder, où cliquer, et pourquoi.</p>
<p style="font-family:'Noto Naskh Arabic';direction:rtl;font-size:30px;color:#C9CFDC;max-width:1100px;line-height:1.6">كل صفحة في التطبيق مع أسهم مرقمة: ماذا ننظر، أين نضغط، ولماذا.</p>
</div>
<div style="position:absolute;right:110px;bottom:110px;text-align:center;background:#fff;color:#0F1424;padding:22px;border-radius:16px">
<img src="../img/qr.png" style="width:250px;height:250px;display:block"><div style="font-size:20px;font-weight:700;margin-top:10px">${URL_APP}</div></div>
<div style="position:absolute;left:110px;bottom:80px;font-size:22px;color:#9AA3B5">Anass Kraifa · Faculté des Sciences d’El Jadida, Université Chouaïb Doukkali</div></section>`;
const demo = [
 ['Barre du haut','Roche : Khouribga. Cible : 20.','اختر خريبكة والهدف 20.'],
 ['Jumeau de l’usine','« Réglage le moins cher pour 20 » puis « Meilleur réglage » : regardez le gypse.','اضغط على أرخص ضبط ثم أفضل ضبط، وانظر إلى الجبس.'],
 ['Optimiseur IA','« Nouvelle campagne », puis « 5 essais de plus » 2 ou 3 fois.','حملة جديدة، ثم «5 تجارب أخرى» مرتين أو ثلاثا.'],
 ['Optimiseur IA','Montrez les « Consignes recommandées » : c’est ce qu’on envoie à l’usine.','أظهر الضبط الموصى به: هذا ما يرسل إلى المصنع.'],
 ['Usine réelle','Mode « Usine réelle » : un résultat, « Enregistrer et apprendre », l’essai suivant apparaît.','وضع المصنع الحقيقي: أدخل نتيجة، احفظ، وتظهر التجربة التالية.'],
 ['Valeur','20 $ par tonne, 44 essais évités, 240 t contre 42 t de Cd.','القيمة: 20 دولارا للطن، 44 تجربة أقل، 240 مقابل 42 طنا.'] ];
const last = `<section class="slide"><div class="hd"><span class="n">Résumé</span><span class="fr">La démo en 60 secondes</span><span class="ar">العرض في 60 ثانية</span></div>
<div class="grid big" style="top:160px;right:420px;grid-template-columns:1fr;gap:16px">${demo.map((d, i) => stepHtml(i, ['', d[0], d[1], d[2]])).join('')}</div>
<div style="position:absolute;right:60px;top:200px;width:320px;text-align:center;background:#fff;padding:20px;border-radius:16px;border:1px solid #E1E4EC"><img src="../img/qr.png" style="width:270px;height:270px"><div style="font-weight:700;font-size:18px;margin-top:8px">${URL_APP}</div></div>
<div style="position:absolute;right:40px;top:600px;width:360px;display:flex;flex-direction:column;gap:14px;font-size:21px;line-height:1.4">
<span>Si Internet ne marche pas : <b>lancer_demo.bat</b> (hors ligne) ou la vidéo de secours.</span>
<span style="font-family:'Noto Naskh Arabic';direction:rtl;font-size:26px">إذا لم يعمل الإنترنت: شغّل lancer_demo.bat أو الفيديو الاحتياطي.</span></div>
<div class="pg">Cadmium-Fate AI · ${URL_APP} · ${total}/${total}</div></section>`;
const html = `<!doctype html><html><head><meta charset="utf-8"><title>Guide d’utilisation · Cadmium-Fate AI</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&family=Noto+Naskh+Arabic:wght@400;700&display=swap">
<style>${css}@page{size:1920px 1080px;margin:0}</style></head><body>${cover}${S.map((sl, i) => slideShot(sl, i + 2, total)).join('')}${last}</body></html>`;
fs.writeFileSync(path.join(DIR, 'guide.html'), html);
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto('file://' + path.join(DIR, 'guide.html'), { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
  const over = await p.$$eval('.slide', ss => ss.map((s, i) => { const r = s.getBoundingClientRect(); let m = 0;
    s.querySelectorAll('.panel,.grid').forEach(e => { m = Math.max(m, e.getBoundingClientRect().bottom - r.top, e.scrollHeight > e.clientHeight + 2 ? 9999 : 0); }); return [i + 1, Math.round(m)]; }).filter(x => x[1] > 1040));
  console.log('overflow', JSON.stringify(over));
  await p.pdf({ path: path.join(OUT, 'Guide_application_FR_AR.pdf'), width: '1920px', height: '1080px', printBackground: true });
  if (process.argv[2]) { for (let i = 0; i < total; i++) { await p.evaluate(y => window.scrollTo(0, y), i * 1080);
    await p.screenshot({ path: `${process.argv[2]}/g${String(i + 1).padStart(2, '0')}.png`, clip: { x: 0, y: i * 1080, width: 1920, height: 1080 }, fullPage: true }); } }
  await b.close();
})();

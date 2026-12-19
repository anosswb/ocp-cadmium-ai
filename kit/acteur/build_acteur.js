// Guide de l'acteur : kit/out/Guide_acteur_presentation_FR_AR.pdf (A4)
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const D = __dirname, C = require('./content.js');
const isAr = s => /[\u0600-\u06FF]/.test(s.replace(/<[^>]+>/g, '').slice(0, 12));
const T = s => isAr(s) ? `<div class="ar">${s}</div>` : `<div class="fr">${s}</div>`;
const li = arr => `<ul>${arr.map(s => `<li class="${isAr(s) ? 'ar' : 'fr'}">${s}</li>`).join('')}</ul>`;
const qblock = (qs, title = 'Questions possibles ici · أسئلة محتملة هنا') => !qs.length ? '' : `<div class="box q"><div class="lab">${title}</div>${qs.map(x => `
<div class="qa"><div class="qq">❓ ${x.q}</div><div class="rr"><span class="tag">Tu réponds</span> ${x.r}</div><div class="ar ex">${x.ar}</div></div>`).join('')}</div>`;

const css = `
.two{display:grid;grid-template-columns:44% 1fr;gap:5mm;align-items:start}

@page{size:A4 landscape}
*{box-sizing:border-box}body{margin:0;font-family:Inter,'Noto Naskh Arabic',sans-serif;font-size:11pt;line-height:1.45;color:#0F1424}
.ar{font-family:'Noto Naskh Arabic',serif;direction:rtl;text-align:right;font-size:12.5pt;line-height:1.75}
.fr{direction:ltr}
h1{font-size:30pt;margin:0;line-height:1.1}h2{font-size:20pt;margin:0 0 4mm;color:#1240E0}
.part{page-break-before:always;page-break-after:always;background:#0F1424;color:#fff;border-radius:6mm;padding:40mm 20mm;height:170mm}
.part h2{color:#fff;font-size:26pt}.part .ar{font-size:18pt;color:#C9D3EE}.part .fr{color:#C9CFDC;font-size:13pt}
.sec{page-break-before:always}
.bar{display:flex;align-items:center;gap:4mm;background:#1240E0;color:#fff;border-radius:3mm;padding:3mm 5mm;margin-bottom:4mm}
.bar .n{background:#fff;color:#1240E0;font-weight:800;border-radius:2mm;padding:1mm 3mm;font-size:13pt}
.bar .t{font-size:16pt;font-weight:700;flex:1}.bar .tm{font-size:11pt;font-weight:600;background:#E8590C;padding:1mm 3mm;border-radius:2mm}
img.sl{width:100%;border-radius:2.5mm;border:1px solid #D9DCE4;display:block;margin-bottom:4mm}
.box{border-radius:3mm;padding:3.5mm 4.5mm;margin-bottom:3.5mm;break-inside:avoid}
.lab{font-size:9pt;font-weight:800;letter-spacing:.06em;text-transform:uppercase;margin-bottom:1.5mm}
.do{background:#FFF4EC;border-left:5px solid #E8590C}.do .lab{color:#E8590C}
.say{background:#EEF2FF;border-left:5px solid #1240E0}.say .lab{color:#1240E0}.say .fr{font-size:11.5pt;line-height:1.5}
.mean .ar{font-size:11.5pt;line-height:1.65}.box{padding:3mm 4mm;margin-bottom:3mm}
.mean{background:#F2F8F4;border-right:5px solid #0F7B3F}.mean .lab{color:#0F7B3F;text-align:right}
.why{background:#F7F7F9;border-right:5px solid #7A8194}.why .lab{color:#555;text-align:right}
.q{background:#fff;border:1.5px solid #D3DAEA}.q .lab{color:#0F1424}
.qa{break-inside:avoid;padding:2mm 0;border-top:1px dashed #D3DAEA}.qa:first-of-type{border-top:none}
.qq{font-weight:700;font-size:11.5pt}.rr{margin:1mm 0}.tag{background:#1240E0;color:#fff;font-size:8pt;font-weight:700;padding:.4mm 2mm;border-radius:1.5mm;margin-right:1.5mm}
.ex{color:#0F7B3F;font-size:11.5pt}
.keys{display:flex;flex-wrap:wrap;gap:2mm;margin:-1mm 0 3.5mm}.keys span{background:#0F1424;color:#fff;border-radius:2mm;padding:1mm 3mm;font-size:10pt;font-weight:600}
ul{margin:0;padding-left:5mm}.ar ul,li.ar{padding-right:0}li{margin:1mm 0}li.ar{list-style-position:inside}
table{width:100%;border-collapse:collapse;font-size:10.5pt}td,th{border:1px solid #D3DAEA;padding:2mm 2.5mm;vertical-align:top}th{background:#EAEFFD;text-align:left}
td.ar{font-size:11.5pt}
.tl{display:grid;grid-template-columns:repeat(7,1fr);gap:1.5mm;margin:3mm 0}.tl div{background:#EEF2FF;border-radius:2mm;padding:2mm;font-size:9pt;text-align:center}.tl b{display:block;font-size:10pt;color:#1240E0}
.cover{height:174mm;background:#0F1424;color:#fff;border-radius:6mm;padding:18mm 14mm;position:relative}
.small{font-size:9pt;color:#7A8194}
`;

let h = '';
// cover
h += `<div class="cover"><div style="color:#E8590C;font-weight:800;letter-spacing:.1em">CADMIUM-FATE AI · AI VENTURE 2026</div>
<h1 style="margin-top:8mm">Guide de l’acteur</h1><div style="font-size:16pt;color:#C9CFDC;margin-top:3mm">Tout ce que tu fais, tout ce que tu dis, toutes les questions et leurs réponses.</div>
<div class="ar" style="font-size:24pt;margin-top:8mm;font-weight:700">دليل العرض خطوة بخطوة</div>
<div class="ar" style="font-size:14pt;color:#C9CFDC">ماذا تفعل، ماذا تقول بالفرنسية، ماذا يعني بالعربية، الأسئلة المحتملة وأجوبتها.</div>
<div style="margin-top:10mm;display:grid;grid-template-columns:1fr 1fr;gap:4mm;font-size:12pt">
${[['0', 'Avant de monter', 'قبل العرض'], ['1', 'Le pitch : 7 diapos, 5 min', 'العرض: 7 شرائح'], ['2', 'La démo de l’application', 'عرض التطبيق'], ['3', 'Les questions du jury', 'أسئلة اللجنة'], ['4', 'Les concepts expliqués', 'شرح المفاهيم'], ['5', 'Phrases de secours, jour du 23', 'جمل الطوارئ، يوم 23']]
  .map(x => `<div style="background:#1A2238;border-radius:3mm;padding:3mm 4mm"><b style="color:#E8590C">Partie ${x[0]}</b> · ${x[1]}<div class="ar" style="font-size:12pt;color:#C9D3EE">${x[2]}</div></div>`).join('')}</div>
<div style="margin-top:8mm" class="ar">كيف تقرأ هذا الدليل: <span style="color:#F7A072">البرتقالي = ماذا تفعل</span> · <span style="color:#8FA8FF">الأزرق = ماذا تقول (بالفرنسية، بصوت عال)</span> · <span style="color:#7FD1A0">الأخضر = المعنى بالعربية (لك أنت، لا تقرأه)</span></div></div>`;

// part 0
h += `<div class="part"><h2>Partie 0 · Avant de monter</h2><div class="ar">قبل العرض</div></div>
<div class="two" style="grid-template-columns:1fr 1fr"><div class="box do"><div class="lab">Préparation · التحضير</div>${C.avant.map(x => `<div class="qa"><div class="fr"><b>${x[0]}</b></div><div class="ar">${x[1]}</div></div>`).join('')}</div>
<div class="box say"><div class="lab">Sur scène · على المنصة</div>${C.posture.map(x => `<div class="qa"><div class="fr"><b>${x[0]}</b></div><div class="ar">${x[1]}</div></div>`).join('')}</div></div>
<div class="box why"><div class="lab">Le minutage · التوقيت (5 دقائق)</div><div class="tl">${C.pitch.map(p => `<div><b>${p.n}. ${p.title}</b>${p.clock}</div>`).join('')}</div>
<div class="ar">تمرن 3 مرات بالكرونومتر. إذا تجاوزت 5 دقائق، احذف الجملة المكتوبة بخط مائل (facultatif) في الشريحة 4. لا تحفظ كل شيء كلمة بكلمة: احفظ الجملة الأولى والأخيرة، والأرقام.</div></div>`;

// part 1
h += `<div class="part"><h2>Partie 1 · Le pitch</h2><div class="fr">7 diapositives · 5 minutes · fichier Pitch_5min_Cadmium-Fate_AI.pdf</div><div class="ar">الجزء الأول: العرض. لكل شريحة: الصورة التي تظهر على الشاشة، ماذا تفعل، ماذا تقول، المعنى، والأسئلة المحتملة.</div></div>`;
C.pitch.forEach((p, i) => {
  h += `<div class="${i ? 'sec' : ''}"><div class="bar"><span class="n">Diapo ${p.n}/7</span><span class="t">${p.title}</span><span class="tm">${p.time} · ${p.clock}</span></div>
<div class="two"><div><img class="sl" src="img/${p.img}">
<div class="box do"><div class="lab">À faire · ماذا تفعل</div>${li(p.faire)}</div>
<div class="keys">${p.cle.map(k => `<span>🔑 ${k}</span>`).join('')}</div>
</div>
<div><div class="box say"><div class="lab">À dire (en français, à voix haute) · ماذا تقول</div><div class="fr">${p.dire}</div></div>
<div class="box mean"><div class="lab">المعنى بالعربية</div><div class="ar">${p.sens}</div></div></div></div>
<div class="box why"><div class="lab">لماذا هذه الشريحة؟ · شرح</div><div class="ar">${p.why}</div></div>
${qblock(p.qs)}</div>`;
});

// part 2
h += `<div class="part"><h2>Partie 2 · La démo de l’application</h2><div class="fr">Environ 3 à 4 minutes, au stand ou juste après le pitch. Ordre : Jumeau → Optimiseur IA → Usine réelle → Valeur.</div>
<div class="ar">الجزء الثاني: عرض التطبيق مباشرة. الأرقام البرتقالية في الصور تبين أين تضغط. إذا لم يعمل الإنترنت: الفيديو الاحتياطي.</div></div>`;
C.demo.forEach((d, i) => {
  h += `<div class="${i ? 'sec' : ''}"><div class="bar"><span class="n">Démo ${i + 1}/${C.demo.length}</span><span class="t">${d.title}</span><span class="tm">${d.time}</span></div>
<div class="two" style="grid-template-columns:52% 1fr"><div><img class="sl" src="img/${d.img}">
<div class="box do"><div class="lab">À faire · ماذا تفعل</div>${li(d.faire)}</div></div>
<div><div class="box say"><div class="lab">À dire · ماذا تقول</div><div class="fr">${d.dire}</div></div>
<div class="box mean"><div class="lab">المعنى بالعربية</div><div class="ar">${d.sens}</div></div></div></div>
${qblock(d.qs)}</div>`;
});

// part 3
h += `<div class="part"><h2>Partie 3 · Les questions du jury</h2><div class="fr">Réponds en 20 à 40 secondes. Commence par la réponse, puis une raison, puis un chiffre.</div>
<div class="ar">الجزء الثالث: كل الأسئلة المحتملة. الأزرق = ما تقوله، الأخضر = الشرح بالعربية حتى تفهم الجواب. القاعدة: الجواب أولا، ثم السبب، ثم رقم.</div></div>`;
C.qa.forEach(g => { h += `<div style="column-count:2;column-gap:6mm">${qblock(g.items, g.g).replace('class="box q"','class="box q" style="break-inside:auto"')}</div>`; });

// part 4
h += `<div class="part"><h2>Partie 4 · Les concepts</h2><div class="ar">الجزء الرابع: كل كلمة صعبة، بالفرنسية وبالعربية.</div></div>
<table><tr><th style="width:22%">Mot</th><th style="width:38%">Explication (FR)</th><th style="width:40%;text-align:right">الشرح بالعربية</th></tr>
${C.concepts.map(c => `<tr><td><b>${c[0]}</b></td><td>${c[1]}</td><td class="ar">${c[2]}</td></tr>`).join('')}</table>
<div class="box why" style="margin-top:4mm"><div class="lab">الجزآن في جملة واحدة</div><div class="ar"><b>processus gaussien</b> = «يتوقع»: إذا ضبطنا المصنع هكذا، سنزيل 68% من الكادميوم ± 4. · <b>optimisation bayésienne</b> = «يقرر»: من بين 4000 ضبط في الحاسوب، أي تجربة نجري غدا؟ (للمزيد: ملف Comprendre_le_projet_AR مع الرسوم.)</div></div>`;

// part 5
h += `<div class="part"><h2>Partie 5 · Secours et jour du 23</h2><div class="ar">جمل جاهزة للحالات الصعبة، والتحضير للنهائي.</div></div>
<table><tr><th style="width:24%">Situation</th><th style="width:38%">Tu dis</th><th style="width:38%;text-align:right">المعنى</th></tr>
${C.secours.map(c => `<tr><td><b>${c[0]}</b></td><td>« ${c[1]} »</td><td class="ar">${c[2]}</td></tr>`).join('')}</table>
<div class="box do" style="margin-top:4mm"><div class="lab">Le 23 décembre · النهائي</div>${C.j23.map(x => `<div class="qa"><div class="fr"><b>${x[0]}</b></div><div class="ar">${x[1]}</div></div>`).join('')}</div>
<div class="box say"><div class="lab">À retenir par cœur · احفظها</div><div class="fr" style="font-size:14pt"><b>Moins d’essais, des réponses honnêtes, et une vue claire sur où va le cadmium.</b><br>14 essais au lieu de 36 · 2,5 points d’erreur · 92 % · 20 $/t · 9 M$/an · 240 t → 42 t</div></div>`;

const html = `<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Guide de l’acteur · Cadmium-Fate AI</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&family=Noto+Naskh+Arabic:wght@400;700&display=swap"><style>${css}</style></head><body>${h}</body></html>`;
fs.writeFileSync(path.join(D, 'guide_acteur.html'), html);
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://' + path.join(D, 'guide_acteur.html'), { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
  await p.pdf({ path: path.join(D, '..', 'out', 'Guide_acteur_presentation_FR_AR.pdf'), format: 'A4', landscape: true, printBackground: true,
    displayHeaderFooter: true, headerTemplate: '<span></span>', footerTemplate: '<div style="font-size:8px;color:#888;width:100%;text-align:center">Cadmium-Fate AI · Guide de l’acteur · <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
    margin: { top: '11mm', bottom: '13mm', left: '12mm', right: '12mm' } });
  await b.close();
})();

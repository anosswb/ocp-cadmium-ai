const { chromium } = require('playwright'); const fs = require('fs');
const OUT = '/home/user/ocp-cadmium-ai/kit/guide_app/shots/'; fs.mkdirSync(OUT, { recursive: true });
const EL = '[data-testid="stElementContainer"]', CARD = '[data-testid="stVerticalBlockBorderWrapper"]', COL='[data-testid="stColumn"]';
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1600, height: 3200 }, deviceScaleFactor: 2 });
  await p.goto('http://localhost:8599', { waitUntil: 'networkidle' });
  await p.waitForSelector('[role=tab]', { timeout: 60000 }); await p.waitForTimeout(4000);
  const res = {};
  async function box(spec) {
    if (spec.rect) return spec.rect;
    let loc = spec.role ? p.getByRole(spec.role, { name: spec.text }) : (spec.css ? (spec.text ? p.locator(spec.css, { hasText: spec.text }) : p.locator(spec.css)) : p.getByText(spec.text, { exact: !!spec.exact }));
    loc = loc.filter({ visible: true }).nth(spec.nth || 0);
    const r = await loc.evaluate((e, up) => { const a = up ? (e.closest(up) || e) : e; const r = a.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }, spec.up || null);
    return r;
  }
  async function shot(name, specs, clip) {
    const boxes = []; for (const s of specs) { try { boxes.push(await box(s)); } catch (e) { console.log('MISS', name, JSON.stringify(s)); boxes.push(null); } }
    const c = typeof clip === 'function' ? clip(boxes) : clip;
    await p.screenshot({ path: OUT + name + '.png', clip: { x: c[0], y: c[1], width: c[2], height: c[3] } });
    res[name] = { clip: c, marks: boxes.map(b => b && [b[0] - c[0], b[1] - c[1], b[2], b[3]]) };
    console.log(name, 'ok');
  }
  const tab = async (i, wait = 4000) => { await p.locator('[role=tab]').nth(i).click(); await p.waitForTimeout(wait); };
  // 1 top bar
  await shot('top', [
    { text: 'Roche phosphatée', up: EL }, { text: /^Cible Cd de l/, up: EL }, { role: 'button', text: /Prix/ },
    { text: 'Langue', up: EL }, { css: '.readouts' }, { css: '[role=tablist]' }], [20, 0, 1560, 245]);
  // 2 start
  await shot('start', [
    { text: 'Le projet en une phrase.', up: '.callout' }, { text: 'L’essayer en 3 étapes', up: CARD },
    { text: 'Ce que montre chaque onglet', up: CARD }, { text: 'Les mots de l’application', up: CARD }], [20, 225, 1560, 1150]);
  // 3-4 twin
  await tab(1);
  await shot('twin1', [
    { text: 'Point de fonctionnement', exact: true, up: CARD }, { text: 'Où vont les boues de Cd', up: EL },
    { text: 'Afficher le résultat sur', up: EL }, { role: 'button', text: /Réglage le moins cher/ },
    { role: 'button', text: /Meilleur réglage/ }, { text: 'Cd restant dans l’acide', up: CARD }], [20, 225, 1560, 1100]);
  await shot('twin2', [
    { text: 'Où va le cadmium', exact: true, up: CARD }, { text: /^Détail du coût/, up: CARD },
    { text: 'Ce gypse peut-il être réutilisé ?', up: CARD }, { text: /a été déplacé, pas éliminé/, up: '.callout' }], [20, 600, 1560, 830]);
  // 5-6 AI demo
  await tab(2);
  await p.getByRole('button', { name: /Nouvelle campagne/ }).click(); await p.waitForTimeout(15000);
  await p.getByRole('button', { name: /5 essais de plus/ }).click(); await p.waitForTimeout(25000);
  await shot('ai1', [
    { text: 'Mode', exact: true, up: EL }, { text: 'Voie des boues', exact: true, up: EL }, { role: 'button', text: /Nouvelle campagne/ },
    { role: 'button', text: /IA : essai suivant/ }, { role: 'button', text: /5 essais de plus/ },
    { text: /^Pourquoi une IA/, up: '.callout' }, { text: /meilleur réglage de l’IA$/, up: CARD }], [20, 225, 1560, 650]);
  await shot('ai2', [
    { text: 'Progression', exact: true, up: CARD }, { text: /^Comparer avec la RSM/, up: EL }, { text: 'CONSIGNES RECOMMANDÉES', up: '.ticket' },
    { role: 'button', text: /Télécharger la fiche/ }, { role: 'button', text: /Ouvrir ce réglage dans le jumeau/ },
    { text: /^ESSAI SUIVANT/, up: '.ticket' }, { text: 'Ce que l’IA a appris', up: CARD }, { css: 'summary', text: /Journal des essais/ }],
    bx => [20, 860, 1560, Math.min(1160, bx[7] ? bx[7][1] + bx[7][3] + 20 - 860 : 1140)]);
  // 7-8 real mode
  await p.getByText(/Usine réelle : saisir/).filter({ visible: true }).first().click(); await p.waitForTimeout(5000);
  for (let k = 0; k < 7; k++) { await p.getByRole('button', { name: /Pas de labo/ }).click(); await p.waitForTimeout(k < 6 ? 3500 : 12000); }
  await shot('real1', [
    { text: 'Mode', exact: true, up: EL }, { text: 'PROCHAIN ESSAI À FAIRE', up: '.ticket' }, { role: 'button', text: /Pas de labo/ },
    { text: 'Résultat de l’essai', exact: true, up: '[data-testid="stForm"]' }, { text: /^Cd éliminé, mesuré/, up: EL },
    { text: /^Rendement chimique, mesuré/, up: EL }, { role: 'button', text: /Enregistrer et apprendre/ }], [20, 250, 1560, 770]);
  const y0 = await box({ text: 'Essais enregistrés', exact: true });
  await shot('real2', [
    { text: 'Essais enregistrés', exact: true, up: COL }, { text: /^Meilleur réglage : Cd/, up: COL }, { text: /^Journal des essais ·/, up: EL },
    { role: 'button', text: /Télécharger le journal/ }, { text: 'Reprendre depuis un journal enregistré', up: EL }, { role: 'button', text: /Effacer tous les essais/ }],
    bx => [20, y0[1] - 25, 1560, (bx[5][1] + 90) - (y0[1] - 25)]);
  await p.getByRole('button', { name: /Effacer tous les essais/ }).click(); await p.waitForTimeout(3000);
  await p.getByText(/Démo : usine simulée/).filter({ visible: true }).first().click(); await p.waitForTimeout(3000);
  // 9 targets
  await tab(3);
  await shot('targets', [
    { text: /^Coût à 60 mg\/kg/, up: CARD }, { text: /^Chaque niveau de Cd/, up: CARD }, { text: /^Ce que dit cet onglet/, up: '.callout' },
    { text: 'Ce que coûte chaque cible de l’acide', up: CARD }], [20, 225, 1560, 1180]);
  await tab(4);
  await shot('value', [
    { text: /^Lignes d’acide en bas-Cd/, up: '[data-testid="stHorizontalBlock"]' }, { text: 'Économie par tonne de P2O5', up: CARD },
    { text: 'Coût pour atteindre la cible, par tonne de P2O5', up: CARD }, { text: /^À l’échelle de Jorf Lasfar/, up: CARD },
    { role: 'button', text: /Télécharger cette estimation/ }], [20, 225, 1560, 1130]);
  await tab(5, 9000);
  await shot('lab', [
    { text: /^Essais d’entraînement donnés/, up: EL }, { text: 'Erreur de prédiction', exact: true, up: CARD },
    { text: 'Peut-on se fier aux barres d’erreur ?', up: CARD }, { text: 'Ce que croit chaque modèle', up: CARD }], [20, 225, 1560, 960]);
  await tab(6, 6000);
  await shot('proof', [
    { text: /^Erreur de prédiction selon la quantité/, up: CARD }, { text: /^À quelle vitesse chaque méthode/, up: CARD },
    { text: /^Vérifications sur des données réelles/, up: CARD }, { text: /^Sources · chaque chiffre/, up: EL }], [20, 225, 1560, 1140]);
  fs.writeFileSync(OUT + 'boxes.json', JSON.stringify(res, null, 1));
  await b.close();
})();

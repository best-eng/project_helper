// ============================================================================
//  Автотест интерактивности конфигуратора (headless Chromium via Playwright).
//  Проверяет, что 3D-модель реально пересобирается при изменении параметров:
//  число мешей каркаса, габариты в 3D, цена, спецификация, смета.
//
//  Запуск:
//    npm i -D playwright-core            # или playwright
//    CHROME_PATH=/path/to/chrome node test/interaction.test.js
//  (CHROME_PATH — путь к исполняемому Chromium; если не задан, берётся
//   стандартный из playwright.)
// ============================================================================

const { chromium } = require('playwright-core');
const http = require('http');
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const PORT = 8139;
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' };

const server = http.createServer((req, res) => {
  let p = decodeURIComponent(req.url.split('?')[0]);
  if (p === '/') p = '/index.html';
  fs.readFile(path.join(ROOT, p), (err, data) => {
    if (err) { res.writeHead(404); res.end('404'); return; }
    res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' });
    res.end(data);
  });
});

let pass = 0, fail = 0;
const check = (cond, msg) => { if (cond) { pass++; console.log('  ✓ ' + msg); } else { fail++; console.log('  ✗ FAIL: ' + msg); } };

// Сигнатура модели: меши каркаса+кровли, габариты в мире, цена, смета.
const SIG = () => {
  const groups = [window.frameGroup, window.roofGroup].filter(Boolean);
  let meshes = 0;
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (const g of groups) g.traverse(o => {
    if (!o.isMesh || !o.geometry) return;
    meshes++;
    o.geometry.computeBoundingBox();
    const bb = o.geometry.boundingBox;
    o.updateWorldMatrix(true, false);
    const e = o.matrixWorld.elements;
    for (const cx of [bb.min.x, bb.max.x]) for (const cy of [bb.min.y, bb.max.y]) for (const cz of [bb.min.z, bb.max.z]) {
      const x = e[0]*cx + e[4]*cy + e[8]*cz + e[12];
      const y = e[1]*cx + e[5]*cy + e[9]*cz + e[13];
      const z = e[2]*cx + e[6]*cy + e[10]*cz + e[14];
      min[0]=Math.min(min[0],x); max[0]=Math.max(max[0],x);
      min[1]=Math.min(min[1],y); max[1]=Math.max(max[1],y);
      min[2]=Math.min(min[2],z); max[2]=Math.max(max[2],z);
    }
  });
  const int = (s) => parseInt(String(s).replace(/\D/g, '')) || 0;
  return {
    meshes,
    sx: +(max[0]-min[0]).toFixed(2), sy: +(max[1]-min[1]).toFixed(2), sz: +(max[2]-min[2]).toFixed(2),
    price: int(document.getElementById('badgePrice').textContent),
    spec: document.querySelectorAll('#specList li').length,
    est: document.querySelectorAll('#estimateList li').length,
    fermsQty: document.querySelector('#specList li:nth-child(3) .s-val')?.textContent.trim(),
    roofOpacity: window.roofGroup?.children[0]?.material?.opacity ?? null,
    roofColor: window.roofGroup?.children[0]?.material?.color?.getHexString?.() ?? null,
  };
};

(async () => {
  await new Promise(r => server.listen(PORT, r));
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH || undefined,
    args: ['--no-sandbox', '--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'],
  });
  const page = await browser.newPage({ viewport: { width: 1400, height: 820 } });
  const errors = [];
  page.on('console', m => { if (m.type() === 'error' && !m.text().includes('favicon')) errors.push('CONSOLE: ' + m.text()); });
  page.on('pageerror', e => errors.push('PAGEERROR: ' + e.message));
  await page.goto(`http://localhost:${PORT}/`, { waitUntil: 'networkidle' });
  await page.waitForTimeout(700);
  await page.$$eval('.acc', els => els.forEach(e => e.classList.add('open'))); // раскрыть все секции для теста

  const sig = () => page.evaluate(SIG);
  const setRange = async (id, v) => { await page.$eval(id, (el, val) => { el.value = val; el.dispatchEvent(new Event('input', { bubbles: true })); }, v); await page.waitForTimeout(250); };
  const setSel = async (id, v) => { await page.selectOption(id, v); await page.waitForTimeout(250); };

  let before, after;

  console.log('\n=== ГАБАРИТЫ ===');
  before = await sig(); await setRange('#length', 12); after = await sig();
  check(after.sx > before.sx + 3, `Длина 6→12 м: габарит X вырос (${before.sx}→${after.sx})`);
  check(after.price > before.price, `Длина ↑ → цена ↑ (${before.price}→${after.price})`);
  await setRange('#length', 6);

  before = await sig(); await setRange('#width', 8); after = await sig();
  check(after.sz > before.sz + 3, `Ширина 4→8 м: габарит Z вырос (${before.sz}→${after.sz})`);
  check(after.price > before.price, `Ширина ↑ → цена ↑ (${before.price}→${after.price})`);
  await setRange('#width', 4);

  before = await sig(); await setRange('#height', 3600); after = await sig();
  check(after.sy > before.sy + 0.8, `Высота столбов 2.4→3.6 м: габарит Y вырос (${before.sy}→${after.sy})`);
  await setRange('#height', 2400);

  console.log('\n=== ШАГИ (меняют число элементов) ===');
  before = await sig(); await setRange('#columnDistance', 1500); after = await sig();
  check(after.meshes > before.meshes, `Шаг колонн 3000→1500: мешей больше (${before.meshes}→${after.meshes})`);
  await setRange('#columnDistance', 3000);

  before = await sig(); await setRange('#stepFerms', 3000); after = await sig();
  check(after.meshes < before.meshes, `Шаг ферм 1500→3000: мешей меньше (${before.meshes}→${after.meshes})`);
  check(after.fermsQty !== before.fermsQty, `Кол-во ферм в спецификации изменилось (${before.fermsQty}→${after.fermsQty})`);
  await setRange('#stepFerms', 1500);

  before = await sig(); await setRange('#stepScreed', 400); after = await sig();
  check(after.meshes > before.meshes, `Шаг обрешётки 800→400: мешей больше (${before.meshes}→${after.meshes})`);
  await setRange('#stepScreed', 800);

  console.log('\n=== ПАРАМЕТР ФОРМЫ ===');
  await page.click('.shape-btn[data-shape="slopeTruss"]'); await page.waitForTimeout(300);
  before = await sig(); await setRange('#shapeParam', 2400); after = await sig();
  check(after.sy > before.sy + 0.8, `Высота ската 800→2400: габарит Y вырос (${before.sy}→${after.sy})`);
  check(after.price > before.price, `Высота ската ↑ → цена ↑ (${before.price}→${after.price})`);
  await setRange('#shapeParam', 800);

  console.log('\n=== МАТЕРИАЛЫ (цена меняется, геометрия та же) ===');
  before = await sig(); await setSel('#post', 'profilePipe*140*140*4'); after = await sig();
  check(after.price > before.price, `Колонна 100×100×3 → 140×140×4: цена ↑ (${before.price}→${after.price})`);
  await setSel('#post', 'profilePipe*100*100*3');

  before = await sig(); await setSel('#ferm', 'profilePipe*60*40*3'); after = await sig();
  check(after.price > before.price, `Ферма 50×25×2 → 60×40×3: цена ↑ (${before.price}→${after.price})`);
  await setSel('#ferm', 'profilePipe*50*25*2');

  console.log('\n=== КРОВЛЯ ===');
  before = await sig(); await setSel('#roofType', 'monolithicPolycarbonate'); await page.waitForTimeout(300); after = await sig();
  check(after.price > before.price, `Профнастил → монолит. поликарбонат: цена ↑ (${before.price}→${after.price})`);
  check(after.roofOpacity < 1, `Поликарбонат → кровля прозрачная (opacity=${after.roofOpacity})`);
  await setSel('#roofType', 'profileSheet'); await page.waitForTimeout(300);

  before = await sig();
  await setSel('#roofColor', await page.$eval('#roofColor option:last-child', o => o.value)); after = await sig();
  check(after.roofColor !== before.roofColor, `Смена цвета кровли меняет материал (${before.roofColor}→${after.roofColor})`);

  console.log('\n=== УСЛУГИ ===');
  before = await sig(); await page.uncheck('#installation'); await page.waitForTimeout(250); after = await sig();
  check(after.price < before.price, `Отключить монтаж → цена ↓ (${before.price}→${after.price})`);
  check(after.est < before.est, `Строка «Монтаж» исчезла из сметы (${before.est}→${after.est})`);
  await page.check('#installation'); await page.waitForTimeout(250);

  before = await sig(); await setRange('#deliveryKm', 300); after = await sig();
  check(after.price > before.price, `Доставка 30→300 км: цена ↑ (${before.price}→${after.price})`);
  await setRange('#deliveryKm', 30);

  console.log('\n=== ФОРМЫ (геометрия каждой отличается) ===');
  const shapes = ['arch','archSlope','slopeTruss','slopeTri','slopeStraight','gable'];
  let prev = null;
  for (const s of shapes) {
    await page.click(`.shape-btn[data-shape="${s}"]`); await page.waitForTimeout(350);
    const cur = await sig();
    const sigStr = `${cur.meshes}/${cur.sx}/${cur.sy}/${cur.sz}`;
    check(prev === null || sigStr !== prev, `Форма «${s}»: сигнатура ${sigStr}, цена ${cur.price}`);
    prev = sigStr;
  }

  console.log('\n=== ПРЕСЕТЫ ===');
  await page.click('.preset[data-preset="lightweight"]'); await page.waitForTimeout(300); const lite = await sig();
  await page.click('.preset[data-preset="reinforced"]'); await page.waitForTimeout(300); const reinf = await sig();
  check(reinf.price > lite.price, `Пресет «Усиленный» дороже «Лёгкого» (${lite.price} < ${reinf.price})`);

  console.log(`\n=== ИТОГ: пройдено ${pass}, провалено ${fail} ===`);
  console.log('JS-ошибки:', errors.length ? '\n' + errors.join('\n') : 'нет');

  await browser.close();
  server.close();
  process.exit(fail ? 1 : 0);
})();

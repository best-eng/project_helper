// ============================================================================
//  app.js — связывает UI ↔ расчёт ↔ 3D-сцену
// ============================================================================

import { DATA, roofMaterialsFor } from './data.js';
import { calcEstimate } from './calc.js';
import { initScene, updateScene, fitView } from './scene.js';

const $ = (id) => document.getElementById(id);
const fmt = (n) => new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 0 }).format(Math.round(n || 0));

// --- Заполнение выпадающих списков ------------------------------------------
function fillSelect(id, items, getVal, getLabel, selected) {
  const el = $(id);
  el.innerHTML = '';
  for (const it of items) {
    const opt = document.createElement('option');
    opt.value = getVal(it);
    opt.textContent = getLabel(it);
    if (getVal(it) === selected) opt.selected = true;
    el.appendChild(opt);
  }
}

function fillProfileSelect(id, keys, selected) {
  fillSelect(id, keys, k => k, k => DATA.profiles[k].label, selected);
}

function buildUI() {
  fillProfileSelect('post', DATA.postMaterials, 'profilePipe*100*100*3');
  fillProfileSelect('beam', DATA.beamMaterials, 'profilePipe*100*100*3');
  fillProfileSelect('ferm', DATA.fermMaterials, 'profilePipe*50*25*2');
  fillProfileSelect('screed', DATA.screedMaterials, 'profilePipe*40*25*2');

  fillSelect('fermFilling', Object.entries(DATA.fermFilling),
    ([k]) => k, ([, v]) => v.label, 'reinforced');

  fillSelect('metalColor', DATA.metalColors, c => c.value, c => c.label, '#363d43');

  fillSelect('roofType', Object.entries(DATA.roofTypes),
    ([k]) => k, ([, v]) => v.label, 'profileSheet');

  syncRoofMaterials();     // материалы + цвет под выбранный тип
}

// Материалы кровли и палитра цветов зависят от типа (как handleRoofSelection в оригинале)
function syncRoofMaterials(keepColor) {
  const type = $('roofType').value;
  const mats = roofMaterialsFor(type);
  fillSelect('roofMaterial', mats, m => m.value, m => m.label, mats[0]?.value);

  const transparent = DATA.roofTypes[type].transparent;
  const palette = transparent ? DATA.polyColors : DATA.roofColors;
  const prev = keepColor ? $('roofColor').value : null;
  const has = palette.some(c => c.value === prev);
  fillSelect('roofColor', palette, c => c.value, c => c.label, has ? prev : palette[0].value);

  // авто-шаг обрешётки под тип кровли (setScreedStep из оригинала)
  $('stepScreed').value = DATA.roofTypes[type].screedStep;
}

// --- Чтение параметров формы ------------------------------------------------
function readParams() {
  const num = (id) => Number($(id).value);
  return {
    length: num('length'), width: num('width'), height: num('height'), roofRise: num('roofRise'),
    columnDistance: num('columnDistance'), stepFerms: num('stepFerms'), stepScreed: num('stepScreed'),
    post: $('post').value, beam: $('beam').value, ferm: $('ferm').value, screed: $('screed').value,
    fermFilling: $('fermFilling').value,
    roofType: $('roofType').value, roofMaterial: $('roofMaterial').value,
    installation: $('installation').checked,
    deliveryKm: num('deliveryKm'),
  };
}

function readColors() {
  return { metal: $('metalColor').value, roof: $('roofColor').value };
}

// --- Отрисовка результатов --------------------------------------------------
function renderResults(res) {
  const spec = $('specList');
  spec.innerHTML = res.specification.map(r => `
    <li>
      <span class="s-name">${r.name}</span>
      <span class="s-sub">${r.material ?? ''}</span>
      <span class="s-val">${fmt(r.qty)} ${r.unit}</span>
    </li>`).join('');

  const est = $('estimateList');
  est.innerHTML = res.estimate.map(r => `
    <li>
      <span class="s-name">${r.name}</span>
      <span class="s-sub">${fmt(r.qty)} ${r.unit}</span>
      <span class="s-val">${fmt(r.cost)} ₽</span>
    </li>`).join('');

  const t = res.total;
  $('totals').innerHTML = `
    <div class="row muted"><span>Площадь застройки</span><span>${t.groundArea.toFixed(1)} м²</span></div>
    <div class="row muted"><span>Вес каркаса</span><span>${fmt(t.frameWeight)} кг</span></div>
    <div class="row muted"><span>Материалы</span><span>${fmt(t.materialsTotal)} ₽</span></div>
    <div class="row muted"><span>Работы (изготовление)</span><span>${fmt(t.production)} ₽</span></div>
    ${t.installation ? `<div class="row muted"><span>Монтаж</span><span>${fmt(t.installation)} ₽</span></div>` : ''}
    <div class="row muted"><span>Доставка</span><span>${fmt(t.delivery)} ₽</span></div>
    <div class="row"><span>Цена за м²</span><span>${fmt(t.pricePerM2)} ₽</span></div>
    <div class="row grand"><span>Итого</span><span>${fmt(t.finalTotalCost)} ₽</span></div>`;

  $('badgePrice').textContent = fmt(t.finalTotalCost) + ' ₽';
}

// --- Пересчёт (debounce) ----------------------------------------------------
let raf;
function recompute() {
  cancelAnimationFrame(raf);
  raf = requestAnimationFrame(() => {
    const p = readParams();
    const colors = readColors();
    // обновляем подписи слайдеров
    ['length','width','height','roofRise','columnDistance','stepFerms','stepScreed','deliveryKm']
      .forEach(id => { const o = $('o_' + id); if (o) o.textContent = $(id).value; });
    renderResults(calcEstimate(p));
    updateScene(p, colors);
  });
}

// --- Пресеты ----------------------------------------------------------------
function applyPreset(name) {
  const pr = DATA.presets[name];
  if (!pr) return;
  $('post').value = pr.post; $('beam').value = pr.beam;
  $('ferm').value = pr.ferm; $('screed').value = pr.screed;
  $('columnDistance').value = pr.columnDistance;
  $('stepFerms').value = pr.stepFerms; $('stepScreed').value = pr.stepScreed;
  $('fermFilling').value = pr.fermFilling;
  recompute();
}

// --- Скриншот ---------------------------------------------------------------
function screenshot() {
  const canvas = $('scene');
  const link = document.createElement('a');
  link.download = 'naves.png';
  link.href = canvas.toDataURL('image/png');
  link.click();
}

// --- Инициализация ----------------------------------------------------------
function main() {
  buildUI();
  initScene($('scene'));

  // слушатели на все контролы
  document.querySelectorAll('#panel input, #panel select').forEach(el => {
    el.addEventListener('input', recompute);
    el.addEventListener('change', recompute);
  });
  $('roofType').addEventListener('change', () => { syncRoofMaterials(true); recompute(); });

  document.querySelectorAll('.preset').forEach(b =>
    b.addEventListener('click', () => applyPreset(b.dataset.preset)));

  $('fitBtn').addEventListener('click', () => fitView(readParams()));
  $('shotBtn').addEventListener('click', screenshot);

  recompute();
  setTimeout(() => fitView(readParams()), 60);
}

main();

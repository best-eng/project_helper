// ============================================================================
//  app.js — связывает UI ↔ расчёт ↔ 3D-сцену
// ============================================================================

import { DATA, roofMaterialsFor } from './data.js';
import { SHAPES, PARAM_UI } from './shapes.js';
import { calcEstimate } from './calc.js';
import { initScene, updateScene, fitView } from './scene.js';

const $ = (id) => document.getElementById(id);
const fmt = (n) => new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 0 }).format(Math.round(n || 0));

let currentShape = 'arch';

const SHAPE_ICONS = {
  arch:          '<path class="frame" d="M14 27 V48 M86 27 V48"/><path class="frame" d="M14 31 Q50 12 86 31"/><path class="roofline" d="M14 27 Q50 3 86 27"/>',
  archSlope:     '<path class="frame" d="M14 40 V48 M86 13 V48"/><path class="frame" d="M14 42 Q52 22 86 17"/><path class="roofline" d="M14 40 Q52 9 86 13"/>',
  slopeTruss:    '<path class="frame" d="M14 34 V48 M86 17 V48"/><path class="frame" d="M14 40 L86 23 M28 37 L28 32 M50 33 L50 28 M72 28 L72 23"/><path class="roofline" d="M14 34 L86 17"/>',
  slopeTri:      '<path class="frame" d="M14 40 V48 M86 15 V48"/><path class="frame" d="M14 40 L86 40 M38 40 L52 27 M62 40 L74 20"/><path class="roofline" d="M14 40 L86 15"/>',
  slopeStraight: '<path class="frame" d="M14 33 V48 M86 19 V48"/><path class="roofline" d="M14 31 L86 17"/>',
  gable:         '<path class="frame" d="M14 30 V48 M86 30 V48"/><path class="frame" d="M14 30 L86 30 M32 30 L50 16 M68 30 L50 16 M50 16 V30"/><path class="roofline" d="M14 30 L50 8 L86 30"/>',
};

// --- Заполнение выпадающих списков ------------------------------------------
function fillSelect(id, items, getVal, getLabel, selected) {
  const el = $(id);
  el.innerHTML = '';
  for (const it of items) {
    const opt = document.createElement('option');
    opt.value = getVal(it); opt.textContent = getLabel(it);
    if (getVal(it) === selected) opt.selected = true;
    el.appendChild(opt);
  }
}
const fillProfileSelect = (id, keys, sel) =>
  fillSelect(id, keys, k => k, k => DATA.profiles[k].label, sel);

// --- Селектор форм ----------------------------------------------------------
function buildShapes() {
  const box = $('shapes');
  box.innerHTML = '';
  for (const [key, s] of Object.entries(SHAPES)) {
    const btn = document.createElement('button');
    btn.className = 'shape-btn' + (key === currentShape ? ' active' : '');
    btn.dataset.shape = key;
    btn.innerHTML = `<svg viewBox="0 0 100 50">${SHAPE_ICONS[key]}</svg><span>${s.label}</span>`;
    btn.addEventListener('click', () => setShape(key));
    box.appendChild(btn);
  }
}

function setShape(key) {
  currentShape = key;
  document.querySelectorAll('.shape-btn').forEach(b => b.classList.toggle('active', b.dataset.shape === key));

  const s = SHAPES[key];
  const cfg = PARAM_UI[s.param];
  const val = $(cfg.source).value;
  for (const id of ['shapeParam', 'shapeParamNum']) {
    const el = $(id); el.min = cfg.min; el.max = cfg.max; el.step = cfg.step; el.value = val;
  }
  $('shapeParamLabel').textContent = s.riseLabel || cfg.label;
  $('shapeParamHint').textContent = `до ${cfg.max} ${cfg.unit}`;
  $('shapeParam').dataset.source = cfg.source;
  recompute();
}

// Кровля зависит от типа (материалы + палитра + авто-шаг обрешётки)
function syncRoofMaterials(keepColor) {
  const type = $('roofType').value;
  const mats = roofMaterialsFor(type);
  fillSelect('roofMaterial', mats, m => m.value, m => m.label, mats[0]?.value);

  const transparent = DATA.roofTypes[type].transparent;
  const palette = transparent ? DATA.polyColors : DATA.roofColors;
  const prev = keepColor ? $('roofColor').value : null;
  const has = palette.some(c => c.value === prev);
  fillSelect('roofColor', palette, c => c.value, c => c.label, has ? prev : palette[0].value);
  $('stepScreed').value = DATA.roofTypes[type].screedStep;
}

function buildUI() {
  buildShapes();
  fillProfileSelect('post', DATA.postMaterials, 'profilePipe*100*100*3');
  fillProfileSelect('beam', DATA.beamMaterials, 'profilePipe*100*100*3');
  fillProfileSelect('ferm', DATA.fermMaterials, 'profilePipe*50*25*2');
  fillProfileSelect('screed', DATA.screedMaterials, 'profilePipe*40*25*2');
  fillSelect('fermFilling', Object.entries(DATA.fermFilling), ([k]) => k, ([, v]) => v.label, 'reinforced');
  fillSelect('metalColor', DATA.metalColors, c => c.value, c => c.label, '#363d43');
  fillSelect('roofType', Object.entries(DATA.roofTypes), ([k]) => k, ([, v]) => v.label, 'profileSheet');
  syncRoofMaterials();
  buildWatermark();
  setShape(currentShape);
}

function buildWatermark() {
  const wm = $('watermark');
  wm.innerHTML = Array.from({ length: 80 }, () => '<span>навеси</span>').join('');
}

// Связка число ↔ слайдер
function linkDims() {
  for (const id of ['length', 'width', 'height', 'shapeParam']) {
    const range = $(id), numEl = $(id + 'Num');
    range.addEventListener('input', () => { numEl.value = range.value; recompute(); });
    numEl.addEventListener('input', () => { range.value = numEl.value; recompute(); });
  }
}

// --- Чтение параметров формы ------------------------------------------------
function readParams() {
  const num = (id) => Number($(id).value);
  return {
    shape: currentShape,
    length: num('length') * 1000, width: num('width') * 1000, height: num('height'), // м→мм
    roofRise: num('roofRise'), archPercent: num('archPercent'),
    columnDistance: num('columnDistance'), stepFerms: num('stepFerms'), stepScreed: num('stepScreed'),
    post: $('post').value, beam: $('beam').value, ferm: $('ferm').value, screed: $('screed').value,
    fermFilling: $('fermFilling').value,
    roofType: $('roofType').value, roofMaterial: $('roofMaterial').value,
    installation: $('installation').checked,
    deliveryKm: num('deliveryKm'),
  };
}
const readColors = () => ({ metal: $('metalColor').value, roof: $('roofColor').value });

// --- Отрисовка результатов --------------------------------------------------
function renderResults(res) {
  $('specList').innerHTML = res.specification.map(r => `
    <li><span class="s-name">${r.name}</span>
      <span class="s-sub">${r.material ?? ''}</span>
      <span class="s-val">${fmt(r.qty)} ${r.unit}</span></li>`).join('');

  $('estimateList').innerHTML = res.estimate.map(r => `
    <li><span class="s-name">${r.name}</span>
      <span class="s-sub">${fmt(r.qty)} ${r.unit}</span>
      <span class="s-val">${fmt(r.cost)} ₽</span></li>`).join('');

  const t = res.total;
  $('totals').innerHTML = `
    <div class="row muted"><span>Площадь застройки</span><span>${t.groundArea.toFixed(1)} м²</span></div>
    <div class="row muted"><span>Площадь кровли</span><span>${t.roofArea.toFixed(1)} м²</span></div>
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
    const slider = $('shapeParam');
    if (slider.dataset.source) $(slider.dataset.source).value = slider.value;

    const p = readParams();
    ['columnDistance','stepFerms','stepScreed','deliveryKm']
      .forEach(id => { const o = $('o_' + id); if (o) o.textContent = $(id).value; });

    renderResults(calcEstimate(p));
    updateScene(p, readColors());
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

// --- Действия ---------------------------------------------------------------
function screenshot() {
  const link = document.createElement('a');
  link.download = 'naves.png';
  link.href = $('scene').toDataURL('image/png');
  link.click();
}
function toggleDrawer(open) {
  $('drawer').classList.toggle('open', open);
  $('drawerOverlay').classList.toggle('open', open);
}
function toggleFullscreen() {
  const el = $('viewport');
  if (!document.fullscreenElement) el.requestFullscreen?.();
  else document.exitFullscreen?.();
}

// --- Аккордеоны -------------------------------------------------------------
function initAccordions() {
  document.querySelectorAll('.acc-head').forEach(h =>
    h.addEventListener('click', () => h.parentElement.classList.toggle('open')));
}

// --- Инициализация ----------------------------------------------------------
function main() {
  buildUI();
  initScene($('scene'));
  linkDims();
  initAccordions();

  document.querySelectorAll('#panel input, #panel select').forEach(el => {
    el.addEventListener('change', recompute);
    if (el.type === 'range' || el.type === 'number') el.addEventListener('input', recompute);
  });
  $('roofType').addEventListener('change', () => { syncRoofMaterials(true); recompute(); });
  document.querySelectorAll('.preset').forEach(b => b.addEventListener('click', () => applyPreset(b.dataset.preset)));

  $('fitBtn').addEventListener('click', () => fitView(readParams()));
  $('fullscreenBtn').addEventListener('click', toggleFullscreen);
  $('detailBtn').addEventListener('click', () => toggleDrawer(true));
  $('drawerClose').addEventListener('click', () => toggleDrawer(false));
  $('drawerOverlay').addEventListener('click', () => toggleDrawer(false));
  $('saveBtn').addEventListener('click', screenshot);
  $('orderBtn').addEventListener('click', () =>
    alert('Оформление заказа — демо. Здесь будет форма заявки / отправка расчёта менеджеру.'));

  document.addEventListener('fullscreenchange', () => window.dispatchEvent(new Event('resize')));

  recompute();
  setTimeout(() => fitView(readParams()), 60);
}

main();

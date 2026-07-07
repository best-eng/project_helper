// ============================================================================
//  calc.js — расчёт спецификации и сметы (аналог серверного calcServer.php)
//  Вся математика прозрачна и живёт здесь. Цены берутся из data.js.
// ============================================================================

import { DATA } from './data.js';

const kgPerM = (key) => DATA.profiles[key]?.kgPerM ?? 0;
const mm2m   = (v) => (Number(v) || 0) / 1000;

// params: {
//   length, width, height, roofRise   — мм
//   columnDistance, stepFerms, stepScreed, stepSupports — мм
//   post, beam, ferm, screed          — ключи профилей
//   fermFilling                       — ключ решётки
//   roofType, roofMaterial            — ключ типа + значение материала
//   installation (bool), deliveryKm   — доставка
// }
export function calcEstimate(p) {
  const L = mm2m(p.length);          // длина, м
  const W = mm2m(p.width);           // ширина (пролёт фермы), м
  const H = mm2m(p.height);          // высота колонны (низкая сторона), м
  const rise = mm2m(p.roofRise);     // подъём ската, м
  const slant = Math.sqrt(W * W + rise * rise); // длина ската / фермы, м

  // --- Количество элементов ------------------------------------------------
  const rows = Math.max(2, Math.round(L / mm2m(p.columnDistance)) + 1); // рядов колонн вдоль длины
  const posts = rows * 2;                                               // колонны с двух сторон
  const fermsCount = Math.max(2, Math.round(L / mm2m(p.stepFerms)) + 1);// ферм по длине
  const purlins = Math.max(2, Math.round(W / mm2m(p.stepScreed)) + 1);  // обрешётка поперёк ската

  // --- Длина металла по типам (м) ------------------------------------------
  // Колонны: низкая сторона H, высокая H+rise
  const postLenTotal = rows * (H + (H + rise)); // сумма высот с двух сторон
  // Прогоны (балки) по верху с двух сторон
  const beamLenTotal = 2 * L;
  // Фермы: пролёт slant × коэффициент заполнения решётки
  const fillFactor = DATA.fermFilling[p.fermFilling]?.factor ?? 2.9;
  const fermLenTotal = fermsCount * slant * fillFactor;
  // Обрешётка вдоль длины
  const screedLenTotal = purlins * L;

  // --- Вес металла (кг) ----------------------------------------------------
  const wPosts  = postLenTotal   * kgPerM(p.post);
  const wBeams  = beamLenTotal   * kgPerM(p.beam);
  const wFerms  = fermLenTotal   * kgPerM(p.ferm);
  const wScreed = screedLenTotal * kgPerM(p.screed);
  const frameWeight = wPosts + wBeams + wFerms + wScreed;

  // --- Площадь кровли (м²) -------------------------------------------------
  const roofArea = L * slant;
  const groundArea = L * W; // площадь застройки (в плане)

  // --- Стоимость материалов ------------------------------------------------
  const R = DATA.rates;
  const roofType = DATA.roofTypes[p.roofType];
  const roofMat  = roofType?.materials.find(m => m.value === p.roofMaterial) ?? roofType?.materials[0];
  const roofPricePerM2 = roofMat?.pricePerM2 ?? 0;

  const frameMaterial = frameWeight * R.steelPerKg;
  const paintMaterial = frameWeight * R.paintMaterialPerKg;
  const roofMaterialCost = roofArea * roofPricePerM2;
  const supplies = (frameMaterial + roofMaterialCost) * R.suppliesPercent;
  const materialsTotal = frameMaterial + paintMaterial + roofMaterialCost + supplies;

  // --- Работы --------------------------------------------------------------
  const fabrication = frameWeight * R.fabricationPerKg;
  const painting    = frameWeight * R.paintLaborPerKg;
  const production  = fabrication + painting;
  const installation = p.installation ? roofArea * R.installationPerM2 : 0;
  const delivery = R.deliveryBase + (Number(p.deliveryKm) || 0) * R.deliveryPerKm;

  // --- Итоги ---------------------------------------------------------------
  const net = materialsTotal + production + installation + delivery;
  const total = net * (1 + R.markup);
  const discount = 0; // задел под скидку
  const finalTotal = total - discount;

  return {
    specification: [
      { name: 'Колонны',    material: DATA.profiles[p.post]?.label,   qty: posts,      unit: 'шт' },
      { name: 'Прогоны',    material: DATA.profiles[p.beam]?.label,   qty: 2,          unit: 'шт' },
      { name: 'Фермы',      material: DATA.profiles[p.ferm]?.label,   qty: fermsCount, unit: 'шт' },
      { name: 'Обрешётка',  material: DATA.profiles[p.screed]?.label, qty: purlins,    unit: 'шт' },
      { name: 'Кровля',     material: roofMat?.label,                 qty: roofArea,   unit: 'м²' },
    ],
    estimate: [
      { name: 'Металл каркаса', qty: frameWeight, unit: 'кг', cost: frameMaterial },
      { name: 'ЛКМ (грунт+эмаль)', qty: frameWeight, unit: 'кг', cost: paintMaterial },
      { name: 'Кровельный материал', qty: roofArea, unit: 'м²', cost: roofMaterialCost },
      { name: 'Крепёж и метизы', qty: 1, unit: 'компл', cost: supplies },
      { name: 'Изготовление и сварка', qty: frameWeight, unit: 'кг', cost: fabrication },
      { name: 'Покраска', qty: frameWeight, unit: 'кг', cost: painting },
      ...(installation ? [{ name: 'Монтаж на объекте', qty: roofArea, unit: 'м²', cost: installation }] : []),
      { name: 'Доставка', qty: Number(p.deliveryKm) || 0, unit: 'км', cost: delivery },
    ],
    total: {
      groundArea,
      roofArea,
      frameWeight,
      posts, fermsCount, purlins,
      materialsTotal,
      production,
      installation,
      delivery,
      pricePerM2: groundArea > 0 ? finalTotal / groundArea : 0,
      totalCost: total,
      discount,
      finalTotalCost: finalTotal,
    },
  };
}

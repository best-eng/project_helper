// ============================================================================
//  shapes.js — формы навеса (геометрия крыши/ферм).
//  Чистая математика без three.js: используется и расчётом (calc.js),
//  и 3D-сценой (scene.js). Профиль крыши задаётся функцией yAt(t), t∈[0..1]
//  по ширине навеса (от переднего края к заднему).
// ============================================================================

const num = (v) => Number(v) || 0;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

// Метаданные форм (порядок = порядок кнопок в UI)
export const SHAPES = {
  arch:         { label: 'Арочная',              param: 'arch', truss: true,  triangular: false },
  archSlope:    { label: 'Полуарочная',          param: 'arch', truss: true,  triangular: false },
  slopeTruss:   { label: 'Односкатная ферменная', param: 'rise', truss: true,  triangular: false },
  slopeTri:     { label: 'Односкатная треугольная',param: 'rise', truss: true,  triangular: true },
  slopeStraight:{ label: 'Односкатная прямая',    param: 'rise', truss: false, triangular: false },
  gable:        { label: 'Двускатная',            param: 'rise', truss: true,  triangular: true, riseLabel: 'Высота конька, мм' },
};

// Конфиг динамического параметра под форму
export const PARAM_UI = {
  arch: { source: 'archPercent', label: 'Выгнутость арки, %', min: 10, max: 90,  step: 5,   unit: '%' },
  rise: { source: 'roofRise',    label: 'Высота скатов, мм',  min: 200, max: 2500, step: 100, unit: 'мм' },
};

// Построить модель формы из параметров
export function shapeModel(p) {
  const W = num(p.width) / 1000;
  const H = num(p.height) / 1000;
  const shape = SHAPES[p.shape] || SHAPES.slopeTruss;
  const z0 = -W / 2;
  const arch = clamp(num(p.archPercent) || 50, 10, 90) / 100;
  const rise = num(p.roofRise) / 1000;
  const depth = shape.truss ? clamp(W * 0.09, 0.25, 0.5) : 0.12; // высота фермы, м

  let yAt, postFront, postBack;
  switch (p.shape) {
    case 'arch': {                                   // симметричная арка
      const peak = (W / 2) * arch;
      yAt = (t) => H + peak * Math.sin(Math.PI * t);
      postFront = postBack = H;
      break;
    }
    case 'archSlope': {                              // изогнутый односкат (четверть арки)
      const r = W * 0.55 * arch;
      yAt = (t) => H + r * Math.sin((Math.PI / 2) * t);
      postFront = H; postBack = H + r;
      break;
    }
    case 'gable': {                                  // двускатная (конёк по центру)
      yAt = (t) => H + rise * (1 - Math.abs(2 * t - 1));
      postFront = postBack = H;
      break;
    }
    default: {                                       // односкатные (прямая линия ската)
      yAt = (t) => H + rise * t;
      postFront = H; postBack = H + rise;
    }
  }

  // Нижний пояс фермы
  let bottomYAt = null;
  if (shape.truss) {
    bottomYAt = shape.triangular ? (() => H) : ((t) => yAt(t) - depth);
  }

  // Длина профиля крыши (для площади и погонажа ферм)
  let roofLen = 0, prev = null;
  const S = 48;
  for (let i = 0; i <= S; i++) {
    const t = i / S, z = z0 + W * t, y = yAt(t);
    if (prev) roofLen += Math.hypot(z - prev.z, y - prev.y);
    prev = { z, y };
  }

  return { W, H, z0, shape, yAt, bottomYAt, postFront, postBack, depth, roofLen };
}

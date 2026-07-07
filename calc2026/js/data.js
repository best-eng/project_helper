// ============================================================================
//  data.js — справочники материалов и ПРИМЕРНЫЕ цены (прототип)
//  ВНИМАНИЕ: все цены и коэффициенты здесь ориентировочные (для демонстрации).
//  Реальные значения подставляются из прайса заказчика — правьте только этот файл.
// ============================================================================

export const DATA = {

  // --- Базовые ставки (₽) ---------------------------------------------------
  rates: {
    steelPerKg:        95,   // прокат (профтруба/швеллер), ₽ за кг
    fabricationPerKg:  48,   // изготовление (резка, сварка, сборка), ₽ за кг
    paintMaterialPerKg: 14,  // ЛКМ (грунт + эмаль), ₽ за кг металла
    paintLaborPerKg:   26,   // покраска (работа), ₽ за кг металла
    suppliesPercent:   0.08, // крепёж/метизы/саморезы — % от стоимости материалов
    installationPerM2: 950,  // монтаж на объекте, ₽ за м² кровли
    deliveryBase:      3500, // подача машины, ₽
    deliveryPerKm:     65,   // доставка, ₽ за км
    markup:            0.20, // наценка (в исходнике profit=20)
  },

  // --- Профильная труба / прокат: вес погонного метра, кг/м -----------------
  profiles: {
    'profilePipe*25*25*2':   { label: 'Профтруба 25×25×2',    kgPerM: 1.39 },
    'profilePipe*25*25*1.5': { label: 'Профтруба 25×25×1,5',  kgPerM: 1.07 },
    'profilePipe*40*20*2':   { label: 'Профтруба 40×20×2',    kgPerM: 1.74 },
    'profilePipe*40*25*2':   { label: 'Профтруба 40×25×2',    kgPerM: 1.91 },
    'profilePipe*40*25*1.5': { label: 'Профтруба 40×25×1,5',  kgPerM: 1.46 },
    'profilePipe*50*25*2':   { label: 'Профтруба 50×25×2',    kgPerM: 2.23 },
    'profilePipe*50*25*2.5': { label: 'Профтруба 50×25×2,5',  kgPerM: 2.73 },
    'profilePipe*50*25*1.5': { label: 'Профтруба 50×25×1,5',  kgPerM: 1.70 },
    'profilePipe*40*40*2':   { label: 'Профтруба 40×40×2',    kgPerM: 2.31 },
    'profilePipe*60*30*3':   { label: 'Профтруба 60×30×3',    kgPerM: 3.90 },
    'profilePipe*60*30*2':   { label: 'Профтруба 60×30×2',    kgPerM: 2.70 },
    'profilePipe*50*50*3':   { label: 'Профтруба 50×50×3',    kgPerM: 4.25 },
    'profilePipe*60*40*3':   { label: 'Профтруба 60×40×3',    kgPerM: 4.25 },
    'profilePipe*80*40*3':   { label: 'Профтруба 80×40×3',    kgPerM: 5.19 },
    'profilePipe*80*80*3':   { label: 'Профтруба 80×80×3',    kgPerM: 7.05 },
    'profilePipe*80*80*5':   { label: 'Профтруба 80×80×5',    kgPerM: 11.10 },
    'profilePipe*100*60*4':  { label: 'Профтруба 100×60×4',   kgPerM: 9.42 },
    'profilePipe*100*100*3': { label: 'Профтруба 100×100×3',  kgPerM: 8.97 },
    'profilePipe*100*100*5': { label: 'Профтруба 100×100×5',  kgPerM: 14.40 },
    'profilePipe*120*60*3':  { label: 'Профтруба 120×60×3',   kgPerM: 8.03 },
    'profilePipe*120*120*3': { label: 'Профтруба 120×120×3',  kgPerM: 10.80 },
    'profilePipe*120*120*4': { label: 'Профтруба 120×120×4',  kgPerM: 14.20 },
    'profilePipe*140*140*4': { label: 'Профтруба 140×140×4',  kgPerM: 16.80 },
    'channel*12':            { label: 'Швеллер 12',           kgPerM: 10.40 },
    'channel*14':            { label: 'Швеллер 14',           kgPerM: 12.30 },
    'ibeam*14':              { label: 'Двутавр 14',           kgPerM: 13.70 },
    'ibeam*18':              { label: 'Двутавр 18',           kgPerM: 18.40 },
  },

  // Какие профили доступны в каждом селекте
  postMaterials:   ['profilePipe*80*80*3','profilePipe*80*80*5','profilePipe*100*100*3','profilePipe*100*100*5','profilePipe*120*120*3','profilePipe*120*120*4','profilePipe*140*140*4'],
  beamMaterials:   ['profilePipe*80*80*3','profilePipe*100*60*4','profilePipe*100*100*3','profilePipe*120*60*3','profilePipe*120*120*3','profilePipe*120*120*4'],
  fermMaterials:   ['profilePipe*25*25*2','profilePipe*40*25*2','profilePipe*50*25*2','profilePipe*50*25*2.5','profilePipe*60*30*3','profilePipe*40*40*2','profilePipe*50*50*3','profilePipe*60*40*3'],
  screedMaterials: ['profilePipe*25*25*2','profilePipe*40*20*2','profilePipe*40*25*2','profilePipe*50*25*2','profilePipe*60*30*2'],

  // --- Тип заполнения ферм → коэффициент расхода металла ---------------------
  // (моделирует typesFermFilling: сколько металла в решётке относительно пролёта)
  fermFilling: {
    vertical:   { label: 'Вертикальное',   factor: 2.6 },
    triangular: { label: 'Треугольное',    factor: 2.9 },
    reinforced: { label: 'Усиленное',      factor: 3.3 },
    solid:      { label: 'Сплошное',       factor: 3.8 },
  },

  // --- Типы кровли и материалы (цена ₽/м²) -----------------------------------
  roofTypes: {
    profileSheet: {
      label: 'Профнастил', transparent: false, screedStep: 800,
      materials: [
        { value: 'profileSheetC20*04*1100', label: 'Профлист С-20, 0,4 мм', pricePerM2: 480 },
        { value: 'profileSheetH60*07*1100', label: 'Профлист Н-60, 0,7 мм', pricePerM2: 990 },
      ],
    },
    metalTiles: {
      label: 'Металлочерепица', transparent: false, screedStep: 350,
      materials: [
        { value: 'metalTilesGrandlineClassic*0.4',    label: 'Grandline Классик 0,4 мм',   pricePerM2: 620 },
        { value: 'metalTilesGrandlineMonterossa*0.5', label: 'Grandline Монтеросса 0,5 мм', pricePerM2: 720 },
        { value: 'metalTilesGrandlineMontecristo*0.5',label: 'Grandline Монтекристо 0,5 мм',pricePerM2: 760 },
      ],
    },
    softRoof: {
      label: 'Мягкая кровля', transparent: false, screedStep: 1000,
      materials: [
        { value: 'collectionTechnonicol*FinSkayaSonata', label: '«Финская соната» (с ОСП)', pricePerM2: 1050 },
        { value: 'collectionTechnonicol*Western',        label: '«Вестерн» (с ОСП)',        pricePerM2: 1090 },
        { value: 'collectionTechnonicol*Fazenda',        label: '«Фазенда» (с ОСП)',        pricePerM2: 1120 },
      ],
    },
    cellularPolycarbonate: {
      label: 'Сотовый поликарбонат', transparent: true, screedStep: 700,
      materials: [
        { value: 'cellularPolycarbonateUGStandart*8*2100*12000',  label: 'UG Standart 8 мм',  pricePerM2: 620 },
        { value: 'cellularPolycarbonateUGStandart*10*2100*12000', label: 'UG Standart 10 мм', pricePerM2: 780 },
        { value: 'cellularPolycarbonateBerolux*16*2100*12000',    label: 'Berolux 16 мм',     pricePerM2: 1450 },
      ],
    },
    monolithicPolycarbonate: {
      label: 'Монолитный поликарбонат', transparent: true, screedStep: 500,
      materials: [
        { value: 'monolithicPolycarbonateBorex*205*305*5', label: 'Borex 5 мм', pricePerM2: 2400 },
        { value: 'monolithicPolycarbonateBorex*205*305*6', label: 'Borex 6 мм', pricePerM2: 2850 },
        { value: 'monolithicPolycarbonateBorex*205*305*8', label: 'Borex 8 мм', pricePerM2: 3600 },
      ],
    },
  },

  // --- Цвета кровли (RAL) — подмножество из оригинала ------------------------
  roofColors: [
    { value: '#363d43', label: 'Антрацитово-серый (RAL 7016)' },
    { value: '#45302b', label: 'Шоколад (RAL 8017)' },
    { value: '#3b3332', label: 'Тёмно-коричневый (RAL 8019)' },
    { value: '#871024', label: 'Рубиново-красный (RAL 3003)' },
    { value: '#581e29', label: 'Красное вино (RAL 3005)' },
    { value: '#276230', label: 'Лиственно-зелёный (RAL 6002)' },
    { value: '#0e4438', label: 'Зелёный мох (RAL 6005)' },
    { value: '#162e7b', label: 'Ультрамариново-синий (RAL 5002)' },
    { value: '#004389', label: 'Сигнальный синий (RAL 5005)' },
    { value: '#f8f9fb', label: 'Сигнальный белый (RAL 9003)' },
    { value: '#151619', label: 'Чёрный (RAL 9005)' },
    { value: '#9fb0bc', label: 'Цинк' },
  ],

  // Цвета прозрачной кровли (поликарбонат)
  polyColors: [
    { value: 'transparent', label: 'Прозрачный' },
    { value: '#cd7f32', label: 'Бронза' },
    { value: '#808080', label: 'Серый' },
    { value: '#8b0000', label: 'Гранат' },
    { value: '#0000ff', label: 'Синий' },
    { value: '#008000', label: 'Зелёный' },
    { value: '#ffff00', label: 'Жёлтый' },
  ],

  // --- Цвета металлоконструкции (порошок/эмаль) -----------------------------
  metalColors: [
    { value: '#0f0f11', label: 'Чёрный' },
    { value: '#363d43', label: 'Антрацит (RAL 7016)' },
    { value: '#7d7f82', label: 'Серый (RAL 7004)' },
    { value: '#45302b', label: 'Коричневый (RAL 8017)' },
    { value: '#581e29', label: 'Красное вино (RAL 3005)' },
    { value: '#0e4438', label: 'Зелёный мох (RAL 6005)' },
    { value: '#f8f9fb', label: 'Белый (RAL 9003)' },
  ],

  // --- Пресеты конструкций (из PreConfigured.js) ----------------------------
  presets: {
    lightweight: {
      label: 'Лёгкий',
      post: 'profilePipe*80*80*3', beam: 'profilePipe*80*80*3',
      ferm: 'profilePipe*40*25*2', screed: 'profilePipe*25*25*2',
      columnDistance: 2500, stepFerms: 2000, stepScreed: 600,
      fermFilling: 'triangular',
    },
    standard: {
      label: 'Стандарт',
      post: 'profilePipe*100*100*3', beam: 'profilePipe*100*100*3',
      ferm: 'profilePipe*50*25*2', screed: 'profilePipe*40*25*2',
      columnDistance: 3000, stepFerms: 1500, stepScreed: 800,
      fermFilling: 'reinforced',
    },
    reinforced: {
      label: 'Усиленный',
      post: 'profilePipe*120*120*3', beam: 'profilePipe*120*120*3',
      ferm: 'profilePipe*60*30*3', screed: 'profilePipe*50*25*2',
      columnDistance: 3000, stepFerms: 1500, stepScreed: 800,
      fermFilling: 'reinforced',
    },
  },
};

// Хелпер: подобрать список материалов кровли по типу
export function roofMaterialsFor(typeKey) {
  return DATA.roofTypes[typeKey]?.materials ?? [];
}

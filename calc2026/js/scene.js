// ============================================================================
//  scene.js — параметрическая 3D-модель навеса (three.js)
//  Строит колонны, прогоны, фермы с решёткой, обрешётку и кровлю
//  из тех же параметров, что идут в расчёт.
// ============================================================================

import * as THREE from './vendor/three/three.module.min.js';
import { OrbitControls } from './vendor/three/controls/OrbitControls.js';
import { DATA } from './data.js';

let renderer, scene, camera, controls, frameGroup, roofGroup;
let metalMat;

const mm2u = (v) => (Number(v) || 0) / 1000; // мм → метры (1 unit = 1 м)

export function initScene(canvas) {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  scene = new THREE.Scene();
  scene.background = new THREE.Color(0xeef2f6);

  camera = new THREE.PerspectiveCamera(45, 1, 0.1, 1000);
  camera.position.set(10, 7, 12);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.target.set(0, 1.5, 0);
  // экспорт для совместимости со стилем оригинала (camera/controls в window)
  window.camera = camera; window.controls = controls; window.scene = scene; window.renderer = renderer;

  // Свет
  const hemi = new THREE.HemisphereLight(0xffffff, 0x8899aa, 0.9);
  scene.add(hemi);
  const sun = new THREE.DirectionalLight(0xffffff, 1.4);
  sun.position.set(8, 14, 6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.left = -20; sun.shadow.camera.right = 20;
  sun.shadow.camera.top = 20; sun.shadow.camera.bottom = -20;
  scene.add(sun);

  // Земля
  const ground = new THREE.Mesh(
    new THREE.CircleGeometry(40, 64),
    new THREE.MeshStandardMaterial({ color: 0xdfe6ec, roughness: 1 })
  );
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  scene.add(ground);
  const grid = new THREE.GridHelper(40, 40, 0xc2ccd4, 0xd6dee4);
  scene.add(grid);

  metalMat = new THREE.MeshStandardMaterial({ color: 0x1a1a1d, metalness: 0.6, roughness: 0.45 });
  frameGroup = new THREE.Group();
  roofGroup = new THREE.Group();
  scene.add(frameGroup, roofGroup);

  window.addEventListener('resize', onResize);
  onResize();
  animate();
}

function onResize() {
  const el = renderer.domElement;
  const w = el.clientWidth, h = el.clientHeight;
  if (w === 0 || h === 0) return;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}

// Прямоугольная балка между двумя точками
function beamBetween(a, b, w, h, mat) {
  const dir = new THREE.Vector3().subVectors(b, a);
  const len = dir.length();
  if (len < 1e-4) return null;
  const geo = new THREE.BoxGeometry(w, h, len);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.castShadow = true; mesh.receiveShadow = true;
  mesh.position.copy(a).add(b).multiplyScalar(0.5);
  mesh.lookAt(b);
  return mesh;
}

// сечение профиля (для толщины балок в 3D), м
function section(key) {
  const m = String(key).split('*');
  const a = Number(m[1]) || 40, b = Number(m[2]) || a;
  return { w: Math.max(a, b) / 1000, h: Math.min(a, b) / 1000 };
}

export function updateScene(p, colors) {
  if (!scene) return;
  frameGroup.clear();
  roofGroup.clear();

  metalMat.color.set(colors.metal || '#1a1a1d');

  const L = mm2u(p.length);
  const W = mm2u(p.width);
  const H = mm2u(p.height);
  const rise = mm2u(p.roofRise);
  const x0 = -L / 2, z0 = -W / 2;

  const rows = Math.max(2, Math.round(L / mm2u(p.columnDistance)) + 1);
  const fermsCount = Math.max(2, Math.round(L / mm2u(p.stepFerms)) + 1);
  const purlins = Math.max(2, Math.round(W / mm2u(p.stepScreed)) + 1);

  const postSec = section(p.post);
  const beamSec = section(p.beam);
  const fermSec = section(p.ferm);
  const scrSec = section(p.screed);

  const yLow = H, yHigh = H + rise; // высокая сторона — задняя (z = z0+W)

  // --- Колонны ---
  for (let i = 0; i < rows; i++) {
    const x = x0 + (L * i) / (rows - 1);
    addPost(x, z0, yLow, postSec);
    addPost(x, z0 + W, yHigh, postSec);
  }
  function addPost(x, z, top, sec) {
    const geo = new THREE.BoxGeometry(sec.w, top, sec.h);
    const m = new THREE.Mesh(geo, metalMat);
    m.castShadow = true; m.position.set(x, top / 2, z);
    frameGroup.add(m);
  }

  // --- Прогоны (по верху колонн, вдоль длины) ---
  addBeamLine(z0, yLow, beamSec);
  addBeamLine(z0 + W, yHigh, beamSec);
  function addBeamLine(z, y, sec) {
    const a = new THREE.Vector3(x0, y, z);
    const b = new THREE.Vector3(x0 + L, y, z);
    const m = beamBetween(a, b, sec.w, sec.h, metalMat);
    if (m) frameGroup.add(m);
  }

  // --- Фермы (поперёк, по скату) с решёткой ---
  const fermH = 0.35; // высота фермы, м
  for (let i = 0; i < fermsCount; i++) {
    const x = x0 + (L * i) / (fermsCount - 1);
    addFerm(x, fermSec, fermH, purlins);
  }
  function addFerm(x, sec, fh, nWeb) {
    const front = new THREE.Vector3(x, yLow, z0);
    const back = new THREE.Vector3(x, yHigh, z0 + W);
    // верхний пояс
    frameGroup.add(beamBetween(front, back, sec.w, sec.h, metalMat));
    // нижний пояс
    const frontB = front.clone().setY(yLow - fh);
    const backB = back.clone().setY(yHigh - fh);
    frameGroup.add(beamBetween(frontB, backB, sec.w, sec.h, metalMat));
    // решётка (вертикали + диагонали)
    const steps = Math.max(2, nWeb);
    let prevTop = front, prevBot = frontB;
    for (let k = 1; k <= steps; k++) {
      const t = k / steps;
      const top = new THREE.Vector3().lerpVectors(front, back, t);
      const bot = new THREE.Vector3().lerpVectors(frontB, backB, t);
      frameGroup.add(beamBetween(top, bot, sec.h * 0.8, sec.h * 0.8, metalMat));       // вертикаль
      frameGroup.add(beamBetween(prevBot, top, sec.h * 0.7, sec.h * 0.7, metalMat));   // диагональ
      prevTop = top; prevBot = bot;
    }
  }

  // --- Обрешётка (вдоль длины, по верху ферм) ---
  for (let j = 0; j < purlins; j++) {
    const t = j / (purlins - 1);
    const y = yLow + (yHigh - yLow) * t;
    const z = z0 + W * t;
    const a = new THREE.Vector3(x0, y + fermSec.h / 2, z);
    const b = new THREE.Vector3(x0 + L, y + fermSec.h / 2, z);
    frameGroup.add(beamBetween(a, b, scrSec.h, scrSec.h, metalMat));
  }

  // --- Кровля (наклонная плоскость) ---
  const roofType = DATA.roofTypes[p.roofType];
  const transparent = !!roofType?.transparent;
  const roofColor = (colors.roof === 'transparent') ? '#bfe3ea' : (colors.roof || '#363d43');
  const roofMat = new THREE.MeshStandardMaterial({
    color: roofColor,
    metalness: transparent ? 0.0 : 0.35,
    roughness: transparent ? 0.1 : 0.6,
    transparent: transparent,
    opacity: transparent ? 0.45 : 1,
    side: THREE.DoubleSide,
  });
  const slant = Math.sqrt(W * W + rise * rise);
  const roof = new THREE.Mesh(new THREE.PlaneGeometry(L, slant), roofMat);
  roof.receiveShadow = true; roof.castShadow = !transparent;
  // позиционируем плоскость по скату
  roof.position.set(0, (yLow + yHigh) / 2 + fermSec.h, 0);
  roof.rotation.x = -Math.PI / 2 + Math.atan2(rise, W);
  roofGroup.add(roof);

  // авто-подгонка цели камеры
  controls.target.set(0, (yLow + yHigh) / 2, 0);
}

// вписать камеру в габарит (кнопка «по центру»)
export function fitView(p) {
  const L = mm2u(p.length), W = mm2u(p.width), H = mm2u(p.height) + mm2u(p.roofRise);
  const r = Math.max(L, W, H) * 1.3;
  camera.position.set(r * 0.8, H * 0.9 + 3, r);
  controls.target.set(0, H / 2, 0);
  controls.update();
}

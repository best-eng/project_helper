// ============================================================================
//  scene.js — параметрическая 3D-модель навеса (three.js)
//  Форма крыши берётся из shapes.js (арочная / скатные / двускатная).
// ============================================================================

import * as THREE from './vendor/three/three.module.min.js';
import { OrbitControls } from './vendor/three/controls/OrbitControls.js';
import { DATA } from './data.js';
import { shapeModel } from './shapes.js';

let renderer, scene, camera, controls, frameGroup, roofGroup;
let metalMat;

const mm2u = (v) => (Number(v) || 0) / 1000;

export function initScene(canvas) {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setClearColor(0x000000, 0); // прозрачный фон — под ним виден водяной знак
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  scene = new THREE.Scene();
  scene.background = null;

  camera = new THREE.PerspectiveCamera(45, 1, 0.1, 1000);
  camera.position.set(10, 7, 12);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.target.set(0, 1.5, 0);
  window.camera = camera; window.controls = controls; window.scene = scene; window.renderer = renderer;

  scene.add(new THREE.HemisphereLight(0xffffff, 0x8899aa, 0.9));
  const sun = new THREE.DirectionalLight(0xffffff, 1.4);
  sun.position.set(8, 14, 6);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -25, right: 25, top: 25, bottom: -25 });
  scene.add(sun);

  // прозрачный «ловец теней» — на фоне виден водяной знак, как в референсе
  const ground = new THREE.Mesh(
    new THREE.CircleGeometry(60, 64),
    new THREE.ShadowMaterial({ opacity: 0.16 })
  );
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  scene.add(ground);

  metalMat = new THREE.MeshStandardMaterial({ color: 0x1a1a1d, metalness: 0.6, roughness: 0.45 });
  frameGroup = new THREE.Group();
  roofGroup = new THREE.Group();
  scene.add(frameGroup, roofGroup);
  window.frameGroup = frameGroup; window.roofGroup = roofGroup; // для отладки/тестов

  window.addEventListener('resize', onResize);
  onResize();
  animate();
}

function onResize() {
  const el = renderer.domElement;
  const w = el.clientWidth, h = el.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}

// Балка (короб) между двумя точками
function beamBetween(a, b, w, h, mat) {
  const len = a.distanceTo(b);
  if (len < 1e-4) return null;
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, len), mat);
  mesh.castShadow = true; mesh.receiveShadow = true;
  mesh.position.copy(a).add(b).multiplyScalar(0.5);
  mesh.lookAt(b);
  return mesh;
}

// сечение профиля (толщина в 3D), м
function section(key) {
  const m = String(key).split('*');
  const a = Number(m[1]) || 40, b = Number(m[2]) || a;
  return { w: Math.max(a, b) / 1000, h: Math.min(a, b) / 1000 };
}

// Кровля как поверхность, повторяющая профиль (арка/скат/двускат)
function roofRibbon(m, x0, L, yOffset, samples = 40) {
  const pos = [];
  for (let i = 0; i <= samples; i++) {
    const t = i / samples;
    const z = m.z0 + m.W * t;
    const y = m.yAt(t) + yOffset;
    pos.push([x0, y, z], [x0 + L, y, z]);
  }
  const vertices = [], normals = [];
  const flat = pos.flat();
  const idx = [];
  for (let i = 0; i < samples; i++) {
    const a = i * 2, b = i * 2 + 1, c = i * 2 + 2, d = i * 2 + 3;
    idx.push(a, b, c, c, b, d);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(flat, 3));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  return geo;
}

export function updateScene(p, colors) {
  if (!scene) return;
  frameGroup.clear();
  roofGroup.clear();
  metalMat.color.set(colors.metal || '#1a1a1d');

  const L = mm2u(p.length);
  const m = shapeModel(p);
  const { W, z0 } = m;
  const x0 = -L / 2;

  const rows = Math.max(2, Math.round(L / mm2u(p.columnDistance)) + 1);
  const fermsCount = Math.max(2, Math.round(L / mm2u(p.stepFerms)) + 1);
  const purlins = Math.max(2, Math.round(W / mm2u(p.stepScreed)) + 1);

  const postSec = section(p.post);
  const beamSec = section(p.beam);
  const fermSec = section(p.ferm);
  const scrSec = section(p.screed);

  // --- Колонны (перед z0 высотой postFront, зад z0+W высотой postBack) ---
  for (let i = 0; i < rows; i++) {
    const x = x0 + (L * i) / (rows - 1);
    addPost(x, z0, m.postFront, postSec);
    addPost(x, z0 + W, m.postBack, postSec);
  }
  function addPost(x, z, top, sec) {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(sec.w, top, sec.h), metalMat);
    mesh.castShadow = true; mesh.position.set(x, top / 2, z);
    frameGroup.add(mesh);
  }

  // --- Прогоны (по краям крыши вдоль длины) ---
  [0, 1].forEach(edge => {
    const y = m.yAt(edge), z = z0 + W * edge;
    const mesh = beamBetween(new THREE.Vector3(x0, y, z), new THREE.Vector3(x0 + L, y, z), beamSec.w, beamSec.h, metalMat);
    if (mesh) frameGroup.add(mesh);
  });

  // --- Фермы (по профилю формы) ---
  const M = 14; // сегментов пояса
  for (let i = 0; i < fermsCount; i++) {
    const x = x0 + (L * i) / (fermsCount - 1);
    addFerm(x);
  }
  function addFerm(x) {
    const topPts = [], botPts = [];
    for (let k = 0; k <= M; k++) {
      const t = k / M, z = z0 + W * t;
      topPts.push(new THREE.Vector3(x, m.yAt(t), z));
      if (m.bottomYAt) botPts.push(new THREE.Vector3(x, m.bottomYAt(t), z));
    }
    // верхний пояс
    for (let k = 0; k < M; k++) frameGroup.add(beamBetween(topPts[k], topPts[k + 1], fermSec.w, fermSec.h, metalMat));
    if (m.bottomYAt) {
      // нижний пояс
      for (let k = 0; k < M; k++) frameGroup.add(beamBetween(botPts[k], botPts[k + 1], fermSec.w, fermSec.h, metalMat));
      // решётка: вертикали + диагонали
      const web = fermSec.h * 0.7;
      for (let k = 0; k <= M; k++) {
        if (topPts[k].y - botPts[k].y > 0.02) frameGroup.add(beamBetween(topPts[k], botPts[k], web, web, metalMat));
        if (k < M) frameGroup.add(beamBetween(botPts[k], topPts[k + 1], web, web, metalMat));
      }
    }
  }

  // --- Обрешётка (вдоль длины, поверх профиля) ---
  for (let j = 0; j < purlins; j++) {
    const t = j / (purlins - 1), z = z0 + W * t, y = m.yAt(t) + fermSec.h / 2;
    frameGroup.add(beamBetween(new THREE.Vector3(x0, y, z), new THREE.Vector3(x0 + L, y, z), scrSec.h, scrSec.h, metalMat));
  }

  // --- Кровля (поверхность по профилю) ---
  const roofType = DATA.roofTypes[p.roofType];
  const transparent = !!roofType?.transparent;
  const roofColor = (colors.roof === 'transparent') ? '#bfe3ea' : (colors.roof || '#363d43');
  const roofMat = new THREE.MeshStandardMaterial({
    color: roofColor,
    metalness: transparent ? 0.0 : 0.35,
    roughness: transparent ? 0.1 : 0.6,
    transparent, opacity: transparent ? 0.45 : 1,
    side: THREE.DoubleSide,
  });
  const roof = new THREE.Mesh(roofRibbon(m, x0, L, fermSec.h + 0.02), roofMat);
  roof.receiveShadow = true; roof.castShadow = !transparent;
  roofGroup.add(roof);

  controls.target.set(0, (m.postFront + m.postBack) / 2 + 0.4, 0);
}

export function fitView(p) {
  const L = mm2u(p.length);
  const m = shapeModel(p);
  const top = Math.max(m.postFront, m.postBack) + 0.6;
  const r = Math.max(L, m.W, top) * 1.35;
  camera.position.set(r * 0.75, top * 0.9 + 2.5, r);
  controls.target.set(0, top / 2, 0);
  controls.update();
}

/* 格斗机器人装配台 · 空台逐件装配原型
   车架框常驻；玩家点零件自动装到预设位置；无孔位选择。无战斗逻辑。 */

/* ---------- 1. 零件数据 ---------- */
const PARTS = {
  chassis: [
    { id: 'skeleton', name: '基础车架框', desc: '常驻骨架 · 三角减重孔', mass: 2.4, cog: 0.56, rigidity: 0.85, ground: 0.70, h: 0.78 },
    { id: 'low',      name: '低矮车架框', desc: '重心更低 · 内部空间小', mass: 2.2, cog: 0.32, rigidity: 0.78, ground: 0.88, h: 0.62 },
    { id: 'heavy',    name: '加固车架框', desc: '厚筋板 · 可扛重武器',   mass: 3.8, cog: 0.60, rigidity: 1.50, ground: 0.58, h: 0.86 },
    { id: 'wide',     name: '宽体车架框', desc: '更宽 · 侧板面积大',     mass: 3.1, cog: 0.54, rigidity: 1.10, ground: 0.66, h: 0.78 }
  ],
  bottom: [
    { id: 'skid',    name: '防滑平板底', desc: '均衡 · 基础防护',       mass: 0.9, tough: 0.95, ground: 0.62 },
    { id: 'light',   name: '减重孔底板', desc: '最轻 · 强度一般',       mass: 0.5, tough: 0.65, ground: 0.78 },
    { id: 'armor',   name: '装甲底板',   desc: '厚实 · 重量明显',       mass: 1.6, tough: 1.50, ground: 0.50 },
    { id: 'wedge',   name: '楔形铲底',   desc: '贴地 · 兼作前铲',       mass: 1.1, tough: 1.00, ground: 0.95 }
  ],
  mount: [
    { id: 'std',   name: '标准武器架', desc: '通用 · 承重一般',       mass: 0.7, height: 0.00, cap: 1.2 },
    { id: 'heavy', name: '加固武器架', desc: '双筋板 · 可装重武器',   mass: 1.2, height: 0.00, cap: 2.4 },
    { id: 'high',  name: '高举升架',   desc: '转轴抬高 · 打顶用',     mass: 0.9, height: 0.22, cap: 1.5 }
  ],
  weapon: [
    { id: 'drum',       name: '转鼓',       desc: '起转快 · 连续挑打', mass: 1.4, spinup: 1.35, impulse: 0.85, energy: 26, kind: 'drum' },
    { id: 'vertical',   name: '垂直圆盘',   desc: '一击抛飞 · 起转慢', mass: 2.0, spinup: 0.62, impulse: 1.55, energy: 34, kind: 'vertical' },
    { id: 'horizontal', name: '水平转杆',   desc: '伤害最高 · 起转慢', mass: 2.3, spinup: 0.48, impulse: 1.75, energy: 40, kind: 'horizontal' },
    { id: 'hammer',     name: '破甲锤',     desc: '长臂砸顶',          mass: 1.8, spinup: 0.90, impulse: 1.40, energy: 22, kind: 'hammer' }
  ],
  plow: [
    { id: 'wedge', name: '钢楔前铲', desc: '贴地 · 铲到车底', mass: 0.9, ground: 0.85, deflect: 0.55 },
    { id: 'wide',  name: '宽铲',     desc: '挡转武器 · 推车', mass: 1.3, ground: 0.60, deflect: 0.80 }
  ],
  armor: [
    { id: 'aluminum', name: '铝板',   desc: '最轻 · 基础防护', mass: 0.8, tough: 0.80 },
    { id: 'titanium', name: '钛合金', desc: '又轻又硬',        mass: 1.1, tough: 1.15 },
    { id: 'steel',    name: '耐磨钢', desc: '最硬最重',        mass: 1.8, tough: 1.50 }
  ],
  wheel: [
    { id: 'hard', name: '小硬轮',   desc: '最快 · 抓地差', mass: 0.6, grip: 0.60, radius: 26 },
    { id: 'poly', name: '聚氨酯轮', desc: '均衡',          mass: 0.9, grip: 0.85, radius: 32 },
    { id: 'foam', name: '大泡沫轮', desc: '抓地强 · 耐打', mass: 1.3, grip: 1.10, radius: 38 }
  ],
  motor: [
    { id: 'brush',       name: '有刷电机', desc: '基础动力',           mass: 1.0, power: 1.00, spin: 1.00, energy: 18 },
    { id: 'brushless',   name: '无刷电机', desc: '动力 +25 · 起转快',  mass: 1.2, power: 1.25, spin: 1.30, energy: 26 },
    { id: 'competition', name: '竞赛电机', desc: '动力 +50 · 吃电凶',  mass: 1.5, power: 1.50, spin: 1.65, energy: 38 }
  ]
};

const CATS = [
  { id: 'chassis', label: '车架框' },
  { id: 'bottom',  label: '底板' },
  { id: 'mount',   label: '武器架' },
  { id: 'weapon',  label: '武器' },
  { id: 'plow',    label: '前铲' },
  { id: 'armor',   label: '装甲' },
  { id: 'wheel',   label: '轮子' },
  { id: 'motor',   label: '电机' }
];

const PAINTS = [
  { id: 'orange', name: '警示橙', hex: '#ff6b2c' },
  { id: 'steel',  name: '钢灰',   hex: '#9fb0bd' },
  { id: 'olive',  name: '军绿',   hex: '#8b9c6a' },
  { id: 'red',    name: '信号红', hex: '#d94f4f' },
  { id: 'sand',   name: '沙黄',   hex: '#d7b56a' }
];

const LIMIT = 13.6;
const ZERO = { mass: 0, cog: 0.55, rigidity: 0.6, ground: 0, tough: 0.6, grip: 0.6,
  radius: 32, power: 0, spin: 0, spinup: 0, impulse: 0, energy: 0, h: 0.78, kind: 'none', height: 0 };

/* ---------- 2. 状态 ---------- */
const state = {
  installed: { chassis: 'skeleton' },
  cat: 'chassis', thick: 1.0, angle: 50, paint: 'orange'
};

const $ = (id) => document.getElementById(id);
const g = (cat) => state.installed[cat]
  ? (PARTS[cat].find(p => p.id === state.installed[cat]) || ZERO)
  : ZERO;

function install(cat, id) {
  if (!PARTS[cat] || !PARTS[cat].some(p => p.id === id)) return;
  if (cat === 'weapon' && !state.installed.mount) state.installed.mount = 'std';
  state.installed[cat] = id;
}
function uninstall(cat) {
  if (cat === 'chassis') state.installed.chassis = 'skeleton';
  else delete state.installed[cat];
}

/* ---------- 3. 指标推导 ---------- */
function compute() {
  const c = g('chassis'), b = g('bottom'), m = g('motor'), w = g('weapon');
  const p = g('plow'), a = g('armor'), wh = g('wheel'), mt = g('mount');

  const thicknessMass = (state.thick - 1) * 1.4;
  const mass = CATS.reduce((sum, cat) => sum + g(cat.id).mass, 0) + thicknessMass;

  const rigidity = c.rigidity * state.thick * (0.65 + 0.35 * b.tough) * (0.8 + 0.2 * a.tough);
  const cog = c.cog * (0.85 + 0.15 * state.thick) - (state.angle - 50) / 500 + mt.height * 0.12;
  const ground = Math.min(1, b.ground * 0.55 + p.ground * 0.25 + (wh.radius - 26) / 160);

  const antiFlip = clamp01(1 - cog * 0.9 + wh.grip * 0.28 + (mass / LIMIT) * 0.16);
  const spinUp = w.spinup ? clamp01(w.spinup * (m.spin || 0.55)) : 0;
  const push = clamp01(m.power * (1.35 - mass / LIMIT * 0.5) * wh.grip * 0.7);
  const structure = clamp01(rigidity / 1.7);
  const energy = m.energy + w.energy;

  return {
    mass, energy, cog, ground, rigidity,
    gauges: [
      { name: '贴地性', val: ground, note: state.installed.bottom ? '底板与前铲共同决定' : '尚未安装底板' },
      { name: '抗掀翻', val: antiFlip, note: '重心与抓地共同决定' },
      { name: '起转速度', val: spinUp, note: state.installed.weapon ? '电机 × 武器惯量' : '尚未安装武器' },
      { name: '推重比', val: push, note: state.installed.motor ? '动力减去自重负担' : '尚未安装电机' },
      { name: '结构强度', val: structure, note: '车架 × 底板 × 装甲' }
    ]
  };
}
function clamp01(x) { return Math.max(0, Math.min(1, x)); }
const pct = (x) => Math.round(x * 100);

/* ---------- 4. 界面渲染 ---------- */
function renderNav() {
  $('catNav').innerHTML = CATS.map(c =>
    `<button class="cat-btn ${c.id === state.cat ? 'on' : ''}" data-cat="${c.id}" type="button" aria-pressed="${c.id === state.cat}">${c.label}</button>`
  ).join('');
}
function renderOptions() {
  $('optList').innerHTML = PARTS[state.cat].map(p => {
    const on = state.installed[state.cat] === p.id;
    return `<button class="opt ${on ? 'installed' : ''}" data-id="${p.id}" type="button" role="listitem">
      <span class="opt-main"><span class="opt-name">${p.name}</span><span class="opt-desc">${p.desc}</span></span>
      <span class="opt-mass">${on ? '已装 · ' : ''}${p.mass > 0 ? p.mass.toFixed(1) + ' kg' : '—'}</span>
    </button>`;
  }).join('');
}
function renderInstalled() {
  const entries = CATS.filter(c => state.installed[c.id] && c.id !== 'chassis');
  $('installedCount').textContent = `${entries.length + 1} 项`;
  $('installedList').innerHTML =
    `<span class="installed-chip"><b>车架框</b> ${g('chassis').name}<button class="installed-x" data-remove="chassis" type="button" title="恢复基础框">×</button></span>` +
    (entries.length ? entries.map(c =>
      `<span class="installed-chip"><b>${c.label}</b> ${g(c.id).name}<button class="installed-x" data-remove="${c.id}" type="button" title="卸下">×</button></span>`
    ).join('') : `<span class="installed-empty">暂无外挂零件</span>`);
}
function renderSwatches() {
  $('swatches').innerHTML = PAINTS.map(p =>
    `<button class="swatch ${state.paint === p.id ? 'on' : ''}" data-paint="${p.id}" type="button" title="${p.name}" aria-label="${p.name}" aria-checked="${state.paint === p.id}" role="radio">
      <span style="background:${p.hex}"></span>
    </button>`).join('');
}
function renderGauges(d) {
  $('gaugeList').innerHTML = d.gauges.map(x => `
    <div class="gauge">
      <div class="gauge-head"><span class="gauge-name">${x.name}</span><span class="gauge-val">${pct(x.val)}</span></div>
      <div class="gauge-track"><div class="gauge-fill" style="width:${pct(x.val)}%"></div></div>
      <div class="gauge-note">${x.note}</div>
    </div>`).join('');
}
function renderBudget(d) {
  $('massNow').textContent = d.mass.toFixed(1);
  $('budgetFill').style.width = Math.min(100, d.mass / LIMIT * 100) + '%';
  $('budget').classList.toggle('over', d.mass > LIMIT + 0.04);
  $('energyFill').style.width = Math.min(100, d.energy) + '%';
  $('energyVal').textContent = Math.round(d.energy) + ' / 100';

  const verdict = $('verdict');
  verdict.classList.remove('over', 'warn');
  if (d.mass > LIMIT + 0.04) {
    verdict.classList.add('over');
    $('verdictTag').textContent = '超重';
    $('verdictText').textContent = `超出 ${(d.mass - LIMIT).toFixed(1)} kg。需要卸掉零件或换更轻的板件。`;
  } else if (d.mass > LIMIT * 0.92) {
    verdict.classList.add('warn');
    $('verdictTag').textContent = '接近上限';
    $('verdictText').textContent = '重量快用完了，剩下的预算只够小改。';
  } else {
    $('verdictTag').textContent = '装配中';
    $('verdictText').textContent = `已装 ${CATS.filter(c => state.installed[c.id]).length} 类零件，仍在重量预算内。`;
  }
  $('footSpec').textContent = `${CATS.filter(c => state.installed[c.id]).length} 类零件 · ${d.mass.toFixed(1)} kg`;
}
function renderLabels() {
  const names = CATS.filter(c => state.installed[c.id]).map(c => g(c.id).name);
  $('buildName').textContent = names.length > 1 ? names.join(' · ') : '车架框 · 尚未安装零件';
}
function renderThickAngle() {
  $('thickOut').textContent = state.thick < 0.85 ? '薄' : state.thick > 1.25 ? '厚' : '标准';
  $('angleOut').textContent = state.angle < 30 ? '平直' : state.angle > 70 ? '陡楔' : '标准';
}

/* ---------- 5. Three.js 场景 ---------- */
const stageEl = $('stage');
const canvas = $('scene3d');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.outputEncoding = THREE.sRGBEncoding;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.setClearColor(0x000000, 0);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(38, 16 / 9, 0.1, 100);
camera.position.set(5.6, 3.9, 6.2);
const controls = new THREE.OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.minDistance = 3.6;
controls.maxDistance = 14;
controls.maxPolarAngle = Math.PI / 2 - 0.03;
controls.target.set(0, 0.85, 0);
controls.autoRotateSpeed = 1.2;
controls.update();

scene.add(new THREE.AmbientLight(0xffffff, 0.42));
scene.add(new THREE.HemisphereLight(0xc8d8e8, 0x2a211a, 0.5));
const keyLight = new THREE.DirectionalLight(0xffd9b0, 1.45);
keyLight.position.set(4.5, 7, 5);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
keyLight.shadow.camera.left = -5; keyLight.shadow.camera.right = 5;
keyLight.shadow.camera.top = 5; keyLight.shadow.camera.bottom = -5;
keyLight.shadow.bias = -0.0015;
scene.add(keyLight);
const rimLight = new THREE.DirectionalLight(0x86b4ff, 0.55);
rimLight.position.set(-5, 3, -4);
scene.add(rimLight);
const accentLight = new THREE.PointLight(0xff6b2c, 0.75, 12);
accentLight.position.set(1.5, 1.6, 3.2);
scene.add(accentLight);

const floorMesh = new THREE.Mesh(
  new THREE.CircleGeometry(3.7, 64),
  new THREE.MeshStandardMaterial({ color: 0x100e0c, roughness: 0.94, metalness: 0.1 })
);
floorMesh.rotation.x = -Math.PI / 2;
floorMesh.position.y = -0.012;
floorMesh.receiveShadow = true;
scene.add(floorMesh);
const ring = new THREE.Mesh(new THREE.RingGeometry(3.62, 3.7, 64),
  new THREE.MeshBasicMaterial({ color: 0x4a4238, side: THREE.DoubleSide }));
ring.rotation.x = -Math.PI / 2; ring.position.y = 0.002; scene.add(ring);
const grid = new THREE.GridHelper(7.2, 18, 0x574d40, 0x332d26);
grid.position.y = 0.005; grid.material.transparent = true; grid.material.opacity = 0.42;
scene.add(grid);

const robotRoot = new THREE.Group();
scene.add(robotRoot);
let explodeGroups = [], spinRef = null, explodeT = 0, explodeTarget = 0;
const tmpV = new THREE.Vector3();

function mat(color, metal = 0.72, rough = 0.42) {
  return new THREE.MeshStandardMaterial({ color, metalness: metal, roughness: rough });
}
function addEdges(mesh, opacity = 0.55, color = 0x0d0b09) {
  mesh.add(new THREE.LineSegments(
    new THREE.EdgesGeometry(mesh.geometry, 30),
    new THREE.LineBasicMaterial({ color, transparent: true, opacity })
  ));
}
function addMesh(geo, material, parent, x, y, z, rx = 0, ry = 0, rz = 0) {
  const mesh = new THREE.Mesh(geo, material);
  mesh.position.set(x, y, z); mesh.rotation.set(rx, ry, rz);
  mesh.castShadow = true; mesh.receiveShadow = true;
  parent.add(mesh); return mesh;
}
function box(w, h, d, color, parent, x, y, z, edges = true, metal = 0.72, rough = 0.42) {
  const m = addMesh(new THREE.BoxGeometry(w, h, d), mat(color, metal, rough), parent, x, y, z);
  if (edges) addEdges(m); return m;
}
function cyl(rt, rb, h, seg, color, parent, x, y, z, rx = 0, ry = 0, rz = 0, edges = true) {
  const m = addMesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat(color, 0.75, 0.38), parent, x, y, z, rx, ry, rz);
  if (edges) addEdges(m, 0.4); return m;
}
function roundedShape(w, h, r) {
  const s = new THREE.Shape(), x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return s;
}
function triHoles(s, w, h, n) {
  for (let i = 0; i < n; i++) {
    const cx = (i - (n - 1) / 2) * (w / (n + 0.45));
    const p = new THREE.Path();
    p.moveTo(cx - 0.11, -h * 0.20);
    p.lineTo(cx, h * 0.20);
    p.lineTo(cx + 0.11, -h * 0.20);
    p.closePath();
    s.holes.push(p);
  }
}
function plate(parent, w, h, d, color, x, y, z, holes = 0, rx = 0, ry = 0, rz = 0) {
  const shape = roundedShape(w, h, Math.min(0.09, Math.min(w, h) * 0.12));
  if (holes) triHoles(shape, w, h, holes);
  const geo = new THREE.ExtrudeGeometry(shape, { depth: d, bevelEnabled: false, curveSegments: 3 });
  geo.translate(0, 0, -d / 2);
  const m = addMesh(geo, mat(color, 0.7, 0.44), parent, x, y, z, rx, ry, rz);
  addEdges(m, 0.45); return m;
}
function extrudeSide(parent, pts, depth, color, x = 0, y = 0, z = 0) {
  const s = new THREE.Shape();
  s.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) s.lineTo(pts[i][0], pts[i][1]);
  s.closePath();
  const geo = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: false, curveSegments: 2 });
  geo.translate(0, 0, -depth / 2);
  const m = addMesh(geo, mat(color, 0.7, 0.44), parent, x, y, z);
  addEdges(m, 0.45); return m;
}
function bolts(parent, xs, y, z, color = 0xbfb6a6) {
  xs.forEach(x => cyl(0.035, 0.035, 0.045, 8, color, parent, x, y, z, Math.PI / 2, 0, 0, false));
}
function makeGroup(ex, ey, ez) {
  const g = new THREE.Group();
  g.userData.explode = new THREE.Vector3(ex, ey, ez);
  robotRoot.add(g); explodeGroups.push(g); return g;
}
function clearRobot() {
  while (robotRoot.children.length) {
    const child = robotRoot.children.pop();
    child.traverse(n => {
      if (n.geometry) n.geometry.dispose();
      if (n.material) (Array.isArray(n.material) ? n.material : [n.material]).forEach(m => m.dispose());
    });
  }
  explodeGroups = []; spinRef = null;
}

function buildRobot(d) {
  clearRobot();
  const c = g('chassis'), b = g('bottom'), m = g('motor'), w = g('weapon');
  const p = g('plow'), a = g('armor'), wh = g('wheel'), mt = g('mount');
  const paint = PAINTS.find(x => x.id === state.paint).hex;
  const bodyPaint = new THREE.Color(paint).lerp(new THREE.Color(0x2a2622), 0.34);
  const platePaint = new THREE.Color(paint).lerp(new THREE.Color(0xffffff), 0.22);

  const L = 3.4, W = 1.9;
  const wheelR = wh.radius * 0.0135;
  const bodyBottom = wheelR * 0.86;
  const bodyH = c.h * (0.82 + 0.18 * state.thick);
  const bodyTop = bodyBottom + bodyH;
  const midY = (bodyBottom + bodyTop) / 2;

  /* 车架框：侧板带三角减重孔 + 上下纵梁 + 横梁 */
  const frameG = makeGroup(0, 0, 0);
  const railH = bodyH * (c.id === 'heavy' ? 1.0 : 0.9);
  [-1, 1].forEach(s => {
    plate(frameG, L - 0.1, railH, c.id === 'heavy' ? 0.14 : 0.1, bodyPaint, 0, midY, s * (W / 2 - 0.11), 4);
    bolts(frameG, [-L / 2 + 0.22, -0.55, 0.55, L / 2 - 0.22], midY + railH / 2 - 0.1, s * (W / 2 - 0.02));
  });
  [-1, 1].forEach(s => box(L - 0.1, 0.09, 0.16, bodyPaint, frameG, 0, s > 0 ? bodyTop - 0.05 : bodyBottom + 0.05, 0));
  [-1.15, 0, 1.15].forEach(x => box(0.14, bodyH - 0.16, W - 0.26, bodyPaint, frameG, x, midY, 0));

  /* 底板 */
  if (state.installed.bottom) {
    const bg = makeGroup(0, -0.22, 0);
    if (b.id === 'wedge') {
      extrudeSide(bg, [[-L / 2 + 0.1, -0.03], [L / 2 + 0.16, -0.16], [-L / 2 + 0.1, 0.13]],
        W - 0.14, bodyPaint, 0, bodyBottom, 0);
      box(0.08, 0.07, W - 0.1, 0xf0a46a, bg, L / 2 + 0.12, bodyBottom - 0.12, 0, false, 0.4, 0.3);
    } else {
      const holes = b.id === 'light' ? 5 : b.id === 'skid' ? 3 : 0;
      plate(bg, L - 0.18, W - 0.14, b.id === 'armor' ? 0.11 : 0.06,
        b.id === 'armor' ? platePaint : bodyPaint, 0, bodyBottom + 0.03, 0, holes, -Math.PI / 2);
      if (b.id === 'armor') [-1.2, 0, 1.2].forEach(x => box(0.18, 0.12, W - 0.2, platePaint, bg, x, bodyBottom + 0.12, 0));
    }
  }

  /* 前铲 */
  if (state.installed.plow) {
    const pg = makeGroup(1.35, -0.1, 0);
    const tipX = L / 2 + (p.id === 'wedge' ? 0.72 : 0.48);
    const tipY = p.id === 'wedge' ? 0.045 : 0.17;
    extrudeSide(pg, [[L / 2 - 0.06, bodyBottom + 0.02], [tipX, tipY],
      [L / 2 - 0.06, bodyBottom + (p.id === 'wedge' ? 0.3 : 0.62)]],
      W + 0.18, new THREE.Color(paint).lerp(new THREE.Color(0xffffff), 0.12));
    if (p.id === 'wide') box(0.11, 0.5, W + 0.3, platePaint, pg, L / 2, bodyBottom + 0.55, 0);
    box(0.07, 0.07, W + 0.2, 0xf0a46a, pg, tipX - 0.03, tipY + 0.04, 0, false, 0.4, 0.3);
  }

  /* 轮子：整车四个一起装 */
  if (state.installed.wheel) {
    const wg = makeGroup(0, -0.45, 0);
    [-1.12, 1.12].forEach(cx => [-1, 1].forEach(s => {
      const cz = s * (W / 2 + 0.1);
      cyl(wheelR, wheelR, 0.24, 24, 0x211e1a, wg, cx, wheelR, cz, Math.PI / 2);
      cyl(wheelR * 0.52, wheelR * 0.52, 0.26, 16, paint, wg, cx, wheelR, cz, Math.PI / 2, 0, 0, false);
      for (let k = 0; k < 3; k++) {
        const spoke = box(0.045, wheelR * 1.44, 0.05, 0x3a352e, wg, cx, wheelR, cz + s * 0.14, false);
        spoke.rotation.z = k * Math.PI / 3;
      }
      cyl(0.055, 0.055, 0.28, 10, 0x0f0d0b, wg, cx, wheelR, cz, Math.PI / 2, 0, 0, false);
    }));
  }

  /* 装甲：侧板 */
  if (state.installed.armor) {
    const ag = makeGroup(0, 0.9, 0.3);
    const layers = a.id === 'steel' ? 3 : a.id === 'titanium' ? 2 : 1;
    for (let i = 0; i < layers; i++) {
      [-1, 1].forEach(s => plate(ag, L * 0.74, 0.17, 0.05, platePaint, -0.05,
        bodyBottom + 0.24 + i * 0.19, s * (W / 2 + 0.03 + i * 0.012)));
    }
    plate(ag, L * 0.62, W * 0.78, 0.06, platePaint, -0.12, bodyTop + 0.05, 0, 0, -Math.PI / 2);
  }

  /* 电机与电池 */
  if (state.installed.motor) {
    const mg = makeGroup(-0.85, 0.75, 0);
    const motorR = 0.15 * m.power;
    cyl(motorR, motorR, 0.44, 16, 0x35302a, mg, -0.78, bodyTop - 0.02, 0.36, 0, 0, Math.PI / 2);
    cyl(motorR * 1.12, motorR * 1.12, 0.08, 16, paint, mg, -0.56, bodyTop - 0.02, 0.36, 0, 0, Math.PI / 2, false);
    box(0.68, 0.19, 0.42, 0x2b2824, mg, 0.52, bodyTop - 0.06, -0.34);
  }

  /* 武器架 + 武器 */
  if (state.installed.mount) {
    const mg = makeGroup(0.85, 1.5, 0);
    const pivotY = bodyTop + mt.height + 0.34;
    [-1, 1].forEach(s => {
      box(0.46, pivotY - bodyTop + 0.1, 0.07, mt.id === 'heavy' ? platePaint : bodyPaint,
        mg, 0.28, (bodyTop + pivotY) / 2, s * 0.28);
      cyl(0.055, 0.055, 0.09, 10, 0x1b1815, mg, 0.28, bodyTop + 0.08, s * 0.28, Math.PI / 2, 0, 0, false);
    });
    box(0.14, 0.14, 0.62, bodyPaint, mg, 0.28, bodyTop + 0.08, 0);
    cyl(0.085, 0.085, 0.72, 12, 0x1b1815, mg, 0.28, pivotY, 0, Math.PI / 2, 0, 0, false);

    if (state.installed.weapon) {
      const spinner = new THREE.Group();
      spinner.position.set(0.28, pivotY, 0);
      mg.add(spinner);
      const spinVal = clamp01(w.spinup * (m.spin || 0.55));
      if (w.kind === 'drum' || w.kind === 'vertical') {
        const r = w.kind === 'drum' ? 0.4 : 0.52;
        const thickW = w.kind === 'drum' ? 0.9 : 0.16;
        cyl(r, r, thickW, 24, paint, spinner, 0, 0, 0, Math.PI / 2);
        const teeth = w.kind === 'drum' ? 10 : 8;
        for (let k = 0; k < teeth; k++) {
          const a2 = k * Math.PI * 2 / teeth;
          const tx = Math.cos(a2) * (r + 0.035), ty = Math.sin(a2) * (r + 0.035);
          if (w.kind === 'drum') {
            for (let z = -0.32; z <= 0.33; z += 0.32)
              cyl(0.05, 0.05, 0.16, 8, platePaint, spinner, tx, ty, z, Math.PI / 2, 0, 0, false);
          } else cyl(0.06, 0.06, 0.22, 8, platePaint, spinner, tx, ty, 0, Math.PI / 2, 0, 0, false);
        }
        cyl(0.09, 0.09, thickW + 0.06, 12, 0x1b1815, spinner, 0, 0, 0, Math.PI / 2, 0, 0, false);
        spinRef = { obj: spinner, axis: 'z', speed: 1.4 + spinVal * 3.4, mode: 'spin' };
      } else if (w.kind === 'horizontal') {
        cyl(0.38, 0.38, 0.11, 24, paint, spinner, 0, 0, 0);
        box(1.5, 0.13, 0.22, platePaint, spinner, 0, 0, 0);
        [-1, 1].forEach(s => box(0.22, 0.15, 0.3, paint, spinner, s * 0.74, 0, 0));
        spinRef = { obj: spinner, axis: 'y', speed: 1.1 + spinVal * 2.8, mode: 'spin' };
      } else if (w.kind === 'hammer') {
        const pivot = new THREE.Group(); spinner.add(pivot);
        cyl(0.11, 0.11, 0.4, 12, 0x1b1815, pivot, 0, 0, 0, Math.PI / 2, 0, 0, false);
        box(1.16, 0.13, 0.15, platePaint, pivot, 0.56, 0.06, 0);
        box(0.44, 0.36, 0.5, paint, pivot, 1.16, 0.06, 0);
        spinRef = { obj: pivot, axis: 'z', speed: 2.4, mode: 'hammer' };
      }
    }
  }

  /* 重心标记 */
  const cgG = makeGroup(0, 0, 0);
  const cgY = bodyBottom + bodyH * (0.35 + d.cog * 0.4);
  cgG.position.set(0, cgY, 0);
  cgG.add(new THREE.Mesh(new THREE.SphereGeometry(0.085, 12, 8),
    new THREE.MeshBasicMaterial({ color: 0xff6b2c, wireframe: true })));
  const lineGeo = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, -cgY + 0.02, 0)
  ]);
  const cgLine = new THREE.Line(lineGeo, new THREE.LineDashedMaterial({
    color: 0xff6b2c, dashSize: 0.09, gapSize: 0.07, transparent: true, opacity: 0.6
  }));
  cgLine.computeLineDistances(); cgG.add(cgLine);
}

/* 视角 */
const VIEWS = {
  iso:   { p: [5.6, 3.9, 6.2], t: [0, 0.85, 0], label: 'ISO VIEW / 等轴' },
  side:  { p: [0.02, 1.05, 8.2], t: [0, 0.82, 0], label: 'SIDE VIEW / 侧视' },
  top:   { p: [0.01, 9.6, 0.01], t: [0, 0.5, 0], label: 'TOP VIEW / 顶视' },
  front: { p: [8.4, 1.5, 0.02], t: [0, 0.82, 0], label: 'FRONT VIEW / 正视' }
};
function setView(name) {
  const v = VIEWS[name]; if (!v) return;
  camera.position.set(v.p[0], v.p[1], v.p[2]);
  camera.up.set(0, name === 'top' ? 0 : 1, name === 'top' ? -1 : 0);
  controls.target.set(v.t[0], v.t[1], v.t[2]);
  controls.update();
  $('viewStamp').textContent = v.label;
  document.querySelectorAll('[data-view]').forEach(b => b.classList.toggle('on', b.dataset.view === name));
}
function resizeScene() {
  const w = stageEl.clientWidth, h = stageEl.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h, false);
  camera.aspect = w / h; camera.updateProjectionMatrix();
}
new ResizeObserver(resizeScene).observe(stageEl);
resizeScene();

const clock = new THREE.Clock();
function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);
  if (spinRef) {
    if (spinRef.mode === 'hammer') spinRef.obj.rotation.z = -0.55 + Math.sin(clock.elapsedTime * 2.3) * 0.62;
    else spinRef.obj.rotation[spinRef.axis] += spinRef.speed * dt;
  }
  explodeT += (explodeTarget - explodeT) * 0.11;
  explodeGroups.forEach(g => {
    tmpV.copy(g.userData.explode).multiplyScalar(explodeT);
    g.position.lerp(tmpV, 0.16);
  });
  controls.update();
  renderer.render(scene, camera);
}
animate();

/* ---------- 6. 事件 ---------- */
function render() {
  const d = compute();
  renderNav(); renderOptions(); renderInstalled(); renderSwatches();
  renderGauges(d); renderBudget(d); renderLabels(); renderThickAngle();
  buildRobot(d);
}
$('catNav').addEventListener('click', e => {
  const b = e.target.closest('[data-cat]'); if (!b) return;
  state.cat = b.dataset.cat; render();
});
$('optList').addEventListener('click', e => {
  const b = e.target.closest('[data-id]'); if (!b) return;
  install(state.cat, b.dataset.id); render();
});
$('installedList').addEventListener('click', e => {
  const b = e.target.closest('[data-remove]'); if (!b) return;
  uninstall(b.dataset.remove); render();
});
$('swatches').addEventListener('click', e => {
  const b = e.target.closest('[data-paint]'); if (!b) return;
  state.paint = b.dataset.paint; render();
});
$('clearBtn').addEventListener('click', () => {
  state.installed = { chassis: 'skeleton' }; render();
});
$('thickRange').addEventListener('input', e => { state.thick = parseFloat(e.target.value); render(); });
$('angleRange').addEventListener('input', e => { state.angle = parseFloat(e.target.value); render(); });
$('resetBtn').addEventListener('click', () => {
  state.installed = { chassis: 'skeleton' };
  state.thick = 1; state.angle = 50; state.paint = 'orange';
  $('thickRange').value = 1; $('angleRange').value = 50;
  render(); setView('iso');
});
document.querySelectorAll('[data-view]').forEach(b => b.addEventListener('click', () => {
  setView(b.dataset.view);
  controls.autoRotate = false;
  $('spinBtn').classList.remove('on'); $('spinBtn').setAttribute('aria-pressed', 'false');
}));
$('spinBtn').addEventListener('click', e => {
  controls.autoRotate = !controls.autoRotate;
  e.currentTarget.classList.toggle('on', controls.autoRotate);
  e.currentTarget.setAttribute('aria-pressed', String(controls.autoRotate));
});
$('explodeBtn').addEventListener('click', e => {
  explodeTarget = explodeTarget > 0.5 ? 0 : 1;
  e.currentTarget.classList.toggle('on', explodeTarget > 0.5);
  e.currentTarget.setAttribute('aria-pressed', String(explodeTarget > 0.5));
});

/* URL 预设：?chassis=low&bottom=wedge&weapon=hammer&view=side&explode=1 */
const qs = new URLSearchParams(location.search);
CATS.forEach(c => { if (qs.has(c.id)) install(c.id, qs.get(c.id)); });
if (qs.has('paint') && PAINTS.some(p => p.id === qs.get('paint'))) state.paint = qs.get('paint');
if (qs.has('thick')) {
  state.thick = Math.max(0.7, Math.min(1.6, parseFloat(qs.get('thick')) || 1));
  $('thickRange').value = String(state.thick);
}
if (qs.has('angle')) {
  state.angle = Math.max(0, Math.min(100, parseFloat(qs.get('angle')) || 50));
  $('angleRange').value = String(state.angle);
}
render();
if (qs.has('view') && VIEWS[qs.get('view')]) setView(qs.get('view'));
if (qs.get('explode') === '1') {
  explodeTarget = 1;
  $('explodeBtn').classList.add('on');
  $('explodeBtn').setAttribute('aria-pressed', 'true');
}
requestAnimationFrame(() => {
  document.querySelectorAll('.reveal').forEach(el => el.classList.add('in'));
});

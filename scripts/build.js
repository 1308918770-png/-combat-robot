/* 装配台：把拆解出的零件做成可逐件安装的对象 */
(function () {
  'use strict';

  var GLB_URL = 'parts-check/ai3d/parts_glb/robot_parts.glb';

  /* ---------- 零件定义 ---------- */
  var PARTS = [
    { key: 'frame', label: '车架框体', group: '车体', mass: 4.6, color: 0x6a717b,
      metal: 0.34, rough: 0.52, offset: [0, 0, 0], requires: [] },
    { key: 'teeth', label: '前铲铲齿', group: '车体', mass: 1.0, color: 0x2059b8,
      metal: 0.22, rough: 0.42, offset: [0, 0.30, -0.42], requires: ['frame'] },
    { key: 'weapon', label: '竖转武器', group: '车体', mass: 3.8, color: 0x99a2ac,
      metal: 0.48, rough: 0.30, offset: [0, 0.44, 0], requires: ['frame'] },
    { key: 'wheel_front_L', label: '前轮 · 左', group: '行走', mass: 1.05, color: 0x121214,
      metal: 0.02, rough: 0.92, offset: [-0.40, 0.10, -0.08], requires: ['frame'] },
    { key: 'wheel_front_R', label: '前轮 · 右', group: '行走', mass: 1.05, color: 0x121214,
      metal: 0.02, rough: 0.92, offset: [0.40, 0.10, -0.08], requires: ['frame'] },
    { key: 'wheel_rear_L', label: '后轮 · 左', group: '行走', mass: 1.05, color: 0x121214,
      metal: 0.02, rough: 0.92, offset: [-0.40, 0.10, 0.08], requires: ['frame'] },
    { key: 'wheel_rear_R', label: '后轮 · 右', group: '行走', mass: 1.05, color: 0x121214,
      metal: 0.02, rough: 0.92, offset: [0.40, 0.10, 0.08], requires: ['frame'] }
  ];

  var MASS_LIMIT = 13.6;
  var DEF = {};
  PARTS.forEach(function (p) { DEF[p.key] = p; });

  var QS = new URLSearchParams(location.search);
  var DBG = QS.get('debug') || '';
  var FLIP = QS.get('flip') === '1';

  var installed = {};       /* key -> true */
  var partObjs = {};        /* key -> { def, mesh, installT, flash } */
  var explodeT = 0, explodeTarget = 0;
  var hoverKey = null;
  var spinOn = false;

  var $ = function (id) { return document.getElementById(id); };

  function installedCount() { return Object.keys(installed).length; }

  /* ---------- 场景 ---------- */
  var host = $('stage');
  var canvas = $('gl');
  var renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.outputEncoding = THREE.sRGBEncoding;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.98;

  var scene = new THREE.Scene();
  var camera = new THREE.PerspectiveCamera(34, 1, 0.02, 40);

  /* 程序化环境贴图：给金属件提供可反射的环境，否则高金属度会发黑 */
  (function buildEnv() {
    var c = document.createElement('canvas');
    c.width = 1024; c.height = 512;
    var ctx = c.getContext('2d');

    var sky = ctx.createLinearGradient(0, 0, 0, 512);
    sky.addColorStop(0.00, '#b9c9e2');
    sky.addColorStop(0.32, '#7d8b9e');
    sky.addColorStop(0.46, '#4b4a4c');
    sky.addColorStop(0.52, '#2b2724');
    sky.addColorStop(1.00, '#0e0d0c');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, 1024, 512);

    /* 三处灯板：主光、补光、暖色轮廓光 */
    function panel(x, y, rx, ry, col, a) {
      var g = ctx.createRadialGradient(x, y, 0, x, y, rx);
      g.addColorStop(0, 'rgba(' + col + ',' + a + ')');
      g.addColorStop(1, 'rgba(' + col + ',0)');
      ctx.save();
      ctx.translate(x, y); ctx.scale(1, ry / rx); ctx.translate(-x, -y);
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(x, y, rx, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }
    panel(300, 70, 300, 150, '255,246,232', 0.95);
    panel(760, 120, 250, 120, '176,200,255', 0.62);
    panel(520, 250, 420, 90, '255,150,90', 0.30);

    var tex = new THREE.CanvasTexture(c);
    tex.mapping = THREE.EquirectangularReflectionMapping;
    tex.encoding = THREE.sRGBEncoding;

    var pmrem = new THREE.PMREMGenerator(renderer);
    pmrem.compileEquirectangularShader();
    scene.environment = pmrem.fromEquirectangular(tex).texture;
    pmrem.dispose();
    tex.dispose();
  })();

  var controls = new THREE.OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.085;
  controls.minDistance = 0.7;
  controls.maxDistance = 4.2;
  controls.maxPolarAngle = Math.PI * 0.495;
  controls.autoRotateSpeed = 1.1;

  /* 灯光 */
  scene.add(new THREE.HemisphereLight(0xcdd9ef, 0x2a2320, 0.42));

  var key = new THREE.DirectionalLight(0xfff2e2, 1.35);
  key.position.set(1.5, 2.0, 1.2);
  scene.add(key);

  var fill = new THREE.DirectionalLight(0x9dbcff, 0.48);
  fill.position.set(-1.6, 0.8, -1.0);
  scene.add(fill);

  var rim = new THREE.DirectionalLight(0xffb27a, 0.40);
  rim.position.set(0.4, 0.7, -1.8);
  scene.add(rim);

  /* 地面：网格 + 接触阴影 */
  var grid = new THREE.GridHelper(2.4, 24, 0x4a423a, 0x272320);
  grid.position.y = 0;
  grid.material.opacity = 0.5;
  grid.material.transparent = true;
  scene.add(grid);

  (function addBlob() {
    var c = document.createElement('canvas');
    c.width = c.height = 256;
    var ctx = c.getContext('2d');
    var g = ctx.createRadialGradient(128, 128, 10, 128, 128, 124);
    g.addColorStop(0, 'rgba(0,0,0,0.62)');
    g.addColorStop(0.55, 'rgba(0,0,0,0.24)');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 256, 256);
    var tex = new THREE.CanvasTexture(c);
    var m = new THREE.Mesh(
      new THREE.PlaneGeometry(1.15, 1.15),
      new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false })
    );
    m.rotation.x = -Math.PI / 2;
    m.position.set(0, 0.002, -0.02);
    scene.add(m);
  })();

  /* 空台提示框：车架安装范围 */
  var ghost = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.BoxGeometry(0.80, 0.17, 0.66)),
    new THREE.LineBasicMaterial({ color: 0xff6b2c, transparent: true, opacity: 0.4 })
  );
  ghost.position.set(0, 0.084, 0.076);
  scene.add(ghost);

  /* ---------- 视角 ---------- */
  var VIEWS = {
    iso:   { p: [1.06, 0.64, 1.26], t: [0, 0.17, -0.01] },
    side:  { p: [1.74, 0.21, 0.02], t: [0, 0.19, -0.01] },
    top:   { p: [0.02, 1.74, 0.02], t: [0, 0.14, -0.01] },
    front: { p: [0.02, 0.21, -1.74], t: [0, 0.19, -0.01] }
  };

  function setView(name) {
    var v = VIEWS[name] || VIEWS.iso;
    camera.up.set(0, 1, 0);
    if (name === 'top') camera.up.set(0, 0, -1);
    camera.position.set(v.p[0], v.p[1], v.p[2]);
    controls.target.set(v.t[0], v.t[1], v.t[2]);
    controls.update();
  }

  /* ---------- 加载模型 ---------- */
  var loader = new THREE.GLTFLoader();

  function onLoaded(gltf) {
    gltf.scene.traverse(function (o) {
      if (!o.isMesh) return;
      var def = DEF[o.name];
      if (!def) return;

      if (FLIP && o.geometry.index) {
        var ia = o.geometry.index.array;
        for (var i = 0; i < ia.length; i += 3) {
          var t = ia[i + 1]; ia[i + 1] = ia[i + 2]; ia[i + 2] = t;
        }
        o.geometry.index.needsUpdate = true;
        o.geometry.computeVertexNormals();
      }

      var mat;
      if (DBG === 'basic') {
        mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(def.color).convertSRGBToLinear(), side: THREE.DoubleSide });
      } else if (DBG === 'normal') {
        mat = new THREE.MeshNormalMaterial({ side: THREE.DoubleSide });
      } else {
        mat = new THREE.MeshStandardMaterial({
          color: new THREE.Color(def.color).convertSRGBToLinear(),
          metalness: def.metal,
          roughness: def.rough,
          emissive: new THREE.Color(0xff6b2c),
          emissiveIntensity: 0,
          envMapIntensity: 0.55,
          side: THREE.DoubleSide,
          transparent: false,
          opacity: 1,
          depthWrite: true
        });
      }
      o.material = mat;
      o.frustumCulled = true;
      o.visible = false;
      o.geometry.computeBoundingBox();
      var ctr = new THREE.Vector3();
      o.geometry.boundingBox.getCenter(ctr);
      partObjs[o.name] = { def: def, mesh: o, installT: 0, flash: 0, center: ctr };
    });

    var missing = PARTS.filter(function (p) { return !partObjs[p.key]; });
    if (missing.length) {
      $('loadingText').textContent = '缺少零件：' + missing.map(function (m) { return m.key; }).join(', ');
      return;
    }
    scene.add(gltf.scene);
    Object.keys(partObjs).forEach(function (k) {
      if (installed[k]) partObjs[k].installT = 1;
    });
    $('loading').classList.add('done');
    setView('iso');
    renderUI();
  }

  function onProgress(e) {
    if (e && e.total) {
      $('loadingText').textContent = '正在载入模型 ' + Math.round(e.loaded / e.total * 100) + '%';
    }
  }

  function onErr(err) {
    console.error(err);
    $('loadingText').textContent = '模型载入失败';
  }

  if (window.__GLB_B64) {
    /* 自包含模式：模型以 base64 内嵌，无需外部文件 */
    try {
      var bin = atob(window.__GLB_B64);
      var bytes = new Uint8Array(bin.length);
      for (var bi = 0; bi < bin.length; bi++) bytes[bi] = bin.charCodeAt(bi);
      loader.parse(bytes.buffer, '', onLoaded, onErr);
    } catch (e) {
      console.error(e);
      onErr(e);
    }
  } else {
    loader.load(GLB_URL, onLoaded, onProgress, onErr);
  }

  /* ---------- 装配状态 ---------- */
  function canInstall(def) {
    return def.requires.every(function (r) { return installed[r]; });
  }

  function install(key, silent) {
    var def = DEF[key];
    if (!def || installed[key] || !canInstall(def)) return false;
    installed[key] = true;
    if (partObjs[key]) partObjs[key].flash = 1;
    if (!silent) renderUI();
    return true;
  }

  function uninstall(key, silent) {
    if (!installed[key]) return false;
    /* 先检查是否有其他零件依赖它 */
    var dependents = PARTS.filter(function (p) {
      return installed[p.key] && p.requires.indexOf(key) >= 0;
    });
    if (dependents.length) {
      flashWarn('先卸下依赖它的零件：' + dependents.map(function (d) { return d.label; }).join('、'));
      return false;
    }
    delete installed[key];
    if (!silent) renderUI();
    return true;
  }

  function toggle(key) {
    if (installed[key]) uninstall(key);
    else if (!canInstall(DEF[key])) {
      flashWarn('需要先安装：' + DEF[key].requires.map(function (r) { return DEF[r].label; }).join('、'));
    } else install(key);
  }

  var warnTimer = null;
  function flashWarn(msg) {
    var box = $('warnBox');
    box.hidden = false;
    box.innerHTML = '<strong>装不上</strong> · ' + msg;
    clearTimeout(warnTimer);
    warnTimer = setTimeout(function () { box.hidden = true; }, 3200);
  }

  /* ---------- UI ---------- */
  function renderUI() {
    /* 列表 */
    var list = $('partList');
    list.innerHTML = '';
    var groups = ['车体', '行走'];
    groups.forEach(function (g) {
      var head = document.createElement('div');
      head.className = 'part-group-label';
      head.textContent = g;
      list.appendChild(head);

      PARTS.filter(function (p) { return p.group === g; }).forEach(function (p) {
        var on = !!installed[p.key];
        var lock = !on && !canInstall(p);
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'part-item' + (on ? ' installed' : '') + (lock ? ' locked' : '');
        btn.setAttribute('aria-pressed', on ? 'true' : 'false');

        var dot = document.createElement('span');
        dot.className = 'part-dot';
        dot.style.background = '#' + p.color.toString(16).padStart(6, '0');

        var nm = document.createElement('span');
        nm.className = 'part-name';
        nm.textContent = p.label;

        var st = document.createElement('span');
        st.className = 'part-state';
        st.textContent = on ? '已装' : (lock ? '待前置' : '安装');

        btn.appendChild(dot); btn.appendChild(nm); btn.appendChild(st);
        btn.addEventListener('click', function () { toggle(p.key); });
        btn.addEventListener('mouseenter', function () { hoverKey = p.key; });
        btn.addEventListener('mouseleave', function () { if (hoverKey === p.key) hoverKey = null; });
        list.appendChild(btn);
      });
    });

    /* 顶栏统计 */
    var n = installedCount();
    var mass = 0, my = 0, mFront = 0, mRear = 0;
    PARTS.forEach(function (p) {
      if (!installed[p.key]) return;
      mass += p.mass;
      var ob = partObjs[p.key];
      var cy = ob && ob.center ? ob.center.y : 0.08;
      var cz = ob && ob.center ? ob.center.z : 0;
      my += p.mass * cy;
      if (cz < 0) mFront += p.mass; else mRear += p.mass;
    });

    $('statCount').textContent = n + ' / ' + PARTS.length;
    $('statMass').innerHTML = mass.toFixed(1) + ' <em>kg</em>';
    $('statCg').textContent = mass > 0 ? (my / mass * 1000).toFixed(0) + ' mm' : '—';

    /* 名称 */
    var names = PARTS.filter(function (p) { return installed[p.key]; }).map(function (p) { return p.label; });
    $('buildName').textContent = names.length === 0 ? '尚未安装任何零件'
      : (names.length === PARTS.length ? '整机装配完成 · 可上场' : '已装 ' + names.join(' · '));

    /* 指标 */
    var cgMM = mass > 0 ? my / mass * 1000 : 0;
    /* 抗掀翻 = 前后轮距的一半 / 重心高度，横向对比才有意义 */
    var lever = cgMM > 0 ? (0.25 / (cgMM / 1000)) : 0;
    var antiRoll = mass > 0 ? Math.max(0, Math.min(100, lever / 2.6 * 100)) : 0;
    var weaponRatio = mass > 0 ? (installed['weapon'] ? 3.8 / mass * 100 : 0) : 0;
    var complete = n / PARTS.length * 100;

    var gauges = [
      { label: '结构完整', val: Math.round(complete) + '%', pct: complete,
        note: n === PARTS.length ? '零件齐备，结构闭合' : '还差 ' + (PARTS.length - n) + ' 件' },
      { label: '抗掀翻', val: Math.round(antiRoll) + '', pct: antiRoll,
        note: cgMM > 0 ? '重心 ' + cgMM.toFixed(0) + 'mm · 力臂比 ' + lever.toFixed(2) : '等待装配' },
      { label: '武器质量占比', val: weaponRatio.toFixed(0) + '%', pct: Math.min(100, weaponRatio * 3),
        note: installed['weapon'] ? '武器越重，扭转惯性越大、起转越慢' : '未装武器' }
    ];

    var gb = $('gaugeBlock');
    gb.innerHTML = '';
    gauges.forEach(function (g) {
      var wrap = document.createElement('div');
      wrap.className = 'gauge';
      wrap.innerHTML =
        '<span class="gauge-label">' + g.label + '</span>' +
        '<span class="gauge-val">' + g.val + '</span>' +
        '<span class="gauge-track"><span class="gauge-fill" style="width:' + g.pct.toFixed(1) + '%"></span></span>' +
        '<span class="gauge-note">' + g.note + '</span>';
      gb.appendChild(wrap);
    });

    /* 质量分布 */
    var tot = mFront + mRear;
    $('balanceFill').style.width = tot > 0 ? (mRear / tot * 100).toFixed(1) + '%' : '50%';
    $('massFront').textContent = mFront.toFixed(1);
    $('massRear').textContent = mRear.toFixed(1);

    /* 超重提示 */
    if (mass > MASS_LIMIT) {
      $('warnBox').hidden = false;
      $('warnBox').innerHTML = '<strong>超重</strong> · 整备 ' + mass.toFixed(1) + ' kg 已超过 13.6 kg 上限';
    } else if ($('warnBox').innerHTML.indexOf('超重') >= 0) {
      $('warnBox').hidden = true;
    }

    /* 空台提示框 */
    ghost.visible = !installed['frame'];
  }

  /* ---------- 交互 ---------- */
  $('resetBtn').addEventListener('click', function () {
    PARTS.slice().reverse().forEach(function (p) { uninstall(p.key, true); });
    renderUI();
  });

  $('demoBtn').addEventListener('click', function () {
    var queue = ['frame', 'weapon', 'teeth', 'wheel_front_L', 'wheel_front_R', 'wheel_rear_L', 'wheel_rear_R'];
    queue.forEach(function (k, i) {
      setTimeout(function () { install(k, true); renderUI(); }, i * 130);
    });
  });

  $('viewGroup').addEventListener('click', function (e) {
    var btn = e.target.closest('.view-btn');
    if (!btn) return;
    [].forEach.call(this.querySelectorAll('.view-btn'), function (b) { b.classList.remove('on'); });
    btn.classList.add('on');
    setView(btn.dataset.view);
  });

  $('spinBtn').addEventListener('click', function () {
    spinOn = !spinOn;
    controls.autoRotate = spinOn;
    this.setAttribute('aria-pressed', spinOn ? 'true' : 'false');
  });

  $('explodeBtn').addEventListener('click', function () {
    explodeTarget = explodeTarget > 0.5 ? 0 : 1;
    this.setAttribute('aria-pressed', explodeTarget > 0.5 ? 'true' : 'false');
  });

  /* 3D 点击卸下 */
  var ray = new THREE.Raycaster();
  var ndc = new THREE.Vector2();
  var downXY = null;

  canvas.addEventListener('pointerdown', function (e) { downXY = [e.clientX, e.clientY]; });
  canvas.addEventListener('pointerup', function (e) {
    if (!downXY) return;
    var moved = Math.abs(e.clientX - downXY[0]) + Math.abs(e.clientY - downXY[1]);
    downXY = null;
    if (moved > 6) return;

    var r = canvas.getBoundingClientRect();
    ndc.x = ((e.clientX - r.left) / r.width) * 2 - 1;
    ndc.y = -((e.clientY - r.top) / r.height) * 2 + 1;
    ray.setFromCamera(ndc, camera);

    var meshes = Object.keys(partObjs)
      .filter(function (k) { return installed[k]; })
      .map(function (k) { return partObjs[k].mesh; });
    var hits = ray.intersectObjects(meshes, false);
    if (hits.length) {
      var nm = hits[0].object.name;
      if (nm && installed[nm]) uninstall(nm);
    }
  });

  /* ---------- 尺寸 ---------- */
  function resize() {
    var w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  window.addEventListener('resize', resize);

  /* ---------- 主循环 ---------- */
  var last = performance.now();
  function loop(now) {
    var dt = Math.min((now - last) / 1000, 0.05);
    last = now;

    explodeT += (explodeTarget - explodeT) * Math.min(1, dt * 5.5);

    Object.keys(partObjs).forEach(function (k) {
      var p = partObjs[k];
      var target = installed[k] ? 1 : 0;
      p.installT += (target - p.installT) * Math.min(1, dt * 6.5);
      if (Math.abs(p.installT - target) < 0.002) p.installT = target;

      var kk = (1 - p.installT) + explodeT * (p.def.key === 'frame' ? 0 : 1);
      p.mesh.position.set(
        p.def.offset[0] * kk,
        p.def.offset[1] * kk,
        p.def.offset[2] * kk
      );
      p.mesh.visible = p.installT > 0.004;

      if (hoverKey === k) {
        p.mesh.material.emissiveIntensity = 0.22;
      } else if (p.flash > 0.001) {
        p.flash *= Math.pow(0.02, dt);
        p.mesh.material.emissiveIntensity = p.flash * 0.55;
      } else if (p.mesh.material.emissiveIntensity !== 0) {
        p.mesh.material.emissiveIntensity = 0;
      }
    });

    controls.update();
    renderer.render(scene, camera);
    requestAnimationFrame(loop);
  }

  resize();
  renderUI();
  setView('iso');
  requestAnimationFrame(loop);

  /* URL 预设：?parts=frame,weapon,... （调试时可直接指定，忽略前置依赖） */
  var pre = QS.get('parts');
  if (pre) {
    pre.split(',').forEach(function (k) {
      k = k.trim();
      if (DEF[k]) {
        installed[k] = true;
        if (partObjs[k]) partObjs[k].installT = 1;
      }
    });
    renderUI();
  }
  if (QS.get('explode') === '1') {
    explodeT = 1; explodeTarget = 1;
    var eb = $('explodeBtn');
    if (eb) eb.setAttribute('aria-pressed', 'true');
  }
})();

// 用页面自己的 autoPose/applyTransform 规则，把"武器架装到前排座孔 + 武器装到 M10 孔"算出来，
// 得到武器旋转时需要的净空间（俯视平面上的矩形），写 weapon_zone.json 给 make_plates.py 用。
// 不写死任何坐标：座孔来自 TARGETS，孔口来自 PART_PORTS，武器半径来自武器自身顶点。
var fs = require('fs'), vm = require('vm');
var ctx = { console: console };
ctx.self = ctx; ctx.window = ctx;
vm.createContext(ctx);
vm.runInContext(fs.readFileSync('vendor/three.min.js', 'utf8'), ctx);

var tpl = fs.readFileSync('assembly_template.html', 'utf8');
var html = fs.readFileSync('assembly.html', 'utf8');
['PARTS', 'TARGETS', 'PART_PORTS', 'WEAPON_PORT', 'IFACE', 'DECKS'].forEach(function (n) {
  var m = html.match(new RegExp('^var ' + n + ' = [\\s\\S]*?;\\r?\\n', 'm'));
  if (!m) throw new Error('数据缺失 ' + n);
  vm.runInContext(m[0], ctx);
});
function grab(name) {
  var i = tpl.indexOf('function ' + name + '(');
  if (i < 0) throw new Error('函数缺失 ' + name);
  var j = tpl.indexOf('{', i), d = 0;
  for (var k = j; k < tpl.length; k++) {
    if (tpl[k] === '{') d++;
    else if (tpl[k] === '}') { d--; if (d === 0) return tpl.slice(i, k + 1); }
  }
  throw new Error('括号不闭合 ' + name);
}
['axisVec', 'angDiff', 'matrixOf', 'matrixOfEuler', 'bodyVec', 'outwardOf', 'bodyOut', 'portLegal', 'autoPose']
  .forEach(function (n) { vm.runInContext(grab(n), ctx); });

var THREE = ctx.THREE, T = ctx.TARGETS;
var CLEAR = 0.6;

function verts(name) {
  var d = ctx.PARTS[name] || ctx.DECKS[name], b = Buffer.from(d.b64, 'base64');
  var f = new Float32Array(b.buffer, b.byteOffset, b.length / 4);
  var out = [];
  for (var i = 0; i < f.length; i += 3) out.push(new THREE.Vector3(f[i], f[i + 1], f[i + 2]));
  return out;
}

// ---- 甲板顶面（挖缺口只到这一层，用于算扫掠圆在甲板高度上的弦） ----
var deckTop = -1e9;
verts('顶板').forEach(function (v) { deckTop = Math.max(deckTop, v.y + ctx.DECKS['顶板'].c[1]); });

// ---- 武器自身的旋转轴与半径：轴 = 它自己那组 M10 孔心的平均位置，半径 = 顶点到轴的最大距离 ----
var wv = verts('武器模块');
var wp = ctx.PART_PORTS['武器模块'].filter(function (p) { return p.axis === 0; });
var ay = 0, az = 0;
wp.forEach(function (p) { ay += p.p[1]; az += p.p[2]; });
ay /= wp.length; az /= wp.length;
var R = 0, halfX = 0;
wv.forEach(function (v) {
  R = Math.max(R, Math.hypot(v.y - ay, v.z - az));
  halfX = Math.max(halfX, Math.abs(v.x));
});

// ---- 把武器架按页面规则装到前排座孔（|x| 最小的一对），取本体不落地、M10 高于甲板的姿态 ----
var m3 = T.filter(function (t) { return t.spec === 'M3'; });
var minAbs = Math.min.apply(null, m3.map(function (t) { return Math.abs(t.pos[0]); }));
var front = m3.filter(function (t) { return Math.abs(Math.abs(t.pos[0]) - minAbs) < 0.01; });

var cands = [];
front.forEach(function (t) {
  ctx.PART_PORTS['武器架'].forEach(function (port, pi) {
    var pose = ctx.autoPose({ rot: { x: 0, y: 0, z: 0 } }, t, port);
    var par = Math.abs(ctx.axisVec(port.axis, 1).transformDirection(ctx.matrixOfEuler(pose.x, pose.y, pose.z)).dot(ctx.axisVec(t.axis, 1)));
    if (par < 0.98) return;
    if (ctx.bodyOut(port, t, pose.x, pose.y, pose.z) <= 1e-6) return;
    var M = ctx.matrixOfEuler(pose.x, pose.y, pose.z);
    var pc = new THREE.Vector3(port.p[0], port.p[1], port.p[2]).applyMatrix4(M);
    var org = new THREE.Vector3(t.pos[0] - pc.x, t.pos[1] - pc.y, t.pos[2] - pc.z);
    var minY = 1e9;
    verts('武器架').forEach(function (v) { minY = Math.min(minY, v.clone().applyMatrix4(M).add(org).y); });
    var m10 = new THREE.Vector3(ctx.WEAPON_PORT.p[0], ctx.WEAPON_PORT.p[1], ctx.WEAPON_PORT.p[2])
      .applyMatrix4(M).add(org);
    var dy = Math.abs(m10.y - deckTop);
    var half = dy < R ? Math.sqrt(R * R - dy * dy) : 0;   // 扫掠圆在甲板高度上的半弦长
    cands.push({
      seat: t.pos.map(function (v) { return +v.toFixed(2); }), port: pi,
      rot: [pose.x, pose.y, pose.z].map(function (v) { return Math.round(v * 180 / Math.PI); }),
      mountMinY: +minY.toFixed(2), m10: [+m10.x.toFixed(2), +m10.y.toFixed(2), +m10.z.toFixed(2)],
      dy: +dy.toFixed(2), chord: +half.toFixed(2),
      zBack: +(m10.z + half + CLEAR).toFixed(2),
      xLo: +(m10.x - halfX - CLEAR).toFixed(2), xHi: +(m10.x + halfX + CLEAR).toFixed(2),
      ok: minY >= 0 && m10.y > deckTop && half > 0
    });
  });
});

var good = cands.filter(function (c) { return c.ok; });
console.log('候选姿态：');
cands.forEach(function (c) {
  console.log((c.ok ? '  ✓' : '  ✗') + ' 座' + c.seat.join(',') + ' 孔' + c.port + ' 姿态' + c.rot.join('/') +
    ' 本体最低Y=' + c.mountMinY + ' M10=' + c.m10.join(',') + ' 半弦=' + c.chord + ' 需挖到Z=' + c.zBack);
});
if (!good.length) throw new Error('没有可用的武器架姿态');

// 武器挂到 M10 座上时，用它的哪一个 M10 孔口由"最近孔口"决定 —— 它的 6 个孔沿自身轴线分布，
// 选不同孔整根武器会沿轴平移。板的缺口必须把这些位置的并集全盖住，否则换个孔就穿模。
var wports = ctx.PART_PORTS['武器模块'].filter(function (p) { return p.axis === 0; });
var xLo = 1e9, xHi = -1e9, zb = -1e9, combos = 0;
good.forEach(function (c) {
  wports.forEach(function (wp) {
    combos++;
    // 该孔口对齐到 M10 座 → 武器本体世界 X 范围（本体绕自身轴，X 上就是 ±halfX）
    var cx = c.m10[0] - wp.p[0];
    xLo = Math.min(xLo, cx - halfX);
    xHi = Math.max(xHi, cx + halfX);
    var dy = Math.abs(c.m10[1] - deckTop);
    var half = dy < R ? Math.sqrt(R * R - dy * dy) : 0;
    zb = Math.max(zb, c.m10[2] + half);
  });
});
xLo -= CLEAR; xHi += CLEAR; zb += CLEAR;
var pick = good.reduce(function (a, b) { return b.zBack > a.zBack ? b : a; });

var out = {
  clear: CLEAR, deckTop: +deckTop.toFixed(2),
  weaponRadius: +R.toFixed(2), weaponHalfX: +halfX.toFixed(2), weaponAxisLocal: [+ay.toFixed(2), +az.toFixed(2)],
  mount: { seat: pick.seat, port: pick.port, rot: pick.rot },
  axis: pick.m10, chordHalf: pick.chord, combos: combos,
  x_lo: +xLo.toFixed(2), x_hi: +xHi.toFixed(2), z_back: +zb.toFixed(2)
};
fs.writeFileSync('weapon_zone.json', JSON.stringify(out, null, 2));
console.log('\n武器扫掠：半径 R=' + R.toFixed(1) + 'mm  半宽 ' + halfX.toFixed(1) + 'mm  甲板顶面 Y=' + deckTop.toFixed(1));
console.log('缺口：X[' + out.x_lo + ',' + out.x_hi + ']  Z<=' + out.z_back +
  '  （' + good.length + ' 个架姿态 × ' + wports.length + ' 个武器孔口）');

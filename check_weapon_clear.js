// 诊断：把武器按页面规则装到武器架的 M10 座上，检查武器本体是否穿进顶板/底板。
// 组合 = 6 个可行武器架姿态 × 武器自己 6 个 M10 孔口（页面按"最近孔口"吸附，孔口不同轴向位置就不同）。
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
  var j = tpl.indexOf('{', i), d = 0;
  for (var k = j; k < tpl.length; k++) {
    if (tpl[k] === '{') d++;
    else if (tpl[k] === '}') { d--; if (d === 0) return tpl.slice(i, k + 1); }
  }
  throw new Error(name);
}
['axisVec', 'angDiff', 'matrixOf', 'matrixOfEuler', 'bodyVec', 'outwardOf', 'bodyOut', 'portLegal', 'autoPose']
  .forEach(function (n) { vm.runInContext(grab(n), ctx); });

var THREE = ctx.THREE;

// STL 三角形（零件/甲板的 b64 顶点 + 索引）
function mesh(name) {
  var d = ctx.PARTS[name] || ctx.DECKS[name];
  var b = Buffer.from(d.b64, 'base64');
  var f = new Float32Array(b.buffer, b.byteOffset, b.length / 4);
  var ib = Buffer.from(d.ib64, 'base64');
  var idx = new Uint32Array(ib.buffer, ib.byteOffset, ib.length / 4);
  var v = [];
  for (var i = 0; i < f.length; i += 3) v.push(new THREE.Vector3(f[i], f[i + 1], f[i + 2]));
  var tris = [];
  for (var t = 0; t < idx.length; t += 3) tris.push([v[idx[t]], v[idx[t + 1]], v[idx[t + 2]]]);
  return { verts: v, tris: tris, c: d.c };
}

// 点是否在闭合网格内：沿 +Y 打射线数交点
function inside(p, tris) {
  var n = 0;
  for (var i = 0; i < tris.length; i++) {
    var a = tris[i][0], b = tris[i][1], c = tris[i][2];
    // 2D 点在三角形 (x,z)
    var d1 = (b.z - a.z) * (p.x - a.x) - (b.x - a.x) * (p.z - a.z);
    var d2 = (c.z - b.z) * (p.x - b.x) - (c.x - b.x) * (p.z - b.z);
    var d3 = (a.z - c.z) * (p.x - c.x) - (a.x - c.x) * (p.z - c.z);
    if (!((d1 >= 0 && d2 >= 0 && d3 >= 0) || (d1 <= 0 && d2 <= 0 && d3 <= 0))) continue;
    // 该三角在 p 处的 y
    var det = (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z);
    if (Math.abs(det) < 1e-9) continue;
    var l1 = ((b.z - c.z) * (p.x - c.x) + (c.x - b.x) * (p.z - c.z)) / det;
    var l2 = ((c.z - a.z) * (p.x - c.x) + (a.x - c.x) * (p.z - c.z)) / det;
    var y = l1 * a.y + l2 * b.y + (1 - l1 - l2) * c.y;
    if (y > p.y) n++;
  }
  return n % 2 === 1;
}

var deck = {};
['顶板', '底板'].forEach(function (n) {
  var m = mesh(n);
  deck[n] = m.tris.map(function (t) {
    return t.map(function (v) { return v.clone().add(new THREE.Vector3(m.c[0], m.c[1], m.c[2])); });
  });
});
var wm = mesh('武器模块');

// 武器架候选姿态（与 zone_weapon.js 同规则）
var m3 = ctx.TARGETS.filter(function (t) { return t.spec === 'M3'; });
var minAbs = Math.min.apply(null, m3.map(function (t) { return Math.abs(t.pos[0]); }));
var poses = [];
m3.filter(function (t) { return Math.abs(Math.abs(t.pos[0]) - minAbs) < 0.01; }).forEach(function (t) {
  ctx.PART_PORTS['武器架'].forEach(function (port, pi) {
    var pose = ctx.autoPose({ rot: { x: 0, y: 0, z: 0 } }, t, port);
    var par = Math.abs(ctx.axisVec(port.axis, 1).transformDirection(ctx.matrixOfEuler(pose.x, pose.y, pose.z)).dot(ctx.axisVec(t.axis, 1)));
    if (par < 0.98) return;
    if (ctx.bodyOut(port, t, pose.x, pose.y, pose.z) <= 1e-6) return;
    var M = ctx.matrixOfEuler(pose.x, pose.y, pose.z);
    var pc = new THREE.Vector3(port.p[0], port.p[1], port.p[2]).applyMatrix4(M);
    var org = new THREE.Vector3(t.pos[0] - pc.x, t.pos[1] - pc.y, t.pos[2] - pc.z);
    var minY = 1e9;
    mesh('武器架').verts.forEach(function (v) { minY = Math.min(minY, v.clone().applyMatrix4(M).add(org).y); });
    if (minY < 0 || minY < 0) return;
    var m10 = new THREE.Vector3(ctx.WEAPON_PORT.p[0], ctx.WEAPON_PORT.p[1], ctx.WEAPON_PORT.p[2]).applyMatrix4(M).add(org);
    if (m10.y <= 32) return;                      // M10 必须在甲板以上
    poses.push({ seat: t.pos.map(function (v) { return +v.toFixed(1); }), pi: pi, M: M, org: org, m10: m10 });
  });
});

var ZN = JSON.parse(fs.readFileSync('weapon_zone.json', 'utf8'));
console.log('当前缺口 X[' + ZN.x_lo + ',' + ZN.x_hi + '] Z<=' + ZN.z_back + '\n');

var bad = [];
poses.forEach(function (po) {
  ctx.PART_PORTS['武器模块'].forEach(function (wp, wi) {
    // 武器装到 M10 座：把 wp 对齐到 m10（姿态 0，因为孔轴都是 X）
    var org = new THREE.Vector3(po.m10.x - wp.p[0], po.m10.y - wp.p[1], po.m10.z - wp.p[2]);
    var box = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9];
    var hitT = 0, hitB = 0, pts = 0;
    wm.tris.forEach(function (t, k) {
      var q = t.map(function (v) { return v.clone().add(org); });
      var cx = (q[0].x + q[1].x + q[2].x) / 3, cy = (q[0].y + q[1].y + q[2].y) / 3, cz = (q[0].z + q[1].z + q[2].z) / 3;
      box[0] = Math.min(box[0], cx); box[1] = Math.min(box[1], cy); box[2] = Math.min(box[2], cz);
      box[3] = Math.max(box[3], cx); box[4] = Math.max(box[4], cy); box[5] = Math.max(box[5], cz);
      if (k % 3) return;
      pts++;
      var p = new THREE.Vector3(cx, cy, cz);
      if (inside(p, deck['顶板'])) hitT++;
      if (inside(p, deck['底板'])) hitB++;
    });
    var rec = { seat: po.seat.join(','), pi: po.pi, wi: wi, wpx: wp.p[0],
                x: [+box[0].toFixed(1), +box[3].toFixed(1)], y: [+box[1].toFixed(1), +box[4].toFixed(1)],
                z: [+box[2].toFixed(1), +box[5].toFixed(1)], 顶板: hitT, 底板: hitB, 采样: pts };
    if (hitT || hitB) bad.push(rec);
    console.log((hitT || hitB ? '✗' : '✓') + ' 座' + rec.seat + ' 架孔' + po.pi + ' 武器孔' + wi + '(x=' + wp.p[0] + ')' +
      ' 武器 X[' + rec.x + '] Y[' + rec.y + '] Z[' + rec.z + '] 顶板穿点' + hitT + '/' + pts + ' 底板' + hitB);
  });
});
console.log('\n穿模组合 ' + bad.length + ' 个');

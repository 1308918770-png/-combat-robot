// 用页面的 autoPose / applyTransform 逻辑，算武器架装到每个 M3 座孔后的真实世界位置，
// 以及武器（M10 孔心）的位置和扫掠半径，用来给甲板定"挖哪里"。
var fs = require('fs'), vm = require('vm');
var ctx = { console: console };
ctx.self = ctx; ctx.window = ctx;
vm.createContext(ctx);
vm.runInContext(fs.readFileSync('vendor/three.min.js', 'utf8'), ctx);

var tpl = fs.readFileSync('assembly_template.html', 'utf8');
var html = fs.readFileSync('assembly.html', 'utf8');
['PARTS', 'TARGETS', 'PART_PORTS', 'WEAPON_PORT', 'IFACE', 'DECKS'].forEach(function (n) {
  var re = new RegExp('^var ' + n + ' = [\\s\\S]*?;\\r?\\n', 'm');
  var m2 = html.match(re);
  if (!m2) throw new Error('数据缺失 ' + n);
  vm.runInContext(m2[0], ctx);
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

var THREE = ctx.THREE, T = ctx.TARGETS, P = ctx.PART_PORTS;
var step = Math.PI / 2;

// 零件顶点（页面用 base64 float32 存储，坐标已减中心）
function verts(name) {
  var d = ctx.PARTS[name], s = Buffer.from(d.b64, 'base64');
  var f = new Float32Array(s.buffer, s.byteOffset, s.length / 4);
  var out = [];
  for (var i = 0; i < f.length; i += 3) out.push([f[i], f[i + 1], f[i + 2]]);
  return out;
}

function install(type, t, port, rot) {
  var M = ctx.matrixOfEuler(rot.x, rot.y, rot.z);
  var pc = new THREE.Vector3(port.p[0], port.p[1], port.p[2]).applyMatrix4(M);
  return { M: M, pos: new THREE.Vector3(t.pos[0] - pc.x, t.pos[1] - pc.y, t.pos[2] - pc.z), rot: rot };
}

function bboxOf(name, st) {
  var v = verts(name), mm = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  v.forEach(function (p) {
    var q = new THREE.Vector3(p[0], p[1], p[2]).applyMatrix4(st.M).add(st.pos);
    mm[0] = Math.min(mm[0], q.x); mm[1] = Math.min(mm[1], q.y); mm[2] = Math.min(mm[2], q.z);
    mx[0] = Math.max(mx[0], q.x); mx[1] = Math.max(mx[1], q.y); mx[2] = Math.max(mx[2], q.z);
  });
  return { min: mm, max: mx };
}

var seats = T.filter(function (t) { return t.spec === 'M3'; });
console.log('M3 座孔 ' + seats.length + ' 个');
var mountBest = null;
seats.forEach(function (t) {
  // 玩家拖到座孔附近时，姿态从 0 开始归正
  var p = { rot: { x: 0, y: 0, z: 0 } };
  var best = null;
  P['武器架'].forEach(function (port, pi) {
    var pose = ctx.autoPose(p, t, port);
    // 取锚孔口就是该 port 的情况（applyTransform 用 p.port）
    var par = Math.abs(ctx.axisVec(port.axis, 1).transformDirection(ctx.matrixOfEuler(pose.x, pose.y, pose.z)).dot(ctx.axisVec(t.axis, 1)));
    if (par < 0.98) return;
    var out = ctx.bodyOut(port, t, pose.x, pose.y, pose.z);
    if (out <= 1e-6) return;
    var st = install('武器架', t, port, pose);
    var bb = bboxOf('武器架', st);
    var mk = new THREE.Vector3(ctx.WEAPON_PORT.p[0], ctx.WEAPON_PORT.p[1], ctx.WEAPON_PORT.p[2])
      .applyMatrix4(st.M).add(st.pos);
    var nx = st.pos.x + bb.min[0] * 0; // 占位
    var rec = {
      seat: 'X' + t.pos[0] + ' Y' + t.pos[1] + ' Z' + t.pos[2], port: pi,
      rot: [Math.round(pose.x * 180 / Math.PI), Math.round(pose.y * 180 / Math.PI), Math.round(pose.z * 180 / Math.PI)],
      bb: bb, marker: mk, out: out
    };
    console.log(JSON.stringify({
      seat: rec.seat, port: pi, rot: rec.rot.join('/'),
      bbox: [bb.min.map(function (v) { return +v.toFixed(1); }), bb.max.map(function (v) { return +v.toFixed(1); })],
      m10: [+mk.x.toFixed(1), +mk.y.toFixed(1), +mk.z.toFixed(1)]
    }));
    if (!mountBest) mountBest = rec;
  });
});

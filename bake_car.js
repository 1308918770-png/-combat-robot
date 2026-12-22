// 预置车：用装配台自己的算法（autoPose/portLegal/bodyOut）把零件装到座孔上，
// 直接输出"世界位姿"，场地页不需要再实现一遍装配逻辑。
// 只在浏览器里读不到存档时兜底用。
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
  if (i < 0) throw new Error('缺函数 ' + name);
  var j = tpl.indexOf('{', i), d = 0;
  for (var k = j; k < tpl.length; k++) {
    if (tpl[k] === '{') d++;
    else if (tpl[k] === '}') { d--; if (d === 0) return tpl.slice(i, k + 1); }
  }
  throw new Error(name);
}
['axisVec', 'angDiff', 'matrixOf', 'matrixOfEuler', 'bodyVec', 'outwardOf', 'bodyOut', 'portLegal', 'autoPose']
  .forEach(function (n) { vm.runInContext(grab(n), ctx); });

var THREE = ctx.THREE, TARGETS = ctx.TARGETS, PART_PORTS = ctx.PART_PORTS;

/** 选定孔口 + 姿态：孔口只要存在"本体朝车外"的合法档，就挑本体最朝外的那端（贯穿孔两端对称，这决定贴板哪一侧） */
function pickPose(type, t, preferAxisCenter) {
  var out = ctx.axisVec(t.axis, t.out);
  var best = null, bs = -1e9;
  PART_PORTS[type].forEach(function (port) {
    var fake = { type: type, rot: { x: 0, y: 0, z: 0 }, userRot: { x: 0, y: 0, z: 0 } };
    if (!ctx.portLegal(port, t, fake)) return;
    var pose = ctx.autoPose(fake, t, port);
    var M = ctx.matrixOfEuler(pose.x, pose.y, pose.z);
    var pc = new THREE.Vector3(port.p[0], port.p[1], port.p[2]).applyMatrix4(M);
    var score = preferAxisCenter ? -Math.abs(pc.dot(out)) : -pc.dot(out);
    if (score > bs) { bs = score; best = { rot: pose, port: port }; }
  });
  if (!best) throw new Error(type + ' 没有合法孔口');
  return best;
}

function place(type, t, preferAxisCenter) {
  var pick = pickPose(type, t, preferAxisCenter);
  var M = ctx.matrixOfEuler(pick.rot.x, pick.rot.y, pick.rot.z);
  var pc = new THREE.Vector3(pick.port.p[0], pick.port.p[1], pick.port.p[2]).applyMatrix4(M);
  var q = new THREE.Quaternion().setFromRotationMatrix(M);
  return {
    type: type,
    rot: [pick.rot.x, pick.rot.y, pick.rot.z],
    port: { axis: pick.port.axis, p: pick.port.p },
    key: t.key || null,
    pos: [+(t.pos[0] - pc.x).toFixed(3), +(t.pos[1] - pc.y).toFixed(3), +(t.pos[2] - pc.z).toFixed(3)],
    quat: [+q.x.toFixed(6), +q.y.toFixed(6), +q.z.toFixed(6), +q.w.toFixed(6)]
  };
}

var car = [];

/* 轮子：只装"外法线朝车外"的那两排（out*pos.x>0），贯穿孔口朝外 → 轮子在侧壁外侧 */
TARGETS.filter(function (t) { return t.spec === 'M5' && t.out * t.pos[0] > 0; })
  .forEach(function (t) { car.push(place('轮子', t)); });

/* 武器架：用 weapon_zone.json 里定下来的那一组（顶板/底板的武器净空就是按它切的，
   换一组轴心高度就变，武器会刮地/刮板） */
var ZN = JSON.parse(fs.readFileSync('weapon_zone.json', 'utf8'));
var mountSeat = TARGETS.filter(function (t) {
  return t.spec === 'M3' && ['seat'].every(function () { return true; }) &&
    Math.abs(t.pos[0] - ZN.mount.seat[0]) < 0.01 && Math.abs(t.pos[1] - ZN.mount.seat[1]) < 0.01 &&
    Math.abs(t.pos[2] - ZN.mount.seat[2]) < 0.01;
})[0];
if (!mountSeat) throw new Error('找不到武器架座孔');
var mountPort = PART_PORTS['武器架'][ZN.mount.port];
var mountPose = { x: ZN.mount.rot[0], y: ZN.mount.rot[1], z: ZN.mount.rot[2] };
var mount = (function () {
  var M = ctx.matrixOfEuler(mountPose.x, mountPose.y, mountPose.z);
  var pc = new THREE.Vector3(mountPort.p[0], mountPort.p[1], mountPort.p[2]).applyMatrix4(M);
  var q = new THREE.Quaternion().setFromRotationMatrix(M);
  return {
    type: '武器架', rot: [mountPose.x, mountPose.y, mountPose.z],
    port: { axis: mountPort.axis, p: mountPort.p }, key: mountSeat.key,
    pos: [+(mountSeat.pos[0] - pc.x).toFixed(3), +(mountSeat.pos[1] - pc.y).toFixed(3), +(mountSeat.pos[2] - pc.z).toFixed(3)],
    quat: [+q.x.toFixed(6), +q.y.toFixed(6), +q.z.toFixed(6), +q.w.toFixed(6)]
  };
})();
car.push(mount);

/* 武器：M10 轴 = 武器架本地 X 轴经姿态变换；武器自己的孔口取最靠近轴心的（杆件两边露得最匀） */
var mq = new THREE.Quaternion(mount.quat[0], mount.quat[1], mount.quat[2], mount.quat[3]);
var mp = new THREE.Vector3(mount.pos[0], mount.pos[1], mount.pos[2]);
var wLocal = new THREE.Vector3(ctx.WEAPON_PORT.p[0], ctx.WEAPON_PORT.p[1], ctx.WEAPON_PORT.p[2]).applyQuaternion(mq);
var wPos = mp.clone().add(wLocal);
var wAxis = ctx.axisVec(ctx.WEAPON_PORT.axis, 1).applyQuaternion(mq);
var wOut = new THREE.Vector3(); wOut.setComponent(ctx.WEAPON_PORT.axis, Math.sign(wAxis.getComponent(ctx.WEAPON_PORT.axis)) || 1);
car.push(place('武器模块', {
  spec: 'M10', axis: ctx.WEAPON_PORT.axis, out: Math.sign(wAxis.getComponent(ctx.WEAPON_PORT.axis)) || 1,
  pos: [wPos.x, wPos.y, wPos.z], key: 'D_mount'
}, true));

/* 叉子：中路两座（和演示配置一致，避开武器架伸出的臂） */
['F0', 'F1'].forEach(function (k) {
  var t = TARGETS.filter(function (x) { return x.key === k; })[0];
  if (t) car.push(place('长叉子', t));
});

fs.writeFileSync('car_default.json', JSON.stringify(car, null, 1));
console.log('预置车 ' + car.length + ' 件');
car.forEach(function (c) {
  console.log('  ' + c.type + ' key=' + c.key + ' pos=' + c.pos.join(',') + ' rot=' + c.rot.map(function (v) { return Math.round(v * 180 / Math.PI); }).join('/'));
});

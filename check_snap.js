// 用页面自带的 three.js 直接执行 assembly_template.html 里的装配函数，验证真实代码路径。
// 用法: node check_snap.js [geo]   geo = v2（四轮竖转，默认）| beater（四轮打蛋器）
var fs = require('fs'), vm = require('vm');
var ctx = { console: console };
ctx.self = ctx; ctx.window = ctx;
vm.createContext(ctx);
vm.runInContext(fs.readFileSync('vendor/three.min.js', 'utf8'), ctx);

var tpl = fs.readFileSync('assembly_template.html', 'utf8');
var html = fs.readFileSync('assembly.html', 'utf8');
var geo = process.argv[2] || 'v2';

// 1) 注入数据：GEOS 里按 geo 取，模板表取 iface
var mG = html.match(/^var GEOS = ([\s\S]*?);\r?\n/m);
var mT = html.match(/^var TEMPLATES = ([\s\S]*?);\r?\n/m);
if (!mG || !mT) throw new Error('GEOS / TEMPLATES 数据缺失');
vm.runInContext('var GEOS = ' + mG[1] + ';', ctx);
vm.runInContext('var TEMPLATES = ' + mT[1] + ';', ctx);
var G = ctx.GEOS[geo];
if (!G) throw new Error('没有这套几何: ' + geo);
var TP = null;
ctx.TEMPLATES.forEach(function (t) { if (t.geo === geo) TP = t; });
vm.runInContext('var TARGETS = ' + JSON.stringify(G.targets) + ';', ctx);
vm.runInContext('var PART_PORTS = ' + JSON.stringify(G.partPorts) + ';', ctx);

// 2) 抽取函数源码（按名字取到配对的大括号）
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
['axisVec', 'angDiff', 'matrixOf', 'matrixOfEuler', 'bodyVec', 'outwardOf', 'bodyOut', 'portLegal', 'autoPose', 'portsOf']
  .forEach(function (n) { vm.runInContext(grab(n), ctx); });

var TARGETS = ctx.TARGETS, PART_PORTS = ctx.PART_PORTS;
var deg = function (v) { return Math.round(v * 180 / Math.PI); };

console.log('几何 ' + geo + '  模板「' + (TP ? TP.name : '?') + '」  座孔 ' + TARGETS.length + ' 个: ' +
  JSON.stringify(TARGETS.reduce(function (a, t) { a[t.spec] = (a[t.spec] || 0) + 1; return a; }, {})));

var total = 0, noLegal = 0, flip = 0;
Object.keys(TP.iface).forEach(function (typ) {
  var ports = PART_PORTS[typ] || [];
  var seats = TARGETS.filter(function (t) { return t.spec === TP.iface[typ]; });
  if (!ports.length || !seats.length) return;
  var issues = [];
  seats.forEach(function (t) {
    total++;
    var hit = null;
    ports.forEach(function (port) {
      if (hit) return;
      if (!ctx.portLegal(port, t, null)) return;
      var pose = ctx.autoPose({ rot: { x: 0, y: 0, z: 0 } }, t, port);
      if (ctx.bodyOut(port, t, pose.x, pose.y, pose.z) <= 1e-6) return;
      hit = { pose: pose, port: port };
    });
    if (!hit) { noLegal++; issues.push('座X=' + t.pos[0].toFixed(1) + ' 孔口全非法'); return; }
    if (hit.pose.x !== 0 || hit.pose.z !== 0) {
      flip++;
      issues.push('座X=' + t.pos[0].toFixed(1) + ' 需上下翻 ' + [deg(hit.pose.x), deg(hit.pose.y), deg(hit.pose.z)].join('/'));
    }
  });
  console.log('  ' + typ + ' (' + TP.iface[typ] + '): ' + seats.length + ' 座 / ' + ports.length + ' 孔口, 问题 ' +
    issues.length + (issues.length ? ' -> ' + issues.slice(0, 3).join(' ; ') : '  OK'));
});
console.log('\n合计 ' + total + ' 座, 孔口全非法 ' + noLegal + ', 需要绕水平轴翻 ' + flip);
process.exit(noLegal ? 1 : 0);

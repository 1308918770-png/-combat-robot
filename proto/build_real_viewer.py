# -*- coding: utf-8 -*-
"""把 STL 转成自包含的可查看 HTML（three.js 内联，顶点数据 base64 内嵌）"""
import struct, base64, os, json, array, sys

SRC = r"C:\Users\田泽林\Desktop\车架.STL"
OUT = r"F:\格斗机器人装配台\proto\frame_real.html"
THREE = r"F:\格斗机器人装配台\vendor\three.min.js"
ORBIT = r"F:\格斗机器人装配台\vendor\OrbitControls.js"

raw = open(SRC, 'rb').read()
n = struct.unpack('<I', raw[80:84])[0]
off = 84

idx_map, positions, indices = {}, [], []
for i in range(n):
    base = off + i * 50
    for k in range(3):
        x, y, z = struct.unpack('<3f', raw[base + 12 + k * 12: base + 24 + k * 12])
        key = (round(x, 4), round(y, 4), round(z, 4))
        j = idx_map.get(key)
        if j is None:
            j = len(positions); idx_map[key] = j; positions.append((x, y, z))
        indices.append(j)

xs = [v[0] for v in positions]; ys = [v[1] for v in positions]; zs = [v[2] for v in positions]
dims = [max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)]
cx = (min(xs) + max(xs)) / 2; cy = (min(ys) + max(ys)) / 2; cz = (min(zs) + max(zs)) / 2
positions = [(x - cx, y - cy, z - cz) for (x, y, z) in positions]

pos_arr = array.array('f')
for v in positions:
    pos_arr.extend(v)
idx_arr = array.array('I', indices)
b64 = base64.b64encode(pos_arr.tobytes() + idx_arr.tobytes()).decode('ascii')

meta = {"nv": len(positions), "ni": len(indices),
        "bbox": [round(d, 2) for d in dims], "tris": n}

three = open(THREE, encoding='utf-8', errors='ignore').read()
orbit = open(ORBIT, encoding='utf-8', errors='ignore').read()

HTML = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>车架 · 原始几何</title>
<style>
html,body{margin:0;height:100%;overflow:hidden;background:#f2f0ec;
  font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
#gl{display:block;width:100%;height:100%}
#hud{position:fixed;left:18px;top:16px;color:#3b3835;font-size:13px;line-height:1.75;
  background:rgba(255,255,255,.86);padding:12px 16px;border-radius:10px;
  box-shadow:0 2px 14px rgba(0,0,0,.07);pointer-events:none}
#hud b{font-size:14px;color:#bf5520}
#hud small{color:#8a837c}
#bar{position:fixed;left:18px;bottom:18px;display:flex;gap:8px;flex-wrap:wrap}
#bar button{background:rgba(255,255,255,.93);border:1px solid #d8d3ca;color:#3b3835;
  padding:7px 13px;border-radius:8px;font-size:12.5px;cursor:pointer;font-family:inherit;transition:.15s}
#bar button:hover{background:#fff;border-color:#bf5520;color:#bf5520}
#bar button.on{background:#bf5520;border-color:#bf5520;color:#fff}
</style></head><body>
<div id="hud"><b>车架 · 原始几何</b><br>
<small id="info"></small><br><small>拖拽旋转 · 滚轮缩放 · 右键平移</small></div>
<div id="bar">
<button data-v="iso" class="on">等轴测</button><button data-v="front">前视</button>
<button data-v="side">侧视</button><button data-v="top">俯视</button>
<button id="edge" class="on">棱线</button><button id="wire">线框</button>
</div>
<canvas id="gl"></canvas>
<script>__THREE__</script>
<script>__ORBIT__</script>
<script>
var META = __META__;
var B64 = "__B64__";
document.getElementById('info').textContent =
  META.bbox[0].toFixed(1)+' × '+META.bbox[1].toFixed(1)+' × '+META.bbox[2].toFixed(1)+
  ' mm ｜ '+META.tris+' 面';

var bin = atob(B64);
var u8 = new Uint8Array(bin.length);
for (var i=0;i<bin.length;i++) u8[i]=bin.charCodeAt(i);

var geo = new THREE.BufferGeometry();
geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(u8.buffer,0,META.nv*3), 3));
geo.setIndex(new THREE.BufferAttribute(new Uint32Array(u8.buffer, META.nv*12, META.ni), 1));
geo.computeVertexNormals();
geo.computeBoundingSphere();

var canvas=document.getElementById('gl');
var renderer=new THREE.WebGLRenderer({canvas:canvas,antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
renderer.outputEncoding=THREE.sRGBEncoding;
renderer.toneMapping=THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure=0.82;

var scene=new THREE.Scene(); scene.background=new THREE.Color(0xf2f0ec);
var cam=new THREE.PerspectiveCamera(30,1,1,8000);
var R = geo.boundingSphere.radius;

var mat=new THREE.MeshStandardMaterial({color:0x8f959e,metalness:0.22,roughness:0.68,
  side:THREE.DoubleSide,flatShading:false});
var mesh=new THREE.Mesh(geo,mat); scene.add(mesh);

var eg=new THREE.EdgesGeometry(geo,26);
var edgeLines=new THREE.LineSegments(eg,
  new THREE.LineBasicMaterial({color:0x24272b,transparent:true,opacity:0.5}));
edgeLines.visible=true; scene.add(edgeLines);

scene.add(new THREE.HemisphereLight(0xffffff,0x5b544c,0.42));
var k1=new THREE.DirectionalLight(0xfff4e8,0.78); k1.position.set(1.2,2.2,1.0); scene.add(k1);
var k2=new THREE.DirectionalLight(0xdbe6ff,0.32); k2.position.set(-1.6,0.9,-1.2); scene.add(k2);
var k3=new THREE.DirectionalLight(0xffcf9e,0.20); k3.position.set(0.2,0.5,-1.8); scene.add(k3);

var ctrl=new THREE.OrbitControls(cam,canvas);
ctrl.enableDamping=true; ctrl.dampingFactor=0.08;
ctrl.target.set(0,0,0);
ctrl.minDistance=R*0.85; ctrl.maxDistance=R*9;
ctrl.maxPolarAngle=Math.PI*0.495;

var VIEWS={
  iso:[0.72,0.60,0.88],
  front:[0,0.06,2.0],
  side:[2.0,0.06,0],
  top:[0,2.0,0.0008]
};
function setView(name){
  var v=VIEWS[name]||VIEWS.iso, d=R*2.55;
  cam.position.set(v[0]*d, v[1]*d, v[2]*d);
  ctrl.target.set(0,0,0); ctrl.update();
  document.querySelectorAll('#bar button[data-v]').forEach(function(b){
    b.classList.toggle('on', b.dataset.v===name);
  });
}
document.querySelectorAll('#bar button[data-v]').forEach(function(b){
  b.addEventListener('click',function(){ setView(b.dataset.v); });
});
document.getElementById('wire').addEventListener('click',function(){
  var on=this.classList.toggle('on');
  mat.wireframe=on; mat.needsUpdate=true;
});
document.getElementById('edge').addEventListener('click',function(){
  var on=this.classList.toggle('on');
  edgeLines.visible=on;
});
function resize(){
  var w=innerWidth,h=innerHeight;
  renderer.setSize(w,h,false);
  cam.aspect=w/h; cam.updateProjectionMatrix();
}
addEventListener('resize',resize); resize(); setView('iso');
var _q=new URLSearchParams(location.search).get('v'); if(_q) setView(_q);
(function loop(){requestAnimationFrame(loop);ctrl.update();renderer.render(scene,cam);})();
</script></body></html>
"""

HTML = HTML.replace('__THREE__', three).replace('__ORBIT__', orbit)
HTML = HTML.replace('__META__', json.dumps(meta)).replace('__B64__', b64)
open(OUT, 'w', encoding='utf-8').write(HTML)
print("written %s  %.0f KB  verts=%d tris=%d dims=%s" % (
    OUT, os.path.getsize(OUT) / 1024, len(positions), n, meta['bbox']))

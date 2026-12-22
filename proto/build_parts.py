# -*- coding: utf-8 -*-
"""把 6 个 STL 打成自包含零件查看器：零件浏览 + 按孔径自动装配"""
import struct, base64, array, json, os

BASE = r"C:\Users\田泽林\Desktop\新建文件夹 (2)"
OUT = r"F:\格斗机器人装配台\proto\parts_viewer.html"
THREE = r"F:\格斗机器人装配台\vendor\three.min.js"
ORBIT = r"F:\格斗机器人装配台\vendor\OrbitControls.js"
META = json.load(open(r"F:\格斗机器人装配台\proto\parts_holes.json", encoding='utf-8'))

PARTS = ["车架", "轮子", "侧挡", "武器架", "武器模块", "长叉子"]
data = {}
for name in PARTS:
    raw = open(os.path.join(BASE, name + '.STL'), 'rb').read()
    n = struct.unpack('<I', raw[80:84])[0]
    idx = {}; pos = []; faces = []
    for i in range(n):
        b = 84 + i*50
        v = struct.unpack('<9f', raw[b+12:b+48])
        ids = []
        for k in range(3):
            p = v[k*3:k*3+3]
            key = (round(p[0],3), round(p[1],3), round(p[2],3))
            j = idx.get(key)
            if j is None:
                j = len(pos); idx[key] = j; pos.append((p[0],p[1],p[2]))
            ids.append(j)
        if len(set(ids)) == 3: faces.extend(ids)
    pa = array.array('f')
    for p in pos: pa.extend(p)
    ia = array.array('I', faces)
    data[name] = {
        "b64": base64.b64encode(pa.tobytes()+ia.tobytes()).decode('ascii'),
        "nv": len(pos), "ni": len(faces),
        "bbox": META[name]["bbox"],
        "circles": META[name]["circles"]
    }
    print("%s: %d 顶点 %d 面" % (name, len(pos), len(faces)))

three = open(THREE, encoding='utf-8', errors='ignore').read()
orbit = open(ORBIT, encoding='utf-8', errors='ignore').read()

HTML = r"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>零件与孔位</title>
<style>
html,body{margin:0;height:100%;overflow:hidden;background:#eceae5;font-family:"Microsoft YaHei",sans-serif;-webkit-user-select:none;user-select:none}
#gl{display:block;width:100%;height:100%;touch-action:none}
.card{position:fixed;background:rgba(255,255,255,.92);border-radius:12px;box-shadow:0 4px 22px rgba(60,50,40,.1);backdrop-filter:blur(8px)}
#ui{left:18px;top:16px;padding:14px 18px;width:270px}
#ui h1{margin:0 0 8px;font-size:15px;color:#26221e;font-weight:600}
#ui p{margin:0 0 10px;font-size:12px;color:#7d756c;line-height:1.6}
.btn{display:inline-block;padding:7px 13px;margin:0 5px 5px 0;background:#fff;border:1px solid #ddd6cd;border-radius:7px;color:#584f46;font-size:12px;cursor:pointer;font-family:inherit}
.btn:hover{border-color:#c2551f;color:#c2551f}
.btn.on{background:#c2551f;border-color:#c2551f;color:#fff}
#legend{left:18px;bottom:16px;padding:12px 16px;font-size:12px;color:#6f675e;line-height:1.9}
#legend i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px}
#info{right:18px;top:16px;padding:12px 16px;font-size:12px;color:#6f675e;line-height:1.7;max-width:220px}
</style></head><body>
<canvas id="gl"></canvas>
<div id="ui" class="card">
  <h1>零件与孔位</h1>
  <p>按孔径配对：φ5.5 轮子 · φ3.4 武器架 · φ2.4 前铲 · φ4.5 轮档 · φ10.5 武器</p>
  <div><span class="btn on" id="bBrowse">分件浏览</span><span class="btn" id="bAssemble">按孔装配</span></div>
  <div id="browselist"></div>
</div>
<div id="legend" class="card">
  <div><i style="background:#e24b4a"></i>φ5.5 轮轴孔 (M5)</div>
  <div><i style="background:#378add"></i>φ3.4 武器架孔 (M3)</div>
  <div><i style="background:#639922"></i>φ2.4 前铲孔 (M2)</div>
  <div><i style="background:#ba7517"></i>φ4.5 轮档孔 (M4)</div>
  <div><i style="background:#7f77dd"></i>φ7.6 武器座孔</div>
  <div><i style="background:#888780"></i>其他孔/凸台</div>
</div>
<div id="info" class="card"></div>
<script>__THREE__</script>
<script>__ORBIT__</script>
<script>
var DATA = __DATA__;
var NAMES = ["车架","轮子","侧挡","武器架","武器模块","长叉子"];
var COLOR = {"5":0xe24b4a,"3":0x378add,"2":0x639922,"4":0xba7517,"10":0x7f77dd,"7.6":0x7f77dd};

var canvas = document.getElementById('gl');
var renderer = new THREE.WebGLRenderer({canvas:canvas, antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
renderer.outputEncoding = THREE.sRGBEncoding;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.92;
var scene = new THREE.Scene();
scene.background = new THREE.Color(0xeceae5);
var camera = new THREE.PerspectiveCamera(38,1,1,5000);
camera.position.set(420,340,520);
var controls = new THREE.OrbitControls(camera, canvas);
controls.enableDamping=true; controls.dampingFactor=.08;
controls.target.set(0,30,0);
scene.add(new THREE.HemisphereLight(0xf4f7ff,0x6d655c,0.5));
var key=new THREE.DirectionalLight(0xfff1de,1.0); key.position.set(200,400,300); scene.add(key);
var fill=new THREE.DirectionalLight(0xd9e5ff,0.3); fill.position.set(-300,150,-200); scene.add(fill);
var ground=new THREE.Mesh(new THREE.PlaneGeometry(3000,3000),new THREE.MeshStandardMaterial({color:0xe4e0d9,roughness:.95}));
ground.rotation.x=-Math.PI/2; ground.position.y=-.5; scene.add(ground);
scene.add(new THREE.GridHelper(2000,40,0xc4bdb3,0xd7d1c8));

function geom(name){
  var d=DATA[name], bin=atob(d.b64), u8=new Uint8Array(bin.length);
  for(var i=0;i<bin.length;i++) u8[i]=bin.charCodeAt(i);
  var g=new THREE.BufferGeometry();
  g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(u8.buffer,0,d.nv*3),3));
  g.setIndex(new THREE.BufferAttribute(new Uint32Array(u8.buffer,d.nv*12,d.ni),1));
  g.computeVertexNormals();
  return g;
}

var mats={};
NAMES.forEach(function(n,i){
  mats[n]=new THREE.MeshStandardMaterial({color:[0x868d97,0x25272c,0x9aa1aa,0xb9c0c9,0xa8adb5,0xc2c8cf][i],metalness:.35,roughness:.6,side:THREE.DoubleSide});
});

var groups={}, marks={};
NAMES.forEach(function(n){
  var g=new THREE.Group();
  var mesh=new THREE.Mesh(geom(n),mats[n]);
  g.add(mesh);
  var m=new THREE.Group();
  DATA[n].circles.forEach(function(c){
    var dia=c.r*2;
    var key=String(Math.round(dia*10)/10);
    var col=COLOR[key] || 0x888780;
    var dot=new THREE.Mesh(new THREE.SphereGeometry(Math.max(2.6,Math.min(6,c.r*.75)),12,10),
      new THREE.MeshBasicMaterial({color:col,depthTest:false}));
    dot.position.set(c.c[0],c.c[1],c.c[2]);
    dot.renderOrder=10;
    m.add(dot);
    var rod=new THREE.Mesh(new THREE.CylinderGeometry(Math.max(.7,c.r*.16),Math.max(.7,c.r*.16),Math.max(24,c.r*9),8),
      new THREE.MeshBasicMaterial({color:col,transparent:true,opacity:.55,depthTest:false}));
    if(c.axis==='X')rod.rotation.z=Math.PI/2;
    if(c.axis==='Z')rod.rotation.x=Math.PI/2;
    rod.position.set(c.c[0],c.c[1],c.c[2]);
    rod.renderOrder=9;
    m.add(rod);
  });
  g.add(m);
  groups[n]=g; marks[n]=m;
  scene.add(g);
});

function centerOf(n){
  var bb=DATA[n].bbox;
  return new THREE.Vector3((bb[0][0]+bb[1][0])/2,(bb[0][1]+bb[1][1])/2,(bb[0][2]+bb[1][2])/2);
}

function browse(){
  var xs=[-520,-260,0,280,540,820];
  NAMES.forEach(function(n,i){
    var g=groups[n];
    g.visible=true;
    var c=centerOf(n);
    g.position.set(xs[i]-c.x, -c.y, -c.z);
    g.rotation.set(0,0,0);
    g.scale.setScalar(1);
    marks[n].visible=true;
  });
  controls.target.set(150,20,0);
  camera.position.set(420,340,780);
  document.getElementById('info').innerHTML='<b>分件浏览</b><br>六个零件各自居中，彩色球是识别到的孔口。<br>左键拖动旋转视角，滚轮缩放。';
}

/* 装配：车架为基准。孔位配对 = 零件孔心平移到车架孔心，轴同为 X。
   四个轮位用四个独立副本，其余零件按各自配对孔定位 */
function assemble(){
  /* 清掉旧副本 */
  NAMES.forEach(function(n){
    var g=groups[n];
    if(g.userData && g.userData.copies){
      g.userData.copies.forEach(function(c){scene.remove(c);});
      g.userData.copies=[];
    }
    g.visible=(n==='车架');
    marks[n].visible=(n==='车架');
  });

  var info=['<b>按孔位装配</b>'];

  /* 车架 φ5 轮孔（内立板）: X=26/34/178/186, Y=16, Z=46.7 与 152.7
     轮子 φ5 孔: X=0 与 20, Y=20, Z=19.93（轮子中心） */
  var wh=DATA['轮子'].circles.filter(function(c){return Math.abs(c.r-2.5)<.1;});
  var wc=wh[0].c;                       // 轮子孔心 = [0,20,19.93]
  var wheelTargets=[
    {x:6,  y:16, z:46.7}, {x:6,  y:16, z:152.7},
    {x:186,y:16, z:46.7}, {x:186,y:16, z:152.7}
  ];
  for(var i=0;i<4;i++){
    var t=wheelTargets[i];
    var wg=groups['轮子'].clone();
    wg.visible=true;
    wg.position.set(t.x-wc[0], t.y-wc[1], t.z-wc[2]);
    if(wg.children[1]) wg.children[1].visible=false;
    scene.add(wg);
    groups['轮子'].userData.copies=groups['轮子'].userData.copies||[];
    groups['轮子'].userData.copies.push(wg);
  }
  info.push('轮子 4 个：φ5 孔 → 车架内侧立板');

  /* 侧挡 φ4 孔: X=0/10, Y=7/15/23, Z=4/68/98/161
     车架 φ4 孔: X=0/10, Y=7/23, Z=22.7/179.65 及内侧立板 Z=84.7/114.7
     配对: 侧挡 Z=4 → 车架 Z=22.7, 侧挡 Z=161 → 车架 Z=179.65
     即整体 Z 平移 +18.7；侧挡贴 X=0 外表面 */
  var sc=groups['侧挡'];
  sc.visible=true; marks['侧挡'].visible=true;
  sc.position.set(0,0,18.7);
  info.push('侧挡：φ4 孔 → 车架端面');

  /* 武器架 φ3 孔: X=0/5, Y=8/21.89, Z=114.5
     车架 φ3 孔: X=76/86/126/136, Y=7/23, Z=22.7
     配对: Y 8→7, Z 114.5→22.7；X 对齐 76 */
  var ac=groups['武器架'];
  ac.visible=true; marks['武器架'].visible=true;
  ac.position.set(76,-1,-91.8);
  info.push('武器架：φ3 孔 → 车架中央立板');

  /* 武器模块 φ5 孔: X=1/8/18/28, Y=55.11, Z=104.6
     武器架 φ? 座孔: X=0/5, Y=33.15, Z=66.15（φ7.6）
     先用 φ5 孔对武器架的 φ7.6 座孔做同轴 */
  var mc=groups['武器模块'];
  mc.visible=true; marks['武器模块'].visible=true;
  mc.position.set(76+0, (33.15-55.11)-1, (66.15-104.6)-91.8);
  info.push('武器模块：装到武器架');

  /* 长叉子 φ2 孔: X=0, Y=10.91, Z=95
     车架 φ2 孔: X=13/79/86/126/139/205/212, Y=6.71, Z=14.7
     配对: Y 10.91→6.71, Z 95→14.7；X 对齐 79（左前） */
  var lc=groups['长叉子'];
  lc.visible=true; marks['长叉子'].visible=true;
  lc.position.set(79, -4.2, -80.3);
  info.push('长叉子：φ2 孔 → 车架前端面');

  controls.target.set(106,20,92);
  camera.position.set(400,330,560);
  document.getElementById('info').innerHTML=info.join('<br>');
}

var bBrowse=document.getElementById('bBrowse'), bAssemble=document.getElementById('bAssemble');
bBrowse.onclick=function(){browse();bBrowse.className='btn on';bAssemble.className='btn';};
bAssemble.onclick=function(){assemble();bAssemble.className='btn on';bBrowse.className='btn';};

NAMES.forEach(function(n){
  var b=document.createElement('div');
  b.className='btn'; b.textContent=n;
  b.onclick=function(){
    NAMES.forEach(function(m){groups[m].visible=(m===n);});
  };
  document.getElementById('browselist').appendChild(b);
});

function resize(){renderer.setSize(innerWidth,innerHeight,false);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();}
addEventListener('resize',resize); resize();

/* URL: ?part=车架  单件放大居中；?hide=1 隐藏孔标记 */
(function(){
  var q=new URLSearchParams(location.search);
  var p=q.get('part');
  if(q.get('asm')==='1'){
    assemble(); bAssemble.className='btn on'; bBrowse.className='btn';
  } else if(p && NAMES.indexOf(p)>=0){
    NAMES.forEach(function(n){ groups[n].visible=(n===p); });
    var c=centerOf(p), bb=DATA[p].bbox;
    var size=Math.max(bb[1][0]-bb[0][0],bb[1][1]-bb[0][1],bb[1][2]-bb[0][2]);
    groups[p].position.set(-c.x,-c.y,-c.z);
    controls.target.set(0,0,0);
    var d=size*2.1;
    camera.position.set(d*.8,d*.55,d*1.05);
    document.getElementById('info').innerHTML='<b>'+p+'</b><br>尺寸 '+
      (bb[1][0]-bb[0][0]).toFixed(1)+' × '+(bb[1][2]-bb[0][2]).toFixed(1)+' × '+
      (bb[1][1]-bb[0][1]).toFixed(1)+' mm<br>孔 '+DATA[p].circles.length+' 个';
    bBrowse.className='btn'; bAssemble.className='btn';
  } else browse();
  if(q.get('hide')==='1') NAMES.forEach(function(n){marks[n].visible=false;});
})();
(function loop(){requestAnimationFrame(loop);controls.update();renderer.render(scene,camera);})();
</script></body></html>
"""

HTML = HTML.replace('__THREE__', three).replace('__ORBIT__', orbit).replace('__DATA__', json.dumps(data, ensure_ascii=False))
open(OUT, 'w', encoding='utf-8').write(HTML)
print("written", OUT, "%.0f KB" % (os.path.getsize(OUT)/1024))

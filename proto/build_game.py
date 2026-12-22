# -*- coding: utf-8 -*-
"""生成装配游戏：真实车架 + 轮子/叉子，孔心锁定 + 磁性角度 + 对称复制。"""
import struct, base64, os, json, array, math

SRC_DIR = r"F:\格斗机器人装配台\stl"   # 从桌面 CAD 目录复制来的 STL 缓存
OUT     = r"F:\格斗机器人装配台\proto\game_wheels.html"
THREE   = r"F:\格斗机器人装配台\vendor\three.min.js"
ORBIT   = r"F:\格斗机器人装配台\vendor\OrbitControls.js"

NAMES = ["车架", "轮子", "侧挡", "武器架", "武器模块", "长叉子"]
Y0 = 4.0
CX, CZ = 106.0, 91.85


def read_stl(path):
    raw = open(path, 'rb').read()
    n = struct.unpack('<I', raw[80:84])[0]
    idx, pos, tri = {}, [], []
    for i in range(n):
        b = 84 + i * 50
        ids = []
        for k in range(3):
            x, y, z = struct.unpack('<3f', raw[b + 12 + k * 12: b + 24 + k * 12])
            key = (round(x, 4), round(y, 4), round(z, 4))
            j = idx.get(key)
            if j is None:
                j = len(pos); idx[key] = j; pos.append((x, y, z))
            ids.append(j)
        tri.extend(ids)
    return pos, tri


parts = {}
for name in NAMES:
    p, t = read_stl(os.path.join(SRC_DIR, name + '.STL'))
    xs = [v[0] for v in p]; ys = [v[1] for v in p]; zs = [v[2] for v in p]
    c = [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2]
    pc = [(v[0] - c[0], v[1] - c[1], v[2] - c[2]) for v in p]
    a = array.array('f')
    for v in pc: a.extend(v)
    b = array.array('I', t)
    parts[name] = {
        "b64": base64.b64encode(a.tobytes()).decode(),
        "ib64": base64.b64encode(b.tobytes()).decode(),
        "nv": len(pc), "ni": len(t), "c": [round(v, 4) for v in c],
        "xmin": round(min(xs) - c[0], 3), "xmax": round(max(xs) - c[0], 3),
        "bbox": [[round(v, 3) for v in [min(xs), min(ys), min(zs)]],
                 [round(v, 3) for v in [max(xs), max(ys), max(zs)]]]
    }

# ---- 所有孔都参与匹配：从 STL 解析结果自动生成车架座孔 + 零件全部孔 ----
HD_PATH = os.path.join(os.path.dirname(OUT), "parts_holes.json")
HD = json.load(open(HD_PATH, encoding="utf-8"))
# 半径 -> 规格（按零件语义）
R2SPEC = {2.5: "M5", 1.0: "M2", 2.0: "M4", 1.5: "M3", 1.49: "M3", 5.0: "M10"}
def spec_of(r):
    for rr, sp in R2SPEC.items():
        if abs(r - rr) < 0.05: return sp
    return None

def frame_hole_pos(c):
    """STL 原始坐标 -> 场景世界坐标（车架 mesh 抬高了 c[1]+4，故 Y 直接用原始Y+4）"""
    x, y, z = c
    return [round(x - CX, 3), round(y + Y0, 3), round(z - CZ, 3)]

# 真实贴面坐标：从车架 STL 提取的共面三角片（faces.json）里取，不靠 plate/2 猜。
_FACES = json.load(open(os.path.join(os.path.dirname(OUT), "faces.json"), encoding="utf-8"))
# 车架所有真实 X 面（场景坐标），成对出现，每对是一块板的两个面：
#   -106/-80, -80/-72(侧梁外面/内面), -30/-20, 20/30(中间竖板), 72/80, 80/106(端板)
_X_FACES = sorted(set(round(f["pos"], 2) for f in _FACES if f["ax"] == "X"))

# 孔轴方向：STL 孔检测证实，车架和所有零件的孔 axis 都是 X。
# 外法线数据驱动：孔开在板的哪一面，实体就在另一侧，零件就该往孔这一面的外侧伸。
#   做法：找到离孔最近的真实 X 面（孔所在面），再看它的配对面在 +X 还是 -X；
#   配对面在 +X → 实体在孔右侧 → 法线 -X；配对面在 -X → 实体在孔左侧 → 法线 +X。
#   不按规格猜、不按 x 正负猜，任何新零件/新座孔都成立。
def outward_normal(p, sp):
    x, y, z = p
    near = min(_X_FACES, key=lambda fx: abs(fx - x))
    others = [fx for fx in _X_FACES if abs(fx - near) > 1e-6]
    mate = min(others, key=lambda fx: abs(fx - near))
    s = -1 if mate > near else 1
    return [s, 0, 0], 'x'

# 轮孔所在侧梁的外表面 |x|：X 面里面积>2000 的最外侧那片（=80）
X_OUTER = max(abs(f["pos"]) for f in _FACES if f["ax"] == "X" and f["area"] > 2000)

# 车架所有座孔（每个解析出的孔都是一个座）
targets = []
_seen = set()
for c in HD["车架"]["circles"]:
    sp = spec_of(c["r"])
    if not sp: continue
    p = frame_hole_pos(c["c"])
    key = (sp, p[0], p[1], p[2])
    if key in _seen: continue
    _seen.add(key)
    n, ax = outward_normal(p, sp)
    # 贴合面 = 孔心 X。孔口精确落在真实板面上（STL 逐孔验证过），faces.json 漏小面不可用。
    t = {"spec": sp, "pos": p, "plate": 10, "n": n, "axis": ax, "face": p[0],
         "key": "F" + str(len(targets))}   # 稳定标识：存档按它还原零件装到哪个孔
    targets.append(t)
TOTAL_TARGETS = len(targets)

# 每个零件的全部同规格孔（局部坐标 = 原始 - 零件中心）
# PART_HOLES 保持老格式 [x,y,z]：x 取最小面，供标记/吸附/存档等一切原有逻辑使用，不动。
# HOLE_FACES 是同一孔在 STL 上真实开口的全部 X 面（局部坐标），按孔的 (y,z) 索引。
# 贯穿孔两端都有圆 → 两面；盲孔/单端孔只有一端 → 一面。贴面时选朝向车架的那一面，
# 这是几何事实，与规格、零件名、配套车架都无关，换零件换车照样成立。
HOLE_FACES = {}
for name in NAMES:
    sp = {"轮子": "M5", "长叉子": "M2", "侧挡": "M4", "武器架": "M3", "武器模块": "M10"}.get(name)
    if not sp:
        PART_HOLES[name] = []
        HOLE_FACES[name] = []
        continue
    cen = parts[name]["c"]
    holes = []
    faces = []
    for c in HD[name]["circles"]:
        if spec_of(c["r"]) != sp: continue
        h = [round(c["c"][0] - cen[0], 3), round(c["c"][1] - cen[1], 3), round(c["c"][2] - cen[2], 3)]
        # 同一 (Y,Z) 的所有 X 端面都属于同一个孔：合并成一个孔，记下全部开口面
        same = None
        for q, f in zip(holes, faces):
            if abs(h[1]-q[1])<0.5 and abs(h[2]-q[2])<0.5:
                same = f; break
        if same is None:
            holes.append(h); faces.append([h[0]])
        elif h[0] not in same:
            same.append(h[0])
    PART_HOLES[name] = holes
    # 每个孔的面列表按局部 X 排序；与 PART_HOLES 的孔一一对应（h[0] 已是局部 X）
    HOLE_FACES[name] = [sorted(set(f)) for f in faces]

# 武器架桁架臂末端的大孔（武器 M10 座）：直接从 STL 端面拟合圆，不写死坐标。
# 孔检测的 parts_holes.json 漏掉了这个大孔（只报出板中间 r=3.8 的小孔），
# 所以不能信它——从真实三角网格的端面闭合圆边环里，找圆度最好、半径最大的那个圆。
def fit_weapon_hole():
    from collections import defaultdict
    raw = open(os.path.join(SRC_DIR, "武器架.STL"), "rb").read()
    nf = struct.unpack('<I', raw[80:84])[0]
    tris = []
    for i in range(nf):
        b = 84 + i * 50
        tris.append([struct.unpack('<3f', raw[b+12+k*12:b+24+k*12]) for k in range(3)])
    xv = 0.0   # 端面 X=0
    edges = defaultdict(int)
    for tri in tris:
        f = [(round(v[1],2), round(v[2],2)) for v in tri if abs(v[0]-xv) < 0.3]
        if len(f) == 3:
            for a, b in [(0,1),(1,2),(2,0)]:
                e = tuple(sorted([f[a], f[b]]))
                edges[e] += 1
    boundary = [e for e, c in edges.items() if c == 1]
    adj = defaultdict(list)
    for a, b in boundary:
        adj[a].append(b); adj[b].append(a)
    seen = set(); best = None
    for s in list(adj):
        if s in seen: continue
        ring = [s]; seen.add(s); cur = s; prev = None
        while True:
            nxt = [x for x in adj[cur] if x != prev]
            if not nxt: break
            nx = nxt[0]
            if nx == s or nx in seen: break
            ring.append(nx); seen.add(nx); prev, cur = cur, nx
        if len(ring) < 8: continue
        n = len(ring); sy = sum(p[0] for p in ring); sz = sum(p[1] for p in ring)
        # 代数圆拟合：解 2y*c + 2z*d + e = y^2+z^2，圆心(c,d)，半径 sqrt(e+c^2+d^2)
        A = [[2*p[0], 2*p[1], 1.0] for p in ring]
        bvec = [p[0]**2 + p[1]**2 for p in ring]
        # 3x3 正规方程（纯 Python 高斯消元）
        M = [[sum(A[k][i]*A[k][j] for k in range(n)) for j in range(3)] for i in range(3)]
        V = [sum(A[k][i]*bvec[k] for k in range(n)) for i in range(3)]
        for col in range(3):
            piv = max(range(col,3), key=lambda r: abs(M[r][col]))
            M[col], M[piv] = M[piv], M[col]; V[col], V[piv] = V[piv], V[col]
            pv = M[col][col]
            if abs(pv) < 1e-9: break
            for j in range(col,3): M[col][j] /= pv
            V[col] /= pv
            for r in range(3):
                if r == col: continue
                fac = M[r][col]
                for j in range(col,3): M[r][j] -= fac*M[col][j]
                V[r] -= fac*V[col]
        c, d, e = V
        rad = math.sqrt(max(0.0, e + c*c + d*d))
        if rad < 3 or rad > 8: continue        # 武器孔半径约 5mm
        err = math.sqrt(sum((math.hypot(p[0]-c, p[1]-d)-rad)**2 for p in ring)/n)
        if err > 0.3: continue                  # 只要圆度好的真圆，排除桁架镂空多边形
        cand = (rad, err, c, d)
        # 优先圆度最好，其次半径最大
        if best is None or (err, -rad) < (best[1], -best[0]): best = cand
    if best is None:
        raise RuntimeError('武器架大孔拟合失败')
    return best[2], best[3]   # 原始 (Y,Z)

_wy, _wz = fit_weapon_hole()
_wp_cen = parts["武器架"]["c"]
# 孔轴沿 X，X 取端面 0；孔心转到零件局部坐标（减中心）
WEAPON_HOLE = [round(0.0 - _wp_cen[0], 3),
               round(_wy - _wp_cen[1], 3),
               round(_wz - _wp_cen[2], 3)]

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>格斗机器人 · 自由装配</title>
<style>
*{box-sizing:border-box}
html,body{margin:0;height:100%;overflow:hidden;background:#eceae5;font-family:"Microsoft YaHei",system-ui,sans-serif;color:#25282d}
#gl{position:fixed;inset:0;display:block}
.card{position:fixed;background:rgba(255,255,255,.93);border:1px solid #d7d2c8;border-radius:10px;box-shadow:0 6px 22px rgba(40,36,30,.12)}
#hud{left:18px;top:18px;width:270px;padding:14px 16px}
#hud h1{font-size:16px;margin:0 0 5px}
#hud .sub{font-size:11px;color:#777;margin-bottom:10px;line-height:1.6}
.row{display:flex;align-items:center;gap:6px;margin:5px 0;font-size:12px}
.row .nm{flex:1}
.dot{width:9px;height:9px;border-radius:50%;display:inline-block;margin-right:5px}
button{font:inherit;font-size:11px;border:1px solid #c9c4bb;background:#fff;border-radius:5px;padding:3px 8px;cursor:pointer}
button:hover{background:#f2eee6}
button.on{background:#dbe7f7;border-color:#3c82d8;color:#1f5fa8}
.row .num{min-width:34px;text-align:center;font-variant-numeric:tabular-nums}
#tag{margin-top:10px;padding:6px 8px;border-radius:6px;background:#f2efe9;font-size:12px;font-weight:bold}
#tag.ok{background:#dff0df;color:#26632b}
#legend{left:18px;bottom:18px;padding:9px 12px;font-size:11px;line-height:1.8}
#legend b{display:block;margin-bottom:3px}
#tip{position:fixed;left:50%;bottom:26px;transform:translateX(-50%);background:rgba(35,37,42,.88);color:#fff;padding:7px 14px;border-radius:20px;font-size:12px;opacity:0;transition:opacity .15s;pointer-events:none;white-space:nowrap}
#rotpad{position:fixed;right:18px;bottom:18px;width:112px;height:112px;border-radius:50%;border:2px solid rgba(60,130,216,.8);background:radial-gradient(circle,rgba(255,255,255,.92),rgba(255,255,255,.62));display:none;z-index:30;touch-action:none;cursor:grab;box-shadow:0 4px 18px rgba(30,50,80,.25)}
#rotknob{position:absolute;left:50%;top:50%;width:16px;height:16px;margin:-8px;border-radius:50%;background:#3c82d8;border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.3)}
#rotval{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:14px;font-weight:bold;color:#2c5f9e;pointer-events:none}
#rotbtns{margin-top:9px;padding-top:8px;border-top:1px dashed #d7d2c8;display:none}
#rotbtns .lbl{font-size:11px;color:#777;margin-bottom:5px}
#rotbtns button{margin:2px 2px 2px 0}
#rotbtns .axisbtn.on{background:#3c82d8;color:#fff;border-color:#3c82d8}
</style></head><body>
<canvas id="gl"></canvas>
<div id="hud" class="card">
  <h1>装配台 · 孔匹配
    <button id="unlockBtn" style="float:right;font-size:10px;display:none">解除定型</button>
    <button id="saveBtn" style="float:right;font-size:10px">保存定型</button>
    <button id="mirrorBtn" style="float:right;font-size:10px">对称复制</button>
  </h1>
  <div class="sub">
    <b>流程：取件 → 转到差不多 → ① 孔先自动对上（Y/Z 同心）→ ② 面再沿孔轴吸上去（X 贴面）</b>。<br>
    孔只管位置（Y/Z），面只管沿孔轴贴多深（X），这两步互不干扰。<br>
    旋转：选中后用「绕轴 X/Y/Z」切轴，再拖蓝色旋转盘、右键/Shift 拖零件、双指拖，或按 ±90°。<br>
    手机上：单指拖零件移动，双指拖零件旋转；也可用旋转盘和按钮。<br>
    键盘：1/2/3 选 X/Y/Z 轴，Q / E 转 90°，F 翻面（内↔外），R 旋转模式；Alt+滚轮缩放视角。
  </div>
  <div id="rows"></div>
  <div id="rotbtns">
    <div class="lbl">旋转 · <span id="selName">未选中零件</span></div>
    <div class="axisrow">绕轴：<button class="axisbtn on" data-axis="x">X</button><button class="axisbtn" data-axis="y">Y</button><button class="axisbtn" data-axis="z">Z</button></div>
    <button data-rot="-1.5708">↺ 90°</button><button data-rot="1.5708">↻ 90°</button>
    <button data-rot="3.1416">180°</button><button data-rot="zero">归零</button><br>
    <button id="flipSide">翻面（内↔外）</button><button id="rotateBtn">旋转模式</button>
    <div style="font-size:11px;margin-top:4px">摆正当前轴：<button data-snap="0">0°</button><button data-snap="1">90°</button><button data-snap="2">180°</button><button data-snap="3">270°</button></div>
  </div>
    <div id="facebar">看车架的面：<select id="faceSel" style="font:inherit;font-size:11px;max-width:200px"><option value="-1">— 全部隐藏 —</option></select> <button id="facePrev" title="上一个面">◀</button><button id="faceNext" title="下一个面">▶</button></div>
  <div id="tag">开始装配</div>
</div>
<div id="rotpad"><div id="rotknob"></div><div id="rotval">0°</div></div>
<div id="legend" class="card"><b>孔位规格</b>
  <span class="dot" style="background:#e2622d"></span>M5 轮子（4）<br>
  <span class="dot" style="background:#3c82d8"></span>M3 武器架（2）<br>
  <span class="dot" style="background:#d5a326"></span>M4 轮档（4）<br>
  <span class="dot" style="background:#4f9b45"></span>M2 长叉子（7）<br>
  <span class="dot" style="background:#8d6bc9"></span>M10 武器（装在武器架上）
</div>
<div id="tip"></div>
<script>__THREE__</script>
<script>__ORBIT__</script>
<script>
var PARTS = __PARTS__;
var TARGETS = __TARGETS__;
var TARGET_COUNT = TARGETS.length;
/* 零件的接口孔（几何中心为原点）：孔心 + 孔轴（这里全部沿 X） */
var PART_HOLES = __PART_HOLES__;
var WEAPON_HOLE = __WEAPON_HOLE__;   // 武器架大孔的局部孔心（STL 检测数据）
var IFACE = {
  '轮子':    {spec:'M5',  thick:20},
  '长叉子':  {spec:'M2',  thick:5},
  '侧挡':    {spec:'M4',  thick:10},
  '武器架':  {spec:'M3',  thick:5},
  '武器模块':{spec:'M10', thick:28}
};
/* 出厂朝向：武器架的安装孔在零件一端，必须翻面才能让板体伸向车架内部。
   这是由 STL 几何算出来的（孔在 Z≈+114，板体向 -Z 延伸 132mm），不是看图猜的。 */
var DEFAULT_ROT = {'武器架':{x:0,y:Math.PI,z:0}};
var SPEC_COLOR = {M5:0xe2622d, M2:0x4f9b45, M4:0xd5a326, M3:0x3c82d8, M10:0x8d6bc9};
var TYPE_OF = {};
Object.keys(IFACE).forEach(function(n){ TYPE_OF[n]=IFACE[n].spec; });
/* 零件的孔列表：优先用真实解析的全部孔，动态武器座由 M10 孔补 */
function holesOf(p){
  var hs=PART_HOLES[p.type]||[];
  if(p.type==='武器模块'&&!hs.length) hs=[[0, 55.11-PARTS['武器模块'].c[1], 104.6-PARTS['武器模块'].c[2]]];
  return hs;
}

function decode(b64, ctor){
  var s=atob(b64), u=new Uint8Array(s.length);
  for(var i=0;i<s.length;i++) u[i]=s.charCodeAt(i);
  return new ctor(u.buffer);
}
var GEO = {};
Object.keys(PARTS).forEach(function(n){
  var p=PARTS[n], g=new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(decode(p.b64,Float32Array),3));
  g.setIndex(new THREE.BufferAttribute(decode(p.ib64,Uint32Array),1));
  g.computeVertexNormals(); GEO[n]=g;
});

var canvas=document.getElementById('gl');
var renderer=new THREE.WebGLRenderer({canvas:canvas,antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
renderer.outputEncoding=THREE.sRGBEncoding;
renderer.shadowMap.enabled=true; renderer.shadowMap.type=THREE.PCFSoftShadowMap;
var scene=new THREE.Scene(); scene.background=new THREE.Color(0xeceae5);
scene.fog=new THREE.Fog(0xeceae5,1100,2200);
var camera=new THREE.PerspectiveCamera(36,1,1,4000);
camera.position.set(400,320,500);
var controls=new THREE.OrbitControls(camera,canvas);
controls.enableDamping=true; controls.dampingFactor=.09;
controls.target.set(40,20,-20);
scene.add(new THREE.HemisphereLight(0xffffff,0xb9b2a5,.78));
var key=new THREE.DirectionalLight(0xfff3df,1.05); key.position.set(280,420,340);
key.castShadow=true; key.shadow.mapSize.set(2048,2048);
var sc=key.shadow.camera; sc.left=-520;sc.right=520;sc.top=520;sc.bottom=-520;sc.far=1400;
scene.add(key);
var fill=new THREE.DirectionalLight(0xdce7ff,.3); fill.position.set(-300,180,-240); scene.add(fill);
var ground=new THREE.Mesh(new THREE.PlaneGeometry(2400,2400),
  new THREE.MeshStandardMaterial({color:0xe4e0d8,roughness:1}));
ground.rotation.x=-Math.PI/2; ground.receiveShadow=true; scene.add(ground);
scene.add(new THREE.GridHelper(1800,36,0xc9c3b8,0xd9d4cb));

/* 车架 */
var frame=new THREE.Mesh(GEO['车架'],
  new THREE.MeshStandardMaterial({color:0xb7bec7,roughness:.44,metalness:.62,side:THREE.DoubleSide}));
frame.position.set(0, PARTS['车架'].c[1]+4, 0);
frame.castShadow=true; frame.receiveShadow=true; scene.add(frame);
var fe=new THREE.LineSegments(new THREE.EdgesGeometry(GEO['车架'],28),
  new THREE.LineBasicMaterial({color:0x6e7783,transparent:true,opacity:.35}));
fe.position.copy(frame.position); scene.add(fe);

/* ===== 车架真实贴合面可视化（可开关，纯显示，不影响装配） =====
   数据来自车架 STL 的真实共面三角片。每个面按轴向着色，并标注坐标，
   用来肉眼确认"孔"和"面"是两回事：孔在面内定位，面负责贴合。
   X=±72/±80 是左右侧梁的内外面；Z=-73.8 是前端面。 */
var FACES=__FACES__;
function faceColor(f){
  if(f.ax==='X') return 0xe2622d;   // X 面（左右侧梁）橙
  if(f.ax==='Z') return 0x3c82d8;   // Z 面（前后端面）蓝
  return 0x4f9b45;                  // Y 面（上下）绿
}
/* 给每个面起个人话名字，方便肉眼判断它是谁 */
function faceName(f){
  var p=f.pos;
  if(f.ax==='X'){
    if(Math.abs(p-80)<1) return 'X=+80 右侧梁外面';
    if(Math.abs(p+80)<1) return 'X=-80 左侧梁外面';
    if(Math.abs(p-72)<1) return 'X=+72 右侧梁内面';
    if(Math.abs(p+72)<1) return 'X=-72 左侧梁内面';
    if(Math.abs(p-20)<1||Math.abs(p+20)<1) return 'X='+p.toFixed(0)+' 中间竖板';
    return 'X='+p.toFixed(1)+' 侧面';
  }
  if(f.ax==='Z'){
    if(Math.abs(p+73.8)<1) return 'Z=-73.8 前端面';
    if(p<-60) return 'Z='+p.toFixed(1)+' 前端内面';
    if(p>80) return 'Z='+p.toFixed(1)+' 后端面';
    return 'Z='+p.toFixed(1)+' 端面';
  }
  if(Math.abs(p-4)<1) return 'Y=4 底面';
  return 'Y='+p.toFixed(1)+' 顶面/横板';
}
/* 每个面单独一个 group，同一时刻只显示一个 */
var faceItems=[];
var faceSel=document.getElementById('faceSel');
FACES.forEach(function(f,idx){
  var lo=f.lo, hi=f.hi, pos=f.pos;
  var g=new THREE.Group(); g.visible=false; scene.add(g);
  var w,h;
  if(f.ax==='X'){ w=hi[2]-lo[2]; h=hi[1]-lo[1]; }
  else if(f.ax==='Y'){ w=hi[0]-lo[0]; h=hi[2]-lo[2]; }
  else { w=hi[0]-lo[0]; h=hi[1]-lo[1]; }
  var geom=new THREE.PlaneGeometry(w,h);
  var col=faceColor(f);
  var m=new THREE.Mesh(geom,new THREE.MeshBasicMaterial({
    color:col,transparent:true,opacity:.42,side:THREE.DoubleSide,depthWrite:false}));
  if(f.ax==='X'){ m.rotation.y=Math.PI/2; m.position.set(pos,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2); }
  else if(f.ax==='Y'){ m.rotation.x=-Math.PI/2; m.position.set((lo[0]+hi[0])/2,pos,(lo[2]+hi[2])/2); }
  else { m.position.set((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,pos); }
  g.add(m);
  /* 大标签：面名 */
  var cv=document.createElement('canvas'); cv.width=512; cv.height=96;
  var cx=cv.getContext('2d');
  cx.fillStyle='rgba(255,255,255,.92)'; cx.fillRect(0,0,512,96);
  cx.strokeStyle='#'+col.toString(16).padStart(6,'0'); cx.lineWidth=6; cx.strokeRect(3,3,506,90);
  cx.fillStyle='#'+col.toString(16).padStart(6,'0'); cx.font='bold 34px sans-serif';
  cx.textAlign='center'; cx.textBaseline='middle'; cx.fillText(faceName(f),256,50);
  var sp=new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(cv),depthTest:false,transparent:true}));
  sp.scale.set(96,18,1);
  if(f.ax==='X') sp.position.set(pos+(pos>=0?40:-40),(lo[1]+hi[1])/2+12,(lo[2]+hi[2])/2);
  else if(f.ax==='Z') sp.position.set((lo[0]+hi[0])/2,(lo[1]+hi[1])/2+12,pos+(pos>=0?36:-36));
  else sp.position.set((lo[0]+hi[0])/2,pos+14,(lo[2]+hi[2])/2);
  g.add(sp);
  faceItems.push(g);
  var opt=document.createElement('option'); opt.value=idx; opt.textContent=faceName(f);
  faceSel.appendChild(opt);
});
function showFace(i){
  faceItems.forEach(function(g,k){g.visible=(k===i);});
}
faceSel.onchange=function(){showFace(parseInt(faceSel.value));};
function stepFace(d){
  var i=parseInt(faceSel.value)+d;
  if(i<0) i=faceItems.length-1; if(i>=faceItems.length) i=0;
  faceSel.value=i; showFace(i);
}
document.getElementById('facePrev').onclick=function(){stepFace(-1);};
document.getElementById('faceNext').onclick=function(){stepFace(1);};

/* 座孔标记 */
var markerGeo=new THREE.SphereGeometry(1,12,10), ringGeo=new THREE.TorusGeometry(1,.16,8,24);
TARGETS.forEach(function(t){
  t.piece=null;
  var g=new THREE.Group(), col=SPEC_COLOR[t.spec];
  var d=new THREE.Mesh(markerGeo,new THREE.MeshBasicMaterial({color:col,transparent:true,opacity:.85}));
  d.scale.setScalar(3.4); g.add(d);
  var r=new THREE.Mesh(ringGeo,new THREE.MeshBasicMaterial({color:col,transparent:true,opacity:.55}));
  r.scale.setScalar(7); g.add(r);
  g.position.set(t.pos[0],t.pos[1],t.pos[2]);
  scene.add(g); t.marker=g;
});

/* 零件 */
var pieces=[];
var COLORS={'轮子':'#2a2d33','侧挡':'#8f959c','武器架':'#5b6470','武器模块':'#b4752b','长叉子':'#a9b0b8'};
function makePiece(type){
  var g=new THREE.Group();
  var m=new THREE.Mesh(GEO[type],new THREE.MeshStandardMaterial({
    color:COLORS[type]||'#a9b0b8', roughness:type==='轮子'?.92:.5,
    metalness:type==='轮子'?.05:.55, side:THREE.DoubleSide}));
  m.castShadow=true; m.receiveShadow=true; g.add(m);
  g.userData.mesh=m; scene.add(g);
  /* 所有同规格孔都做标记，玩家把任意一个孔对准座孔即可吸附 */
  var col=SPEC_COLOR[IFACE[type].spec];
  (PART_HOLES[type]||[]).forEach(function(hole){
    var hm=new THREE.Group();
    var d=new THREE.Mesh(markerGeo,new THREE.MeshBasicMaterial({color:col}));
    d.scale.setScalar(2.0); hm.add(d);
    var r=new THREE.Mesh(ringGeo,new THREE.MeshBasicMaterial({color:col,transparent:true,opacity:.5}));
    r.scale.setScalar(4.2); hm.add(r);
    hm.position.set(hole[0],hole[1],hole[2]); g.add(hm);
  });
  /* 武器架大孔 = 武器架上的一个孔，和安装孔完全一样：做成子对象标记，
     位置取 STL 真实孔心，挂在 group 下自动跟随武器架移动/旋转。 */
  if(type==='武器架'){
    var wm=new THREE.Group();
    var wd=new THREE.Mesh(markerGeo,new THREE.MeshBasicMaterial({color:SPEC_COLOR.M10,transparent:true,opacity:.85}));
    wd.scale.setScalar(4.2); wm.add(wd);
    var wr=new THREE.Mesh(ringGeo,new THREE.MeshBasicMaterial({color:SPEC_COLOR.M10,transparent:true,opacity:.55}));
    wr.scale.setScalar(8); wm.add(wr);
    wm.position.set(WEAPON_HOLE[0],WEAPON_HOLE[1],WEAPON_HOLE[2]); g.add(wm);
    g.userData.weaponHoleMarker=wm;
  }
  var def=DEFAULT_ROT[type]||{x:0,y:0,z:0};
  var p={group:g,type:type,target:null,home:null,rot:{x:def.x,y:def.y,z:def.z},side:1,hole:null};
  g.quaternion.setFromRotationMatrix(matrixOf(p));
  pieces.push(p); return p;
}
function homeOf(type,idx){
  var row=['轮子','长叉子','侧挡','武器架','武器模块'].indexOf(type);
  if(row<0) row=0;
  return new THREE.Vector3(250+(idx%4)*52, 2, -135+row*66+Math.floor(idx/4)*26);
}
function spawn(type,idx){
  var p=makePiece(type), h=homeOf(type,idx||0);
  p.home=h.clone(); p.group.position.copy(h); return p;
}
function removePiece(p){
  if(p.type==='武器架') dropDynamic(p);
  if(p.target) p.target.piece=null;
  scene.remove(p.group);
  var i=pieces.indexOf(p); if(i>=0) pieces.splice(i,1);
  refreshHUD();
}

/* 武器架装上后，在其 φ10 大孔派生 M10 座；拆下则消失 */
function dropDynamic(owner){
  TARGETS.slice().forEach(function(t){
    if(t.dynamic&&t.owner===owner){
      if(t.piece){ t.piece.target=null; t.piece.group.position.y=Math.max(2,t.piece.group.position.y); }
      var i=TARGETS.indexOf(t); if(i>=0) TARGETS.splice(i,1);
      /* 标记是武器架自身的孔，跟着武器架在场景里，不单独移除 */
    }
  });
}
/* 大孔的位置不手算：它就是武器架上的子对象标记，从场景图读世界坐标。
   getWorldPosition 会沿父链把 group 的平移/旋转/缩放全部累积进来，
   和车架孔写死 t.pos 本质相同，只是这个孔会跟着武器架动。 */
function markerWorld(owner){
  owner.group.updateMatrixWorld(true);
  return owner.group.userData.weaponHoleMarker.getWorldPosition(new THREE.Vector3());
}
function addDynamic(owner){
  dropDynamic(owner);
  var pos=markerWorld(owner);
  /* 武器架大孔所在板的外法线，随武器架姿态走（局部 X 转后的方向） */
  var nv=new THREE.Vector3(1,0,0).transformDirection(matrixOf(owner));
  var t={spec:'M10',pos:[pos.x,pos.y,pos.z],plate:5,dynamic:true,owner:owner,piece:null,
         n:[Math.round(nv.x),Math.round(nv.y),Math.round(nv.z)],axis:'x',
         key:'D_'+(owner.target?owner.target.key:'?')};   // 存档稳定标识：挂在哪个武器架的固定孔上
  t.marker=owner.group.userData.weaponHoleMarker;   // 标记就是武器架上的孔，不再单独造
  TARGETS.push(t);
}
/* 武器架姿态变化时，同步 M10 座位置，并让装在上面的武器跟着走 */
function syncDynamic(owner){
  TARGETS.forEach(function(t){
    if(!t.dynamic||t.owner!==owner) return;
    var pos=markerWorld(owner);
    t.pos=[pos.x,pos.y,pos.z];
    if(t.piece) applyTransform(t.piece,t,t.piece.side);
  });
}
function refreshDynamic(){
  TARGETS.slice().forEach(function(t){ if(t.dynamic&&(!t.owner.target||pieces.indexOf(t.owner)<0)) dropDynamic(t.owner); });
  pieces.forEach(function(p){ if(p.type==='武器架'&&p.target&&!TARGETS.some(function(t){return t.dynamic&&t.owner===p;})) addDynamic(p); });
  pieces.forEach(function(p){ if(p.type==='武器架'&&p.target) syncDynamic(p); });
}

/* 姿态 = X/Y/Z 三轴欧拉角；先把零件方向摆正，再靠孔吸附装到位置 */
function matrixOf(p){
  return new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(p.rot.x,p.rot.y,p.rot.z,'XYZ'));
}
/* 自动摆正：枚举三轴 0/90/180/270 标准档，选与玩家当前角度最接近的那一档。
   只做最小幅度归正，不再大幅旋转到"孔对齐最多"的姿态。 */
function matrixOfEuler(rx,ry,rz){
  return new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx,ry,rz,'XYZ'));
}
/* 角度差归一到 [-π,π] */
function angDiff(a,b){
  var d=(a-b)%(Math.PI*2);
  if(d>Math.PI) d-=Math.PI*2;
  if(d<-Math.PI) d+=Math.PI*2;
  return Math.abs(d);
}
/* 贴板偏移：零件内侧面贴在车架外表面外侧，方向一律沿座孔外法线 n（不猜 side） */
/* 座孔外法线（世界单位向量）；动态武器座继承其主人所在面的法线 */
function seatNormal(t){
  return new THREE.Vector3(t.n?t.n[0]:1, t.n?t.n[1]:0, t.n?t.n[2]:0);
}
/* 自动摆正：枚举三轴 0/90/180/270 标准档，找让零件孔轴(局部X)平行 X 轴的档，
   在满足条件的档里选最接近玩家当前角度的。孔轴是圆柱轴线、没有方向，故用 abs(dot)；
   朝哪一侧伸由玩家自己转到对的一边，程序不锁朝向——内外两面都能贴。 */
function autoPose(p,t,h){
  var N=seatNormal(t);
  var step=Math.PI/2, best=null, bd=1e9;
  for(var xi=0;xi<4;xi++) for(var yi=0;yi<4;yi++) for(var zi=0;zi<4;zi++){
    var rx=xi*step, ry=yi*step, rz=zi*step, M=matrixOfEuler(rx,ry,rz);
    var axis=new THREE.Vector3(1,0,0).transformDirection(M); // 零件孔轴（局部X）转后方向
    if(Math.abs(axis.dot(N))<0.98) continue;  // 孔轴平行 X 即可，两个朝向都允许
    var diff=angDiff(rx,p.rot.x)+angDiff(ry,p.rot.y)+angDiff(rz,p.rot.z);
    if(diff<bd-1e-6){bd=diff;best={x:rx,y:ry,z:rz};}
  }
  return best||{x:p.rot.x,y:p.rot.y,z:p.rot.z};
}
/* 装配严格分两步，绝不混在一起：
   阶段一【孔同心】零件锚孔的 Y/Z 对齐座孔 Y/Z。孔轴已由 autoPose 对齐到 ±X，
          圆柱孔轴无方向，所以只需让孔心在 Y/Z 这个平面内重合。
   阶段二【沿轴贴面】只沿孔轴(X)方向滑动，让零件朝向车架的端面贴到座孔的 X 平面。
          这两步互不干扰：Y/Z 由孔唯一决定，X 由面唯一决定。
   所有锁定场景（拖动吸附、程序安装、对称复制、旋转、武器随动）统一走这里。 */
function applyTransform(p,t){
  var hs=holesOf(p);
  var h=p.hole||hs[0]||[0,0,0], M=matrixOf(p);
  p.group.quaternion.setFromRotationMatrix(M);
  var N=seatNormal(t);                                   // 座孔外法线 ±X
  var axis=new THREE.Vector3(1,0,0).transformDirection(M); // 零件孔轴世界方向 ±X
  var gap=0.6;
  /* ---- 阶段一：孔同心（Y/Z 由孔决定）----
     孔心线局部经过 (0,h1,h2)，随姿态转到世界；把它的 Y/Z 对齐座孔 Y/Z。 */
  var holePt=new THREE.Vector3(0,h[1],h[2]).applyMatrix4(M);
  var y=t.pos[1]-holePt.y, z=t.pos[2]-holePt.z;
  /* ---- 阶段二：沿轴贴面（X 由面决定）----
     贴面端固定是孔口所在的端面 h[0]——这是几何事实，不随玩家朝向变。
     之前按 axis.x*N.x 猜 xmin/xmax，前叉这类孔开在单端的零件转到反向时
     会选成无孔的另一端，孔口偏离座孔面一个板厚，看起来就是贴不上。
     M 绕 X 转，局部 Y/Z 不影响世界 X，故端面 X 偏移 = axis.x * endX。 */
  var endX=h[0];
  var faceX=(t.face!==undefined?t.face:t.pos[0]) + N.x*gap;
  var x=faceX-axis.x*endX;
  p.group.position.set(x,y,z);
}
/* a 作用在当前旋转轴 rotAxis 上；接近 90° 档时温和磁吸 */
function setAngle(p,a){
  if(frozen) return;   // 定型后不许旋转任何零件
  var step=Math.PI/2, k=Math.round(a/step);
  if(Math.abs(a-k*step)<0.12) a=k*step;   // ±7° 自动归位到标准档
  p.rot[rotAxis]=a;
  var t = p.target || (drag===p ? hot : null);   // 已装零件用原孔，拖动中用候选孔
  if(t){ applyTransform(p,t,p.side); if(p.type==='武器架') syncDynamic(p); }
  else p.group.quaternion.setFromRotationMatrix(matrixOf(p));
  if(p===selected) syncPad();
}

/* 拖拽：零件跟手，只有接口孔靠近同规格座孔时锁孔心 */
var ray=new THREE.Raycaster(), ndc=new THREE.Vector2(), drag=null, hot=null, hover=null;
var dragPlane=new THREE.Plane(), hit=new THREE.Vector3(), grabOff=new THREE.Vector3();
var normal=new THREE.Vector3(), altDown=false, dragFrom=null, grabY=0;
var selected=null, rotateMode=false, rotating=false, rotStartX=0, rotAng0=0, rotAxis='x', poseLocked=false;
var touchPts={}, twoFingerPrev=null;
var rotPad=document.getElementById('rotpad'), rotKnob=document.getElementById('rotknob');
var rotVal=document.getElementById('rotval'), rotBtns=document.getElementById('rotbtns');
var selName=document.getElementById('selName');
function selectPiece(p){
  selected=p;
  rotBtns.style.display=p?'block':'none';
  rotPad.style.display=p?'block':'none';
  selName.textContent=p?p.type:'未选中零件';
  syncPad();
}
function fmtAngles(){return 'X'+Math.round(selected.rot.x*180/Math.PI)+' Y'+Math.round(selected.rot.y*180/Math.PI)+' Z'+Math.round(selected.rot.z*180/Math.PI);}
function syncPad(){
  Array.prototype.forEach.call(rotBtns.querySelectorAll('.axisbtn'),function(b){b.classList.toggle('on',b.dataset.axis===rotAxis);});
  if(!selected) return;
  var deg=((selected.rot[rotAxis]*180/Math.PI)%360+360)%360;
  rotVal.textContent=Math.round(deg)+'°';
  var rad=selected.rot[rotAxis]-Math.PI/2;
  rotKnob.style.left=(50+37*Math.cos(rad))+'%';
  rotKnob.style.top=(50+37*Math.sin(rad))+'%';
  selName.textContent=selected.type+' · '+fmtAngles();
}
function padAngle(e){
  var r=rotPad.getBoundingClientRect();
  return Math.atan2(e.clientY-r.top-r.height/2, e.clientX-r.left-r.width/2)+Math.PI/2;
}
rotPad.addEventListener('pointerdown',function(e){
  if(frozen||!selected) return;
  e.preventDefault(); e.stopPropagation();
  rotPad.setPointerCapture(e.pointerId); rotPad.style.cursor='grabbing';
});
rotPad.addEventListener('pointermove',function(e){
  if(!selected||!rotPad.hasPointerCapture(e.pointerId)) return;
  setAngle(selected,padAngle(e));
  tip('绕'+rotAxis.toUpperCase()+'轴 '+(selected.rot[rotAxis]*180/Math.PI).toFixed(0)+'° · '+fmtAngles(),true);
});
rotPad.addEventListener('pointerup',function(){rotPad.style.cursor='grab';});
var tipEl=document.getElementById('tip'), tipTimer=null;
function tip(msg,hold){
  tipEl.textContent=msg; tipEl.style.opacity=1;
  clearTimeout(tipTimer);
  if(!hold) tipTimer=setTimeout(function(){tipEl.style.opacity=0;},1300);
}
function setPointer(e){
  var r=canvas.getBoundingClientRect();
  ndc.set((e.clientX-r.left)/r.width*2-1, -((e.clientY-r.top)/r.height*2-1));
  ray.setFromCamera(ndc,camera);
}
function screenOf(v){
  var p=v.clone().project(camera), r=canvas.getBoundingClientRect();
  return {x:(p.x+1)*r.width/2, y:(1-p.y)*r.height/2};
}
function pick(e){
  setPointer(e);
  var h=ray.intersectObjects(pieces.map(function(p){return p.group.userData.mesh;}),false);
  if(!h.length) return null;
  var g=h[0].object.parent;
  return pieces.filter(function(p){return p.group===g;})[0]||null;
}
canvas.addEventListener('contextmenu',function(e){e.preventDefault();});
canvas.addEventListener('pointerdown',function(e){
  if(frozen) return;   // 定型后视角仍可转（OrbitControls），但不能拖/拆零件
  if(e.pointerType==='touch'){
    touchPts[e.pointerId]={x:e.clientX,y:e.clientY};
    if(Object.keys(touchPts).length===2){ twoFingerPrev=null; return; }
  }
  if(e.button!==0&&e.button!==2) return;
  var p=pick(e); if(!p){ selectPiece(null); return; }
  selectPiece(p);
  /* 右键拖 / 旋转模式 / Shift 拖 = 原地旋转，不拆零件 */
  rotating=(e.button===2||rotateMode||e.shiftKey);
  if(rotating){
    rotStartX=e.clientX; rotAng0=p.rot[rotAxis]; drag=p; controls.enabled=false;
    tip('旋转中 · 左右拖动调整角度',true);
    canvas.setPointerCapture(e.pointerId); return;
  }
  dragFrom=p.target;
  p.hole=null;   // 重新拖时清空孔绑定，由最近孔对重新决定
  if(p.type==='武器架') dropDynamic(p);
  if(p.target){ p.target.piece=null; p.target=null; }
  drag=p; controls.enabled=false; poseLocked=false;
  camera.getWorldDirection(normal);
  dragPlane.setFromNormalAndCoplanarPoint(normal,p.group.position);
  if(ray.ray.intersectPlane(dragPlane,hit)) grabOff.copy(p.group.position).sub(hit);
  else grabOff.set(0,0,0);
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener('pointermove',function(e){
  if(e.pointerType==='touch'&&touchPts[e.pointerId]) touchPts[e.pointerId]={x:e.clientX,y:e.clientY};
  if(drag&&Object.keys(touchPts).length>=2){
    var ts=Object.keys(touchPts).slice(0,2).map(function(k){return touchPts[k];});
    var ang=Math.atan2(ts[1].y-ts[0].y,ts[1].x-ts[0].x);
    if(twoFingerPrev!==null){
      var da=ang-twoFingerPrev;
      if(da>Math.PI) da-=Math.PI*2; if(da<-Math.PI) da+=Math.PI*2;
      setAngle(drag,drag.rot[rotAxis]+da);
      tip('绕'+rotAxis.toUpperCase()+'轴 '+(drag.rot[rotAxis]*180/Math.PI).toFixed(0)+'°',true);
    }
    twoFingerPrev=ang; return;
  }
  if(!drag){ hover=pick(e); canvas.style.cursor=hover?'pointer':'default'; return; }
  if(rotating){
    setAngle(drag,rotAng0+(e.clientX-rotStartX)*0.012);
    tip('绕'+rotAxis.toUpperCase()+'轴 '+(drag.rot[rotAxis]*180/Math.PI).toFixed(0)+'°',true);
    return;
  }
  setPointer(e);
  if(!ray.ray.intersectPlane(dragPlane,hit)) return;
  var free=hit.clone().add(grabOff);
  free.y=Math.max(2,free.y);
  /* 所有同规格孔两两配对：零件每个孔 vs 车架每个座孔，找屏幕距离最近的一对 */
  var M=matrixOf(drag), hs=holesOf(drag);
  var r=canvas.getBoundingClientRect();
  var px=e.clientX-r.left, py=e.clientY-r.top;
  var best=null, bd=1e9, bh=null, closestMouse=1e9;
  var seats=TARGETS.filter(function(t){
    return t.spec===IFACE[drag.type].spec && !(t.piece&&t.piece!==drag);
  });
  seats.forEach(function(t){
    var s=screenOf(new THREE.Vector3(t.pos[0],t.pos[1],t.pos[2]));
    closestMouse=Math.min(closestMouse,Math.hypot(s.x-px,s.y-py));
    hs.forEach(function(hh){
      var off=new THREE.Vector3(hh[0],hh[1],hh[2]).applyMatrix4(M);
      var q=screenOf(free.clone().add(off));
      var d=Math.hypot(s.x-q.x,s.y-q.y);
      /* 允许鼠标靠近座孔作为兜底（孔在一端的零件也能吸） */
      var dm=Math.hypot(s.x-px,s.y-py);
      d=Math.min(d,dm+8);
      if(t===dragFrom && d<45) return;
      if(d<bd){bd=d;best=t;bh=hh;}
    });
  });
  hot=(bd<70)?best:null;
  if(hot){
    /* 面的朝向由座孔外法线决定，不再用鼠标位置猜 side；锁定瞬间做最小幅度归正 */
    if(!poseLocked){
      var pose=autoPose(drag,hot,bh);
      drag.rot.x=pose.x; drag.rot.y=pose.y; drag.rot.z=pose.z;
      M=matrixOf(drag);
      poseLocked=true;
    }
    drag.hole=bh;   // 记住是哪一对孔锁定
    applyTransform(drag,hot);
    if(drag===selected) syncPad();
    tip('已锁 '+hot.spec+' · 贴外侧 · X'+Math.round(drag.rot.x*180/Math.PI)+' Y'+Math.round(drag.rot.y*180/Math.PI)+' Z'+Math.round(drag.rot.z*180/Math.PI),true);
  }else{
    poseLocked=false;
    drag.group.position.copy(free);
    drag.group.quaternion.setFromRotationMatrix(matrixOf(drag));
    tip('自由拖动 · 靠近彩色孔位锁定孔心',true);
  }
});
canvas.addEventListener('wheel',function(e){
  if(e.altKey||e.ctrlKey) return;             // Alt+滚轮 = 缩放视角
  var p=drag||selected; if(!p) return;
  e.preventDefault();
  var step=(e.shiftKey?0.02:0.0873)*(e.deltaY>0?1:-1);
  setAngle(p,p.rot[rotAxis]+step);
  tip('绕'+rotAxis.toUpperCase()+'轴 '+(p.rot[rotAxis]*180/Math.PI).toFixed(0)+'°',true);
},{passive:false});
addEventListener('keydown',function(e){
  if(e.key==='Alt') altDown=true;
});
addEventListener('keyup',function(e){
  if(e.key==='Alt'){ altDown=false; if(drag&&hot) setAngle(drag,drag.rot[rotAxis]); }
});
addEventListener('keydown',function(e){
  var k=e.key.toLowerCase();
  if(k==='1'||k==='2'||k==='3'){ setRotAxis(['x','y','z'][+k-1]); return; }
  if(!selected) return;
  if(k==='q'){ setAngle(selected,selected.rot[rotAxis]-Math.PI/2); }
  if(k==='e'){ setAngle(selected,selected.rot[rotAxis]+Math.PI/2); }
  if(k==='f'){ setAngle(selected,selected.rot[rotAxis]+Math.PI); }
  if(k==='r'){ rotateMode=!rotateMode; var rb=document.getElementById('rotateBtn'); if(rb) rb.classList.toggle('on',rotateMode); }
});
function endDrag(e){
  if(e&&e.pointerType==='touch'){ delete touchPts[e.pointerId]; if(Object.keys(touchPts).length<2) twoFingerPrev=null; }
  if(!drag) return;
  if(!rotating){
    if(hot){ drag.target=hot; hot.piece=drag; applyTransform(drag,hot,drag.side);
      if(drag.type==='武器架') addDynamic(drag); }
    else if(dragFrom){ // 没吸上新孔：留在原地，方便微调位置（不再飞回零件区）
      // 位置已在 pointermove 里设为跟手位置，这里保持不动
      drag.group.quaternion.setFromRotationMatrix(matrixOf(drag));
    }
  }
  drag=null; hot=null; dragFrom=null; rotating=false; poseLocked=false; controls.enabled=true;
  tipEl.style.opacity=0; refreshHUD();
}
canvas.addEventListener('pointerup',endDrag);
canvas.addEventListener('pointercancel',endDrag);

/* 旋转按钮 + 旋转模式开关 */
function setRotAxis(ax){
  rotAxis=ax;
  Array.prototype.forEach.call(rotBtns.querySelectorAll('.axisbtn'),function(b){b.classList.toggle('on',b.dataset.axis===ax);});
  if(selected) syncPad();
  tip('当前绕 '+ax.toUpperCase()+' 轴旋转');
}
rotBtns.addEventListener('click',function(e){
  if(frozen) return;
  var b=e.target.closest('button'); if(!b) return;
  if(b.dataset.axis){ setRotAxis(b.dataset.axis); return; }
  if(!selected) return;
  if(b.id==='rotateBtn'){
    rotateMode=!rotateMode; b.classList.toggle('on',rotateMode);
    tip(rotateMode?'旋转模式：直接拖零件转角度':'移动模式：拖动零件装到孔上'); return;
  }
  if(b.id==='flipSide'){
    /* 面由座孔外法线定，不再翻内外侧；改为绕当前轴转 180°（真正的翻面） */
    setAngle(selected,selected.rot[rotAxis]+Math.PI);
    tip('绕 '+rotAxis.toUpperCase()+' 轴翻 180°'); return;
  }
  if(b.dataset.snap!==undefined){
    selected.rot[rotAxis]=(+b.dataset.snap)*(Math.PI/2);
    if(selected.target) applyTransform(selected,selected.target,selected.side);
    else selected.group.quaternion.setFromRotationMatrix(matrixOf(selected));
    if(selected.type==='武器架') syncDynamic(selected);
    syncPad(); tip('摆正 '+rotAxis.toUpperCase()+' 轴到 '+(+b.dataset.snap*90)+'°'); return;
  }
  var v=b.dataset.rot; if(v===undefined) return;
  setAngle(selected,(v==='zero')?0:selected.rot[rotAxis]+parseFloat(v));
  tip('绕'+rotAxis.toUpperCase()+'轴 '+(selected.rot[rotAxis]*180/Math.PI).toFixed(0)+'°');
});

/* 对称复制：X 镜像，Z 保持 */
document.getElementById('mirrorBtn').onclick=function(){
  if(frozen) return;
  var src=pieces.filter(function(p){return p.target;}).slice(-1)[0];
  if(!src){ tip('先装一个零件再复制'); return; }
  var mx=-src.target.pos[0], mz=src.target.pos[2], best=null, bd=1e9;
  TARGETS.forEach(function(t){
    if(t.spec!==IFACE[src.type].spec || t.piece) return;
    var d=Math.hypot(t.pos[0]-mx,t.pos[2]-mz);
    if(d<bd){bd=d;best=t;}
  });
  if(!best||bd>25){ tip('找不到对称空座'); return; }
  var q=spawn(src.type);
  q.rot={x:src.rot.x,y:src.rot.y,z:src.rot.z}; q.side=-src.side;
  /* 镜像时选一个与源孔 Y/Z 最近的孔（X 取反） */
  var sh=src.hole||holesOf(src)[0]||[0,0,0], mh=null, md=1e9;
  holesOf(q).forEach(function(h){
    var d=Math.hypot(h[1]-sh[1],h[2]-sh[2]);
    if(d<md){md=d;mh=h;}
  });
  q.hole=mh||holesOf(q)[0]||[0,0,0];
  applyTransform(q,best,q.side); q.target=best; best.piece=q;
  if(q.type==='武器架') addDynamic(q);
  refreshHUD(); tip('已对称复制');
};

/* HUD */
var rows=document.getElementById('rows'), tag=document.getElementById('tag');
var ORDER=['轮子','侧挡','武器架','长叉子','武器模块'], counts={};
ORDER.forEach(function(n){
  counts[n]=0;
  var d=document.createElement('div'); d.className='row';
  d.innerHTML='<span class="dot" style="background:'+COLORS[n]+'"></span>'+
    '<span class="nm">'+n+'</span><button data-t="'+n+'" data-a="-1">－</button>'+
    '<span class="num" id="c_'+n+'">0</span><button data-t="'+n+'" data-a="1">＋</button>';
  rows.appendChild(d);
});
rows.addEventListener('click',function(e){
  if(frozen) return;
  var b=e.target.closest('button'); if(!b) return;
  var n=b.dataset.t, a=+b.dataset.a;
  if(a>0){ var np=spawn(n,counts[n]++); selectPiece(np); }
  else {
    var arr=pieces.filter(function(p){return p.type===n&&!p.target;});
    if(!arr.length) arr=pieces.filter(function(p){return p.type===n;});
    if(arr.length){ removePiece(arr[arr.length-1]); counts[n]--; }
  }
  refreshHUD();
});
function refreshHUD(){
  ORDER.forEach(function(n){
    var el=document.getElementById('c_'+n);
    if(el) el.textContent=pieces.filter(function(p){return p.type===n;}).length;
  });
  var c=pieces.filter(function(p){return p.target;}).length;
  tag.textContent=c?'已安装 '+c+' 件 / 场上 '+pieces.length+' 件':'开始装配';
  tag.className=c>=4?'ok':'';
}
function install(p,t,side){
  p.side=side||1;
  var hs=holesOf(p), best=null, bd=1e9, M=matrixOf(p);
  hs.forEach(function(h){
    var w=new THREE.Vector3(h[0],h[1],h[2]).applyMatrix4(M).add(p.group.position);
    var d=Math.hypot(w.y-t.pos[1],w.z-t.pos[2]);
    if(d<bd){bd=d;best=h;}
  });
  p.hole=best||hs[0]||[0,0,0];
  var pose=autoPose(p,t,p.hole);           // 程序安装也要摆正朝向，避免本体穿进车架
  p.rot.x=pose.x; p.rot.y=pose.y; p.rot.z=pose.z;
  applyTransform(p,t,p.side,true); p.target=t; t.piece=p;
}
function rotateSelected(d){ if(!selected) return; setAngle(selected,selected.rot[rotAxis]+d); }

/* ===== 存档 / 定型 =====
   存每个零件：类型、姿态、锚孔、装到哪个座孔（key）、零件区位置。
   动态武器座的 key = 'D_'+武器架固定孔 key，读档时先装武器架、再装武器即可还原。 */
var SAVE_KEY='robot_save_v1', frozen=false;
function serializeCar(){
  return pieces.map(function(p){
    return {type:p.type, rot:[p.rot.x,p.rot.y,p.rot.z], side:p.side,
            hole:p.hole||null, key:p.target?p.target.key:null,
            home:[p.home.x,p.home.y,p.home.z]};
  });
}
function saveCar(){
  localStorage.setItem(SAVE_KEY,JSON.stringify(serializeCar()));
  setFrozen(true);
  tip('已保存并定型 · 这辆车可用于比赛',true);
}
function restoreCar(list){
  /* 清空当前场上零件 */
  pieces.slice().forEach(function(p){ removePiece(p); });
  /* 两遍：先装固定孔(key=F*)，生成武器架的动态孔；再装动态孔(key=D*) */
  function place(o){
    var p=spawn(o.type);
    p.rot={x:o.rot[0],y:o.rot[1],z:o.rot[2]}; p.side=o.side||1;
    p.hole=o.hole||null;
    if(o.key){
      var t=TARGETS.filter(function(x){return x.key===o.key;})[0];
      if(t){ applyTransform(p,t); p.target=t; t.piece=p;
             if(p.type==='武器架') addDynamic(p); return; }
    }
    p.group.position.set(o.home[0],o.home[1],o.home[2]);  // 没装上的零件回零件区
  }
  list.filter(function(o){return o.key&&o.key.charAt(0)==='F';}).forEach(place);
  list.filter(function(o){return o.key&&o.key.charAt(0)==='D';}).forEach(place);
  list.filter(function(o){return !o.key;}).forEach(place);
  refreshHUD();
}
function loadCar(){
  var raw=localStorage.getItem(SAVE_KEY);
  if(!raw) return false;
  try{ restoreCar(JSON.parse(raw)); return true; }
  catch(e){ return false; }
}
function setFrozen(v){
  frozen=v;
  if(v){
    if(drag){ drag=null; hot=null; }
    selectPiece(null);
    document.getElementById('saveBtn').style.display='none';
    document.getElementById('unlockBtn').style.display='';
    document.getElementById('mirrorBtn').disabled=true;
    tag.textContent='已定型 · 比赛用车'; tag.className='ok';
    tip('车已定型 · 视角仍可旋转查看',true);
  }else{
    document.getElementById('saveBtn').style.display='';
    document.getElementById('unlockBtn').style.display='none';
    document.getElementById('mirrorBtn').disabled=false;
    refreshHUD();
  }
}
document.getElementById('saveBtn').onclick=saveCar;
document.getElementById('unlockBtn').onclick=function(){
  localStorage.removeItem(SAVE_KEY); setFrozen(false); tip('已解除定型 · 可继续改装',true);
};

/* 初始：4 个轮子在零件区 */
for(var i=0;i<4;i++){ spawn('轮子',i); counts['轮子']++; }
refreshHUD();

/* 有存档就先还原并定型，否则走 URL 演示参数 */
if(!loadCar()){
var q=new URLSearchParams(location.search);
if(q.get('demo')){
  TARGETS.filter(function(t){return t.spec==='M5';}).forEach(function(t){ install(spawn('轮子'),t); });
  TARGETS.filter(function(t){return t.spec==='M4';}).forEach(function(t){ install(spawn('侧挡'),t); });
  TARGETS.filter(function(t){return t.spec==='M3';}).forEach(function(t){
    var p=spawn('武器架'); install(p,t); addDynamic(p); });
  TARGETS.filter(function(t){return t.spec==='M2';}).slice(0,q.get('demo')==='2'?2:5).forEach(function(t){ install(spawn('长叉子'),t); });
  if(q.get('weapon')){
    TARGETS.filter(function(t){return t.spec==='M10';}).forEach(function(t){ install(spawn('武器模块'),t); });
  }
  refreshHUD();
}
if(q.get('selftest')){
  var p=spawn('轮子'), t=TARGETS.filter(function(x){return x.spec==='M5';})[0];
  install(p,t);
  function sizeOf(g){g.computeBoundingBox();var b=g.boundingBox;
    return [b.max.x-b.min.x,b.max.y-b.min.y,b.max.z-b.min.z];}
  var fs=sizeOf(GEO['车架']), ws=sizeOf(GEO['轮子']), ks=sizeOf(GEO['长叉子']);
  var dimsOk=Math.abs(fs[0]-212)<1&&Math.abs(fs[2]-184)<2&&
             Math.abs(ws[1]-40)<1&&Math.abs(ks[2]-100)<2;
  var hole=PART_HOLES['长叉子'][0]||[0,0,0];
  var ok=isFinite(p.group.position.x)&&TARGETS.length===TARGET_COUNT&&dimsOk&&isFinite(hole[2])
         &&Object.keys(GEO).length===6&&PART_HOLES['侧挡'].length===6;
  document.title=(ok?'SNAP_OK':'SNAP_FAIL');
}
}

function resize(){renderer.setSize(innerWidth,innerHeight,false);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();}
addEventListener('resize',resize);resize();
(function loop(){requestAnimationFrame(loop);controls.update();renderer.render(scene,camera);})();
</script></body></html>
"""

HTML = (HTML.replace('__THREE__', open(THREE, encoding='utf-8', errors='ignore').read())
            .replace('__ORBIT__', open(ORBIT, encoding='utf-8', errors='ignore').read())
            .replace('__PARTS__', json.dumps(parts, ensure_ascii=False))
            .replace('__PART_HOLES__', json.dumps(PART_HOLES, ensure_ascii=False))
            .replace('__WEAPON_HOLE__', json.dumps(WEAPON_HOLE))
            .replace('__TARGETS__', json.dumps(targets, ensure_ascii=False))
            .replace('__FACES__', json.dumps(sorted(json.load(open(os.path.join(os.path.dirname(OUT), "faces.json"), encoding="utf-8")),
                key=lambda f:(
                    0 if (f['ax']=='X' and abs(abs(f['pos'])-80)<1) else
                    1 if (f['ax']=='Z' and abs(f['pos']+73.8)<1) else
                    2 if f['ax']=='X' else 3 if f['ax']=='Z' else 4,
                    -abs(f['pos']))), ensure_ascii=False)))
open(OUT, 'w', encoding='utf-8').write(HTML)
print('built', OUT, len(HTML), 'bytes; targets:', len(targets))

# -*- coding: utf-8 -*-
"""装配游戏 v2：通用"对孔 + 贴面"模型。
每个检测到的圆 = 一个孔口 {spec, axis, center}。
装配 = ① 孔轴对齐（转到 90° 档，轴平行）② 孔口圆心对齐座孔圆心（圆心在孔口面上，
圆心对齐即孔对孔且面贴面）。不与规格/零件名/轴向绑定，X/Y/Z 任意轴通用。
"""
import struct, base64, os, json, array, math

SRC_DIR = r"F:\格斗机器人装配台\stl"
HERE    = os.path.dirname(os.path.abspath(__file__))
OLD     = os.path.join(HERE, "proto")
OUT     = os.path.join(HERE, "assembly_rapier.html")
THREE   = os.path.join(HERE, "vendor", "three.min.js")
ORBIT   = os.path.join(HERE, "vendor", "OrbitControls.js")
CANNON  = os.path.join(HERE, "vendor", "cannon.min.js")
TPL     = os.path.join(HERE, "assembly_template_rapier.html")
BUILTIN = os.path.join(HERE, "builtin_cars.json")

NAMES = ["车架", "轮子", "侧挡", "武器架", "武器模块", "长叉子", "耳朵", "顶轮"]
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


def read_stl_tris(path):
    """读 STL 三角形（含文件内法线），用于从真实几何判板面朝向。"""
    raw = open(path, 'rb').read()
    n = struct.unpack('<I', raw[80:84])[0]
    out = []
    for i in range(n):
        b = 84 + i * 50
        nn = struct.unpack('<3f', raw[b: b + 12])
        v = [struct.unpack('<3f', raw[b + 12 + k * 12: b + 24 + k * 12]) for k in range(3)]
        out.append((nn, v))
    return out


parts = {}
PV = {}
for name in NAMES:
    p, t = read_stl(os.path.join(SRC_DIR, name + '.STL'))
    PV[name] = p
    xs = [v[0] for v in p]; ys = [v[1] for v in p]; zs = [v[2] for v in p]
    c = [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2]
    pc = [(v[0] - c[0], v[1] - c[1], v[2] - c[2]) for v in p]
    a = array.array('f')
    for v in pc: a.extend(v)
    parts[name] = {
        "b64": base64.b64encode(a.tobytes()).decode(),
        "ib64": base64.b64encode(array.array('I', t).tobytes()).decode(),
        "c": [round(v, 4) for v in c],
        "bmin": [round(min(v[j] for v in pc), 3) for j in range(3)],
        "bmax": [round(max(v[j] for v in pc), 3) for j in range(3)],
    }

# ---------- 甲板：由 make_plates.py 从车架几何算出（无孔，靠外轮廓贴合） ----------
DECKS = {}
for name in ("顶板", "底板"):
    fp = os.path.join(SRC_DIR, name + ".STL")
    if not os.path.exists(fp):
        continue
    try:
        p, t = read_stl(fp)
    except Exception as e:
        print('跳过甲板', name, e)
        continue
    xs = [v[0] for v in p]; ys = [v[1] for v in p]; zs = [v[2] for v in p]
    c = [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2]
    pc = [(v[0] - c[0], v[1] - c[1], v[2] - c[2]) for v in p]
    a = array.array('f')
    for v in pc: a.extend(v)
    DECKS[name] = {
        "b64": base64.b64encode(a.tobytes()).decode(),
        "ib64": base64.b64encode(array.array('I', t).tobytes()).decode(),
        "c": [round(v, 4) for v in c],
    }

# ---------- 孔数据：每个圆 = 一个孔口 ----------
HD = json.load(open(os.path.join(OLD, "parts_holes.json"), encoding="utf-8"))
# 后加的零件（耳朵/顶轮）在 proto/parts_holes.json 里没有预计算孔数据，
# 现场用圆柱面法检测一次补上：圆柱面三角形的法线必然垂直于孔轴，按法线筛面片再圆拟合。
# 不按零件名硬写孔位 —— 孔在哪由 STL 自己决定。
try:
    import _holefind as _hf
    for _n in ("耳朵", "顶轮"):
        if _n in HD: continue
        _fp = os.path.join(SRC_DIR, _n + '.STL')
        if not os.path.exists(_fp): continue
        _pos, _tri, _hs = _hf.find_holes(_fp)
        HD[_n] = {"circles": [{"r": h['r'], "c": h['c'], "axis": h['axis']} for h in _hs]}
        print('现场检测 %s 的孔: %s' % (_n, [(round(h['r'],2), h['axis']) for h in _hs]))
except Exception as _e:
    print('孔检测跳过:', _e)
R2SPEC = {2.5: "M5", 1.0: "M2", 2.0: "M4", 1.5: "M3", 1.49: "M3", 5.0: "M10",
          1.25: "M2.5"}   # 翻身耳朵顶端的 M2.5 孔（实测 r=1.25），装顶轮用
def spec_of(r):
    for rr, sp in R2SPEC.items():
        if abs(r - rr) < 0.05: return sp
    return None
AXI = {'X': 0, 'Y': 1, 'Z': 2}


def frame_to_world(c):
    x, y, z = c
    return [round(x - CX, 3), round(y + Y0, 3), round(z - CZ, 3)]


# 座孔：车架每个圆一个孔口，世界坐标；axis 0/1/2；outward=孔口朝车外的方向
FACES = json.load(open(os.path.join(OLD, "faces.json"), encoding="utf-8"))
FACE_POS = {ax: sorted(set(round(f["pos"], 2) for f in FACES if f["ax"] == ax))
            for ax in ("X", "Y", "Z")}


def outward(center_world, axis_idx):
    """回退：孔口朝车外的方向（faces.json 推断，漏面时会错，仅作兜底）。"""
    ax = "XYZ"[axis_idx]
    v = center_world[axis_idx]
    faces = FACE_POS[ax]
    if not faces: return 1
    near = min(faces, key=lambda f: abs(f - v))
    others = [f for f in faces if abs(f - near) > 1e-6]
    if not others: return 1
    mate = min(others, key=lambda f: abs(f - near))
    return -1 if mate > near else 1


FTRI = read_stl_tris(os.path.join(SRC_DIR, "车架.STL"))


def surface_normal(center_world, axis_idx):
    """座孔所在板面的真实外法线（沿 axis 的 ±1）。
    在孔心附近取法线平行该轴的三角形，多数法线朝向 = 板面朝外的方向；
    法线朝 +axis 表示材料在 -axis 侧 → 零件本体应落在 +axis 侧。
    这就是"贴哪一侧"的唯一依据：本体朝法线方向才在板外，否则钻进板里。"""
    perp = [j for j in range(3) if j != axis_idx]
    pv = [center_world[0] + CX, center_world[1] - Y0, center_world[2] + CZ]
    s = 0.0; cnt = 0
    for nn, v in FTRI:
        if abs(nn[axis_idx]) < 0.9: continue
        c = [(v[0][j] + v[1][j] + v[2][j]) / 3 for j in range(3)]
        if abs(c[axis_idx] - pv[axis_idx]) > 0.6: continue
        if abs(c[perp[0]] - pv[perp[0]]) > 7 or abs(c[perp[1]] - pv[perp[1]]) > 7: continue
        s += nn[axis_idx]; cnt += 1
    if cnt < 4: return 0
    return 1 if s > 0 else -1


TARGETS = []
_seen = set()
for cid, c in enumerate(HD["车架"]["circles"]):
    sp = spec_of(c["r"])
    if not sp or c["axis"] not in AXI: continue
    ai = AXI[c["axis"]]
    pos = frame_to_world(c["c"])
    key = (sp, ai, tuple(round(v, 2) for j, v in enumerate(pos) if j != ai), pos[ai])
    if key in _seen: continue
    _seen.add(key)
    _n = surface_normal(pos, ai)
    TARGETS.append({
        "spec": sp, "axis": ai, "pos": pos,
        "out": _n if _n else outward(pos, ai),
        "key": "F" + str(len(TARGETS)),
    })

# 零件孔口：每个圆一个，局部坐标（减零件中心）。贯穿孔两端各有独立孔口，谁近吸谁。
PART_PORTS = {}
TYPE_SPEC = {"轮子": "M5", "长叉子": "M2", "侧挡": "M4", "武器架": "M3", "武器模块": "M10",
             "耳朵": "M10", "顶轮": "M2.5"}
for name in NAMES:
    sp = TYPE_SPEC.get(name)
    if not sp:
        PART_PORTS[name] = []
        continue
    cen = parts[name]["c"]
    mn, mx = parts[name]["bmin"], parts[name]["bmax"]
    verts = PV[name]
    ports = []

    def add_port(ai, q, spc):
        for e in ports:
            if e["axis"] == ai and all(abs(e["p"][j] - q[j]) < 0.1 for j in range(3)): return
        ports.append({"axis": ai, "p": q, "spec": spc})

    # 先收零件主规格（IFACE 默认取第一个孔口），再收这个零件上其它规格的孔。
    # 耳朵除了 M10 大孔（套武器轴）还有 7 个 M2.5 孔（顶端那个装顶轮），
    # 只收主规格的话顶轮在耳朵上就没有孔可对。
    main_c, other_c = [], []
    for c in HD[name]["circles"]:
        s2 = spec_of(c["r"])
        if s2 is None or c["axis"] not in AXI: continue
        (main_c if s2 == sp else other_c).append(c)
    for c in main_c + other_c:
        ai = AXI[c["axis"]]
        add_port(ai, [round(c["c"][j] - cen[j], 3) for j in range(3)], s2)
        # 贯穿孔：轴方向另一端面也有同半径开口时，补一个孔口。
        # 检测常只报一端，缺了这一端就只能往板的单侧装，贴内侧时会钻板。
        perp = [j for j in range(3) if j != ai]
        for xf in (mn[ai] + cen[ai], mx[ai] + cen[ai]):
            hit = any(abs(v[ai] - xf) < 0.02 and
                      abs(math.hypot(v[perp[0]] - c["c"][perp[0]],
                                     v[perp[1]] - c["c"][perp[1]]) - c["r"]) < 0.15
                      for v in verts)
            if not hit: continue
            add_port(ai, [round((xf if j == ai else c["c"][j]) - cen[j], 3) for j in range(3)], s2)
    PART_PORTS[name] = ports

# 顶轮：STL 里只有一个 r=5 的圆，那是轮缘不是螺丝孔 —— 它是用 M2.5 螺丝穿过轮心
# 装到耳朵顶端那个孔上的。装配基准取轮心（中心化后就是原点），对齐耳朵孔的圆心。
_tw = parts.get("顶轮")
if _tw:
    PART_PORTS["顶轮"] = [{"axis": 0, "p": [0.0, 0.0, 0.0], "spec": "M2.5"}]

# 武器架大孔（M10 武器座）：从 STL 端面拟合，不写死。做成孔口，跟随武器架姿态。
def fit_weapon_hole():
    from collections import defaultdict
    raw = open(os.path.join(SRC_DIR, "武器架.STL"), "rb").read()
    nf = struct.unpack('<I', raw[80:84])[0]
    tris = []
    for i in range(nf):
        b = 84 + i * 50
        tris.append([struct.unpack('<3f', raw[b+12+k*12:b+24+k*12]) for k in range(3)])
    xv = 0.0
    edges = defaultdict(int)
    for tri in tris:
        f = [(round(v[1], 2), round(v[2], 2)) for v in tri if abs(v[0] - xv) < 0.3]
        if len(f) == 3:
            for a, b in [(0, 1), (1, 2), (2, 0)]:
                e = tuple(sorted([f[a], f[b]])); edges[e] += 1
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
        n = len(ring)
        sy = sum(p[0] for p in ring); sz = sum(p[1] for p in ring)
        A = [[2*p[0], 2*p[1], 1.0] for p in ring]
        bv = [p[0]**2 + p[1]**2 for p in ring]
        M = [[sum(A[k][i]*A[k][j] for k in range(n)) for j in range(3)] for i in range(3)]
        V = [sum(A[k][i]*bv[k] for k in range(n)) for i in range(3)]
        for col in range(3):
            piv = max(range(col, 3), key=lambda r: abs(M[r][col]))
            M[col], M[piv] = M[piv], M[col]; V[col], V[piv] = V[piv], V[col]
            pv = M[col][col]
            if abs(pv) < 1e-9: break
            for j in range(col, 3): M[col][j] /= pv
            V[col] /= pv
            for r in range(3):
                if r == col: continue
                fac = M[r][col]
                for j in range(col, 3): M[r][j] -= fac*M[col][j]
                V[r] -= fac*V[col]
        c, d, e = V
        rad = math.sqrt(max(0.0, e + c*c + d*d))
        if rad < 3 or rad > 8: continue
        err = math.sqrt(sum((math.hypot(p[0]-c, p[1]-d)-rad)**2 for p in ring)/n)
        if err > 0.3: continue
        if best is None or (err, -rad) < (best[1], -best[0]): best = (rad, err, c, d)
    if best is None: raise RuntimeError('武器架大孔拟合失败')
    return best[2], best[3]

_wy, _wz = fit_weapon_hole()
_wc = parts["武器架"]["c"]
WEAPON_PORT = {"axis": 0, "p": [round(0.0 - _wc[0], 3),
                                round(_wy - _wc[1], 3), round(_wz - _wc[2], 3)]}

# 车架面可视化数据（原样保留）
FACES_DATA = json.load(open(os.path.join(OLD, "faces.json"), encoding="utf-8"))

# ---------- 模板登记 ----------
# 一个模板 = 一套几何（STL 集）+ 一套座孔 + 允许用哪些零件。
# 以后加新机型（横转、滚筒、夹子……）就在这里加一条，几何由各自的 STL 生成。
# 第二套几何：四轮打蛋器（几何数据由 tpl2/build_geo2.py 从另一批 STL 生成）
G2_PATH = os.path.join(HERE, "tpl2", "geo2.json")
G2 = json.load(open(G2_PATH, encoding="utf-8")) if os.path.exists(G2_PATH) else None

GEOS = {
    "v2": {"y0": Y0, "parts": parts, "targets": TARGETS,
           "partPorts": PART_PORTS, "decks": DECKS},
}
if G2:
    GEOS["beater"] = {"y0": G2["y0"], "parts": G2["parts"], "targets": G2["targets"],
                      "partPorts": G2["partPorts"], "decks": G2.get("decks", {})}
# 第三套几何：偏置横转（车尾竖直轴横刀 + 两轮 + 轮档）
G3_PATH = os.path.join(HERE, "tpl3", "geo3.json")
G3 = json.load(open(G3_PATH, encoding="utf-8")) if os.path.exists(G3_PATH) else None
if G3:
    GEOS["htrans"] = {"y0": G3["y0"], "parts": G3["parts"], "targets": G3["targets"],
                      "partPorts": G3["partPorts"], "decks": G3.get("decks", {})}
# 第四套几何：两轮转鼓（车架/轮子/轮档/横向滚筒武器）
G4_PATH = os.path.join(HERE, "tpl4", "geo4.json")
G4 = json.load(open(G4_PATH, encoding="utf-8")) if os.path.exists(G4_PATH) else None
if G4:
    GEOS["drum"] = {"y0": G4["y0"], "parts": G4["parts"], "targets": G4["targets"],
                    "partPorts": G4["partPorts"], "decks": G4.get("decks", {})}
# 第五套几何：锤锯（车架/前轮/后轮/轮档1/2/前叉/挥击臂/刀）
G5_PATH = os.path.join(HERE, "tpl5", "geo5.json")
G5 = json.load(open(G5_PATH, encoding="utf-8")) if os.path.exists(G5_PATH) else None
if G5:
    GEOS["hammer"] = {"y0": G5["y0"], "parts": G5["parts"], "targets": G5["targets"],
                      "partPorts": G5["partPorts"], "decks": G5.get("decks", {}),
                      "armPort": G5.get("armPort"), "armRoot": G5.get("armRoot")}
# 第六套几何：四轮竖转 vd2（方形车体自带武器座 + 顶甲 + 复位 + 叉子装轮档）
G6_PATH = os.path.join(HERE, "tpl6", "geo6.json")
G6 = json.load(open(G6_PATH, encoding="utf-8")) if os.path.exists(G6_PATH) else None
if G6:
    GEOS["vert2"] = {"y0": G6["y0"], "parts": G6["parts"], "targets": G6["targets"],
                     "partPorts": G6["partPorts"], "decks": G6.get("decks", {}),
                     "seatSpecs": G6.get("seatSpecs")}
# 第七套几何：两轮打蛋器（车架/左右两轮/叉/细叉子 + 打蛋器·双刀·窄鼓 三选一）
G7_PATH = os.path.join(HERE, "tpl7", "geo7.json")
G7 = json.load(open(G7_PATH, encoding="utf-8")) if os.path.exists(G7_PATH) else None
if G7:
    GEOS["beater2"] = {"y0": G7["y0"], "parts": G7["parts"], "targets": G7["targets"],
                       "partPorts": G7["partPorts"], "decks": G7.get("decks", {}),
                       "seatSpecs": G7.get("seatSpecs")}
# 第八套几何：底置横转（车架自带竖直 M10 武器轴 · 左右轮 + 轮档 + 叉子 + 水平横刀）
G8_PATH = os.path.join(HERE, "tpl8", "geo8.json")
G8 = json.load(open(G8_PATH, encoding="utf-8")) if os.path.exists(G8_PATH) else None
if G8:
    GEOS["underhtrans"] = {"y0": G8["y0"], "parts": G8["parts"], "targets": G8["targets"],
                           "partPorts": G8["partPorts"], "decks": G8.get("decks", {}),
                           "seatSpecs": G8.get("seatSpecs", {})}
# 第九套几何：两轮竖转（车架宽 314 · 两轮同在车尾 · 武器 M10 轴沿 X 高位 · 刀在竖直 YZ 面转）
G9_PATH = os.path.join(HERE, "tpl9", "geo9.json")
G9 = json.load(open(G9_PATH, encoding="utf-8")) if os.path.exists(G9_PATH) else None
if G9:
    GEOS["vert2w"] = {"y0": G9["y0"], "parts": G9["parts"], "targets": G9["targets"],
                      "partPorts": G9["partPorts"], "decks": G9.get("decks", {}),
                      "seatSpecs": G9.get("seatSpecs", {})}

# ---------- 每套几何自己的耳朵/顶轮孔口 ----------
# 打蛋器用的是另一个耳朵 STL，孔位和竖转完全不一样。以前只有"竖转耳朵"这一份孔数据、
# 所有几何共用，于是打蛋器耳朵的座孔对不上（spec 甚至是 undefined），顶轮永远吸不上。
# 现在对每套几何都用它自己的网格重算一遍耳朵孔口：
#   · 只认圆拟合出来的真实孔，不按零件名写孔位；
#   · 贯穿孔只在两端面各留一个孔口，中面那个圆丢掉（否则会在板中间多出一个座）；
#   · 顶轮统一取轮心（它没有螺丝孔，是 M2.5 螺丝穿过轮心）。
def _geo_mesh(part):
    v = array.array('f'); v.frombytes(base64.b64decode(part["b64"]))
    pos_m = [(v[i], v[i + 1], v[i + 2]) for i in range(0, len(v), 3)]
    t = array.array('I'); t.frombytes(base64.b64decode(part["ib64"]))
    tri_m = [(t[i], t[i + 1], t[i + 2]) for i in range(0, len(t), 3)]
    return pos_m, tri_m

for _gk, _g in GEOS.items():
    _pp = _g.setdefault("partPorts", {})
    _plist = _g.get("parts") or {}
    _ear = _plist.get("耳朵")
    if _ear is not None:
        _pos, _tri = _geo_mesh(_ear)
        _hs = _hf.find_holes_mesh(_pos, _tri)
        _ports = []
        for _h in _hs:
            _sp = spec_of(_h["r"])
            if not _sp or _h["axis"] not in AXI: continue
            _ai = AXI[_h["axis"]]
            _c = [round(_h["c"][j], 3) for j in range(3)]
            _mn, _mx = _ear["bmin"][_ai], _ear["bmax"][_ai]
            _added = 0
            for _xf in (_mn, _mx):
                if abs(_xf - _c[_ai]) < 0.2: continue
                _q = list(_c); _q[_ai] = round(_xf, 3)
                if any(p["axis"] == _ai and all(abs(p["p"][j] - _q[j]) < 0.1 for j in range(3)) for p in _ports): continue
                _ports.append({"axis": _ai, "p": _q, "spec": _sp}); _added += 1
            if _added == 0:
                if not any(p["axis"] == _ai and all(abs(p["p"][j] - _c[j]) < 0.1 for j in range(3)) for p in _ports):
                    _ports.append({"axis": _ai, "p": _c, "spec": _sp})
        _pp["耳朵"] = _ports
        print('  几何 %-7s 耳朵孔口 %d 个（M2.5 %d 个）' % (
            _gk, len(_ports), len([p for p in _ports if p["spec"] == "M2.5"])))
    if "顶轮" in _plist:
        _pp["顶轮"] = [{"axis": 0, "p": [0.0, 0.0, 0.0], "spec": "M2.5"}]

TEMPLATES = [{
    "id": "4w-vert",
    "name": "四轮竖转",
    "desc": "四轮直驱 · 前置竖直旋转武器 · 长叉与侧挡",
    "geo": "v2",
    "parts": list(NAMES),
    "order": ["轮子", "侧挡", "武器架", "长叉子", "武器模块", "耳朵", "顶轮"],
    "iface": {"轮子": "M5", "长叉子": "M2", "侧挡": "M4", "武器架": "M3", "武器模块": "M10",
              "耳朵": "M10", "顶轮": "M2.5"},
    "colors": {"轮子": "#2a2d33", "侧挡": "#8f959c", "武器架": "#5b6470",
               "武器模块": "#b4752b", "长叉子": "#a9b0b8",
               "耳朵": "#d8b24a", "顶轮": "#3a3f47"},
    "weaponPort": WEAPON_PORT,
}, {
    "id": "4w-beater",
    "name": "四轮打蛋器",
    "desc": "车架一体（顶板底板与武器座都在车架上）· 横置打蛋器 · 侧裙轮档 · 前叉",
    "geo": "beater",
    "parts": ["车架", "轮子", "轮档", "前叉", "武器模块", "耳朵", "顶轮"],
    "order": ["轮子", "轮档", "前叉", "武器模块", "耳朵", "顶轮"],
    "iface": {"轮子": "M5", "轮档": "M4", "前叉": "M2", "武器模块": "M10",
              "耳朵": "M10", "顶轮": "M2.5"},
    "colors": {"轮子": "#2a2d33", "轮档": "#8f959c", "前叉": "#a9b0b8",
               "武器模块": "#b4752b", "耳朵": "#d8b24a", "顶轮": "#3a3f47"},
}, {
    "id": "4w-htrans",
    "name": "偏置横转",
    "desc": "两轮 · 车尾偏置竖直轴横刀 · 轮档护体",
    "geo": "htrans",
    "parts": ["车架", "轮子", "轮档", "武器模块"],
    "order": ["轮子", "轮档", "武器模块"],
    "iface": {"轮子": "M5", "轮档": "M4", "武器模块": "M10"},
    "colors": {"轮子": "#2a2d33", "轮档": "#8f959c", "武器模块": "#c8642d"},
}, {
    "id": "2w-drum",
    "name": "两轮转鼓",
    "desc": "两轮 · 车架自带 M10 横置滚筒座 · 轮档护体 · 低重心拼刀",
    "geo": "drum",
    "parts": ["车架", "轮子", "轮档", "武器模块"],
    "order": ["轮子", "轮档", "武器模块"],
    "iface": {"轮子": "M5", "轮档": "M4", "武器模块": "M10"},
    "colors": {"轮子": "#2a2d33", "轮档": "#8f959c", "武器模块": "#c8642d"},
}, {
    "id": "4w-hammer",
    "name": "锤锯",
    "desc": "四轮 · 挥击臂绕车架 M10 座摆动 · 锯片绕挥击臂末端 M10 座自转 · 挥击键 F",
    "geo": "hammer",
    "parts": ["车架", "轮子", "后轮", "轮档", "轮档2", "前叉", "挥击臂", "武器模块"],
    "order": ["轮子", "后轮", "轮档", "轮档2", "前叉", "挥击臂", "武器模块"],
    "iface": {"轮子": "M5", "后轮": "M5", "轮档": "M3", "轮档2": "M3",
              "前叉": "M2", "挥击臂": "M10", "武器模块": "M10"},
    "colors": {"轮子": "#2a2d33", "后轮": "#33363d", "轮档": "#8f959c",
               "轮档2": "#9fa5ac", "前叉": "#a9b0b8", "挥击臂": "#d8b24a",
               "武器模块": "#c8642d"},
    "kind": "hammer",
}, {
    "id": "4w-vert2",
    "name": "四轮竖转 vd2",
    "desc": "方形车体（凹槽两侧壁自带 M10 武器座）· 竖直旋转武器 · 顶甲/复位 · 叉子装在轮档上",
    "geo": "vert2",
    "parts": ["车架", "顶甲", "耳朵", "复位", "轮子", "后轮", "轮档", "轮档2", "叉子", "武器模块"],
    "order": ["轮子", "后轮", "轮档", "轮档2", "叉子", "耳朵", "武器模块", "顶甲", "复位"],
    # 轮档/叉子实数：轮档 8 颗 M3 拧在车体两个侧壁，叉子用同一颗 M3 穿轮档。
    # STL 里这组孔画成 Ø2（开小了），geo 已按实车登记为 M3 —— iface 必须跟孔口
    # 规格一致，否则拖拽时只找 M2 的座，全场对不上就装不上。
    "iface": {"轮子": "M5", "后轮": "M5", "轮档": "M3", "轮档2": "M3", "叉子": "M3",
              "耳朵": "M10", "武器模块": "M10", "顶甲": "M1", "复位": "M2"},
    "colors": {"轮子": "#2a2d33", "后轮": "#33363d", "轮档": "#8f959c",
               "轮档2": "#9fa5ac", "叉子": "#a9b0b8", "耳朵": "#d8b24a",
               "武器模块": "#c8642d", "顶甲": "#6d7b8c", "复位": "#5b6470"},
}, {
    "id": "2w-beater",
    "name": "两轮打蛋器",
    "desc": "两轮后驱 · 车头 Ø10 横轴可选打蛋器/双刀/窄鼓（同一根轴只装一件）· 前叉装车底鳍片孔",
    "geo": "beater2",
    "parts": ["车架", "轮子", "后轮", "叉", "细叉子", "打蛋器", "双刀", "窄鼓"],
    "order": ["轮子", "后轮", "叉", "细叉子", "打蛋器", "双刀", "窄鼓"],
    "iface": {"轮子": "M5", "后轮": "M5", "叉": "M2", "细叉子": "M2",
              "打蛋器": "M10", "双刀": "M10", "窄鼓": "M10"},
    "colors": {"轮子": "#2a2d33", "后轮": "#33363d", "叉": "#a9b0b8",
               "细叉子": "#b7bdc4", "打蛋器": "#b4752b", "双刀": "#9aa3ac",
               "窄鼓": "#c8642d"},
    # 三种武器挂在同一根 Ø10 轴上：声明成"武器"后，座被一件占了别的件就装不上。
    "weapons": ["打蛋器", "双刀", "窄鼓"],
    "kind": "beater",
}, {
    "id": "2w-underhtrans",
    "name": "底置横转",
    "desc": "两轮 · 车架自带底部 M10 竖直轴 · 210mm 水平横刀贴地扫 · 两侧轮档 + 叉子",
    "geo": "underhtrans",
    "parts": ["车架", "轮子", "后轮", "轮档1", "轮档2", "叉子", "武器"],
    "order": ["轮子", "后轮", "轮档1", "轮档2", "叉子", "武器"],
    "iface": {"轮子": "M5", "后轮": "M5", "轮档1": "M3", "轮档2": "M3",
              "叉子": "M2", "武器": "M10"},
    "colors": {"轮子": "#2a2d33", "后轮": "#33363d", "轮档1": "#8f959c",
               "轮档2": "#9fa5ac", "叉子": "#a9b0b8", "武器": "#c8642d"},
    # 这件 STL 的类型名就叫「武器」，不是老机型的「武器模块」；不声明就建不出武器刚体。
    "weapons": ["武器"],
}, {
    "id": "2w-vert",
    "name": "两轮竖转",
    "desc": "两轮后驱 · 车架宽 314 · 武器 M10 轴沿 X 高位 · 刀在竖直面内旋转 · 前叉＋两侧挡",
    "geo": "vert2w",
    "parts": ["车架", "轮子", "叉子", "侧挡", "武器"],
    "order": ["轮子", "叉子", "侧挡", "武器"],
    "iface": {"轮子": "M5", "叉子": "M2", "侧挡": "M3", "武器": "M10"},
    "colors": {"轮子": "#2a2d33", "叉子": "#a9b0b8",
               "侧挡": "#8f959c", "武器": "#c8642d"},
    # 本车武器 STL 类型名就是「武器」。武器轴沿 X（轮轴同向）→ 车头判定沿 Z，
    # 刀在竖直 YZ 面里转 = 竖转；wpn.A 由 place 后的轴几何自动得出，不写死。
    "weapons": ["武器"],
}]

# ---------- 注入数据生成 HTML ----------
# 内置默认车：新玩家打开就能直接选车进场，不用先在装配台装。
# 数据来源是作者自己车库里的车（builtin_cars.json），字段只有 name/tpl/entries。
try:
    BUILTIN_CARS = json.load(open(BUILTIN, encoding='utf-8'))
except Exception as e:
    print('内置车读取失败，按空处理:', e)
    BUILTIN_CARS = []

tpl = open(TPL, encoding="utf-8").read()
html = (tpl
    .replace('__THREE__', open(THREE, encoding='utf-8').read())
    .replace('__ORBIT__', open(ORBIT, encoding='utf-8').read())
    .replace('__CANNON__', open(CANNON, encoding='utf-8').read())
    .replace('__GEOS__', json.dumps(GEOS, ensure_ascii=False))
    .replace('__TEMPLATES__', json.dumps(TEMPLATES, ensure_ascii=False))
    .replace('__BUILTIN_CARS__', json.dumps(BUILTIN_CARS, ensure_ascii=False)))
open(OUT, 'w', encoding='utf-8').write(html)
print('生成', OUT)
print('甲板:', {n: len(v['b64']) for n, v in DECKS.items()})
print('零件孔口数:', {n: len(v) for n, v in PART_PORTS.items()})
print('车架座孔数:', len(TARGETS), ' 其中 M5:', sum(1 for t in TARGETS if t['spec']=='M5'))
print('武器孔口:', WEAPON_PORT)
print('模板:', [(t['id'], t['name'], len(t['order']), t['geo']) for t in TEMPLATES])
print('内置车:', [(c['name'], c['tpl'], len(c['entries'])) for c in BUILTIN_CARS])
print('几何:', {k: (len(v['targets']), list(v['parts'])) for k, v in GEOS.items()})

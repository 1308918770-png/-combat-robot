# -*- coding: utf-8 -*-
"""四轮打蛋器模板的几何数据：读 5 个 STL → {parts, targets, partPorts}
规则与装配台完全一致：每个检测到的圆 = 一个孔口；座孔来自车架本体三角形法线。
本文件只生成数据，不碰页面。
"""
import struct, base64, os, json, array, math, collections

BASE = r"C:\Users\田泽林\Desktop\新建文件夹 (2)\四轮打蛋器1"
HERE = os.path.dirname(os.path.abspath(__file__))
# (STL 文件名, 页面里的零件键名)。耳朵的 STL 叫"打蛋器耳朵"，键名仍用"耳朵"，
# 这样竖转和打蛋器共用同一套"耳朵"逻辑（同轴、可调角度、算质量、不算叉）。
NAMES = [("车架", "车架"), ("轮子", "轮子"), ("轮档", "轮档"), ("前叉", "前叉"),
         ("武器模块", "武器模块"), ("打蛋器耳朵", "耳朵"), ("顶轮", "顶轮")]

# 车架 STL 在世界里的落位：bbox 中心对准原点；Y 不平移居中，底盘面抬 Y0 后轮子刚好触地
SHIFT = None          # 由车架 bbox 算出
# 抬多少：让轮轴孔落在"轮半径"的高度，轮子才刚好触地。
# 旧车架轮轴孔在 STL 的 Y=15，轮半径 21 → 抬 6（Y0=6）。
# 2026-12-05 用户给了加脚撑的新车架：轮轴孔抬到 Y=20，零件高度 61.5→66.5，
# 底盘面从 Y=0 抬到 Y=5.00，脚撑凸到 Y=0。所以 Y0 = 21-20 = 1.0，
# 底盘的绝对高度不变，脚撑落在离地 0+1=1mm 处。
# 2026-12-07 用户又换了一版车架（武器再加高）：轮轴孔在 STL 的 Y=18（上一版是 20），
# 零件高度 66.5→68.5。轮半径 20.993，所以轮轴要落在离地 21 —— Y0 = 21 - 18 = 3.0。
# 不改的话轮子会陷进地里 2mm，整台车的刀也跟着贴地（这正是"一开刀就刮地"的根）。
# 代价：底盘整体抬高 2mm，脚撑/刀尖离地也跟着 +2mm。
Y_GROUND = 3.0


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
    raw = open(path, 'rb').read()
    n = struct.unpack('<I', raw[80:84])[0]
    out = []
    for i in range(n):
        b = 84 + i * 50
        nn = struct.unpack('<3f', raw[b: b + 12])
        v = [struct.unpack('<3f', raw[b + 12 + k * 12: b + 24 + k * 12]) for k in range(3)]
        out.append((nn, v))
    return out


# ---------------- 圆检测（与 proto/analyze_parts.py 同法，下限放到 0.9 才能收进 M2） ----------------
def find_circles(verts, tris):
    def nrm(t):
        a, b, c = verts[t[0]], verts[t[1]], verts[t[2]]
        u = [b[i] - a[i] for i in range(3)]; v = [c[i] - a[i] for i in range(3)]
        nx = u[1] * v[2] - u[2] * v[1]; ny = u[2] * v[0] - u[0] * v[2]; nz = u[0] * v[1] - u[1] * v[0]
        l = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
        return (nx / l, ny / l, nz / l)
    tri = [tuple(tris[i:i + 3]) for i in range(0, len(tris), 3)]
    FN = [nrm(t) for t in tri]
    edges = collections.defaultdict(list)
    for fi, t in enumerate(tri):
        for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            edges[(min(e), max(e))].append(fi)
    sharp = []
    for e, fs in edges.items():
        if len(fs) != 2: continue
        dot = max(-1, min(1, sum(a * b for a, b in zip(FN[fs[0]], FN[fs[1]]))))
        if math.degrees(math.acos(dot)) > 20: sharp.append(e)
    adj = collections.defaultdict(set)
    for a, b in sharp: adj[a].add(b); adj[b].add(a)
    seen = set(); loops = []
    for a, b in sharp:
        if (a, b) in seen: continue
        loop = [a, b]; seen.add((a, b)); seen.add((b, a))
        prev, cur = a, b
        while True:
            nxts = [x for x in adj[cur] if x != prev]
            if not nxts: break
            nxt = nxts[0]
            if nxt == loop[0]:
                loops.append(loop); break
            if (cur, nxt) in seen: break
            seen.add((cur, nxt)); seen.add((nxt, cur))
            loop.append(nxt); prev, cur = cur, nxt
            if len(loop) > 600: break
    res = []
    for loop in loops:
        if len(loop) < 5: continue
        pts = [verts[i] for i in loop]
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        cz = sum(p[2] for p in pts) / len(pts)
        rs = [math.dist(p, (cx, cy, cz)) for p in pts]
        r = sum(rs) / len(rs)
        if r < 0.9 or r > 60: continue
        dev = max(abs(x - r) for x in rs) / max(r, .1)
        if dev > 0.12: continue
        spans = [max(p[j] for p in pts) - min(p[j] for p in pts) for j in range(3)]
        axis = 'XYZ'[min(range(3), key=lambda k: spans[k])]
        res.append({"r": round(r, 2), "c": [round(cx, 2), round(cy, 2), round(cz, 2)],
                    "axis": axis, "n": len(pts), "loop": loop})
    return res


R2SPEC = {2.5: "M5", 1.0: "M2", 2.0: "M4", 1.5: "M3", 1.6: "M3", 5.0: "M10"}


def spec_of(r):
    best = None
    for rr, sp in R2SPEC.items():
        if abs(r - rr) < 0.08:
            if best is None or abs(r - rr) < best[0]: best = (abs(r - rr), sp)
    return best[1] if best else None


AXI = {'X': 0, 'Y': 1, 'Z': 2}

# ---------------- 零件几何 ----------------
parts, PV, HOLES = {}, {}, {}
for stl_name, name in NAMES:
    p, t = read_stl(os.path.join(BASE, stl_name + '.STL'))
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
    HOLES[name] = find_circles(p, t)

FR = parts["车架"]
CX, CY, CZ = FR["c"]
Y0 = Y_GROUND
# 世界坐标：X/Z 用 bbox 中心对齐原点；Y 不平移居中，底面 Y=0 → 抬高 Y0（轮子刚好触地）
# world = (x - CX, y + Y0, z - CZ)


def to_world(pt):
    return [round(pt[0] - CX, 3), round(pt[1] + Y0, 3), round(pt[2] - CZ, 3)]


def to_stl(pt):
    return [pt[0] + CX, pt[1] - Y0, pt[2] + CZ]


FTRI = read_stl_tris(os.path.join(BASE, "车架.STL"))


def build_adj(verts, tris):
    adj = collections.defaultdict(set)
    for i in range(0, len(tris), 3):
        a, b, c = tris[i], tris[i + 1], tris[i + 2]
        for u, v in ((a, b), (b, c), (c, a)):
            adj[u].add(v); adj[v].add(u)
    return adj


_FADJ = None


def surface_normal(loop, ai):
    """孔口所在板面朝哪一侧（±1）：看孔口圆环的顶点沿孔轴的邻居落在哪边。
    环顶点都是孔边上的点，跨板的那一圈三角形会把它们连到板另一面的对应顶点；
    邻居平均落在 +轴 侧 = 材料在 +轴 侧 → 零件应装在 -轴 侧。
    比"法线投票"稳：孔口周围的面片经常是跨整块板的大三角形，质心跑出孔心附近，投票会拿不到票。"""
    global _FADJ
    if _FADJ is None:
        _, ft = read_stl(os.path.join(BASE, "车架.STL"))
        _FADJ = build_adj(PV["车架"], ft)
    s = 0
    for vi in loop:
        for vj in _FADJ.get(vi, ()):
            d = PV["车架"][vj][ai] - PV["车架"][vi][ai]
            if abs(d) > 1.0:
                s += 1 if d > 0 else -1
    return -1 if s > 0 else 1


# ---------------- 座孔（车架） ----------------
raw = []
for c in HOLES["车架"]:
    sp = spec_of(c["r"])
    if not sp or c["axis"] not in AXI: continue
    ai = AXI[c["axis"]]
    raw.append((sp, ai, to_world(c["c"]), c["loop"]))
raw.sort(key=lambda x: (x[1], x[0], round(x[2][0], 2), round(x[2][1], 2), round(x[2][2], 2)))

TARGETS = []
_seen = set()
for sp, ai, pos, loop in raw:
    key = (sp, ai, tuple(round(v, 2) for j, v in enumerate(pos) if j != ai), round(pos[ai], 2))
    if key in _seen: continue
    _seen.add(key)
    TARGETS.append({"spec": sp, "axis": ai, "pos": pos, "out": surface_normal(loop, ai),
                    "key": "F" + str(len(TARGETS))})

# ---------------- 零件孔口 ----------------
TYPE_SPEC = {"轮子": "M5", "轮档": "M4", "前叉": "M2", "武器模块": "M10",
             "耳朵": "M10"}
PART_PORTS = {"车架": []}
for stl_name, name in NAMES:
    sp = TYPE_SPEC.get(name)
    if not sp:
        continue
    cen = parts[name]["c"]
    mn, mx = parts[name]["bmin"], parts[name]["bmax"]
    verts = PV[name]
    ports = []

    def add_port(ai, q):
        for e in ports:
            if e["axis"] == ai and all(abs(e["p"][j] - q[j]) < 0.5 for j in range(3)): return
        ports.append({"axis": ai, "p": q})

    for c in HOLES[name]:
        if spec_of(c["r"]) != sp or c["axis"] not in AXI: continue
        ai = AXI[c["axis"]]
        add_port(ai, [round(c["c"][j] - cen[j], 3) for j in range(3)])
        perp = [j for j in range(3) if j != ai]
        for xf in (mn[ai] + cen[ai], mx[ai] + cen[ai]):
            hit = any(abs(v[ai] - xf) < 0.02 and
                      abs(math.hypot(v[perp[0]] - c["c"][perp[0]],
                                     v[perp[1]] - c["c"][perp[1]]) - c["r"]) < 0.15
                      for v in verts)
            if not hit: continue
            add_port(ai, [round((xf if j == ai else c["c"][j]) - cen[j], 3) for j in range(3)])
    PART_PORTS[name] = ports

out = {"geo": "beater", "y0": Y_GROUND, "parts": parts, "targets": TARGETS,
       "partPorts": PART_PORTS, "decks": {}}
json.dump(out, open(os.path.join(HERE, "geo2.json"), 'w', encoding='utf-8'), ensure_ascii=False)

print('车架世界中心偏移 (%.2f, %.2f, %.2f)  y0=%.2f' % (CX, CY, CZ, Y_GROUND))
print('车架世界 bbox: X %.1f..%.1f  Y %.1f..%.1f  Z %.1f..%.1f' % (
    -FR["bmax"][0], -FR["bmin"][0], FR["bmin"][1] + Y0, FR["bmax"][1] + Y0,
    -FR["bmax"][2], -FR["bmin"][2]))
print('\n座孔 %d 个:' % len(TARGETS))
cc = collections.Counter(t["spec"] for t in TARGETS)
print(' ', dict(cc))
for t in TARGETS:
    print('   %-4s axis=%d pos=%s out=%+d key=%s' % (t["spec"], t["axis"], t["pos"], t["out"], t["key"]))
print('\n零件孔口:')
for n, v in PART_PORTS.items():
    if v: print('  %-6s %d 个  %s' % (n, len(v), v))

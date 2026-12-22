# -*- coding: utf-8 -*-
"""四轮竖转 vd2 的几何数据：读 10 个 STL → {parts, targets, partPorts, seatSpecs}
口径完全沿用 tpl4/tpl5：每个检测到的圆 = 一个孔口；座孔来自车体真实几何。
本文件只生成数据，不碰页面。

与老四轮竖转的区别（都是 STL 自己决定的，不是按名字写规则）：
  · 车体=self-contained：武器架长在车体上（凹槽两侧壁各一个 M10 贯穿孔），没有独立"武器架"件；
  · 多一个顶甲（两个 M1 孔，孔距 50mm，正好对上尾部的 M1 座）；
  · 多一个复位件（两个 M2 孔，孔距 10mm，轴上在车体后部）；
  · 叉子的安装孔在轮档上，不在车体上 → 由 seatSpecs 让轮档派生 M2 座。
"""
import struct, base64, os, json, array, math, collections

SRC = r"C:\Users\田泽林\Desktop\新建文件夹 (2)\四轮vd2"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL2 = os.path.join(ROOT, 'tpl2', 'build_geo2.py')

head = open(TPL2, encoding='utf-8').read().split('R2SPEC = {')[0]
_ns = {'__file__': TPL2}
exec(compile(head, TPL2, 'exec'), _ns)
read_stl = _ns['read_stl']
_find_circles_old = _ns['find_circles']

# tpl2 的检测下限是 r>=0.9（只能收进 M2 及以上）。
# 这辆车用 M1 螺丝（r=0.5）装顶甲，原下限会把 M1 孔全丢掉 → 顶甲在装配台里"没有孔可对"。
# 这里只把半径下限放到 0.35，其余口径（20° 锐边成环、圆度偏差 12%）完全不变。
# 会不会误检小圆角？会 —— 所以能匹配到规格的才算孔（spec_of 只认 0.5/1.0/1.5/2.0/2.5/5.0 ±0.10），
# 且要求顶点数 >= 20（真孔必有 30+ 个边缘顶点）。
def find_circles(verts, tris, rmin=0.35):
    import collections as _c
    def nrm(t):
        a, b, c = verts[t[0]], verts[t[1]], verts[t[2]]
        u = [b[i] - a[i] for i in range(3)]; v = [c[i] - a[i] for i in range(3)]
        nx = u[1]*v[2]-u[2]*v[1]; ny = u[2]*v[0]-u[0]*v[2]; nz = u[0]*v[1]-u[1]*v[0]
        l = math.sqrt(nx*nx+ny*ny+nz*nz) or 1
        return (nx/l, ny/l, nz/l)
    tri = [tuple(tris[i:i+3]) for i in range(0, len(tris), 3)]
    FN = [nrm(t) for t in tri]
    edges = _c.defaultdict(list)
    for fi, t in enumerate(tri):
        for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            edges[(min(e), max(e))].append(fi)
    sharp = []
    for e, fs in edges.items():
        if len(fs) != 2: continue
        dot = max(-1, min(1, sum(a*b for a, b in zip(FN[fs[0]], FN[fs[1]]))))
        if math.degrees(math.acos(dot)) > 20: sharp.append(e)
    adj = _c.defaultdict(set)
    for a, b in sharp: adj[a].add(b); adj[b].add(a)
    seen = set(); loops = []
    for a, b in sharp:
        if (a, b) in seen: continue
        loop = [a, b]; seen.add((a, b)); seen.add((b, a)); prev, cur = a, b
        while True:
            nxts = [x for x in adj[cur] if x != prev]
            if not nxts: break
            nxt = nxts[0]
            if nxt == loop[0]: loops.append(loop); break
            if (cur, nxt) in seen: break
            seen.add((cur, nxt)); seen.add((nxt, cur)); loop.append(nxt); prev, cur = cur, nxt
            if len(loop) > 600: break
    res = []
    for loop in loops:
        if len(loop) < 5: continue
        pts = [verts[i] for i in loop]
        cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts); cz = sum(p[2] for p in pts)/len(pts)
        rs = [math.dist(p, (cx, cy, cz)) for p in pts]; r = sum(rs)/len(rs)
        if r < rmin or r > 60: continue
        dev = max(abs(x - r) for x in rs)/max(r, .1)
        if dev > 0.12: continue
        spans = [max(p[j] for p in pts)-min(p[j] for p in pts) for j in range(3)]
        # 孔轴 = 环所在平面的法线（把环上相邻两点相对圆心的叉积累加）。
        # 这一步是必须的：之前用 spans 最薄的方向当轴，斜面上的孔（本车 25°）
        # 三个方向都有跨度，会被硬归到某条坐标轴，于是"斜孔"在装配台里变成了
        # 正交孔 —— 数值上能凑一个姿态，实际 8 个孔对不上 8 个座（实测只有 1 个
        # 重合，其余偏 5~17mm）。真实轴必须存下来，装配台才能按轴向对齐。
        n_ = len(loop)
        ax = [0.0, 0.0, 0.0]
        for i in range(n_):
            a = pts[i]; b = pts[(i+1) % n_]
            ax[0] += (a[1]-cy)*(b[2]-cz) - (a[2]-cz)*(b[1]-cy)
            ax[1] += (a[2]-cz)*(b[0]-cx) - (a[0]-cx)*(b[2]-cz)
            ax[2] += (a[0]-cx)*(b[1]-cy) - (a[1]-cy)*(b[0]-cx)
        ln = math.sqrt(sum(v*v for v in ax)) or 1.0
        ax = [v/ln for v in ax]
        if ax[0] < 0: ax = [-v for v in ax]
        axis = 'XYZ'[min(range(3), key=lambda k: spans[k])]
        # 与最近的坐标轴夹角：>3° 就是斜孔，装配台必须用真实轴向量对齐
        tilt = min(math.degrees(math.acos(min(1, abs(v)))) for v in ax)
        res.append({'r': round(r, 2), 'c': [round(cx, 2), round(cy, 2), round(cz, 2)],
                    'axis': axis, 'n': len(pts), 'loop': loop,
                    'axv': [round(v, 4) for v in ax], 'tilt': round(tilt, 2)})
    return res

# M1（r=0.5）：顶甲用 M1 螺丝上车体。旧表里没有这一档，所以顶甲的孔一直是"未识别"。
R2SPEC = {2.5: 'M5', 1.0: 'M2', 2.0: 'M4', 1.5: 'M3', 1.6: 'M3', 5.0: 'M10', 0.5: 'M1'}
def spec_of(r):
    best = None
    for rr, sp in R2SPEC.items():
        if abs(r - rr) < 0.10:
            if best is None or abs(r - rr) < best[0]: best = (abs(r - rr), sp)
    return best[1] if best else None
AXI = {'X': 0, 'Y': 1, 'Z': 2}

NAMES = [
    ('车体', '车架'),      # 物理层的车身=车架，键名必须叫"车架"
    ('顶甲', '顶甲'),
    ('耳朵', '耳朵'),
    ('复位', '复位'),
    ('前轮', '轮子'),
    ('后轮', '后轮'),
    ('轮档1', '轮档'),
    ('轮档2', '轮档2'),
    ('叉子', '叉子'),
    ('武器', '武器模块'),
]

parts, PV, HOLES = {}, {}, {}
for stl_name, key in NAMES:
    p, t = read_stl(os.path.join(SRC, stl_name + '.STL'))
    PV[key] = p
    mn = [min(v[j] for v in p) for j in range(3)]
    mx = [max(v[j] for v in p) for j in range(3)]
    c = [(mn[j] + mx[j]) / 2 for j in range(3)]
    pc = [(v[0] - c[0], v[1] - c[1], v[2] - c[2]) for v in p]
    a = array.array('f')
    for v in pc: a.extend(v)
    parts[key] = {
        'b64': base64.b64encode(a.tobytes()).decode(),
        'ib64': base64.b64encode(array.array('I', t).tobytes()).decode(),
        'c': [round(v, 4) for v in c],
        'bmin': [round(mn[j] - c[j], 3) for j in range(3)],
        'bmax': [round(mx[j] - c[j], 3) for j in range(3)],
    }
    HOLES[key] = find_circles(p, t)

FR = parts['车架']
CX, CY, CZ = FR['c']

# 地面抬高：轮轴孔（车体 M5）落在前轮半径高度，前轮才刚好触地。
# 前轮 Ø42 → R21；车体 M5 孔 y=16.41 → Y0 = 21 - 16.41 = 4.59
_ax = [h['c'][1] for h in HOLES['车架'] if spec_of(h['r']) == 'M5']
_rf = max(parts['轮子']['bmax'][1], parts['轮子']['bmax'][2])
Y_GROUND = round(_rf - _ax[0], 3)

def to_world(pt):
    return [round(pt[0] - CX, 3), round(pt[1] + Y_GROUND, 3), round(pt[2] - CZ, 3)]

_CR = read_stl(os.path.join(SRC, '车体.STL'))[1]

# ---------- 孔口所在板面的真实外法线 ----------
# 一根螺丝穿过两块料：两块料在孔口处"背靠背"—— 贴合面的外法线方向相反。
# 斜孔一个孔在两侧各有一个环，也就是零件/车体各有两个"面"，只有一面能贴住对方；
# 以前没有这个量，装配台只能按"本体中心在不在板外"猜（跨槽件必然猜反），
# 于是孔位全中、装上却是反面（叉子座朝车体里）。
_PCACHE = {}
def _pdata(name):
    if name not in _PCACHE:
        pp, tt = read_stl(os.path.join(SRC, name + '.STL'))
        _PCACHE[name] = (pp, [tuple(tt[i:i+3]) for i in range(0, len(tt), 3)])
    return _PCACHE[name]

def face_out(name, loop, axv):
    """孔环所在板面的外法线（单位向量，方向沿孔轴取 ±）。
    判法：贴着这个环的三角面，其法线与孔轴同向的多还是反向的多。"""
    pp, tris = _pdata(name)
    sset = set(loop)
    s = 0
    for tri in tris:
        if not (tri[0] in sset or tri[1] in sset or tri[2] in sset):
            continue
        a, b, c = pp[tri[0]], pp[tri[1]], pp[tri[2]]
        u = [b[j] - a[j] for j in range(3)]
        v = [c[j] - a[j] for j in range(3)]
        nx = u[1]*v[2] - u[2]*v[1]; ny = u[2]*v[0] - u[0]*v[2]; nz = u[0]*v[1] - u[1]*v[0]
        l = math.sqrt(nx*nx + ny*ny + nz*nz) or 1.0
        d = (nx*axv[0] + ny*axv[1] + nz*axv[2]) / l
        if abs(d) > 0.8:
            s += 1 if d > 0 else -1
    sg = 1 if s >= 0 else -1
    return [round(axv[j]*sg, 4) for j in range(3)]
def surface_normal(loop, ai):
    adj = collections.defaultdict(set)
    for i in range(0, len(_CR), 3):
        a, b, cc = _CR[i], _CR[i+1], _CR[i+2]
        for u, v in ((a, b), (b, cc), (cc, a)):
            adj[u].add(v); adj[v].add(u)
    s = 0
    for vi in loop:
        for vj in adj.get(vi, ()):
            d = PV['车架'][vj][ai] - PV['车架'][vi][ai]
            if abs(d) > 1.0: s += 1 if d > 0 else -1
    return -1 if s > 0 else 1

# ---------- 车体座孔 ----------
raw = []
for c in HOLES['车架']:
    sp = spec_of(c['r'])
    if not sp or c['axis'] not in AXI: continue
    if c['n'] < 20: continue          # n 太小的圆是拟合噪声，不是真孔
    ai = AXI[c['axis']]
    raw.append((sp, ai, to_world(c['c']), c['loop'], c['axv'], c['tilt']))
raw.sort(key=lambda x: (x[1], x[0], round(x[2][0], 2), round(x[2][1], 2), round(x[2][2], 2)))
TARGETS = []
_seen = set()
for sp, ai, pos, loop, axv, tilt in raw:
    key = (sp, ai, tuple(round(v, 2) for j, v in enumerate(pos) if j != ai), round(pos[ai], 2))
    if tilt > 3:
        # 斜孔不能用"垂直轴投影去重"（两个斜孔在正交轴上可能撞到同一个 key），
        # 直接按真实圆心去重
        key = (sp, tuple(round(v, 2) for v in pos))
    if key in _seen: continue
    _seen.add(key)
    TARGETS.append({'spec': sp, 'axis': ai, 'pos': pos, 'out': surface_normal(loop, ai),
                    'key': 'F' + str(len(TARGETS)),
                    'axv': axv, 'fo': face_out('车体', loop, axv), 'slant': tilt > 3})

# ---------- 零件孔口 ----------
TYPE_SPEC = {
    '轮子': 'M5', '后轮': 'M5', '轮档': 'M3', '轮档2': 'M3',
    '叉子': 'M3', '耳朵': 'M10', '武器模块': 'M10', '顶甲': 'M1', '复位': 'M2',
}
PART_PORTS = {'车架': []}
for stl_name, key in NAMES:
    sp = TYPE_SPEC.get(key)
    if not sp: continue
    cen = parts[key]['c']
    mn, mx = parts[key]['bmin'], parts[key]['bmax']
    verts = PV[key]
    ports = []
    def add_port(ai, q, spc, axv=None, tilt=0.0, fo=None):
        for e in ports:
            if e['axis'] == ai and all(abs(e['p'][j] - q[j]) < 0.5 for j in range(3)):
                if axv and not e.get('axv'):
                    e['axv'] = axv; e['slant'] = tilt > 3
                    if fo: e['fo'] = fo
                return
        d = {'axis': ai, 'p': q, 'spec': spc}
        if axv:
            d['axv'] = axv; d['slant'] = tilt > 3
            if fo: d['fo'] = fo
        ports.append(d)
    main_c, other_c = [], []
    for c in HOLES[key]:
        s2 = spec_of(c['r'])
        if s2 is None or c['axis'] not in AXI: continue
        if c['n'] < 20: continue
        (main_c if s2 == sp else other_c).append(c)
    for c in main_c + other_c:
        ai = AXI[c['axis']]
        # 用户实测修正：轮档上贴着轮轴附近那 4 个孔，STL 里画成了 Ø2（M2），
        # 实车是 M3 螺丝。这是"孔在模型里开小了"，按真实规格登记，不改几何。
        _sp2 = spec_of(c['r'])
        # 同一个 M3 螺丝穿「叉子 + 轮档」两颗件：轮档上这组孔模型里画成 Ø2，
        # 叉子孔也是 Ø2 —— 实车都是 M3，按真实螺丝登记（不改几何）。
        if key in ('轮档', '轮档2', '叉子') and _sp2 == 'M2':
            _sp2 = 'M3'
        add_port(ai, [round(c['c'][j] - cen[j], 3) for j in range(3)], _sp2, c['axv'], c['tilt'],
                 face_out(stl_name, c['loop'], c['axv']))
        # 斜孔（本车 25° 那批）不做"贯穿孔另一端面"补齐：补端算法是按正交轴
        # 找包围盒两个端面，对斜孔会补在完全错的位置。斜孔的两端本来也不在同一
        # 零件上（螺丝从轮档斜穿进车体，各算各的孔）。
        if c['tilt'] > 3:
            continue
        perp = [j for j in range(3) if j != ai]
        for xf in (mn[ai] + cen[ai], mx[ai] + cen[ai]):
            hit = any(abs(v[ai] - xf) < 0.02 and
                      abs(math.hypot(v[perp[0]] - c['c'][perp[0]],
                                     v[perp[1]] - c['c'][perp[1]]) - c['r']) < 0.15
                      for v in verts)
            if hit:
                add_port(ai, [round((xf if j == ai else c['c'][j]) - cen[j], 3) for j in range(3)],
                         _sp2)
    PART_PORTS[key] = ports

# 哪些零件的孔要派生"可装配的座"（装好之后由它身上出座，别的件往上装）。
# 只认几何：轮档身上有 M2 孔 → 叉子可装轮档。不按零件名判断能不能装。
SEAT_SPECS = {'轮档': ['M3'], '轮档2': ['M3']}

out = {
    'geo': 'vert2', 'y0': Y_GROUND, 'parts': parts, 'targets': TARGETS,
    'partPorts': PART_PORTS, 'decks': {}, 'seatSpecs': SEAT_SPECS,
}
json.dump(out, open(os.path.join(os.path.dirname(__file__), 'geo6.json'), 'w', encoding='utf-8'),
          ensure_ascii=False)

print('车体中心 (%.1f,%.1f,%.1f) y0=%.2f' % (CX, CY, CZ, Y_GROUND))
print('座孔 %d 个:' % len(TARGETS), dict(collections.Counter(t['spec'] for t in TARGETS)))
for t in TARGETS:
    print('  %-4s ax%d pos=%s out=%+d %s' % (t['spec'], t['axis'], t['pos'], t['out'], t['key']))
print('零件孔口:')
for n, v in PART_PORTS.items():
    print('  %-6s %d 个' % (n, len(v)), [(p['spec'], p['axis'], p['p']) for p in v[:6]])

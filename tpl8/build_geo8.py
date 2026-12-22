# -*- coding: utf-8 -*-
"""底置横转（tpl8）：读 6 个 STL → {parts, targets, partPorts, seatSpecs}
口径沿用 tpl7：每个检测到的圆 = 一个孔口；座孔来自车体真实几何。

零件（6 个 STL，轮子左右各用一份 → 入库 7 个 key）：
  车架 / 轮子(左) / 后轮(同一 STL) / 轮档1 / 轮档2 / 叉子 / 武器

几何事实（只按量出来的数，不按零件名猜）：
  车架 bbox X 0..195（宽 195）、Y 0..30（高 30）、Z 0..156.41（长 156）。
  轮轴 M5 孔 axis=X，在 x=0/195、y=12.5、z=45.07 —— 左右各一。
  轮子自 STL：轴心 y=25，外圆 r=25 → 车架抬高 12.5mm，轮子刚好着地。
  武器轴 M10 孔 axis=Y，在 x=97.5、z=121.42/121.55、y=0（底）和 y=30（顶）——
  竖直轴，刀身沿 X 长 210mm 水平横扫，即"底置横转"。
  轮档1/2 的 M3 孔与车架两侧 M3 孔对应（z=17、85），M2 孔给叉子。
  车架绕 Z 不需要翻转：STL 本身 Y 向上、轮子在下方。
"""
import struct, base64, os, json, array, math, collections

SRC = r"C:\Users\田泽林\Desktop\新建文件夹 (2)\底置横转"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL2 = os.path.join(ROOT, 'tpl2', 'build_geo2.py')

head = open(TPL2, encoding='utf-8').read().split('R2SPEC = {')[0]
_ns = {'__file__': TPL2}
exec(compile(head, TPL2, 'exec'), _ns)
read_stl = _ns['read_stl']

import sys
sys.path.insert(0, os.path.join(ROOT, 'tpl7'))
from _feng import load as _load_fc
find_circles = _load_fc()

R2SPEC = {2.5: 'M5', 1.0: 'M2', 2.0: 'M4', 1.5: 'M3', 1.6: 'M3', 5.0: 'M10', 0.5: 'M1'}
def spec_of(r):
    best = None
    for rr, sp in R2SPEC.items():
        if abs(r - rr) < 0.10:
            if best is None or abs(r - rr) < best[0]: best = (abs(r - rr), sp)
    return best[1] if best else None
AXI = {'X': 0, 'Y': 1, 'Z': 2}

# (STL 名, 入库 key, 是否绕 Z 轴转 180°) —— 这车全部不翻
NAMES = [
    ('车架',  '车架',  False),
    ('轮子',  '轮子',  False),
    ('轮子',  '后轮',  False),   # 同一份网格，左右各一
    ('轮档1', '轮档1', False),
    ('轮档2', '轮档2', False),
    ('叉子',  '叉子',  False),
    ('武器',  '武器',  False),
]

def rotz180(verts):
    return [(-v[0], -v[1], v[2]) for v in verts]

parts, PV, HOLES = {}, {}, {}
_MESH = {}
for stl_name, key, flip in NAMES:
    if stl_name not in _MESH:
        _MESH[stl_name] = read_stl(os.path.join(SRC, stl_name + '.STL'))
    p, t = _MESH[stl_name]
    if flip:
        p = rotz180(p)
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
    print('%-6s 顶点%6d  三角%6d  bbox %s..%s' % (key, len(p), len(t)//3,
          [round(x, 1) for x in mn], [round(x, 1) for x in mx]))

FR = parts['车架']
CX, CY, CZ = FR['c']

# 地面抬高：轮轴孔（车体 M5，axis=X）落在轮心高度，轮子才刚好触地
_ax = [h['c'][1] for h in HOLES['车架'] if spec_of(h['r']) == 'M5']
_wp = [h for h in HOLES['轮子'] if spec_of(h['r']) == 'M5']
WHEEL_R = _wp[0]['c'][1] - min(v[1] for v in PV['轮子'])
Y_GROUND = round(WHEEL_R - _ax[0], 3)

def to_world(pt):
    return [round(pt[0] - CX, 3), round(pt[1] + Y_GROUND, 3), round(pt[2] - CZ, 3)]

_CR = read_stl(os.path.join(SRC, '车架.STL'))[1]
_PCACHE = {}
def _pdata(name):
    if name not in _PCACHE:
        pp, tt = read_stl(os.path.join(SRC, name + '.STL'))
        _PCACHE[name] = (pp, [tuple(tt[i:i+3]) for i in range(0, len(tt), 3)])
    return _PCACHE[name]

def face_out(name, loop, axv):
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
    # 车架未翻转，PV['车架'] 就是原始点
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
    if c['n'] < 20: continue
    ai = AXI[c['axis']]
    raw.append((sp, ai, to_world(c['c']), c['loop'], c['axv'], c['tilt']))
raw.sort(key=lambda x: (x[1], x[0], round(x[2][0], 2), round(x[2][1], 2), round(x[2][2], 2)))
TARGETS = []
_seen = set()
for sp, ai, pos, loop, axv, tilt in raw:
    key = (sp, ai, tuple(round(v, 2) for j, v in enumerate(pos) if j != ai), round(pos[ai], 2))
    if key in _seen: continue
    _seen.add(key)
    TARGETS.append({'spec': sp, 'axis': ai, 'pos': pos, 'out': surface_normal(loop, ai),
                    'key': 'F' + str(len(TARGETS)),
                    'axv': axv, 'fo': face_out('车架', loop, axv), 'slant': tilt > 3})

# ---------- 零件孔口 ----------
TYPE_SPEC = {'轮子': 'M5', '后轮': 'M5', '轮档1': 'M3', '轮档2': 'M3',
             '叉子': 'M2', '武器': 'M10'}
STL_OF = dict((k, s) for s, k, _f in NAMES)
PART_PORTS = {'车架': []}
for stl_name, key, flip in NAMES:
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
        _sp2 = spec_of(c['r'])
        add_port(ai, [round(c['c'][j] - cen[j], 3) for j in range(3)], _sp2, c['axv'], c['tilt'],
                 face_out(stl_name, c['loop'], c['axv']))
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

# 铰链座（轮档两片夹板）四个面里，叉子只装"里面两个面"——夹板内表面，
# 面法线相向。vd2 靠几何天然做到：它叉子孔距 10，内侧两面间距也是 10，
# 外侧两面间距 20 —— 背向那对压不上叉子，所以怎么拖都只进内侧。
# 本车叉子孔距 5，内侧两面 (-10.5,-5.5) 是 5，但同一片夹板的外面
# (-15.5,-10.5) 也恰好是 5，于是能被误吸到夹板外面。
# 照 vd2 的做法在数据层消除这种吸法：同一轴四个面按坐标排序，
# 最外两个面登记成不派生座的规格，只留中间两个（内侧）给 seatSpecs 派生。
# 判据纯几何（同轴四面的里外），不按零件名、不给车型开特例。
for _k in ('轮档1', '轮档2'):
    _m2 = sorted([q for q in PART_PORTS[_k] if q['spec'] == 'M2'],
                 key=lambda q: q['p'][q['axis']])
    if len(_m2) >= 4:
        for _q in (_m2[0], _m2[-1]):
            _q['spec'] = 'M2x'   # 外侧夹板面：孔还在，但不参与 seatSpecs 派生座

out = {
    'geo': 'underhtrans', 'y0': Y_GROUND, 'parts': parts, 'targets': TARGETS,
    # 叉子吸附规格是 M2，要吸轮档身上的 M2 孔派生出来的座。
    # 不声明这里，轮档装好后不会把 M2 孔变成座，叉子就没有目标可装。
    # vd2 同理声明 {轮档:['M3'],轮档2:['M3']}（它叉子用 M3）。
    'partPorts': PART_PORTS, 'decks': {}, 'seatSpecs': {'轮档1': ['M2'], '轮档2': ['M2']},
}
json.dump(out, open(os.path.join(os.path.dirname(__file__), 'geo8.json'), 'w', encoding='utf-8'),
          ensure_ascii=False)

print('\n车架中心 (%.1f,%.1f,%.1f) 轮半径 %.2f 轴心 y=%.2f -> y0=%.2f' % (CX, CY, CZ, WHEEL_R, _ax[0], Y_GROUND))
print('车架最低点(世界) %.2f  轮子最低点(世界) %.2f' % (
    (min(v[1] for v in PV['车架']) + Y_GROUND), (min(v[1] for v in PV['轮子']) + Y_GROUND)))
print('座孔 %d 个:' % len(TARGETS), dict(collections.Counter(t['spec'] for t in TARGETS)))
for t in TARGETS:
    if t['spec'] in ('M10', 'M5', 'M4', 'M3'):
        print('  %-4s ax%d pos=%s out=%+d %s' % (t['spec'], t['axis'], t['pos'], t['out'], t['key']))
print('零件孔口:')
for n, v in PART_PORTS.items():
    print('  %-6s %d 个' % (n, len(v)), [(p['spec'], p['axis'], p['p']) for p in v[:8]])

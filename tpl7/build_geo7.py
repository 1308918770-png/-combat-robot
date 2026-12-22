# -*- coding: utf-8 -*-
"""两轮打蛋器（tpl7）的几何数据：读 7 个 STL → {parts, targets, partPorts, seatSpecs}
口径沿用 tpl4/tpl6：每个检测到的圆 = 一个孔口；座孔来自车体真实几何。

零件（7 个 STL）：
  车架 / 轮子（左右各一，同一份网格）/ 叉 / 细叉子 / 打蛋器 / 双刀 / 窄鼓
三种武器挂在同一根 Ø10 轴上，装配时只允许装一件（座被驱动作占用，见页面 portLegal）。

坐标朝向（只按几何量出来，不按零件名）：
  车架 STL 是"底面朝上"画的：两片大水平板在 y=35.9 与 y=65.9，轮轴 Ø5 孔在 y=50.9。
  · 若按 y 向上直接用：Ø5 轴心离车架最低点 50.9，而轮子半径 27.5 → 轮子悬空 23.4mm；
  · 把车架绕 Z 轴转 180°（y→-y、x→-x）后：轴心离地 21.8，轮子最低点比车架最低处再低 5.7mm，
    也就是车架离地 5.7mm、轮子着地 —— 这是唯一能让轮子落地的朝向，所以车架按这个朝向入库。
  其余零件在各自模型里就是正的（轮子轴沿 X、叉子刃朝 -Z 伸出），不做变换。
"""
import struct, base64, os, json, array, math, collections

SRC = r"C:\Users\田泽林\Desktop\新建文件夹 (2)\两轮打蛋器1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL2 = os.path.join(ROOT, 'tpl2', 'build_geo2.py')

head = open(TPL2, encoding='utf-8').read().split('R2SPEC = {')[0]
_ns = {'__file__': TPL2}
exec(compile(head, TPL2, 'exec'), _ns)
read_stl = _ns['read_stl']

# 与 tpl6 同一份圆检测器：带真实孔轴 axv / 斜角 tilt
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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

# (STL 名, 入库 key, 是否绕 Z 轴转 180°)
NAMES = [
    ('车架',     '车架',   True),
    ('轮子',     '轮子',   False),   # 左侧
    ('轮子',     '后轮',   False),   # 右侧（同一份网格；轮子本身关于轮心对称）
    ('叉',       '叉',     False),
    ('细叉子',   '细叉子', False),
    ('打蛋器',   '打蛋器', False),
    ('双刀',     '双刀',   False),
    ('窄鼓',     '窄鼓',   False),
]

def rotz180(verts):
    return [(-v[0], -v[1], v[2]) for v in verts]

parts, PV, HOLES = {}, {}, {}
_MESH = {}                              # STL 名 → 网格（轮子/后轮共用同一份）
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

# 地面抬高：轮轴孔（车体 M5）落在轮心高度，轮子才刚好触地
_ax = [h['c'][1] for h in HOLES['车架'] if spec_of(h['r']) == 'M5']
# 轮子自身：轮心孔 y=27.5、最低点 y=0 → 半径=孔心到最低点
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
    """孔环所在板面的外法线（沿孔轴取 ±）"""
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
TYPE_SPEC = {'轮子': 'M5', '后轮': 'M5', '叉': 'M2', '细叉子': 'M2',
             '打蛋器': 'M10', '双刀': 'M10', '窄鼓': 'M10'}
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

out = {
    'geo': 'beater2', 'y0': Y_GROUND, 'parts': parts, 'targets': TARGETS,
    'partPorts': PART_PORTS, 'decks': {}, 'seatSpecs': {},
}
json.dump(out, open(os.path.join(os.path.dirname(__file__), 'geo7.json'), 'w', encoding='utf-8'),
          ensure_ascii=False)

print('\n车架中心 (%.1f,%.1f,%.1f) 轮半径 %.2f 轴心 y=%.2f -> y0=%.2f' % (CX, CY, CZ, WHEEL_R, _ax[0], Y_GROUND))
print('车架最低点(世界) %.2f  轮子最低点(世界) %.2f' % (
    (min(v[1] for v in PV['车架']) + Y_GROUND), (min(v[1] for v in PV['轮子']) + Y_GROUND)))
print('座孔 %d 个:' % len(TARGETS), dict(collections.Counter(t['spec'] for t in TARGETS)))
for t in TARGETS:
    if t['spec'] != 'M2':
        print('  %-4s ax%d pos=%s out=%+d %s' % (t['spec'], t['axis'], t['pos'], t['out'], t['key']))
print('M2 座孔 z/y:', sorted(set((t['pos'][2], round(t['pos'][1], 1)) for t in TARGETS if t['spec'] == 'M2')))
print('零件孔口:')
for n, v in PART_PORTS.items():
    print('  %-6s %d 个' % (n, len(v)), [(p['spec'], p['axis'], p['p']) for p in v[:6]])

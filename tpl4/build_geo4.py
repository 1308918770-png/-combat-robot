# -*- coding: utf-8 -*-
"""两轮转鼓模板的几何数据：读 4 个 STL → {parts, targets, partPorts}
规则与装配台完全一致：每个检测到的圆 = 一个孔口；座孔朝向来自车架三角形法线。
武器 STL 在游戏里登记为「武器模块」，绕横向 X 轴旋转。
"""
import struct, base64, os, json, array, math, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'tpl2', 'build_geo2.py')

# 复用 tpl2 的读 STL / 检测圆 / 规格
head = open(SRC, encoding='utf-8').read().split('parts, PV, HOLES = {}, {}, {}')[0]
_ns = {'__file__': SRC}
exec(compile(head, SRC, 'exec'), _ns)
read_stl = _ns['read_stl']
find_circles = _ns['find_circles']
spec_of = _ns['spec_of']

def build_adj(verts, tris):
    adj = collections.defaultdict(set)
    for i in range(0, len(tris), 3):
        a, b, c = tris[i], tris[i+1], tris[i+2]
        for u, v in ((a, b), (b, c), (c, a)):
            adj[u].add(v); adj[v].add(u)
    return adj

BASE = r'C:\Users\田泽林\Desktop\新建文件夹 (2)\两轮转鼓'
# STL 文件名 → 游戏里的零件 key
NAMES = [('车架', '车架'), ('轮子', '轮子'), ('轮档', '轮档'), ('转鼓', '武器模块')]

parts, PV, HOLES = {}, {}, {}
for stl_name, key in NAMES:
    p, t = read_stl(os.path.join(BASE, stl_name + '.STL'))
    PV[key] = p
    xs = [v[0] for v in p]; ys = [v[1] for v in p]; zs = [v[2] for v in p]
    c = [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2]
    pc = [(v[0] - c[0], v[1] - c[1], v[2] - c[2]) for v in p]
    a = array.array('f')
    for v in pc:
        a.extend(v)
    parts[key] = {
        'b64': base64.b64encode(a.tobytes()).decode(),
        'ib64': base64.b64encode(array.array('I', t).tobytes()).decode(),
        'c': [round(v, 4) for v in c],
        'bmin': [round(min(v[j] for v in pc), 3) for j in range(3)],
        'bmax': [round(max(v[j] for v in pc), 3) for j in range(3)],
    }
    HOLES[key] = find_circles(p, t)

FR = parts['车架']
CX, CY, CZ = FR['c']
AXI = {'X': 0, 'Y': 1, 'Z': 2}

# 地面偏移从 STL 几何推导：轮心离地 = 轮半径，不写死
# 轮半径 = 轮子最大的那个圆；轮轴孔 y 取车架/轮子各自的 M5 圆
_wr = max(h['r'] for h in HOLES['轮子'] if not spec_of(h['r']))
_ax_f = [h['c'][1] for h in HOLES['车架'] if spec_of(h['r']) == 'M5']
_ax_w = [h['c'][1] - parts['轮子']['c'][1] for h in HOLES['轮子'] if spec_of(h['r']) == 'M5']
Y_GROUND = round(_wr - _ax_f[0] + _ax_w[0], 3)


def to_world(pt):
    return [round(pt[0] - CX, 3), round(pt[1] + Y_GROUND, 3), round(pt[2] - CZ, 3)]


FADJ = build_adj(PV['车架'], read_stl(os.path.join(BASE, '车架.STL'))[1])


def surface_normal(loop, ai):
    s = 0
    for vi in loop:
        for vj in FADJ.get(vi, ()):
            d = PV['车架'][vj][ai] - PV['车架'][vi][ai]
            if abs(d) > 1.0:
                s += 1 if d > 0 else -1
    return -1 if s > 0 else 1


# 座孔：车架每个识别出的圆一个（M10 武器座 / M5 轮轴 / M4 轮档 / M2 叉孔）
raw = []
for c in HOLES['车架']:
    sp = spec_of(c['r'])
    if not sp or c['axis'] not in AXI:
        continue
    ai = AXI[c['axis']]
    raw.append((sp, ai, to_world(c['c']), c['loop']))
raw.sort(key=lambda x: (x[1], x[0], round(x[2][0], 2), round(x[2][1], 2), round(x[2][2], 2)))
TARGETS = []
_seen = set()
for sp, ai, pos, loop in raw:
    key = (sp, ai, tuple(round(v, 2) for j, v in enumerate(pos) if j != ai), round(pos[ai], 2))
    if key in _seen:
        continue
    _seen.add(key)
    TARGETS.append({'spec': sp, 'axis': ai, 'pos': pos, 'out': surface_normal(loop, ai),
                    'key': 'F' + str(len(TARGETS))})

# 零件孔口：轮子 M5 / 轮档 M4 / 武器模块 M10
TYPE_SPEC = {'轮子': 'M5', '轮档': 'M4', '武器模块': 'M10'}
PART_PORTS = {'车架': []}
for name in ['轮子', '轮档', '武器模块']:
    sp = TYPE_SPEC[name]
    cen = parts[name]['c']
    mn, mx = parts[name]['bmin'], parts[name]['bmax']
    verts = PV[name]
    ports = []

    def add_port(ai, q):
        for e in ports:
            if e['axis'] == ai and all(abs(e['p'][j] - q[j]) < 0.5 for j in range(3)):
                return
        ports.append({'axis': ai, 'p': q})

    for c in HOLES[name]:
        if spec_of(c['r']) != sp or c['axis'] not in AXI:
            continue
        ai = AXI[c['axis']]
        add_port(ai, [round(c['c'][j] - cen[j], 3) for j in range(3)])
        perp = [j for j in range(3) if j != ai]
        for xf in (mn[ai] + cen[ai], mx[ai] + cen[ai]):
            hit = any(abs(v[ai] - xf) < 0.02 and
                      abs(math.hypot(v[perp[0]] - c['c'][perp[0]],
                                     v[perp[1]] - c['c'][perp[1]]) - c['r']) < 0.15
                      for v in verts)
            if not hit:
                continue
            add_port(ai, [round((xf if j == ai else c['c'][j]) - cen[j], 3) for j in range(3)])
    PART_PORTS[name] = ports

out = {'geo': 'drum', 'y0': Y_GROUND, 'parts': parts, 'targets': TARGETS,
       'partPorts': PART_PORTS, 'decks': {}}
json.dump(out, open(os.path.join(HERE, 'geo4.json'), 'w', encoding='utf-8'), ensure_ascii=False)

print('车架世界中心偏移 (%.2f, %.2f, %.2f) y0=%.2f' % (CX, CY, CZ, Y_GROUND))
print('座孔 %d 个:' % len(TARGETS), dict(collections.Counter(t['spec'] for t in TARGETS)))
for t in TARGETS:
    print('   %-4s axis=%d pos=%s out=%+d key=%s' % (t['spec'], t['axis'], t['pos'], t['out'], t['key']))
print('零件孔口:')
for n, v in PART_PORTS.items():
    if v:
        print('  %-6s %d 个  %s' % (n, len(v), v))

# -*- coding: utf-8 -*-
"""锤锯模板的几何数据：读 8 个 STL → {parts, targets, partPorts, armPorts}
沿用 tpl2 的孔检测口径：每个检测到的圆 = 一个孔口；座孔来自车架真实几何。
本文件只生成数据，不碰页面。

两套武器：
  挥击臂（arm）：根部 M10 孔装车架 M10 座，末端 M10 孔装刀。
  刀（武器模块）：M10 孔装挥击臂末端座，绕自身 M10 轴自转。
armPorts 登记挥击臂末端 M10 孔，供刀对孔用（这类座孔不在车架上）。
"""
import struct, base64, os, json, array, math, collections

SRC = r"C:\Users\田泽林\Desktop\新建文件夹 (2)\锤锯"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL2 = os.path.join(ROOT, 'tpl2', 'build_geo2.py')

# 复用 tpl2 的 STL 读取 / 圆检测 / 规格映射（同一口径，不另写一套）
head = open(TPL2, encoding='utf-8').read().split('R2SPEC = {')[0]
_ns = {'__file__': TPL2}
exec(compile(head, TPL2, 'exec'), _ns)
read_stl, find_circles = _ns['read_stl'], _ns['find_circles']

R2SPEC = {2.5: 'M5', 1.0: 'M2', 2.0: 'M4', 1.5: 'M3', 1.6: 'M3', 5.0: 'M10'}
def spec_of(r):
    best = None
    for rr, sp in R2SPEC.items():
        if abs(r - rr) < 0.08:
            if best is None or abs(r - rr) < best[0]: best = (abs(r - rr), sp)
    return best[1] if best else None
AXI = {'X': 0, 'Y': 1, 'Z': 2}

# (STL 文件名, 页面里的零件键名)。前轮/后轮、轮档1/轮档2 是不同尺寸的两份几何，
# 必须分开登记，不能共用"轮子"/"轮档"那一份 —— 铁证：前轮 Ø35、后轮 Ø45。
NAMES = [
    ('车架', '车架'),
    ('前轮', '轮子'),       # 复用轮子类型（物理按轮子建）
    ('后轮', '后轮'),       # 大轮，单独类型
    ('轮档1', '轮档'),      # 小轮侧板
    ('轮档2', '轮档2'),     # 大轮侧板
    ('前叉1', '前叉'),
    ('挥击臂', '挥击臂'),
    ('刀', '武器模块'),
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
# 地面抬高：轮轴孔（车架 M5）落在轮半径高度。
# 车架 M5 孔 y=12.5；前轮半径 17.5、后轮半径 22.5 —— 差 5mm。
# 先按前轮算 Y0=5.0（前轮触地）；后轮由轮档2 自己抬高（它的 M5 孔 y 比轮档1 高 5mm），
# 装到车架上后轴心也就高 5mm，正好让 Ø45 后轮也触地。这样两轮同时着地，不写死特例。
_ax_f = [h['c'][1] for h in HOLES['车架'] if spec_of(h['r']) == 'M5']
_rf = max(max(parts['轮子']['bmax'][1], parts['轮子']['bmax'][2]),
           max(parts['后轮']['bmax'][1], parts['后轮']['bmax'][2]) * 0 + 0)
# 轮半径从几何包围盒量（Ø35 → 17.5），不是从轴孔半径
Y_GROUND = round(_rf - _ax_f[0], 3)

def to_world(pt):
    return [round(pt[0] - CX, 3), round(pt[1] + Y_GROUND, 3), round(pt[2] - CZ, 3)]

def surface_normal(loop, ai):
    """座孔所在板面朝哪一侧：看孔环顶点沿轴方向的邻居在哪边。"""
    adj = collections.defaultdict(set)
    for i in range(0, len(read_stl(os.path.join(SRC, '车架.STL'))[1]), 3):
        pass
    _, ft = read_stl(os.path.join(SRC, '车架.STL'))
    for i in range(0, len(ft), 3):
        a, b, cc = ft[i], ft[i+1], ft[i+2]
        for u, v in ((a, b), (b, cc), (cc, a)):
            adj[u].add(v); adj[v].add(u)
    s = 0
    for vi in loop:
        for vj in adj.get(vi, ()):
            d = PV['车架'][vj][ai] - PV['车架'][vi][ai]
            if abs(d) > 1.0: s += 1 if d > 0 else -1
    return -1 if s > 0 else 1

# ---------- 车架座孔 ----------
raw = []
for c in HOLES['车架']:
    sp = spec_of(c['r'])
    if not sp or c['axis'] not in AXI: continue
    ai = AXI[c['axis']]
    raw.append((sp, ai, to_world(c['c']), c['loop']))
raw.sort(key=lambda x: (x[1], x[0], round(x[2][0], 2), round(x[2][1], 2), round(x[2][2], 2)))
TARGETS = []
_seen = set()
for sp, ai, pos, loop in raw:
    key = (sp, ai, tuple(round(v, 2) for j, v in enumerate(pos) if j != ai), round(pos[ai], 2))
    if key in _seen: continue
    _seen.add(key)
    TARGETS.append({'spec': sp, 'axis': ai, 'pos': pos, 'out': surface_normal(loop, ai),
                    'key': 'F' + str(len(TARGETS))})

# ---------- 零件孔口 ----------
# 每种零件的主规格（对孔判定用），其余规格也一并收（挥击臂要同时收 M10 和 M3）
TYPE_SPEC = {
    '轮子': 'M5', '后轮': 'M5', '轮档': 'M3', '轮档2': 'M3',
    '前叉': 'M2', '挥击臂': 'M10', '武器模块': 'M10',
}
PART_PORTS = {'车架': []}
for key in NAMES and [k for _, k in NAMES]:
    sp = TYPE_SPEC.get(key)
    if not sp: continue
    cen = parts[key]['c']
    mn, mx = parts[key]['bmin'], parts[key]['bmax']
    verts = PV[key]
    ports = []
    def add_port(ai, q, spc):
        for e in ports:
            if e['axis'] == ai and all(abs(e['p'][j] - q[j]) < 0.5 for j in range(3)):
                return
        ports.append({'axis': ai, 'p': q, 'spec': spc})
    # 主规格与其余规格都收：挥击臂根部/末端 M10 都要，M3 小孔也保留
    main_c, other_c = [], []
    for c in HOLES[key]:
        s2 = spec_of(c['r'])
        if s2 is None or c['axis'] not in AXI: continue
        (main_c if s2 == sp else other_c).append(c)
    for c in main_c + other_c:
        ai = AXI[c['axis']]
        add_port(ai, [round(c['c'][j] - cen[j], 3) for j in range(3)], spec_of(c['r']))
        perp = [j for j in range(3) if j != ai]
        for xf in (mn[ai] + cen[ai], mx[ai] + cen[ai]):
            hit = any(abs(v[ai] - xf) < 0.02 and
                      abs(math.hypot(v[perp[0]] - c['c'][perp[0]],
                                     v[perp[1]] - c['c'][perp[1]]) - c['r']) < 0.15
                      for v in verts)
            if hit:
                add_port(ai, [round((xf if j == ai else c['c'][j]) - cen[j], 3) for j in range(3)], spec_of(c['r']))
    PART_PORTS[key] = ports

# ---------- 挥击臂末端座孔（刀装在这里）----------
# 挥击臂合体有 4 个 M10 孔：根部两个(z≈78)、末端两个(z≈189)。
# 按 STL 实际坐标分簇（不按序号写死），z 大的那簇是装刀的。
ARM = parts['挥击臂']
arm_m10 = [c for c in HOLES['挥击臂'] if spec_of(c['r']) == 'M10' and c['axis'] == 'X']
arm_m10.sort(key=lambda c: c['c'][2])
_zs = [c['c'][2] for c in arm_m10]
_mid = (_zs[0] + _zs[-1]) / 2
root_holes = [c for c in arm_m10 if c['c'][2] <= _mid]
tip_holes = [c for c in arm_m10 if c['c'][2] > _mid]
assert len(root_holes) >= 1 and len(tip_holes) >= 1, '挥击臂 M10 孔分簇失败'
arm_cen = ARM['c']
tip = tip_holes[0]
# 刀座孔在挥击臂局部坐标（减挥击臂中心），页面会按挥击臂姿态转到世界
ARM_PORT = {
    'axis': 0,
    'p': [round(tip['c'][j] - arm_cen[j], 3) for j in range(3)],
    'spec': 'M10',
    'key': 'A0',
}
# 挥击臂摆动轴同理取根部孔（两个孔同轴，取平均）
root = root_holes[0]
ARM_ROOT = {
    'axis': 0,
    'p': [round(root['c'][j] - arm_cen[j], 3) for j in range(3)],
    'spec': 'M10',
}

out = {
    'geo': 'hammer', 'y0': Y_GROUND, 'parts': parts, 'targets': TARGETS,
    'partPorts': PART_PORTS, 'decks': {},
    'armPort': ARM_PORT, 'armRoot': ARM_ROOT,
}
json.dump(out, open(os.path.join(os.path.dirname(__file__), 'geo5.json'), 'w', encoding='utf-8'), ensure_ascii=False)

print('车架中心 (%.1f,%.1f,%.1f) y0=%.2f' % (CX, CY, CZ, Y_GROUND))
print('座孔 %d 个:' % len(TARGETS), dict(collections.Counter(t['spec'] for t in TARGETS)))
for t in TARGETS:
    print('  %-4s ax%d pos=%s out=%+d %s' % (t['spec'], t['axis'], t['pos'], t['out'], t['key']))
print('零件孔口:')
for n, v in PART_PORTS.items():
    print('  %-8s %d 个' % (n, len(v)), v[:4])
print('挥击臂根孔', ARM_ROOT, ' 末端刀座', ARM_PORT)
print('挥击臂 M10 全表:', [(round(c['c'][0],1), round(c['c'][1],1), round(c['c'][2],1)) for c in arm_m10])

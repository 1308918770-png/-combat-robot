# -*- coding: utf-8 -*-
"""从车架 STL 生成自适应顶板 / 底板。
板 = 车架外轮廓内、扣掉架体与已装零件占位后的中央区域；边与车架内壁齐平。
参数在下面，改完重跑即可。
"""
import os, sys, io, math, struct, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, 'stl', '车架.STL')

# ---------------- 参数 ----------------
TOP_T   = 5.0     # 顶板厚度 mm（防御面，厚一点）
BOT_T   = 4.0     # 底板厚度 mm
CLEAR   = 0.6     # 板与车架/零件的间隙 mm
FLUSH   = True    # True=板的顶面与车架顶面齐平（嵌入）；False=板压在顶面上方
RES     = 0.5     # 栅格精度 mm
WHEEL_CUT = False # 轮位半圆让位：实测轮子装在车架外侧，板不需要让位（False=不挖）
WEAPON_CUT = True # 前部武器净空：武器架穿过车架前开口，武器旋转还要扫掠，板要挖掉这一段

# ---------------- 读 STL ----------------
def read_stl(path):
    raw = open(path, 'rb').read()
    n = struct.unpack('<I', raw[80:84])[0]
    v = np.frombuffer(raw, dtype=np.uint8, count=n * 50, offset=84).reshape(n, 50)
    tri = v[:, 12:48].copy().view('<f4').reshape(n, 3, 3).astype(np.float64)
    return tri

tri = read_stl(STL)                       # STL 原始坐标
mn = tri.reshape(-1, 3).min(0)
mx = tri.reshape(-1, 3).max(0)
W = tri + np.array([-106.0, 4.0, -91.85])  # 与页面/座孔一致的坐标系（同 build_assembly.frame_to_world）

print('车架 STL 范围', np.round(mn, 2), np.round(mx, 2))
print('车架世界 bbox', np.round(W.reshape(-1, 3).min(0), 2), np.round(W.reshape(-1, 3).max(0), 2))

# ---------------- 顶/底平面 ----------------
def plane_of(sign):
    """面积加权，+Y(或-Y) 面积最大的高度 = 主平面"""
    a = W[:, 1, :] - W[:, 0, :]
    b = W[:, 2, :] - W[:, 0, :]
    cr = np.cross(a, b)
    area = 0.5 * np.linalg.norm(cr, axis=1)
    ny = cr[:, 1] / (2 * area + 1e-12)
    yc = W[:, :, 1].mean(1)
    acc = {}
    for y, ar, n in zip(yc, area, ny):
        if (sign > 0 and n > 0.9) or (sign < 0 and n < -0.9):
            k = round(y * 2) / 2
            acc[k] = acc.get(k, 0) + ar
    return max(acc.items(), key=lambda kv: kv[1])[0]

TOP_Y = plane_of(+1)
BOT_Y = plane_of(-1)
print('主顶面 Y=%.2f  主底面 Y=%.2f' % (TOP_Y, BOT_Y))

# ---------------- 栅格 ----------------
X0, X1 = float(W[:, :, 0].min()), float(W[:, :, 0].max())
Z0, Z1 = float(W[:, :, 2].min()), float(W[:, :, 2].max())
NX = int(round((X1 - X0) / RES)) + 1
NZ = int(round((Z1 - Z0) / RES)) + 1
def px(x): return (x - X0) / RES
def pz(z): return (z - Z0) / RES

img = Image.new('1', (NX, NZ), 0)
dr = ImageDraw.Draw(img)
for t in W:                                # 车架全部三角形投影 = 架体占位
    dr.polygon([(px(t[0][0]), pz(t[0][2])), (px(t[1][0]), pz(t[1][2])), (px(t[2][0]), pz(t[2][2]))], fill=1)
mat = np.array(img, dtype=bool).T          # 转成 [x, z]，True = 车架材料

def closing(mask, k):
    """形态学闭运算（先膨胀后腐蚀），用来给架体加一点间隙 / 补小缺口"""
    im = Image.fromarray((mask.T * 255).astype('uint8'), 'L')
    im = im.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.MinFilter(k))
    return (np.array(im) > 127).T

# 内腔不用洪泛（车架外圈有缺口会漏）：实测四个边的壁厚，把外轮廓矩形内缩一个壁厚。
def wall_thick(axis, side):
    """沿外轮廓中轴扫描，量最外侧材料厚度"""
    if axis == 'x':
        zc = NZ // 2
        rng = range(NX) if side == 'lo' else range(NX - 1, -1, -1)
        first = next((i for i in rng if mat[i, zc]), None)
        if first is None: return 6.0
        d = 0
        while 0 <= first + (d if side == 'lo' else -d) < NX and mat[first + (d if side == 'lo' else -d), zc]:
            d += 1
        return d * RES
    zc = NX // 2
    rng = range(NZ) if side == 'lo' else range(NZ - 1, -1, -1)
    first = next((j for j in rng if mat[zc, j]), None)
    if first is None: return 6.0
    d = 0
    while 0 <= first + (d if side == 'lo' else -d) < NZ and mat[zc, first + (d if side == 'lo' else -d)]:
        d += 1
    return d * RES

wl, wr = wall_thick('x', 'lo'), wall_thick('x', 'hi')
wb, wt = wall_thick('z', 'lo'), wall_thick('z', 'hi')
print('实测壁厚 左%.1f 右%.1f 前%.1f 后%.1f mm' % (wl, wr, wb, wt))

inside = np.zeros_like(mat)
il = int(round((wl + CLEAR) / RES)); ir = NX - 1 - int(round((wr + CLEAR) / RES))
ib = int(round((wb + CLEAR) / RES)); it = NZ - 1 - int(round((wt + CLEAR) / RES))
inside[il:ir + 1, ib:it + 1] = True
inside &= ~closing(mat, 3)                 # 扣掉架体（并整体留 0.5mm 间隙）

# ---------------- 轮子让位（可不挖） ----------------
wheels = []
wheel = np.zeros_like(mat)
if WHEEL_CUT:
    # 只有要让位时才去读座孔数据（导入 build_assembly 会顺带重新生成一次页面，所以按需导入）
    sys.path.insert(0, HERE)
    import importlib.util
    spec = importlib.util.spec_from_file_location('ba', os.path.join(HERE, 'build_assembly.py'))
    ba = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ba)
    wheels = [(t['pos'][0], t['pos'][2]) for t in ba.TARGETS if t['spec'] == 'M5']
    hub = Image.new('1', (NX, NZ), 0)
    dh = ImageDraw.Draw(hub)
    for (cx, cz) in wheels:
        r = 20.0 + CLEAR
        dh.ellipse([px(cx - r), pz(cz - r), px(cx + r), pz(cz + r)], fill=1)
    wheel = np.array(hub, dtype=bool).T

# ---------------- 中央区域 ----------------
print('掩膜覆盖率: 架体 %.1f%%  内腔 %.1f%%' % (mat.mean() * 100, inside.mean() * 100))
region = inside & (~wheel)

# ---------------- 前部武器净空 ----------------
# weapon_zone.json 由 zone_weapon.js 用页面自己的吸附规则算出：武器架装到前排座孔后 M10 轴的位置，
# 加上武器自身顶点到该轴的最大半径，取扫掠圆在甲板高度上的弦 → 这一段板必须让开，否则武器转起来打板。
if WEAPON_CUT:
    zp = os.path.join(HERE, 'weapon_zone.json')
    if not os.path.exists(zp):
        print('缺少 weapon_zone.json（先跑 node zone_weapon.js），跳过武器缺口')
    else:
        ZN = json.load(open(zp, encoding='utf-8'))
        x_lo, x_hi, zb_ = ZN['x_lo'], ZN['x_hi'], ZN['z_back']
        i0 = max(int(round((x_lo - X0) / RES)), 0)
        i1 = min(int(round((x_hi - X0) / RES)), NX - 1)
        jb = int(round((zb_ - Z0) / RES))
        region[i0:i1 + 1, :max(jb + 1, 0)] = False
        print('武器净空缺口 X[%.1f,%.1f] Z<%.1f  （武器 R=%.1f, 轴 %s）' % (
            x_lo, x_hi, zb_, ZN.get('weaponRadius', 0), ZN.get('axis')))
# 去掉零星碎块：只保留最大连通块
lbl = np.zeros(region.shape, dtype=np.int32)
cur = 0; best = (0, 0)
for i0 in range(NX):
    for j0 in range(NZ):
        if region[i0, j0] and lbl[i0, j0] == 0:
            cur += 1; cnt = 0
            st = [(i0, j0)]; lbl[i0, j0] = cur
            while st:
                i, j = st.pop(); cnt += 1
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    a, b = i + di, j + dj
                    if 0 <= a < NX and 0 <= b < NZ and region[a, b] and lbl[a, b] == 0:
                        lbl[a, b] = cur; st.append((a, b))
            if cnt > best[1]: best = (cur, cnt)
region = (lbl == best[0])
area = region.sum() * RES * RES
print('最大连通块 %.0f mm²' % area)

# ---------------- 预览图 ----------------
def preview(path):
    k = 3.0
    im = Image.new('RGB', (int(NX * k), int(NZ * k)), (250, 249, 245))
    d = ImageDraw.Draw(im)
    for i in range(NX):
        for j in range(NZ):
            if mat[i, j]:
                d.rectangle([i * k, j * k, (i + 1) * k, (j + 1) * k], fill=(190, 196, 203))
    for i in range(NX):
        for j in range(NZ):
            if region[i, j]:
                d.rectangle([i * k, j * k, (i + 1) * k, (j + 1) * k], fill=(232, 138, 60))
    for (cx, cz) in wheels:
        r = 20.0
        d.ellipse([(cx - r - X0) / RES * k, (cz - r - Z0) / RES * k,
                   (cx + r - X0) / RES * k, (cz + r - Z0) / RES * k],
                  outline=(60, 70, 85), width=2)
    d.text((8, 8), 'frame=grey  plate=orange  wheels=circle', fill=(30, 30, 30))
    im.save(path)
    return path

pv = preview(os.path.join(HERE, 'plate_preview.png'))
print('预览', pv)

# ---------------- 轮廓提取 ----------------
def boundary_loops(mask):
    """把填充区边界提成若干闭合环（格点坐标），方向一致，可含内环（孔）。"""
    NXm, NZm = mask.shape
    edges = {}
    def add(p, q): edges.setdefault(p, []).append(q)
    for i in range(NXm):
        for j in range(NZm):
            if not mask[i, j]: continue
            if i == 0 or not mask[i - 1, j]: add((i, j), (i, j + 1))
            if i == NXm - 1 or not mask[i + 1, j]: add((i + 1, j + 1), (i + 1, j))
            if j == 0 or not mask[i, j - 1]: add((i + 1, j), (i, j))
            if j == NZm - 1 or not mask[i, j + 1]: add((i, j + 1), (i + 1, j + 1))
    loops = []
    while edges:
        start = next(iter(edges))
        loop = [start]; cur = start
        while True:
            nxts = edges.get(cur)
            if not nxts: break
            nxt = nxts.pop()
            if not nxts: edges.pop(cur, None)
            if nxt == start: break
            loop.append(nxt); cur = nxt
            if len(loop) > 400000: break
        if len(loop) > 4: loops.append(loop)
    return loops

def rdp(pts, eps):
    if len(pts) < 3: return list(pts)
    a, b = np.array(pts[0], float), np.array(pts[-1], float)
    ab = b - a; L = float(np.hypot(*ab))
    if L < 1e-9:
        dmax, idx = max((float(np.hypot(*(np.array(p, float) - a))), k) for k, p in enumerate(pts))
    else:
        dmax, idx = 0.0, 0
        for k, p in enumerate(pts):
            ap = np.array(p, float) - a
            d = abs(ab[0] * ap[1] - ab[1] * ap[0]) / L
            if d > dmax: dmax, idx = d, k
    if dmax > eps:
        return rdp(pts[:idx + 1], eps)[:-1] + rdp(pts[idx:], eps)
    return [pts[0], pts[-1]]

loops = boundary_loops(region)
loops.sort(key=len, reverse=True)
print('边界环数', len(loops), '点数', [len(l) for l in loops[:6]])

def ring_to_world(ring, eps=RES * 0.9):
    pts = [(X0 + i * RES, Z0 + j * RES) for (i, j) in ring]
    pts = rdp(pts, eps)
    if len(pts) > 3 and pts[0] == pts[-1]: pts = pts[:-1]
    return pts

def loop_area(p):
    s = 0.0
    for i in range(len(p)):
        x1, z1 = p[i]; x2, z2 = p[(i + 1) % len(p)]
        s += x1 * z2 - x2 * z1
    return s / 2.0

outer = ring_to_world(loops[0])
if loop_area(outer) < 0: outer.reverse()
holes = []
for l in loops[1:]:
    h = ring_to_world(l)
    if abs(loop_area(h)) > (3 * RES) ** 2:
        if loop_area(h) > 0: h.reverse()
        holes.append(h)
print('简化后外环点数 %d  内孔 %d 个 %s' % (len(outer), len(holes), [len(h) for h in holes]))

def bridge(outer, hole):
    hi = max(range(len(hole)), key=lambda k: hole[k][0])
    hp = hole[hi]
    oi = min(range(len(outer)), key=lambda k: (outer[k][0] - hp[0]) ** 2 + (outer[k][1] - hp[1]) ** 2)
    return outer[:oi + 1] + hole[hi:] + hole[:hi + 1] + [outer[oi]] + outer[oi + 1:]

poly = outer
for h in sorted(holes, key=lambda h: -max(p[0] for p in h)):
    poly = bridge(poly, h)

# ---------------- 三角化 + 挤出 ----------------
def signed_area(p):
    s = 0
    for i in range(len(p)):
        x1, y1 = p[i]; x2, y2 = p[(i + 1) % len(p)]
        s += x1 * y2 - x2 * y1
    return s / 2

def cross2(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

def earclip(poly):
    p = list(poly)
    if signed_area(p) < 0: p.reverse()
    idx = list(range(len(p)))
    tris = []
    guard = 0
    while len(idx) > 3 and guard < 60000:
        guard += 1
        done = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[(k - 1) % len(idx)], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = p[i0], p[i1], p[i2]
            if cross2(a, b, c) <= 1e-9: continue
            bad = False
            for m in idx:
                if m in (i0, i1, i2): continue
                q = p[m]
                if (cross2(a, b, q) >= -1e-9 and cross2(b, c, q) >= -1e-9 and cross2(c, a, q) >= -1e-9):
                    bad = True; break
            if bad: continue
            tris.append((i0, i1, i2)); idx.pop(k); done = True; break
        if not done: break
    if len(idx) == 3: tris.append(tuple(idx))
    return tris

tris2d = earclip(poly)
print('三角数(单面)', len(tris2d), '多边形点数', len(poly))

def build_plate(pts, y_lo, y_hi, path):
    V = []
    def vid(x, y, z):
        V.append((x, y, z)); return len(V) - 1
    lo = [vid(x, y_lo, z) for (x, z) in pts]
    hi = [vid(x, y_hi, z) for (x, z) in pts]
    F = []
    for (i0, i1, i2) in tris2d:
        F.append((hi[i0], hi[i1], hi[i2]))
        F.append((lo[i2], lo[i1], lo[i0]))
    n = len(pts)
    for k in range(n):
        a, b = k, (k + 1) % n
        F.append((lo[a], lo[b], hi[b]))
        F.append((lo[a], hi[b], hi[a]))
    with open(path, 'wb') as f:
        f.write(('plate %s' % os.path.basename(path)).encode().ljust(80, b' ')[:80])
        f.write(struct.pack('<I', len(F)))
        for (i0, i1, i2) in F:
            p0, p1, p2 = np.array(V[i0]), np.array(V[i1]), np.array(V[i2])
            nrm = np.cross(p1 - p0, p2 - p0); L = np.linalg.norm(nrm)
            nrm = nrm / L if L > 1e-12 else np.array([0, 1, 0])
            f.write(struct.pack('<3f', *nrm))
            for p in (p0, p1, p2): f.write(struct.pack('<3f', *p))
            f.write(struct.pack('<H', 0))          # 属性字节数，STL 每面固定 50 字节
    return len(F)

topY_lo, topY_hi = (TOP_Y - TOP_T, TOP_Y) if FLUSH else (TOP_Y + CLEAR, TOP_Y + CLEAR + TOP_T)
botY_lo, botY_hi = (BOT_Y, BOT_Y + BOT_T) if FLUSH else (BOT_Y - CLEAR - BOT_T, BOT_Y - CLEAR)
nt = build_plate(poly, topY_lo, topY_hi, os.path.join(HERE, 'stl', '顶板.STL'))
nb = build_plate(poly, botY_lo, botY_hi, os.path.join(HERE, 'stl', '底板.STL'))
print('顶板 Y[%.2f,%.2f] 三角%d' % (topY_lo, topY_hi, nt))
print('底板 Y[%.2f,%.2f] 三角%d' % (botY_lo, botY_hi, nb))

xs = [p[0] for p in outer]; zs = [p[1] for p in outer]
print('板范围 X[%.1f,%.1f] Z[%.1f,%.1f]  尺寸 %.0f x %.0f' % (min(xs), max(xs), min(zs), max(zs), max(xs) - min(xs), max(zs) - min(zs)))

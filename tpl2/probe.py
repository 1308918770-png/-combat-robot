# -*- coding: utf-8 -*-
"""探测新模板零件的几何与圆环（独立脚本，不依赖旧 analyze_parts 的模块级执行）"""
import struct, math, collections, json, os

BASE = r"C:\Users\田泽林\Desktop\新建文件夹 (2)\新建文件夹"
HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ["车架", "轮档", "武器模块", "前叉", "轮子"]


def load_stl(path):
    raw = open(path, 'rb').read()
    n = struct.unpack('<I', raw[80:84])[0]
    V = {}; F = []
    def vid(p):
        k = (round(p[0], 3), round(p[1], 3), round(p[2], 3))
        if k not in V: V[k] = len(V)
        return V[k]
    for i in range(n):
        b = 84 + i * 50
        v = struct.unpack('<9f', raw[b + 12:b + 48])
        a, c, d = vid(v[0:3]), vid(v[3:6]), vid(v[6:9])
        if a != c and c != d and a != d: F.append((a, c, d))
    P = [None] * len(V)
    for k, i in V.items(): P[i] = k
    return P, F


def normal(f, P):
    a, b, c = P[f[0]], P[f[1]], P[f[2]]
    u = [b[i] - a[i] for i in range(3)]; v = [c[i] - a[i] for i in range(3)]
    nx = u[1] * v[2] - u[2] * v[1]; ny = u[2] * v[0] - u[0] * v[2]; nz = u[0] * v[1] - u[1] * v[0]
    l = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
    return (nx / l, ny / l, nz / l)


def find_circles(P, F):
    FN = [normal(f, P) for f in F]
    edges = collections.defaultdict(list)
    for fi, f in enumerate(F):
        for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            edges[(min(e), max(e))].append(fi)
    sharp = []
    for e, fs in edges.items():
        if len(fs) != 2: continue
        dot = max(-1, min(1, sum(a * b for a, b in zip(FN[fs[0]], FN[fs[1]]))))
        if math.degrees(math.acos(dot)) > 22: sharp.append(e)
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
            if len(loop) > 500: break
    res = []
    for loop in loops:
        if len(loop) < 7: continue
        pts = [P[i] for i in loop]
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        cz = sum(p[2] for p in pts) / len(pts)
        rs = [math.dist(p, (cx, cy, cz)) for p in pts]
        r = sum(rs) / len(rs)
        if r < 1.0 or r > 60: continue
        dev = max(abs(x - r) for x in rs) / max(r, 0.1)
        if dev > 0.10: continue
        spans = [max(p[j] for p in pts) - min(p[j] for p in pts) for j in range(3)]
        axis = 'XYZ'[min(range(3), key=lambda k: spans[k])]
        res.append({"r": round(r, 2), "c": [round(cx, 2), round(cy, 2), round(cz, 2)],
                    "axis": axis, "n": len(pts), "dev": round(dev, 3)})
    return res


out = {}
for n in NAMES:
    p = os.path.join(BASE, n + ".STL")
    P, F = load_stl(p)
    mn = [min(v[j] for v in P) for j in range(3)]
    mx = [max(v[j] for v in P) for j in range(3)]
    circ = find_circles(P, F)
    print('=== %s   三角%d 顶点%d' % (n, len(F), len(P)))
    print('  size  %.2f x %.2f x %.2f' % tuple(mx[j] - mn[j] for j in range(3)))
    print('  bbox  %s .. %s' % ([round(v, 2) for v in mn], [round(v, 2) for v in mx]))
    cc = collections.Counter((c['axis'], c['r']) for c in circ)
    print('  圆环（轴, 半径 -> 个数）:')
    for (ax, r), k in sorted(cc.items(), key=lambda x: (x[0][1], x[0][0])):
        print('    %s r=%-6.2f  x%d' % (ax, r, k))
    out[n] = {"circles": circ, "bmin": mn, "bmax": mx, "ntri": len(F)}

json.dump(out, open(os.path.join(HERE, 'holes2.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n写出 tpl2/holes2.json')

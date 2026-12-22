# -*- coding: utf-8 -*-
"""批量分析零件 STL：尺寸 + 所有圆形棱边（孔口/凸台），输出 JSON"""
import struct, math, collections, json, os

BASE = r"C:\Users\田泽林\Desktop\新建文件夹 (2)"
PARTS = ["车架", "轮子", "侧挡", "武器架", "武器模块", "长叉子"]
OUT = r"F:\格斗机器人装配台\proto\parts_holes.json"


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
        v = struct.unpack('<9f', raw[b+12:b+48])
        a, c, d = vid(v[0:3]), vid(v[3:6]), vid(v[6:9])
        if a != c and c != d and a != d: F.append((a, c, d))
    P = [None] * len(V)
    for k, i in V.items(): P[i] = k
    return P, F


def normal(f, P):
    a, b, c = P[f[0]], P[f[1]], P[f[2]]
    u = [b[i]-a[i] for i in range(3)]; v = [c[i]-a[i] for i in range(3)]
    nx = u[1]*v[2]-u[2]*v[1]; ny = u[2]*v[0]-u[0]*v[2]; nz = u[0]*v[1]-u[1]*v[0]
    l = math.sqrt(nx*nx+ny*ny+nz*nz) or 1
    return (nx/l, ny/l, nz/l)


def find_circles(P, F):
    FN = [normal(f, P) for f in F]
    edges = collections.defaultdict(list)
    for fi, f in enumerate(F):
        for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            edges[(min(e), max(e))].append(fi)
    sharp = []
    for e, fs in edges.items():
        if len(fs) != 2: continue
        dot = max(-1, min(1, sum(a*b for a, b in zip(FN[fs[0]], FN[fs[1]]))))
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
        cx = sum(p[0] for p in pts)/len(pts)
        cy = sum(p[1] for p in pts)/len(pts)
        cz = sum(p[2] for p in pts)/len(pts)
        rs = [math.dist(p, (cx, cy, cz)) for p in pts]
        r = sum(rs)/len(rs)
        if r < 1.0 or r > 60: continue
        dev = max(abs(x-r) for x in rs)/max(r, 0.1)
        if dev > 0.10: continue
        # 轴向 = 环点坐标跨度最小的那个轴（圆所在平面的法向）
        spans = [max(p[j] for p in pts)-min(p[j] for p in pts) for j in range(3)]
        axis = 'XYZ'[min(range(3), key=lambda k: spans[k])]
        res.append({"r": round(r, 2), "c": [round(cx, 2), round(cy, 2), round(cz, 2)],
                    "axis": axis, "n": len(pts), "dev": round(dev, 3),
                    "span": [round(s, 2) for s in spans]})
    res.sort(key=lambda d: (d['axis'], d['r'], d['c'][0], d['c'][1], d['c'][2]))
    return res


result = {}
for name in PARTS:
    path = os.path.join(BASE, name + '.STL')
    P, F = load_stl(path)
    xs = [p[0] for p in P]; ys = [p[1] for p in P]; zs = [p[2] for p in P]
    mn = [min(xs), min(ys), min(zs)]; mx = [max(xs), max(ys), max(zs)]
    cs = find_circles(P, F)
    # 半径统计：只保留出现次数 >=1 的，按半径聚合
    groups = collections.defaultdict(list)
    for c in cs:
        groups[c['r']].append(c)
    print("\n=== %s ===  %.0f KB  顶点 %d  面 %d" % (name, os.path.getsize(path)/1024, len(P), len(F)))
    print("  包围盒 X %.2f..%.2f (%.2f)  Y %.2f..%.2f (%.2f)  Z %.2f..%.2f (%.2f)" %
          (mn[0], mx[0], mx[0]-mn[0], mn[1], mx[1], mx[1]-mn[1], mn[2], mx[2], mx[2]-mn[2]))
    print("  圆 %d 个：" % len(cs))
    for r in sorted(groups):
        items = groups[r]
        ax = collections.Counter(i['axis'] for i in items)
        print("    r=%5.2f  x%-3d  %s" % (r, len(items), dict(ax)))
        for i in items[:14]:
            print("        %s  (%.2f, %.2f, %.2f)" % (i['axis'], i['c'][0], i['c'][1], i['c'][2]))
        if len(items) > 14: print("        ...")
    result[name] = {"bbox": [mn, mx], "nv": len(P), "nf": len(F), "circles": cs}

json.dump(result, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print("\nwritten", OUT)

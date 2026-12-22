# -*- coding: utf-8 -*-
"""从车架 STL 里找出侧板上的圆柱孔（轮轴孔），拟合圆心与半径"""
import struct, math, collections

SRC = r"C:\Users\田泽林\Desktop\车架.STL"
raw = open(SRC, 'rb').read()
n = struct.unpack('<I', raw[80:84])[0]

tris = []
off = 84
for i in range(n):
    b = off + i * 50
    nx, ny, nz = struct.unpack('<3f', raw[b:b+12])
    v = struct.unpack('<9f', raw[b+12:b+48])
    p0 = v[0:3]; p1 = v[3:6]; p2 = v[6:9]
    tris.append(((nx,ny,nz), p0, p1, p2))

xs = [p[k] for t in tris for p in t[1:] for k in [0]]
ys = [p[1] for t in tris for p in t[1:]]
zs = [p[2] for t in tris for p in t[1:]]
print("bbox X %.2f..%.2f  Y %.2f..%.2f  Z %.2f..%.2f" % (min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)))
print("size  %.2f x %.2f x %.2f" % (max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs)))
print("tris", len(tris))

# 侧板平面上的孔：圆柱面法线垂直于 X 轴，且三个顶点 X 相同
groups = collections.defaultdict(list)   # x_round -> list of (cy,cz, ny,nz)
for (nx,ny,nz), p0,p1,p2 in tris:
    if abs(nx) > 0.15:      # 圆柱壁法线必须几乎不含 X 分量
        continue
    x0,x1,x2 = p0[0], p1[0], p2[0]
    if max(x0,x1,x2) - min(x0,x1,x2) > 0.25:   # 三个点要共面（同一 X）
        continue
    xr = round((x0+x1+x2)/3.0, 1)
    cy = (p0[1]+p1[1]+p2[1])/3.0
    cz = (p0[2]+p1[2]+p2[2])/3.0
    ln = math.hypot(ny,nz)
    if ln < 0.5: continue
    groups[xr].append((cy,cz, ny/ln, nz/ln))

print("\n候选 X 层（圆柱面法向 ≈ 垂直于X）：")
for xr in sorted(groups):
    g = groups[xr]
    if len(g) < 12: continue
    print("  X=%7.1f  面数=%d" % (xr, len(g)))

# RANSAC 圆拟合：法线方向指向圆心
def fit_circles(pts, tol=0.6):
    """pts: [(cy,cz,ny,nz)] 返回 [(center_y,center_z,r,n_inliers)]"""
    found = []
    remaining = list(pts)
    for _ in range(12):
        if len(remaining) < 10: break
        best = None
        # 用两点的法线求交： c = p + t*n
        sig = remaining[:]
        cand = collections.Counter()
        for i in range(len(sig)):
            py,pz,ny,nz = sig[i]
            for j in range(i+1, len(sig)):
                qy,qz,my,mz = sig[j]
                # 解 p + t n = q + s m
                det = (-ny)*(mz) - (-nz)*(my)
                if abs(det) < 1e-4: continue
                dy, dz = qy-py, qz-pz
                t = (dy*mz - dz*my) / det
                cy_, cz_ = py + t*ny, pz + t*nz
                cand[(round(cy_/1.0), round(cz_/1.0))] += 1
        if not cand: break
        ckey, _ = cand.most_common(1)[0]
        cy0, cz0 = ckey
        # 用全部点精化
        for _ in range(6):
            # 点到圆心距离 ~ 半径；用最小二乘更新中心
            res = [(c[0]-cy0, c[1]-cz0) for c in [(p[0],p[1]) for p in remaining]]
            rs = [math.hypot(a,b) for a,b in res]
            if not rs: break
            r0 = sorted(rs)[len(rs)//2]
            # 只取半径接近的点
            sel = [(p,) for p,rr in zip(remaining, rs) if abs(rr - r0) < tol*3]
            if len(sel) < 8: break
            sy = sum(p[0][0] for p in sel)/len(sel)
            sz = sum(p[0][1] for p in sel)/len(sel)
            if abs(sy-cy0)<1e-3 and abs(sz-cz0)<1e-3:
                break
            cy0, cz0 = sy, sz
        inl = [(i,p) for i,p in enumerate(remaining)
               if abs(math.hypot(p[0]-cy0, p[1]-cz0) - r0) < tol]
        if len(inl) >= 10 and r0 > 3:
            found.append((cy0, cz0, r0, len(inl)))
            keep = [p for i,p in enumerate(remaining) if i not in set(k for k,_ in inl)]
            if len(keep) == len(remaining): break
            remaining = keep
        else:
            break
    return found

for xr in sorted(groups):
    g = groups[xr]
    if len(g) < 20: continue
    res = fit_circles(g)
    if not res: continue
    print("\nX = %.1f  找到圆：" % xr)
    for cy, cz, r, k in res:
        print("   圆心 (Y=%.2f, Z=%.2f)  半径 %.2f  (直径 %.2f)  内点 %d" % (cy, cz, r, r*2, k))

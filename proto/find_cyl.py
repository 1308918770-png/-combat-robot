# -*- coding: utf-8 -*-
"""通用圆柱面检测：对每个轴向，统计所有柱壁法线反推出的轴线中心（霍夫投票）"""
import struct, math, collections
SRC = r"C:\Users\田泽林\Desktop\车架.STL"
raw = open(SRC,'rb').read()
n = struct.unpack('<I', raw[80:84])[0]
tris=[]
for i in range(n):
    b = 84 + i*50
    nx,ny,nz = struct.unpack('<3f', raw[b:b+12])
    v = struct.unpack('<9f', raw[b+12:b+48])
    p = [v[0:3], v[3:6], v[6:9]]
    c = [(p[0][k]+p[1][k]+p[2][k])/3.0 for k in range(3)]
    ln = math.sqrt(nx*nx+ny*ny+nz*nz) or 1
    # 用顶点法线（STL 面法线）判断
    tris.append(((nx/ln,ny/ln,nz/ln), p, c))

def detect(axis, min_votes=10):
    o = [i for i in range(3) if i != axis]
    A,B = o
    pts=[]
    for nrm,p,c in tris:
        if abs(nrm[axis]) > 0.10: continue
        nxo, nyo = nrm[A], nrm[B]
        l = math.hypot(nxo,nyo)
        if l < 0.6: continue
        pts.append((c[A], c[B], nxo/l, nyo/l))
    votes = collections.Counter()
    for i in range(len(pts)):
        for j in range(i+1, min(i+120, len(pts))):
            ay,az,any_,anz = pts[i]; by,bz,bny,bnz = pts[j]
            det = (-any_)*(bnz) - (-anz)*(bny)
            if abs(det) < 1e-3: continue
            dy, dz = by-ay, bz-az
            t = (dy*bnz - dz*bny)/det
            cy_, cz_ = ay + t*any_, az + t*anz
            votes[(round(cy_*2)/2, round(cz_*2)/2)] += 1
    out=[]
    for (cy_,cz_),v in votes.most_common(40):
        if v < min_votes: break
        # 收集半径接近的壁面
        rs = [math.hypot(p[A]-cy_, p[B]-cz_) for p in pts]
        if not rs: continue
        hist = collections.Counter(round(r*2)/2 for r in rs)
        r0, cnt = hist.most_common(1)[0]
        if r0 < 1.2: continue
        # 检查这些点法线是否真的指向/背离中心
        good = 0
        for py,pz,ny_,nz_ in pts:
            dy,dz = py-cy_, pz-cz_
            d = math.hypot(dy,dz)
            if d < 1e-6: continue
            dot = (dy*ny_ + dz*nz_)/d
            if abs(dot) > 0.85 and abs(d-r0) < 0.8: good += 1
        if good >= min_votes:
            out.append((cy_, cz_, r0, good, v))
    # 去重
    res=[]
    for cy_,cz_,r0,good,v in out:
        if any(abs(cy_-a)<2 and abs(cz_-b)<2 for a,b,_,_,_ in res): continue
        res.append((cy_,cz_,r0,good,v))
    return res

for axis,name in ((2,'Z(侧板轮轴孔)'),(1,'Y(竖直孔)'),(0,'X(端面孔)')):
    o = [i for i in range(3) if i!=axis]
    print("\n===== 轴向 %s =====" % name)
    r = detect(axis)
    for cy_,cz_,r0,good,v in r[:10]:
        print("  中心 %s=%.1f  %s=%.1f   半径 %.1f (直径 %.1f)  壁面 %d 票 %d"
              % ('XYZ'[o[0]],cy_,'XYZ'[o[1]],cz_,r0,r0*2,good,v))

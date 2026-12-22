# -*- coding: utf-8 -*-
"""找轴向为 Z 的圆柱孔（轮轴孔），并输出每个孔的位置"""
import struct, math, collections
SRC = r"C:\Users\田泽林\Desktop\车架.STL"
raw = open(SRC,'rb').read()
n = struct.unpack('<I', raw[80:84])[0]
tris=[]
for i in range(n):
    b = 84 + i*50
    nx,ny,nz = struct.unpack('<3f', raw[b:b+12])
    v = struct.unpack('<9f', raw[b+12:b+48])
    tris.append(((nx,ny,nz), v[0:3], v[3:6], v[6:9]))

for axis in (0,1,2):
    name = 'XYZ'[axis]
    others = [i for i in range(3) if i!=axis]
    groups = collections.defaultdict(list)
    for nrm,p0,p1,p2 in tris:
        ln = math.sqrt(sum(c*c for c in nrm)) or 1
        if abs(nrm[axis])/ln > 0.12: continue        # 柱壁法线⊥轴
        vals = [p[axis] for p in (p0,p1,p2)]
        if max(vals)-min(vals) > 0.3: continue        # 三点同层
        a = (p0[others[0]]+p1[others[0]]+p2[others[0]])/3
        b_ = (p0[others[1]]+p1[others[1]]+p2[others[1]])/3
        groups[round(sum(vals)/3,1)].append((a,b_))
    big = {k:v for k,v in groups.items() if len(v)>=8}
    if big:
        print("== 轴 %s 的候选柱面层 ==" % name)
        for k in sorted(big):
            print("    %s=%7.2f  面数 %d" % (name,k,len(big[k])))
        print()

# 直接看 4 个耳板区域：Z 两端
def region(zmin,zmax):
    pts=[]
    for nrm,p0,p1,p2 in tris:
        for p in (p0,p1,p2):
            if zmin <= p[2] <= zmax: pts.append(p)
    if not pts: return None
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts))
print("Z[0,18] 区域范围 X/Y:", region(0,18))
print("Z[166,184] 区域范围 X/Y:", region(166,184))

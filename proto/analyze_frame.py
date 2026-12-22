# -*- coding: utf-8 -*-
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

# 法线直方图（量化到 0.2 网格）
h = collections.Counter()
for nrm,_,_,_ in tris:
    ln = math.sqrt(sum(c*c for c in nrm)) or 1
    k = tuple(round(c/ln*2)/2 for c in nrm)
    h[k]+=1
print("== 法线分布 top20 ==")
for k,c in h.most_common(20):
    print("  %-22s %d" % (str(k), c))

# 轴向平面统计：分别看 X/Y/Z 常数的平面
for axis,idx in (('X',0),('Y',1),('Z',2)):
    planes = collections.Counter()
    for nrm,p0,p1,p2 in tris:
        ln = math.sqrt(sum(c*c for c in nrm)) or 1
        if abs(nrm[idx])/ln < 0.95: continue
        vals = [p[idx] for p in (p0,p1,p2)]
        if max(vals)-min(vals) > 0.3: continue
        planes[round(sum(vals)/3,1)] += 1
    print("\n== 垂直于 %s 的平面（面数>30）==" % axis)
    for v,c in sorted(planes.items()):
        if c>30: print("   %s = %7.2f   %d 面" % (axis, v, c))

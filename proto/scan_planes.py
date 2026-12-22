# -*- coding: utf-8 -*-
"""扫描指定平面上的开孔（可指定法线轴与面坐标）"""
import struct, math
from collections import deque
SRC = r"C:\Users\田泽林\Desktop\车架.STL"
raw = open(SRC,'rb').read()
n = struct.unpack('<I', raw[80:84])[0]
tris=[]
for i in range(n):
    b = 84 + i*50
    nr = struct.unpack('<3f', raw[b:b+12])
    v = struct.unpack('<9f', raw[b+12:b+48])
    tris.append((nr, v[0:3], v[3:6], v[6:9]))

def scan(axis, val, tol=0.8, step=0.5):
    o=[i for i in range(3) if i!=axis]; A,B=o
    faces=[]
    for nrm,p0,p1,p2 in tris:
        ln=math.sqrt(sum(c*c for c in nrm)) or 1
        if abs(nrm[axis])/ln < 0.9: continue
        if max(abs(p[axis]-val) for p in (p0,p1,p2))>tol: continue
        faces.append((p0,p1,p2))
    if not faces: 
        print("  %s=%.1f 无面" % ('XYZ'[axis],val)); return
    a0=min(p[A] for f in faces for p in f); a1=max(p[A] for f in faces for p in f)
    b0=min(p[B] for f in faces for p in f); b1=max(p[B] for f in faces for p in f)
    print("  %s=%.1f  面 %d  %s %.1f..%.1f  %s %.1f..%.1f" % ('XYZ'[axis],val,len(faces),'XYZ'[A],a0,a1,'XYZ'[B],b0,b1))
    W=int((a1-a0)/step)+1; H=int((b1-b0)/step)+1
    g=[[0]*W for _ in range(H)]
    def ins(px,py,a,b,c):
        d1=(px-b[0])*(a[1]-b[1])-(a[0]-b[0])*(py-b[1])
        d2=(px-c[0])*(b[1]-c[1])-(b[0]-c[0])*(py-c[1])
        d3=(px-a[0])*(c[1]-a[1])-(c[0]-a[0])*(py-a[1])
        return not(((d1<0)or(d2<0)or(d3<0)) and ((d1>0)or(d2>0)or(d3>0)))
    for p0,p1,p2 in faces:
        a=[p[A] for p in (p0,p1,p2)]; b=[p[B] for p in (p0,p1,p2)]
        i0=int((min(a)-a0)/step); i1=int((max(a)-a0)/step)
        j0=int((min(b)-b0)/step); j1=int((max(b)-b0)/step)
        for j in range(max(0,j0),min(H,j1+1)):
            py=b0+j*step
            for i in range(max(0,i0),min(W,i1+1)):
                if g[j][i]: continue
                if ins(a0+i*step,py,(p0[A],p0[B]),(p1[A],p1[B]),(p2[A],p2[B])): g[j][i]=1
    seen=[[0]*W for _ in range(H)]; holes=[]
    for j in range(H):
        for i in range(W):
            if g[j][i] or seen[j][i]: continue
            q=deque([(i,j)]); seen[j][i]=1; comp=[]; edge=False
            while q:
                ci,cj=q.popleft(); comp.append((ci,cj))
                if ci in (0,W-1) or cj in (0,H-1): edge=True
                for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
                    ni,nj=ci+di,cj+dj
                    if 0<=ni<W and 0<=nj<H and not g[nj][ni] and not seen[nj][ni]:
                        seen[nj][ni]=1; q.append((ni,nj))
            if not edge and len(comp)>10:
                cx=sum(a0+c[0]*step for c in comp)/len(comp)
                cy=sum(b0+c[1]*step for c in comp)/len(comp)
                wa=(max(c[0] for c in comp)-min(c[0] for c in comp))*step
                hb=(max(c[1] for c in comp)-min(c[1] for c in comp))*step
                holes.append((cx,cy,wa,hb,len(comp)*step*step))
    holes.sort(key=lambda h:-h[4])
    for cx,cy,wa,hb,ar in holes[:8]:
        ratio = max(wa,hb)/max(0.1,min(wa,hb))
        print("    孔 中心(%s=%.1f, %s=%.1f)  %.1fx%.1f  面积%.1f  %s" %
              ('XYZ'[A],cx,'XYZ'[B],cy,wa,hb,ar,'圆' if ratio<1.25 else '槽/方'))

print("== 端板 X=0 / X=212 ==")
scan(0, 0.0); scan(0, 212.0)
print("== 侧板 Z=183.6 ==")
scan(2, 183.6)
print("== 侧板 Z=0 ==")
scan(2, 0.0)
print("== 水平面 Y=0 / Y=30 ==")
scan(1, 0.0); scan(1, 30.0)

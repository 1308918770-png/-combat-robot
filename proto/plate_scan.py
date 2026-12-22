# -*- coding: utf-8 -*-
"""在侧板外表面做二维占位栅格，找出版面上的空洞（孔/槽）及其中心"""
import struct, math
SRC = r"C:\Users\田泽林\Desktop\车架.STL"
raw = open(SRC,'rb').read()
n = struct.unpack('<I', raw[80:84])[0]
tris=[]
for i in range(n):
    b = 84 + i*50
    nx,ny,nz = struct.unpack('<3f', raw[b:b+12])
    v = struct.unpack('<9f', raw[b+12:b+48])
    tris.append(((nx,ny,nz), v[0:3], v[3:6], v[6:9]))

def plate_scan(zc, tol=0.6, step=0.5):
    """zc: 板面 Z 坐标"""
    faces=[]
    for nrm,p0,p1,p2 in tris:
        ln = math.sqrt(sum(c*c for c in nrm)) or 1
        if abs(nrm[2])/ln < 0.9: continue
        if max(abs(p[2]-zc) for p in (p0,p1,p2)) > tol: continue
        faces.append((p0,p1,p2))
    xs = [p[0] for f in faces for p in f]; ys=[p[1] for f in faces for p in f]
    print(" Z=%.2f 板面片数 %d  范围 X %.1f..%.1f Y %.1f..%.1f" % (zc,len(faces),min(xs),max(xs),min(ys),max(ys)))
    x0,x1 = min(xs),max(xs); y0,y1=min(ys),max(ys)
    W = int((x1-x0)/step)+1; H=int((y1-y0)/step)+1
    grid=[[0]*W for _ in range(H)]
    def inside(px,py,a,b,c):
        d1=(px-b[0])*(a[1]-b[1])-(a[0]-b[0])*(py-b[1])
        d2=(px-c[0])*(b[1]-c[1])-(b[0]-c[0])*(py-c[1])
        d3=(px-a[0])*(c[1]-a[1])-(c[0]-a[0])*(py-a[1])
        neg = (d1<0) or (d2<0) or (d3<0); pos=(d1>0) or (d2>0) or (d3>0)
        return not (neg and pos)
    for a,b,c in faces:
        ax,ay=a[0],a[1]; bx,by=b[0],b[1]; cx_,cy_=c[0],c[1]
        i0=int((min(ax,bx,cx_)-x0)/step); i1=int((max(ax,bx,cx_)-x0)/step)
        j0=int((min(ay,by,cy_)-y0)/step); j1=int((max(ay,by,cy_)-y0)/step)
        for j in range(max(0,j0),min(H,j1+1)):
            py=y0+j*step
            for i in range(max(0,i0),min(W,i1+1)):
                if grid[j][i]: continue
                px=x0+i*step
                if inside(px,py,a,b,c): grid[j][i]=1
    # 洪水填充找内部空洞（不与边界连通）
    seen=[[0]*W for _ in range(H)]
    holes=[]
    from collections import deque
    for j in range(H):
        for i in range(W):
            if grid[j][i] or seen[j][i]: continue
            q=deque([(i,j)]); seen[j][i]=1; comp=[]
            edge=False
            while q:
                ci,cj=q.popleft(); comp.append((ci,cj))
                if ci in (0,W-1) or cj in (0,H-1): edge=True
                for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
                    ni,nj=ci+di,cj+dj
                    if 0<=ni<W and 0<=nj<H and not grid[nj][ni] and not seen[nj][ni]:
                        seen[nj][ni]=1; q.append((ni,nj))
            if not edge and len(comp)>12:
                cx_=sum(x0+c[0]*step for c in comp)/len(comp)
                cy_=sum(y0+c[1]*step for c in comp)/len(comp)
                ax_=(min(c[0] for c in comp)*step+x0); bx_=(max(c[0] for c in comp)*step+x0)
                ay_=(min(c[1] for c in comp)*step+y0); by_=(max(c[1] for c in comp)*step+y0)
                holes.append((cx_,cy_,bx_-ax_,by_-ay_,len(comp)*step*step))
    holes.sort(key=lambda h:-h[4])
    print("   内部空洞 %d 个:" % len(holes))
    for cx_,cy_,w,h,ar in holes[:12]:
        print("     中心 X=%6.1f Y=%5.1f   尺寸 %.1f x %.1f  面积 %.1f mm2" % (cx_,cy_,w,h,ar))
    return holes

plate_scan(0.0)
plate_scan(183.6)

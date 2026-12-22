# -*- coding: utf-8 -*-
"""在 X=212 端板平面上打印 ASCII 占位图（Y-Z），直接看清孔位"""
import struct, math
SRC = r"C:\Users\田泽林\Desktop\车架.STL"
raw=open(SRC,'rb').read(); n=struct.unpack('<I',raw[80:84])[0]
tris=[]
for i in range(n):
    b=84+i*50
    nr=struct.unpack('<3f', raw[b:b+12])
    v=struct.unpack('<9f', raw[b+12:b+48])
    tris.append((nr,v[0:3],v[3:6],v[6:9]))

def ins(px,py,a,b,c):
    d1=(px-b[0])*(a[1]-b[1])-(a[0]-b[0])*(py-b[1])
    d2=(px-c[0])*(b[1]-c[1])-(b[0]-c[0])*(py-c[1])
    d3=(px-a[0])*(c[1]-a[1])-(c[0]-a[0])*(py-a[1])
    return not(((d1<0)or(d2<0)or(d3<0)) and ((d1>0)or(d2>0)or(d3>0)))

def show(val, tol, step, title):
    faces=[t for t in tris if max(abs(p[0]-val) for p in t[1:])<=tol]
    print("\n%s  X=%.1f(±%.1f)  面片 %d" % (title,val,tol,len(faces)))
    zs=[p[2] for t in faces for p in t[1:]]; ys=[p[1] for t in faces for p in t[1:]]
    print("  Z %.1f..%.1f   Y %.1f..%.1f" % (min(zs),max(zs),min(ys),max(ys)))
    W=int((max(zs)-min(zs))/step)+1; H=int((max(ys)-min(ys))/step)+1
    g=[[' ']*W for _ in range(H)]
    for _,p0,p1,p2 in faces:
        a=[p[2] for p in (p0,p1,p2)]; b=[p[1] for p in (p0,p1,p2)]
        i0=int((min(a)-min(zs))/step); i1=int((max(a)-min(zs))/step)
        j0=int((min(b)-min(ys))/step); j1=int((max(b)-min(ys))/step)
        for j in range(max(0,j0),min(H,j1+1)):
            for i in range(max(0,i0),min(W,i1+1)):
                if g[j][i]=='#': continue
                if ins(min(zs)+i*step, min(ys)+j*step,
                      (p0[2],p0[1]),(p1[2],p1[1]),(p2[2],p2[1])): g[j][i]='#'
    print("   Z→  " + "".join('%-10d'%int(min(zs)+i*step) if i%10==0 else ' ' for i in range(W)))
    for j in range(H-1,-1,-1):
        print("Y=%5.1f |%s|" % (min(ys)+j*step, ''.join(g[j])))

show(212.0, 1.2, 2.0, "== 端板外侧 X=212 ==")
show(0.0,   1.2, 2.0, "== 端板外侧 X=0 ==")

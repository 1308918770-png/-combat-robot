# -*- coding: utf-8 -*-
"""三视图 ASCII 占位图，搞清车架到底是什么形状"""
import struct, math
SRC = r"C:\Users\田泽林\Desktop\车架.STL"
raw = open(SRC,'rb').read()
n = struct.unpack('<I', raw[80:84])[0]
tris=[]
for i in range(n):
    b = 84 + i*50
    v = struct.unpack('<9f', raw[b+12:b+48])
    tris.append((v[0:3], v[3:6], v[6:9]))

def inside(px,py,a,b,c):
    d1=(px-b[0])*(a[1]-b[1])-(a[0]-b[0])*(py-b[1])
    d2=(px-c[0])*(b[1]-c[1])-(b[0]-c[0])*(py-c[1])
    d3=(px-a[0])*(c[1]-a[1])-(c[0]-a[0])*(py-a[1])
    neg=(d1<0) or (d2<0) or (d3<0); pos=(d1>0) or (d2>0) or (d3>0)
    return not (neg and pos)

def proj(ax,ay,label,W=84,H=34):
    A=[p[ax] for t in tris for p in t]; B=[p[ay] for t in tris for p in t]
    a0,a1=min(A),max(A); b0,b1=min(B),max(B)
    g=[[' ']*W for _ in range(H)]
    for t in tris:
        a=[p[ax] for p in t]; b=[p[ay] for p in t]
        i0=int((min(a)-a0)/(a1-a0)*(W-1)); i1=int((max(a)-a0)/(a1-a0)*(W-1))
        j0=int((min(b)-b0)/(b1-b0)*(H-1)); j1=int((max(b)-b0)/(b1-b0)*(H-1))
        for j in range(max(0,j0),min(H,j1+1)):
            for i in range(max(0,i0),min(W,i1+1)):
                pa=a0+i/(W-1)*(a1-a0); pb=b0+j/(H-1)*(b1-b0)
                if inside(pa,pb,(t[0][ax],t[0][ay]),(t[1][ax],t[1][ay]),(t[2][ax],t[2][ay])):
                    g[j][i]='#'
    print("\n---- %s  横=%s(%.0f..%.0f)  纵=%s(%.0f..%.0f) ----" % (label,'XYZ'[ax],a0,a1,'XYZ'[ay],b0,b1))
    for row in g: print(''.join(row))

proj(0,2,"俯视 X-Z")
proj(2,1,"侧视 Z-Y")
proj(0,1,"正视 X-Y")

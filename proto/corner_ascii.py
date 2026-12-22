# -*- coding: utf-8 -*-
"""放大看一个角（X<50, Z<40）的局部几何：三向 ASCII"""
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

box = dict(x=(0,50), y=(0,35), z=(0,40))
def proj(ax,ay,step=1.0):
    A=ax; B=ay
    sub=[]
    for nr,p0,p1,p2 in tris:
        ok=True
        for p in (p0,p1,p2):
            for k,(lo,hi) in enumerate([box['x'],box['y'],box['z']]):
                if not (lo-0.01 <= p[k] <= hi+0.01): ok=False; break
            if not ok: break
        if ok: sub.append((p0,p1,p2))
    print("\n-- 投影 %s-%s  局部面片 %d --" % ('XYZ'[A],'XYZ'[B],len(sub)))
    if not sub: return
    a0=min(p[A] for t in sub for p in t); a1=max(p[A] for t in sub for p in t)
    b0=min(p[B] for t in sub for p in t); b1=max(p[B] for t in sub for p in t)
    W=int((a1-a0)/step)+1; H=int((b1-b0)/step)+1
    g=[[' ']*W for _ in range(H)]
    for p0,p1,p2 in sub:
        for j in range(H):
            for i in range(W):
                if g[j][i]=='#': continue
                if ins(a0+i*step, b0+j*step, (p0[A],p0[B]),(p1[A],p1[B]),(p2[A],p2[B])):
                    g[j][i]='#'
    print("   %s→ %s" % ('XYZ'[A], ''.join(str(int(a0+i*step))[-1] if int(a0+i*step)%10==0 else ' ' for i in range(W))))
    for j in range(H-1,-1,-1):
        print("%3s=%5.1f |%s|" % ('XYZ'[B], b0+j*step, ''.join(g[j])))

proj(0,2,1.5)   # 俯视 X-Z
proj(0,1,1.0)   # 正视 X-Y
proj(2,1,1.0)   # 侧视 Z-Y

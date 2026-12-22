# -*- coding: utf-8 -*-
"""枚举模型里所有圆形棱边（孔口/凸台），给出圆心、半径、轴向"""
import struct, math, collections
SRC = r"C:\Users\田泽林\Desktop\车架.STL"
raw=open(SRC,'rb').read(); n=struct.unpack('<I',raw[80:84])[0]
V={}; F=[]
def vid(p):
    k=(round(p[0],3),round(p[1],3),round(p[2],3))
    if k not in V: V[k]=len(V)
    return V[k]
for i in range(n):
    b=84+i*50
    v=struct.unpack('<9f', raw[b+12:b+48])
    a=vid(v[0:3]); c=vid(v[3:6]); d=vid(v[6:9])
    if a!=c and c!=d and a!=d: F.append((a,c,d))
P=[None]*len(V)
for k,i in V.items(): P[i]=k
print("顶点 %d  面 %d" % (len(V),len(F)))

# 边 -> 相邻面法线
def normal(f):
    a,b,c=P[f[0]],P[f[1]],P[f[2]]
    u=[b[i]-a[i] for i in range(3)]; v=[c[i]-a[i] for i in range(3)]
    nx=u[1]*v[2]-u[2]*v[1]; ny=u[2]*v[0]-u[0]*v[2]; nz=u[0]*v[1]-u[1]*v[0]
    l=math.sqrt(nx*nx+ny*ny+nz*nz) or 1
    return (nx/l,ny/l,nz/l)
FN=[normal(f) for f in F]
edges=collections.defaultdict(list)
for fi,f in enumerate(F):
    for e in ((f[0],f[1]),(f[1],f[2]),(f[2],f[0])):
        edges[(min(e),max(e))].append(fi)

sharp=[]
for e,fs in edges.items():
    if len(fs)!=2: continue
    n1,n2=FN[fs[0]],FN[fs[1]]
    dot=max(-1,min(1,sum(a*b for a,b in zip(n1,n2))))
    if math.degrees(math.acos(dot))>22: sharp.append(e)
print("锐边 %d" % len(sharp))

# 连成环
adj=collections.defaultdict(set)
for a,b in sharp: adj[a].add(b); adj[b].add(a)
seen=set(); loops=[]
for a,b in sharp:
    if (a,b) in seen: continue
    loop=[a,b]; seen.add((a,b)); seen.add((b,a))
    prev,cur=a,b
    while True:
        nxts=[x for x in adj[cur] if x!=prev]
        if not nxts: break
        nxt=nxts[0]
        if nxt==loop[0]:
            loops.append(loop); break
        if (cur,nxt) in seen: break
        seen.add((cur,nxt)); seen.add((nxt,cur))
        loop.append(nxt); prev,cur=cur,nxt
        if len(loop)>400: break
print("闭合环 %d" % len(loops))

res=[]
for loop in loops:
    if len(loop)<8: continue
    pts=[P[i] for i in loop]
    cx=sum(p[0] for p in pts)/len(pts); cy=sum(p[1] for p in pts)/len(pts); cz=sum(p[2] for p in pts)/len(pts)
    rs=[math.dist(p,(cx,cy,cz)) for p in pts]
    r=sum(rs)/len(rs)
    if r<1.5 or r>45: continue
    dev=max(abs(x-r) for x in rs)/max(r,0.1)
    if dev>0.10: continue          # 不够圆
    # 轴向：平均法线方向（用环上相邻点叉积）
    nx=ny=nz=0
    for i in range(len(pts)):
        a=pts[i]; b=pts[(i+1)%len(pts)]
        u=[b[j]-a[j] for j in range(3)]; v=[a[j]-cx if j==0 else (a[j]-cy if j==1 else a[j]-cz) for j in range(3)]
        cxx=u[1]*v[2]-u[2]*v[1]; cyy=u[2]*v[0]-u[0]*v[2]; czz=u[0]*v[1]-u[1]*v[0]
        nx+=cxx; ny+=cyy; nz+=czz
    l=math.sqrt(nx*nx+ny*ny+nz*nz) or 1
    axis='XYZ'[max(range(3), key=lambda k: abs([nx,ny,nz][k]/l))]
    res.append((r,cx,cy,cz,axis,len(pts),dev))
res.sort()
print("\n半径  圆心(X,Y,Z)                      轴向 点数  形状偏差")
for r,cx,cy,cz,axis,k,dev in res:
    print(" %5.2f  (%7.2f,%6.2f,%7.2f)   %s  %3d  %.3f" % (r,cx,cy,cz,axis,k,dev))

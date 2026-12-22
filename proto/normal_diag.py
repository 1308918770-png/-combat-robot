# -*- coding: utf-8 -*-
"""诊断：用 STL 实体判断每个车架孔所在板的朝向，自动推导外法线。
完全数据驱动：孔开在板的哪一侧，法线就朝那一侧（零件往那一面的外侧伸）。"""
import struct, json, math
import numpy as np

def load_raw(name):
    raw = open(r"F:/格斗机器人装配台/stl/%s.STL" % name, 'rb').read()
    n = struct.unpack('<I', raw[80:84])[0]
    pts = []
    for i in range(n):
        b = 84 + i*50
        for k in range(3):
            pts.append(struct.unpack('<3f', raw[b+12+k*12:b+24+k*12]))
    return np.array(pts)

FR = load_raw('车架')
FT = np.array([FR[i:i+3] for i in range(0, len(FR), 3)])
XMIN = FR[:,0].min()
BUCK = 4.0
y0 = math.floor(FR[:,1].min()/BUCK)*BUCK
z0 = math.floor(FR[:,2].min()/BUCK)*BUCK
NY = int((FR[:,1].max()-y0)/BUCK)+2
NZ = int((FR[:,2].max()-z0)/BUCK)+2
buckets = [[] for _ in range(NY*NZ)]
for ti,T in enumerate(FT):
    jl=max(0,int((T[:,1].min()-y0)/BUCK)); jh=min(NY-1,int((T[:,1].max()-y0)/BUCK))
    kl=max(0,int((T[:,2].min()-z0)/BUCK)); kh=min(NZ-1,int((T[:,2].max()-z0)/BUCK))
    for j in range(jl,jh+1):
        for k in range(kl,kh+1): buckets[j*NZ+k].append(ti)

def _cross(T, y, z):
    a,b,c=T; e1=b-a; e2=c-a
    P=np.array([0.0,-e2[2],e2[1]]); det=e1.dot(P)
    if abs(det)<1e-9: return []
    O=np.array([XMIN-50.0,y,z]); Tv=O-a
    u=Tv.dot(P)/det
    if u<-1e-7 or u>1+1e-7: return []
    Q=np.cross(Tv,e1); v=Q[0]/det
    if v<-1e-7 or u+v>1+1e-7: return []
    t=e2.dot(Q)/det
    return [O[0]+t]

def solid(p):
    x,y,z=p
    j=int((y-y0)/BUCK); k=int((z-z0)/BUCK)
    if j<0 or j>=NY or k<0 or k>=NZ: return False
    xs=[]
    for ti in buckets[j*NZ+k]: xs+=_cross(FT[ti],y,z)
    xs.sort(); uniq=[]
    for v in xs:
        if not uniq or abs(v-uniq[-1])>1e-3: uniq.append(v)
    right=[v for v in uniq if v>x-1e-5]
    return len(right)%2==1 if right else False

R2S={2.5:'M5',1.0:'M2',2.0:'M4',1.5:'M3',1.49:'M3',5.0:'M10'}
def sp(r):
    for rr,s in R2S.items():
        if abs(r-rr)<0.05: return s
    return None

HD=json.load(open('parts_holes.json',encoding='utf-8'))
CX,CZ,Y0=106.0,91.85,4.0

def face_normal(x, y, z, r):
    """返回外法线 ±1：实体在+X侧→-1，实体在-X侧→+1。"""
    dr = r + 1.5          # 采样点离开孔口，落在板实体上
    delta = 1.5           # 沿X探测深度
    samples=[(y+dr,z),(y-dr,z),(y,z+dr),(y,z-dr),
             (y+dr*.7,z+dr*.7),(y+dr*.7,z-dr*.7),(y-dr*.7,z+dr*.7),(y-dr*.7,z-dr*.7)]
    left=right=0
    for ys,zs in samples:
        if solid((x-delta,ys,zs)): left+=1
        if solid((x+delta,ys,zs)): right+=1
    if right>left: return -1, left, right
    if left>right: return 1, left, right
    return 0, left, right

print('%-4s %8s %9s %6s %5s %5s  %s' % ('spec','原始X','场景x','n','L','R','判定'))
counts={}
for c in sorted(HD['车架']['circles'], key=lambda c:(str(sp(c['r'])),c['c'][0])):
    s=sp(c['r'])
    if not s: continue
    x,y,z=c['c']
    n,L,R=face_normal(x,y,z,c['r'])
    counts[(s,n)]=counts.get((s,n),0)+1
    print('%-4s %8.2f %9.2f %+6d %5d %5d  %s' % (s,x,x-CX,n,L,R,
          '实体在-X→法线+X(往车内)' if n==1 else ('实体在+X→法线-X(往车外)' if n==-1 else '无法判定')))
print()
print('汇总 spec->法线计数:')
for (s,n),cnt in sorted(counts.items()): print('  %-4s n=%+d : %d'%(s,n,cnt))

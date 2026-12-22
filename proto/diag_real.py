# -*- coding: utf-8 -*-
"""全程用原始 STL 坐标的自洽诊断：武器架装在红圈位置到底穿不穿。
不做任何中心化/二次平移，孔与三角面都在同一坐标系。"""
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

FR = load_raw('车架')          # 原始坐标三角面顶点
WP = load_raw('武器架')
print('车架原始 bbox X[%.1f,%.1f] Y[%.1f,%.1f] Z[%.1f,%.1f]' %
      (FR[:,0].min(),FR[:,0].max(),FR[:,1].min(),FR[:,1].max(),FR[:,2].min(),FR[:,2].max()))
print('武器架原始 bbox X[%.1f,%.1f] Y[%.1f,%.1f] Z[%.1f,%.1f]' %
      (WP[:,0].min(),WP[:,0].max(),WP[:,1].min(),WP[:,1].max(),WP[:,2].min(),WP[:,2].max()))

CTR = (FR.min(0)+FR.max(0))/2
print('车架中心(中心化平移量) =', np.round(CTR,2))

# ---- 车架实体射线桶（原始坐标）----
FT = np.array([FR[i:i+3] for i in range(0,len(FR),3)])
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

def crosses(T, y, z):
    a,b,c = T
    e1=b-a; e2=c-a
    P=np.array([0.0,-e2[2],e2[1]]); det=e1.dot(P)
    if abs(det)<1e-9: return []
    O=np.array([FR[:,0].min()-50.0, y, z]); Tv=O-a
    u=Tv.dot(P)/det
    if u<-1e-7 or u>1+1e-7: return []
    Q=np.cross(Tv,e1); v=Q[0]/det
    if v<-1e-7 or u+v>1+1e-7: return []
    t=e2.dot(Q)/det
    return [O[0]+t]

def inside_depth(p):
    x,y,z=p
    j=int((y-y0)/BUCK); k=int((z-z0)/BUCK)
    if j<0 or j>=NY or k<0 or k>=NZ: return -1
    xs=[]
    for ti in buckets[j*NZ+k]: xs += crosses(FT[ti],y,z)
    xs.sort(); uniq=[]
    for v in xs:
        if not uniq or abs(v-uniq[-1])>1e-3: uniq.append(v)
    right=[v for v in uniq if v>x-1e-5]
    if not right: return -1
    if len(right)%2==1: return right[0]-x
    return -1

# 对称性与实心点自检
print('\n自检 对称点(原始坐标):')
for x in [60,70,80,90,106,122,132,142,152]:
    print('  x=%3d y=%.0f z=%.0f -> depth %6.2f'%(x,CTR[1],CTR[2]-50,inside_depth((x,CTR[1],CTR[2]-50))))
print('自检 中段扫描 y=%.1f z=%.1f:'%(CTR[1],CTR[2]-50))
runs=[]; inrun=False
for xi in range(int(FR[:,0].min()),int(FR[:,0].max())+1):
    d=inside_depth((float(xi),CTR[1],CTR[2]-50))
    if d>0.5 and not inrun: s=xi; inrun=True
    elif d<=0.5 and inrun: runs.append((s,xi)); inrun=False
if inrun: runs.append((s,int(FR[:,0].max())))
print('  实体X区间:', runs)

# ---- 武器架装配 ----
HD=json.load(open('parts_holes.json',encoding='utf-8'))
R2S={2.5:'M5',1.0:'M2',2.0:'M4',1.5:'M3',1.49:'M3',5.0:'M10'}
def sp(r):
    for rr,s in R2S.items():
        if abs(r-rr)<0.05: return s
    return None
# 车架 M3 座孔（原始坐标）
seats=[c['c'] for c in HD['车架']['circles'] if sp(c['r'])=='M3']
# 武器架孔（原始坐标），取第一个 M3 孔
wh=None
for c in HD['武器架']['circles']:
    if sp(c['r'])=='M3': wh=np.array(c['c']); break
print('\n武器架孔原始坐标 =', np.round(wh,2))
print('车架 M3 座孔原始坐标:')
for s in seats: print('  ', np.round(s,2))

WCTR=(WP.min(0)+WP.max(0))/2
wloc=WP-WCTR
hloc=wh-WCTR
print('武器架局部孔 =', np.round(hloc,2))
print('武器架局部 bbox X[%.1f,%.1f]'%(wloc[:,0].min(),wloc[:,0].max()))

def rotM(k,sx):
    a=k*math.pi/2
    return np.array([[sx,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]],float)

# 对每种座孔、每个贴合朝向（孔在左板贴右/贴左；右板贴左/贴右）、每档姿态
# 孔轴沿X，端面 X = xmin 或 xmax。装配时：孔心Y/Z对齐，端面X贴到座孔X±gap
GAP=0.6
print('\n=== 装配穿模测试（原始坐标，gap=0.6）===')
for seat in seats:
    sx0,sy0,sz0 = seat
    for side in (-1,1):      # side=+1: 零件在座孔 +X 侧；-1: 在 -X 侧
        faceX = sx0 + side*GAP
        for k in range(4):
            for sxs in (1,-1):
                M=rotM(k,sxs)
                axis=M@np.array([1,0,0.0])
                if abs(axis[0])<0.98: continue
                hp=M@np.array([0,hloc[1],hloc[2]])
                pos=np.array([faceX-axis[0]*(wloc[:,0].min() if axis[0]*side>0 else wloc[:,0].max()),
                              sy0-hp[1], sz0-hp[2]])
                # 采样侵入
                hit=0; deep=0
                for v in wloc[::120]:
                    d=inside_depth(pos+M@v)
                    if d>1.0: hit+=1; deep=max(deep,d)
                print('座孔X=%3.0f Y=%2.0f side=%+d k=%d sx=%+d 侵入=%3d 最深=%5.1f group=%s'%(
                    seat[0],seat[1],side,k,sxs,hit,deep,str(np.round(pos,1))))

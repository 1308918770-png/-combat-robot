# -*- coding: utf-8 -*-
"""验证方案：用射线奇偶法判断零件顶点是否落入车架实体内部（STL 封闭流形）。
全数据驱动，无规格规则。用车架三角面 + 空间网格加速。"""
import struct, json, math
import numpy as np

STL = r"F:/格斗机器人装配台/stl/车架.STL"
HD  = json.load(open(r"F:/格斗机器人装配台/proto/parts_holes.json",encoding="utf-8"))
CX, CZ, Y0 = 106.0, 91.85, 4.0

raw=open(STL,'rb').read(); n=struct.unpack('<I',raw[80:84])[0]
tris=[]
for i in range(n):
    b=84+i*50
    v=struct.unpack('<9f',raw[b+12:b+48])
    p=[(v[0],v[1],v[2]),(v[3],v[4],v[5]),(v[6],v[7],v[8])]
    P=[(q[0]-CX, q[1]+Y0, q[2]-CZ) for q in p]
    tris.append(np.array(P,dtype=float))

# 空间网格：按 Z 分桶（射线沿 +X，用 YZ 桶足够）；桶大小 4mm
BUCK=4.0
y0,y1=-2,48; z0,z1=-96,96
NY=int((y1-y0)/BUCK)+1; NZ=int((z1-z0)/BUCK)+1
buckets=[[] for _ in range(NY*NZ)]
for ti,T in enumerate(tris):
    ys=T[:,1]; zs=T[:,2]
    jlo=max(0,int((ys.min()-y0)/BUCK)); jhi=min(NY-1,int((ys.max()-y0)/BUCK))
    klo=max(0,int((zs.min()-z0)/BUCK)); khi=min(NZ-1,int((zs.max()-z0)/BUCK))
    for j in range(jlo,jhi+1):
        for k in range(klo,khi+1): buckets[j*NZ+k].append(ti)

def ray_hit_x(T, origin_y, origin_z):
    """射线 O=(-200,origin_y,origin_z) 沿 +X，用标准 Moller-Trumbore 求交点 X。"""
    a,b,c=T[0],T[1],T[2]
    e1=b-a; e2=c-a
    # D=(1,0,0); P = D x e2 = (0,-e2z,e2y)
    py_vec=np.array([0.0,-e2[2],e2[1]])
    det=e1.dot(py_vec)
    if abs(det)<1e-9: return None
    O=np.array([-200.0,origin_y,origin_z]); Tv=O-a
    u=Tv.dot(py_vec)/det
    if u<-1e-7 or u>1+1e-7: return None
    Q=np.cross(Tv,e1)
    v=Q[0]/det
    if v<-1e-7 or u+v>1+1e-7: return None
    t=e2.dot(Q)/det
    return O[0]+t

def inside(p):
    x,y,z=p
    j=int((y-y0)/BUCK); k=int((z-z0)/BUCK)
    if j<0 or j>=NY or k<0 or k>=NZ: return False
    xs=[]
    for ti in buckets[j*NZ+k]:
        hx=ray_hit_x(tris[ti],y,z)
        if hx is not None and hx<x: xs.append(hx)   # 只数点左侧的交点
    # 去重（同一条棱被两个三角形共享）
    xs.sort(); uniq=[]
    for v in xs:
        if not uniq or abs(v-uniq[-1])>1e-4: uniq.append(v)
    return len(uniq)%2==1

print("抽检内外判定：")
for name,p in [("轮孔外面",(80.6,20,-45)),("侧梁内",(76,20,-45)),("车架外",(95,20,-45)),
               ("中间板内",(25,20,-50)),("前端板内",(0,20,-70)),("前端板外",(0,20,-78)),
               ("底板内",(0,5,0))]:
    print("  %-8s %s -> inside=%s"%(name,p,inside(p)))

def part_vertices(name):
    path=r"F:/格斗机器人装配台/stl/%s.STL"%name
    rr=open(path,'rb').read(); nn=struct.unpack('<I',rr[80:84])[0]
    pts=[]
    for i in range(nn):
        b=84+i*50
        for k in range(3): pts.append(struct.unpack('<3f',rr[b+12+k*12:b+24+k*12]))
    xs=[p[0] for p in pts];ys=[p[1] for p in pts];zs=[p[2] for p in pts]
    c=[(min(xs)+max(xs))/2,(min(ys)+max(ys))/2,(min(zs)+max(zs))/2]
    return [(p[0]-c[0],p[1]-c[1],p[2]-c[2]) for p in pts]

PV={}
for nm in ['武器架','长叉子','轮子','侧挡']: PV[nm]=part_vertices(nm)

def rotM(rx,ry,rz):
    Rx=np.array([[1,0,0],[0,math.cos(rx),-math.sin(rx)],[0,math.sin(rx),math.cos(rx)]])
    Ry=np.array([[math.cos(ry),0,math.sin(ry)],[0,1,0],[-math.sin(ry),0,math.cos(ry)]])
    Rz=np.array([[math.cos(rz),-math.sin(rz),0],[math.sin(rz),math.cos(rz),0],[0,0,1]])
    return Rz@Ry@Rx

def evaluate(name,pos,M,step=7):
    vs=PV[name][::step]
    hit=0
    for v in vs:
        w=np.array(pos)+M@np.array(v)
        if inside(w): hit+=1
    return hit,len(vs)

print("\n武器架在左竖板座孔，绕X各档穿模顶点数（应选侵入=0的档）：")
h=[-2.5,-13.1,48.5]; Nx=-1; faceX=-30-0.6
for k in range(4):
    a=k*math.pi/2
    M=rotM(a,0,0)
    hp=M@np.array(h)
    # 阶段一：孔同心 Y/Z
    y=11-hp[1]; z=-69.11-hp[2]
    # 阶段二：贴面。axis.x=1 (绕X不改变X轴)，Nx=-1 -> axis.x*Nx<0 -> endX=xmax
    axisx=1; endX=2.5
    x=faceX-axisx*endX
    hit,tot=evaluate("武器架",(x,y,z),M)
    print("  rx=%3d° group=(%.1f,%.1f,%.1f) 侵入 %d/%d"%(k*90,x,y,z,hit,tot))

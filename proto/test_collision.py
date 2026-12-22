# -*- coding: utf-8 -*-
"""决定性验证：正确复现游戏的 autoPose + 两阶段装配，
用射线奇偶+侵入深度判定各姿态是否穿进车架实体。"""
import struct, json, math
import numpy as np

CX, CZ, Y0 = 106.0, 91.85, 4.0
def load(name):
    raw=open(r"F:/格斗机器人装配台/stl/%s.STL"%name,'rb').read(); n=struct.unpack('<I',raw[80:84])[0]
    pts=[]
    for i in range(n):
        b=84+i*50
        for k in range(3): pts.append(struct.unpack('<3f',raw[b+12+k*12:b+24+k*12]))
    xs=[p[0] for p in pts];ys=[p[1] for p in pts];zs=[p[2] for p in pts]
    c=np.array([(min(xs)+max(xs))/2,(min(ys)+max(ys))/2,(min(zs)+max(zs))/2])
    loc=[np.array(p)-c for p in pts]
    return loc,c

# ---- 车架实体（世界坐标）+ 射线桶 ----
frame,_=load("车架")
FT=[]
for i in range(0,len(frame),3):
    T=np.array([ [frame[i][0]-CX, frame[i][1]+Y0, frame[i][2]-CZ],
                 [frame[i+1][0]-CX,frame[i+1][1]+Y0,frame[i+1][2]-CZ],
                 [frame[i+2][0]-CX,frame[i+2][1]+Y0,frame[i+2][2]-CZ]])
    FT.append(T)
BUCK=4.0; y0,z0=-2,-96; NY,NZ=13,48
buckets=[[] for _ in range(NY*NZ)]
for ti,T in enumerate(FT):
    jl=max(0,int((T[:,1].min()-y0)/BUCK)); jh=min(NY-1,int((T[:,1].max()-y0)/BUCK))
    kl=max(0,int((T[:,2].min()-z0)/BUCK)); kh=min(NZ-1,int((T[:,2].max()-z0)/BUCK))
    for j in range(jl,jh+1):
        for k in range(kl,kh+1): buckets[j*NZ+k].append(ti)

def crosses(T,y,z,xmax):
    """射线沿+X，返回所有交点X（含三角形边界容差）"""
    a,b,c=T; e1=b-a; e2=c-a
    P=np.array([0.0,-e2[2],e2[1]]); det=e1.dot(P)
    if abs(det)<1e-9: return []
    O=np.array([-200.0,y,z]); Tv=O-a
    u=Tv.dot(P)/det
    if u<-1e-7 or u>1+1e-7: return []
    Q=np.cross(Tv,e1); v=Q[0]/det
    if v<-1e-7 or u+v>1+1e-7: return []
    t=e2.dot(Q)/det
    return [O[0]+t]

def inside_depth(p):
    """返回点在实体内的深度（到右侧出口面的距离），<=0 表示外部"""
    x,y,z=p
    j=int((y-y0)/BUCK); k=int((z-z0)/BUCK)
    if j<0 or j>=NY or k<0 or k>=NZ: return -1
    xs=[]
    for ti in buckets[j*NZ+k]:
        xs+=crosses(FT[ti],y,z,x)
    xs.sort(); uniq=[]
    for v in xs:
        if not uniq or abs(v-uniq[-1])>1e-4: uniq.append(v)
    # 点右侧交点数决定内外；深度=最近右侧交点-x
    right=[v for v in uniq if v>x-1e-6]
    if not right: return -1
    if len(right)%2==1: return right[0]-x   # 内部：到出口面距离
    return -1

def rotM(rx,ry,rz):
    Rx=np.array([[1,0,0],[0,math.cos(rx),-math.sin(rx)],[0,math.sin(rx),math.cos(rx)]])
    Ry=np.array([[math.cos(ry),0,math.sin(ry)],[0,1,0],[-math.sin(ry),0,math.cos(ry)]])
    Rz=np.array([[math.cos(rz),-math.sin(rz),0],[math.sin(rz),math.cos(rz),0],[0,0,1]])
    return Rz@Ry@Rx

# 武器架：孔局部[-2.5,-13.1,48.5]，座孔世界(-30,11,-69.11)，face=-30,Nx=-1
wp,_=load("武器架")
h=np.array([-2.5,-13.1,48.5]); xmin,xmax=-2.5,2.5
tpos=np.array([-30.0,11.0,-69.11]); Nx=-1; faceX=-30-0.6
print("武器架在座孔(-30,11,-69.11)，枚举孔轴平行X的档：")
print("档(rx,ry,rz)  group                 侵入点(深>1mm)  最深")
res=[]
for rx in range(4):
  for ry in (0,2):
    for rz in (0,2):
        a,b,c=rx*math.pi/2,ry*math.pi/2,rz*math.pi/2
        M=rotM(a,b,c)
        axis=M@np.array([1,0,0.0])
        if abs(axis[0])<0.98: continue
        hp=M@np.array([0,h[1],h[2]])   # 阶段一用(0,h1,h2)
        y=tpos[1]-hp[1]; z=tpos[2]-hp[2]
        endX = xmin if axis[0]*Nx>0 else xmax
        x = faceX-axis[0]*endX
        pos=np.array([x,y,z])
        hit=0; deepest=0
        for v in wp[::5]:
            w=pos+M@v
            d=inside_depth(w)
            if d>1.0: hit+=1; deepest=max(deepest,d)
        res.append((hit,deepest,(rx*90,ry*90,rz*90),tuple(np.round(pos,1))))
res.sort()
for hit,deep,ang,pos in res:
    print("  %-14s %-22s 侵入=%3d  最深=%.1f"%(str(ang),str(pos),hit,deep))
print("\n最少侵入档:",res[0][2],"侵入",res[0][0])

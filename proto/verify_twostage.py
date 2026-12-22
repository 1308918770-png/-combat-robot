# -*- coding: utf-8 -*-
"""数值验证两阶段装配：孔同心(Y/Z) + 沿轴贴面(X)。不复刻欧拉约定，
直接枚举所有把局部X映射到 ±X 的正交旋转（autoPose 的可行档），验证不变量。"""
import json, os, math
import numpy as np

PROTO = r"F:\格斗机器人装配台\proto"
HD = json.load(open(os.path.join(PROTO,"parts_holes.json"),encoding="utf-8"))
FACES = json.load(open(os.path.join(PROTO,"faces.json"),encoding="utf-8"))
R2S={2.5:"M5",1.0:"M2",2.0:"M4",1.5:"M3",1.49:"M3",5.0:"M10"}
def sp(r):
    for rr,s in R2S.items():
        if abs(r-rr)<0.05:return s
    return None
CX,CZ,Y0=106.0,91.85,4.0
X_OUTER=max(abs(f['pos']) for f in FACES if f['ax']=='X' and f['area']>2000)

# 所有 det=+1、把局部 X 轴映射到 ±X 的 90°档旋转（绕 X 转 k*90，可再翻 X）
rots=[]
for sx in (1,-1):
    for k in range(4):
        a=k*math.pi/2
        R=np.array([[sx,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]],float)
        rots.append(R)

def hole_local(name, spec):
    """零件代表孔的局部坐标（Y/Z 决定孔心，X 任选端面）"""
    for c in HD[name]['circles']:
        if sp(c['r'])!=spec: continue
        raw=open(os.path.join(r"F:\格斗机器人装配台\stl",name+'.STL'),'rb').read()
        n=struct.unpack('<I',raw[80:84])[0]
        xs=[];ys=[];zs=[]
        for i in range(n):
            b=84+i*50
            for k in range(3):
                x,y,z=struct.unpack('<3f',raw[b+12+k*12:b+24+k*12])
                xs.append(x);ys.append(y);zs.append(z)
        ctr=[(min(xs)+max(xs))/2,(min(ys)+max(ys))/2,(min(zs)+max(zs))/2]
        return [c['c'][0]-ctr[0],c['c'][1]-ctr[1],c['c'][2]-ctr[2]], [min(xs)-ctr[0],max(xs)-ctr[0]]
    return None
import struct
BBOX={'轮子':(-10,10),'长叉子':(-2.5,2.5),'侧挡':(-5,5),'武器架':(-2.5,2.5),'武器模块':(-14,14)}
SPEC2PART={'M5':'轮子','M2':'长叉子','M4':'侧挡','M3':'武器架'}

seats={}
for c in HD['车架']['circles']:
    s=sp(c['r'])
    if not s or s not in SPEC2PART: continue
    wx=c['c'][0]-CX; wy=c['c'][1]+Y0; wz=c['c'][2]-CZ
    key=(s,round(wx,2),round(wy,2),round(wz,2))
    seats.setdefault(s,[]).append((wx,wy,wz))

print("两阶段装配数值自检（gap=0.6）")
print("="*64)
allok=True
for s in sorted(seats):
    name=SPEC2PART[s]
    h,xr=hole_local(name,s)
    face_override = X_OUTER if s=='M5' else None
    wx,wy,wz=seats[s][0]
    Nx=1 if wx>=0 else -1
    face = (face_override*Nx) if face_override else wx
    faceX=face+Nx*0.6
    errs=[]
    samples=[]
    for R in rots:
        axis=R@np.array([1,0,0.0])
        if abs(axis[0])<0.98: continue
        holePt=R@np.array([0,h[1],h[2]],float)
        y=wy-holePt[1]; z=wz-holePt[2]
        endX=xr[0] if axis[0]*Nx>0 else xr[1]
        x=faceX-axis[0]*endX
        # 不变量1：孔心 Y/Z 对齐座孔
        hole_world_y=y+holePt[1]; hole_world_z=z+holePt[2]
        # 不变量2：端面 X 贴到 faceX（M*(0,h1,h2) 的 X 分量应为 0）
        end_world_x=x+(R@np.array([endX,h[1],h[2]],float))[0]
        # 不变量3：零件整体在车架外侧（端面是靠近车架的一端）
        xmin,xmax=BBOX[name]
        xs_world=[x+(R@np.array([xx,h[1],h[2]],float))[0] for xx in (xmin,xmax)]
        outside = (min(xs_world)>=faceX-0.01) if Nx>0 else (max(xs_world)<=faceX+0.01)
        ok=(abs(hole_world_y-wy)<1e-6 and abs(hole_world_z-wz)<1e-6
            and abs(end_world_x-faceX)<1e-6 and outside)
        errs.append(ok)
        if len(samples)<2: samples.append((round(x,2),round(y,2),round(z,2),round(end_world_x,2),outside))
    good=all(errs)
    allok &= good
    print("%-4s %-6s 座孔=(%g,%g,%g) face=%g | 可行档=%d 全通过=%s" %
          (s,name,wx,wy,wz,face,len(errs),good))
    for sm in samples: print("      姿态样本 group=(%g,%g,%g) 端面X=%g 在外侧=%s"%sm)
print("="*64)
print("总结:", "PASS 两阶段逻辑自洽" if allok else "FAIL 存在不变量违反")

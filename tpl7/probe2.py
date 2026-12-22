# -*- coding: utf-8 -*-
import os, sys, math
ROOT=r'F:/格斗机器人装配台'
sys.path.insert(0,os.path.join(ROOT,'tpl6'))
import render_stl
SRC=r"C:/Users/田泽林/Desktop/新建文件夹 (2)/两轮打蛋器1"
def T(fn): return render_stl.read_stl(os.path.join(SRC,fn+'.STL'))
def xf(tris, dx,dy,dz, rotX=0.0, mirrorX=False):
    c,s=math.cos(rotX),math.sin(rotX); out=[]
    for nn,v in tris:
        vv=[]
        for p in v:
            x,y,z=p
            if mirrorX: x=-x
            y2=y*c-z*s; z2=y*s+z*c
            vv.append((x+dx,y2+dy,z2+dz))
        out.append(((nn[0]*(-1 if mirrorX else 1),nn[1],nn[2]),vv))
    return out
body=T('车架')
w=T('轮子')
parts=[(body,0.0,None)]
# 轮子装在车架外侧：左侧轮 bore(x=25) 对 39.9；右侧轮 bore(x=0) 对 169.9（镜像）
parts.append((xf(w, 39.9-25, 50.94-27.5, 102.5-27.43),0.15,None))
parts.append((xf(w, 169.9, 50.94-27.5, 102.5-27.43, 0, True),0.15,None))
b=T('打蛋器')
parts.append((xf(b, 79.9, 33.94-25.15, 16.5-18.57),0.35,None))
for az in (140,200):
    render_stl.render(parts, os.path.join(ROOT,'tpl7','g%03d.png'%az), W=1000, az=az, el=22)
print('ok')

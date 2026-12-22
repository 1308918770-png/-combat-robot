# -*- coding: utf-8 -*-
import os, sys, math
ROOT=r'F:/格斗机器人装配台'
sys.path.insert(0,os.path.join(ROOT,'tpl6'))
import render_stl
SRC=r"C:/Users/田泽林/Desktop/新建文件夹 (2)/两轮打蛋器1"
def T(n): return render_stl.read_stl(os.path.join(SRC,n+'.STL'))
def xf(tris,dx,dy,dz,rx=0.0,rxm=False):
    c,s=math.cos(rx),math.sin(rx); out=[]
    for nn,v in tris:
        vv=[]
        for p in v:
            x,y,z=p
            if rxm: x=-x
            y2=y*c-z*s; z2=y*s+z*c
            vv.append((x+dx,y2+dy,z2+dz))
        out.append(((nn[0]*(-1 if rxm else 1),nn[1],nn[2]),vv))
    return out
body=T('车架'); w=T('轮子'); f=T('叉'); f2=T('细叉子'); b=T('打蛋器')
parts=[(body,0.0,None)]
# 轮：bore(x=0,end) 对 车架 M5 (x=39.9,y=50.94,z=102.5)
parts.append((xf(w, 39.9, 50.94-27.5, 102.5-27.43),0.15,None))
parts.append((xf(w, 169.9, 50.94-27.5, 102.5-27.43),0.15,None))
# 叉：绕X转+90° 让刀身朝下；孔(x=5,y=6.83,z=63.5) 对 车架 M2 (…,66.64,5.5)
parts.append((xf(f, 0, 66.64-(-63.5), 5.5-6.83, math.pi/2),0.72,None))
parts.append((xf(f2,0, 66.64-(-83.5), 5.5-6.02, math.pi/2),0.72,None))
# 武器
parts.append((xf(b, 79.9, 33.94-25.15, 16.5-18.57),0.35,None))
render_stl.render(parts, os.path.join(ROOT,'tpl7','s_side.png'), W=1100, az=0, el=0)
render_stl.render(parts, os.path.join(ROOT,'tpl7','s_iso.png'), W=1100, az=40, el=18)
print('ok')

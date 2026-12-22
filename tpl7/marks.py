# -*- coding: utf-8 -*-
import os, sys, math
ROOT=r'F:/格斗机器人装配台'
sys.path.insert(0,os.path.join(ROOT,'tpl6'))
import render_stl
SRC=r"C:/Users/田泽林/Desktop/新建文件夹 (2)/两轮打蛋器1"
def cube(c,s,col_unused=None):
    x,y,z=c; h=s/2
    V=[(x-h,y-h,z-h),(x+h,y-h,z-h),(x+h,y+h,z-h),(x-h,y+h,z-h),
       (x-h,y-h,z+h),(x+h,y-h,z+h),(x+h,y+h,z+h),(x-h,y+h,z+h)]
    F=[(0,3,2),(0,2,1),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(2,3,7),(2,7,6),(1,2,6),(1,6,5),(0,4,7),(0,7,3)]
    out=[]
    for a,b,c_ in F:
        A,B,C=V[a],V[b],V[c_]
        ux,uy,uz=B[0]-A[0],B[1]-A[1],B[2]-A[2]
        vx,vy,vz=C[0]-A[0],C[1]-A[1],C[2]-A[2]
        nn=(uy*vz-uz*vy, uz*vx-ux*vz, ux*vy-uy*vx)
        l=math.sqrt(sum(q*q for q in nn)) or 1
        out.append(((nn[0]/l,nn[1]/l,nn[2]/l),(A,B,C)))
    return out

holes={
 'M5': [(39.9,50.94,102.5),(169.9,50.94,102.5)],
 'M10':[(79.9,33.94,16.5),(129.9,33.94,16.63)],
}
body=render_stl.read_stl(os.path.join(SRC,'车架.STL'))
parts=[(body,0.0,None)]
for k,(h,c) in enumerate([('M5',3.5),('M10',3.5)]):
    for c0 in holes[h]:
        parts.append((cube(c0,7.0), 0.55 if h=='M5' else 0.9, None))
# M2 孔排：只标首尾
m2=[(13.9,66.64,5.5),(195.9,66.64,5.5)]
for c0 in m2: parts.append((cube(c0,5.0),0.72,None))
render_stl.render(parts, os.path.join(ROOT,'tpl7','m_z.png'), W=1000, az=0, el=0)
render_stl.render(parts, os.path.join(ROOT,'tpl7','m_x.png'), W=1000, az=90, el=0)
render_stl.render(parts, os.path.join(ROOT,'tpl7','m_iso.png'), W=1000, az=32, el=22)
print('ok')

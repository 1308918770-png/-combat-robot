# -*- coding: utf-8 -*-
import os, sys, math
sys.path.insert(0,'F:/格斗机器人装配台/tpl7')
from _feng import load
find_circles = load()
ROOT=r'F:/格斗机器人装配台'
TPL2=os.path.join(ROOT,'tpl2','build_geo2.py')
head=open(TPL2,encoding='utf-8').read().split('R2SPEC = {')[0]
_ns={'__file__':TPL2}; exec(compile(head,TPL2,'exec'),_ns)
read_stl=_ns['read_stl']

SRC = r"C:/Users/田泽林/Desktop/新建文件夹 (2)/两轮打蛋器1"
def vol(p,t):
    V=0
    for k in range(0,len(t),3):
        a,b,c=p[t[k]],p[t[k+1]],p[t[k+2]]
        V+=(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6
    return abs(V)
print('规格: 半径->规格 2.5=M5 1.0=M2 2.0=M4 1.5/1.6=M3 5.0=M10 0.5=M1 0.6=M1.2 0.7=M1.4 0.8=M1.6'.encode('utf-8').decode('utf-8'))
for fn in ['车架','轮子','叉','细叉子','打蛋器','双刀','窄鼓']:
    p,t = read_stl(os.path.join(SRC, fn+'.STL'))
    mn=[min(v[j] for v in p) for j in range(3)]; mx=[max(v[j] for v in p) for j in range(3)]
    print('=== %-4s 顶点%d 三角%d 尺寸%s 范围%s..%s 体积%.1fcm3'%(fn,len(p),len(t)//3,
          [round(mx[j]-mn[j],2) for j in range(3)],[round(x,2) for x in mn],[round(x,2) for x in mx],vol(p,t)/1000))
    hs=[h for h in find_circles(p,t) if h['n']>=20]
    hs.sort(key=lambda h:(-h['r'],h['c'][1],h['c'][2]))
    for h in hs:
        print('    r=%-5.2f n=%-3d axis=%s c=%-22s tilt=%5.2f'%(h['r'],h['n'],h['axis'],
              str([round(x,2) for x in h['c']]),h['tilt']))

# -*- coding: utf-8 -*-
"""验证：用新法线（数据驱动）装配，武器架内侧孔不穿、轮子贴外表面。
复用 diag_real.py 的实体判定（原始 STL 坐标，已修正过二次平移 bug）。"""
import math
import numpy as np
exec(open('diag_real.py', encoding='utf-8').read().split('# 对称性与实心点自检')[0])

import json
_FACES=json.load(open('faces.json',encoding='utf-8'))
_X_FACES=sorted(set(round(f['pos'],2) for f in _FACES if f['ax']=='X'))
HD=json.load(open('parts_holes.json',encoding='utf-8'))
R2S={2.5:'M5',1.0:'M2',2.0:'M4',1.5:'M3',1.49:'M3',5.0:'M10'}
def sp(r):
    for rr,s in R2S.items():
        if abs(r-rr)<0.05: return s
    return None
CX,CZ,Y0=106.0,91.85,4.0

def rotM(k,sx):
    a=k*math.pi/2
    return np.array([[sx,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]],float)

def part_data(name):
    P=load_raw(name)
    ctr=(P.min(0)+P.max(0))/2
    loc=P-ctr
    h=None
    for cc in HD[name]['circles']:
        if sp(cc['r']) in ('M5','M3','M4','M2') or name=='轮子':
            if sp(cc['r'])=={'轮子':'M5','武器架':'M3','侧挡':'M4','长叉子':'M2'}[name]:
                h=np.array(cc['c'])-ctr; break
    return loc,h

CASES=[('武器架','M3'),('轮子','M5'),('侧挡','M4'),('长叉子','M2')]
GAP=0.6
print('新法线装配验证（数据驱动法线，原始坐标）')
print('='*70)
for name,spec in CASES:
    loc,h=part_data(name)
    seats=[c['c'] for c in HD['车架']['circles'] if sp(c['r'])==spec]
    # 每个座孔：新法线 n（由 faces 配对推导），枚举所有姿态，取不穿模比例
    total=0; okcnt=0; worst=[]
    for seat in seats:
        sx0,sy0,sz0=seat
        scene_x=sx0-CX
        near=min(_X_FACES,key=lambda f:abs(f-scene_x))
        others=[f for f in _X_FACES if abs(f-near)>1e-6]
        mate=min(others,key=lambda f:abs(f-near))
        n=-1 if mate>near else 1
        best=None
        for k in range(4):
            for sxs in (1,-1):
                M=rotM(k,sxs); axis=M@np.array([1,0,0.0])
                if abs(axis[0])<0.98: continue
                hp=M@np.array([0,h[1],h[2]])
                end = loc[:,0].min() if axis[0]*n>0 else loc[:,0].max()
                faceX=sx0+n*GAP
                pos=np.array([faceX-axis[0]*end, sy0-hp[1], sz0-hp[2]])
                hit=0
                for v in loc[::60]:
                    if inside_depth(pos+M@v)>1.0: hit+=1
                if best is None or hit<best: best=hit
        total+=1
        if best<=2: okcnt+=1
        else: worst.append((round(scene_x,1),best))
    print('%-5s 座孔%2d个  可干净安装%2d个  %s'%(name,total,okcnt,
          ('问题座孔:'+str(worst)) if worst else '全部OK'))

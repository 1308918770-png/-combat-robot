# -*- coding: utf-8 -*-
"""诊断：新法线下，每个座孔各档姿态的侵入矩阵。找出哪些姿态干净、哪些穿模。"""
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
CX=106.0

def rotM(k,sx):
    a=k*math.pi/2
    return np.array([[sx,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]],float)

def part_data(name,spec):
    P=load_raw(name); ctr=(P.min(0)+P.max(0))/2; loc=P-ctr
    h=None
    for cc in HD[name]['circles']:
        if sp(cc['r'])==spec: h=np.array(cc['c'])-ctr; break
    return loc,h

def normal(scene_x):
    near=min(_X_FACES,key=lambda f:abs(f-scene_x))
    others=[f for f in _X_FACES if abs(f-near)>1e-6]
    mate=min(others,key=lambda f:abs(f-near))
    return -1 if mate>near else 1

def matrix(name,spec):
    loc,h=part_data(name,spec)
    seats=[c['c'] for c in HD['车架']['circles'] if sp(c['r'])==spec]
    print('\n=== %s (%s) ==='%(name,spec))
    print('座孔场景x  法线 | 8档姿态侵入点数 (k=0/90/180/270, sx=±1)  | 干净档数')
    for seat in seats:
        sx0,sy0,sz0=seat; scene_x=sx0-CX
        if scene_x in [s[0] for s in matrix.seen.get(name,[])]: continue
        matrix.seen.setdefault(name,[]).append((scene_x,sy0))
        n=normal(scene_x)
        vals=[]
        for k in range(4):
            for sxs in (1,-1):
                M=rotM(k,sxs); axis=M@np.array([1,0,0.0])
                hp=M@np.array([0,h[1],h[2]])
                end=loc[:,0].min() if axis[0]*n>0 else loc[:,0].max()
                faceX=sx0+n*0.6
                pos=np.array([faceX-axis[0]*end, sy0-hp[1], sz0-hp[2]])
                hit=sum(1 for v in loc[::60] if inside_depth(pos+M@v)>1.0)
                vals.append(hit)
        ok=sum(1 for v in vals if v<=2)
        print('  %7.1f  %+3d | %s | %d/8'%(scene_x,n,' '.join('%3d'%v for v in vals),ok))
matrix.seen={}

for args in [('武器架','M3'),('轮子','M5'),('侧挡','M4'),('长叉子','M2')]:
    matrix(*args)

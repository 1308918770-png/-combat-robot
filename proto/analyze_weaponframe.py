# -*- coding: utf-8 -*-
"""诊断：武器架装在不同 M3 座孔、不同姿态下，板体伸向哪里、是否穿模。
复用 test_collision.py 里已验证的射线奇偶法。"""
import struct, math
import numpy as np
exec(open('test_collision.py', encoding='utf-8').read().split('# 武器架：')[0])

wp, _ = load('武器架')
h = np.array([-2.5, -13.1, 48.5])
xmin, xmax = -2.5, 2.5

# 车架 M3 座孔（场景坐标），来自 parts_holes.json
SEATS = [
    (-30.0, 11.0, -69.11), (-30.0, 27.0, -69.11),
    (-20.0, 11.0, -69.11), (-20.0, 27.0, -69.11),
    (20.0, 11.0, -69.15), (20.0, 27.0, -69.15),
    (30.0, 11.0, -69.15), (30.0, 27.0, -69.15),
]

def rotM(rx, ry, rz):
    Rx = np.array([[1,0,0],[0,math.cos(rx),-math.sin(rx)],[0,math.sin(rx),math.cos(rx)]])
    Ry = np.array([[math.cos(ry),0,math.sin(ry)],[0,1,0],[-math.sin(ry),0,math.cos(ry)]])
    Rz = np.array([[math.cos(rz),-math.sin(rz),0],[math.sin(rz),math.cos(rz),0],[0,0,1]])
    return Rz @ Ry @ Rx

# 所有把局部 X 映射到 ±X 的 90 档旋转（autoPose 的可行集）
CANDS = []
for sx in (1, -1):
    for k in range(4):
        a = k * math.pi / 2
        R = np.array([[sx,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]], float)
        CANDS.append((sx, k*90, R))

for seat in SEATS:
    tx, ty, tz = seat
    Nx = 1 if tx >= 0 else -1
    faceX = tx + Nx * 0.6
    print('=' * 78)
    print('座孔 (%.1f, %.1f, %.1f)  Nx=%+d  faceX=%.1f' % (tx,ty,tz,Nx,faceX))
    print('  档(sx,k)  板体世界包围盒 X/Y/Z                侵入点  最深  结论')
    for sx, k, M in CANDS:
        axis = M @ np.array([1,0,0.0])
        holePt = M @ np.array([0, h[1], h[2]], float)   # 阶段一：孔心 Y/Z
        y = ty - holePt[1]; z = tz - holePt[2]
        endX = xmin if axis[0]*Nx > 0 else xmax
        x = faceX - axis[0]*endX
        pos = np.array([x,y,z])
        # 板体世界包围盒
        w = np.array([pos + M@v for v in wp[::3]])
        lo, hi = w.min(0), w.max(0)
        # 侵入计数
        hit = 0; deepest = 0
        for v in wp[::8]:
            d = inside_depth(pos + M@v)
            if d > 1.0: hit += 1; deepest = max(deepest, d)
        verdict = '穿模' if hit > 5 else ('轻微' if hit else 'OK')
        print('  (%+d,%3d°)  X[%7.1f,%7.1f] Y[%6.1f,%6.1f] Z[%7.1f,%7.1f]  %4d  %5.1f  %s' %
              (sx,k,lo[0],hi[0],lo[1],hi[1],lo[2],hi[2],hit,deepest,verdict))

# -*- coding: utf-8 -*-
"""底置横转：先只量几何，不做任何变换。输出每个 STL 的 bbox / 孔位 / 体积。"""
import os, sys, collections
sys.path.insert(0, 'F:/格斗机器人装配台/tpl7')
from _feng import load
find_circles = load()
ROOT = r'F:/格斗机器人装配台'
TPL2 = os.path.join(ROOT, 'tpl2', 'build_geo2.py')
head = open(TPL2, encoding='utf-8').read().split('R2SPEC = {')[0]
_ns = {'__file__': TPL2}; exec(compile(head, TPL2, 'exec'), _ns)
read_stl = _ns['read_stl']

SRC = r"C:/Users/田泽林/Desktop/新建文件夹 (2)/底置横转"
NAMES = ['车架', '轮子', '轮档1', '轮档2', '叉子', '武器']

def vol(p, t):
    V = 0
    for k in range(0, len(t), 3):
        a, b, c = p[t[k]], p[t[k+1]], p[t[k+2]]
        V += (a[0]*(b[1]*c[2]-b[2]*c[1]) + a[1]*(b[2]*c[0]-b[0]*c[2]) +
              a[2]*(b[0]*c[1]-b[1]*c[0]))/6
    return abs(V)

for fn in NAMES:
    p, t = read_stl(os.path.join(SRC, fn + '.STL'))
    mn = [min(v[j] for v in p) for j in range(3)]
    mx = [max(v[j] for v in p) for j in range(3)]
    print('=== %-4s 顶点%d 三角%d 尺寸%s 范围%s..%s 体积%.1fcm3' % (
        fn, len(p), len(t)//3, [round(mx[j]-mn[j], 2) for j in range(3)],
        [round(x, 2) for x in mn], [round(x, 2) for x in mx], vol(p, t)/1000))
    hs = [h for h in find_circles(p, t) if h['n'] >= 20]
    hs.sort(key=lambda h: (-h['r'], h['axis'], h['c'][1], h['c'][2]))
    print('   圆 %d 个' % len(hs))
    for h in hs:
        print('    r=%-5.2f n=%-3d axis=%s c=%-22s axv=%-16s tilt=%5.2f' % (
            h['r'], h['n'], h['axis'], str([round(x, 2) for x in h['c']]),
            str([round(x, 2) for x in h.get('axv', [])]), h['tilt']))

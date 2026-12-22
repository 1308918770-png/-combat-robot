# -*- coding: utf-8 -*-
import os, sys, collections
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tpl2', 'build_geo2.py')
s = open(SRC, encoding='utf-8').read()
head = s.split('parts, PV, HOLES = {}, {}, {}')[0]
ns = {'__file__': SRC}
exec(compile(head, SRC, 'exec'), ns)
read_stl = ns['read_stl']; find_circles = ns['find_circles']; spec_of = ns['spec_of']
BASE = r'C:/Users/田泽林/Desktop/新建文件夹 (2)\横转1'
for name in ['车架','刀','轮档','轮子']:
    p,t = read_stl(os.path.join(BASE,name+'.STL'))
    xs=[v[0] for v in p]; ys=[v[1] for v in p]; zs=[v[2] for v in p]
    print('\n===',name,'===')
    print('tris',len(t)//3,'verts',len(p))
    print('bbox X %.1f..%.1f  Y %.1f..%.1f  Z %.1f..%.1f'%(min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)))
    cs=find_circles(p,t)
    print('circles',len(cs))
    for c in cs:
        print('   r=%5.2f spec=%-4s axis=%s c=%s n=%d'%(c['r'],spec_of(c['r']),c['axis'],c['c'],c['n']))

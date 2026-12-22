# -*- coding: utf-8 -*-
"""从 tpl6/build_geo6.py 里抽出"带真实孔轴(axv/tilt)"的圆检测器，供 tpl7 复用。"""
import os, math, collections
def load():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tpl6', 'build_geo6.py')
    s = open(p, encoding='utf-8').read()
    i = s.index('def find_circles(verts, tris, rmin=0.35):')
    j = s.index('# M1（r=0.5）')
    ns = {'math': math, 'collections': collections}
    exec(compile(s[i:j], p, 'exec'), ns)
    return ns['find_circles']

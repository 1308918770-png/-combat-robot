# -*- coding: utf-8 -*-
"""把装配台的数据（零件网格、座孔、孔口、甲板）+ 预置车 注入训练场页面。
数据源与 build_assembly.py 完全一致，避免两套几何。"""
import os, json, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'arena.html')

spec = importlib.util.spec_from_file_location('ba', os.path.join(HERE, 'build_assembly.py'))
ba = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ba)

car = json.load(open(os.path.join(HERE, 'car_default.json'), encoding='utf-8'))
tpl = open(os.path.join(HERE, 'arena_template.html'), encoding='utf-8').read()

html = (tpl
        .replace('__THREE__', open(os.path.join(HERE, 'vendor', 'three.min.js'), encoding='utf-8').read())
        .replace('__PARTS__', json.dumps(ba.parts, ensure_ascii=False))
        .replace('__TARGETS__', json.dumps(ba.TARGETS, ensure_ascii=False))
        .replace('__PART_PORTS__', json.dumps(ba.PART_PORTS, ensure_ascii=False))
        .replace('__DECKS__', json.dumps(ba.DECKS, ensure_ascii=False))
        .replace('__WEAPON_PORT__', json.dumps(ba.WEAPON_PORT, ensure_ascii=False))
        .replace('__CAR__', json.dumps(car, ensure_ascii=False)))

open(OUT, 'w', encoding='utf-8').write(html)
print('生成', OUT, '%.2f MB' % (os.path.getsize(OUT) / 1048576))
print('预置车 %d 件 · 座孔 %d 个' % (len(car), len(ba.TARGETS)))

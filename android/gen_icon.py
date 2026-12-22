# -*- coding: utf-8 -*-
"""生成 APK 图标（纯标准库画 PNG，不引第三方库）。
图案：深灰圆角方块 + 橙色环形（武器）+ 白色中心点，和页面上的橙色主题一致。"""
import os, zlib, struct, math

W = H = 192
SS = 4  # 超采样倍数，边缘不锯齿

BG = (47, 58, 70)       # #2f3a46
OR = (226, 98, 45)      # #e2622d
WH = (240, 242, 245)

def inside_round_rect(x, y, w, h, r):
    if x < r and y < r:
        return (x - r) ** 2 + (y - r) ** 2 <= r * r
    if x > w - r and y < r:
        return (x - (w - r)) ** 2 + (y - r) ** 2 <= r * r
    if x < r and y > h - r:
        return (x - r) ** 2 + (y - (h - r)) ** 2 <= r * r
    if x > w - r and y > h - r:
        return (x - (w - r)) ** 2 + (y - (h - r)) ** 2 <= r * r
    return True

def sample(x, y):
    """返回这一点的颜色（x,y 是 0..1 的比例坐标）"""
    cx = cy = 0.5
    dx, dy = x - cx, y - cy
    d = math.hypot(dx, dy)
    if d < 0.155:
        return WH                       # 中心轴
    if 0.20 <= d <= 0.335:
        ang = math.atan2(dy, dx)
        # 环形上开 8 个缺口，像武器的齿
        if abs(math.sin(ang * 4)) < 0.16 and d > 0.205:
            return BG
        return OR
    return BG

def px_at(x, y):
    if not inside_round_rect(x, y, 1.0, 1.0, 0.22):
        return (0, 0, 0, 0)
    return sample(x, y) + (255,)

rows = []
for j in range(H):
    row = []
    for i in range(W):
        acc = [0, 0, 0, 0]
        for sy in range(SS):
            for sx in range(SS):
                c = px_at((i + (sx + .5) / SS) / W, (j + (sy + .5) / SS) / H)
                for k in range(4):
                    acc[k] += c[k]
        n = SS * SS
        row.append(tuple(int(round(v / n)) for v in acc))
    rows.append(row)

raw = bytearray()
for row in rows:
    raw.append(0)
    for c in row:
        raw += bytes(c)

def chunk(tag, data):
    return (struct.pack('>I', len(data)) + tag + data
            + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))

png = (b'\x89PNG\r\n\x1a\n'
       + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 6, 0, 0, 0))
       + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
       + chunk(b'IEND', b''))

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'res', 'drawable', 'icon.png')
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, 'wb').write(png)
print('icon ->', out, len(png), 'bytes')

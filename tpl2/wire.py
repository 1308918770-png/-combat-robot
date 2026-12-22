# -*- coding: utf-8 -*-
"""用正交投影+简单光照把 STL 画成小图墙，用来肉眼核对结构（不依赖浏览器）"""
import struct, os, math
import numpy as np
from PIL import Image, ImageDraw

BASE = r"C:\Users\田泽林\Desktop\新建文件夹 (2)\新建文件夹"
HERE = os.path.dirname(os.path.abspath(__file__))


def tris(path):
    raw = open(path, 'rb').read()
    n = struct.unpack('<I', raw[80:84])[0]
    a = np.frombuffer(raw[84:84 + n * 50], dtype=np.uint8)
    a = a.reshape(n, 50)
    v = a[:, 12:48].copy().view('<f4').reshape(n, 3, 3).astype(np.float64)
    return v


def rot(yaw, pitch):
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    return Rx @ Ry


def render(V, yaw, pitch, size=420, pad=14, base=(176, 184, 196)):
    """车坐标：X 横(左+)、Y 上、Z 前。yaw 绕 Y，pitch 俯仰。"""
    c = (V.reshape(-1, 3).min(0) + V.reshape(-1, 3).max(0)) / 2
    P = V - c
    R = rot(yaw, pitch)
    Q = P @ R.T
    # 屏幕 x = Q.x, y = -Q.y（Y 朝上）
    xy = np.stack([Q[:, :, 0], -Q[:, :, 1]], -1)
    lo = xy.reshape(-1, 2).min(0); hi = xy.reshape(-1, 2).max(0)
    span = max(hi - lo); k = (size - pad * 2) / span
    off = (np.array([size, size]) / 2) - (lo + hi) / 2 * k
    xy = xy * k + off

    n = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
    ln = np.linalg.norm(n, axis=1); ln[ln == 0] = 1
    n = n / ln[:, None]
    depth = Q[:, :, 2].mean(1)
    # 相机沿 -Z 看，z 越大越近 → 远的先画
    order = np.argsort(depth)
    L = np.array([0.35, 0.75, 0.55]); L = L / np.linalg.norm(L)
    im = Image.new('RGB', (size, size), (250, 248, 244))
    d = ImageDraw.Draw(im)
    for i in order:
        sh = 0.34 + 0.66 * abs(float(n[i] @ L))
        col = tuple(int(min(255, base[j] * sh + 26)) for j in range(3))
        pts = [tuple(xy[i, k2]) for k2 in range(3)]
        d.polygon(pts, fill=col)
        d.line(pts + [pts[0]], fill=(96, 102, 110), width=1)
    return im


NAMES = ["车架", "轮档", "武器模块", "前叉", "轮子"]
VIEWS = [("iso", -0.62, 0.42), ("side", 1.5708, 0.0), ("top", 0.0, 1.5708)]
CELL = 420
sheet = Image.new('RGB', (CELL * 3, CELL * len(NAMES)), (255, 255, 255))
d = ImageDraw.Draw(sheet)
for r, n in enumerate(NAMES):
    V = tris(os.path.join(BASE, n + ".STL"))
    for c, (vn, yaw, pitch) in enumerate(VIEWS):
        im = render(V, yaw, pitch)
        sheet.paste(im, (c * CELL, r * CELL))
        d.text((c * CELL + 10, r * CELL + 8), n + ' / ' + vn, fill=(30, 30, 30))
sheet.save(os.path.join(HERE, 'sheet.png'))
print('ok', sheet.size)

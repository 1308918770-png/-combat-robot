# -*- coding: utf-8 -*-
"""纯标准库的 STL 正交投影渲染器（z-buffer + 简单朗伯光照 + 转折边描边）。
用途：加新车时"边建边看"——先看清零件长什么样、孔在哪，再写几何数据。
不依赖 numpy/PIL，PNG 用 zlib 手写。

用法：
  python render_stl.py out.png a.STL b.STL ...            # 多个零件放在同一张图（各自原坐标）
  python render_stl.py out.png --az 35 --el 25 a.STL
每个零件按自己的 STL 世界坐标画，不做任何平移 —— 便于核对"两件是否真的对齐"。
"""
import struct, sys, math, zlib, os

# ---------- STL ----------
def read_stl(path):
    raw = open(path, 'rb').read()
    n = struct.unpack('<I', raw[80:84])[0]
    tris = []
    for i in range(n):
        b = 84 + i * 50
        nn = struct.unpack('<3f', raw[b:b + 12])
        v = [struct.unpack('<3f', raw[b + 12 + k * 12: b + 24 + k * 12]) for k in range(3)]
        tris.append((nn, v))
    return tris


# ---------- 颜色 ----------
def hsv(h, s, v):
    h = (h % 1.0) * 6.0
    i = int(h) % 6
    f = h - int(h)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r, g, b = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]
    return (r, g, b)


# ---------- 渲染 ----------
def render(parts, out, W=1100, az=35.0, el=24.0, gap=0.0, bg=(0.12, 0.13, 0.15)):
    """parts: [(tris, hue, shift(optional premultiplied already))]. 正交投影，等轴视角。"""
    A = math.radians(az); E = math.radians(el)
    # 视线方向（从相机看向模型）
    fwd = (-math.sin(A) * math.cos(E), -math.sin(E), -math.cos(A) * math.cos(E))
    right = (math.cos(A), 0.0, -math.sin(A))
    up = (right[1] * fwd[2] - right[2] * fwd[1],
          right[2] * fwd[0] - right[0] * fwd[2],
          right[0] * fwd[1] - right[1] * fwd[0])
    up = (-up[0], -up[1], -up[2])
    pts = []
    for tris, hue, _ in parts:
        for nn, v in tris:
            for p in v:
                pts.append(p)
    if not pts:
        return
    def proj(p):
        return (p[0] * right[0] + p[1] * right[1] + p[2] * right[2],
                p[0] * up[0] + p[1] * up[1] + p[2] * up[2],
                p[0] * fwd[0] + p[1] * fwd[1] + p[2] * fwd[2])
    pr = [proj(p) for p in pts]
    x0 = min(q[0] for q in pr); x1 = max(q[0] for q in pr)
    y0 = min(q[1] for q in pr); y1 = max(q[1] for q in pr)
    m = 18
    sc = min((W - 2 * m) / max(1e-6, x1 - x0), (W - 2 * m) / max(1e-6, y1 - y0))
    H = int((y1 - y0) * sc) + 2 * m
    cx = (x0 + x1) / 2; cy = (y0 + y1) / 2
    px = bytearray(int(bg[0] * 255) for _ in range(W * H * 3))
    zb = [-1e30] * (W * H)
    def shade(nn, base):
        l = (0.45, 0.62, -0.65)
        ln = math.sqrt(sum(x * x for x in l)) or 1
        l = (l[0] / ln, l[1] / ln, l[2] / ln)
        d = abs(nn[0] * l[0] + nn[1] * l[1] + nn[2] * l[2])
        k = 0.30 + 0.70 * d
        return (min(255, int(base[0] * 255 * k)), min(255, int(base[1] * 255 * k)),
                min(255, int(base[2] * 255 * k)))
    for tris, hue, _ in parts:
        base = hsv(hue, 0.30, 0.94)
        for nn, v in tris:
            p = [proj(q) for q in v]
            sp = [((q[0] - cx) * sc + W / 2, H / 2 - (q[1] - cy) * sc) for q in p]
            dep = (p[0][2] + p[1][2] + p[2][2]) / 3
            col = shade(nn, base)
            # 三角形光栅化（含 z-buffer）
            xs = [q[0] for q in sp]; ys = [q[1] for q in sp]
            xmin = max(0, int(min(xs))); xmax = min(W - 1, int(max(xs)) + 1)
            ymin = max(0, int(min(ys))); ymax = min(H - 1, int(max(ys)) + 1)
            (ax, ay), (bx, by), (cx_, cy_) = sp
            den = (by - cy_) * (ax - cx_) + (cx_ - bx) * (ay - cy_)
            if abs(den) < 1e-9:
                continue
            for yy in range(ymin, ymax + 1):
                for xx in range(xmin, xmax + 1):
                    w0 = ((by - cy_) * (xx + .5 - cx_) + (cx_ - bx) * (yy + .5 - cy_)) / den
                    w1 = ((cy_ - ay) * (xx + .5 - cx_) + (ax - cx_) * (yy + .5 - cy_)) / den
                    w2 = 1 - w0 - w1
                    if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6:
                        continue
                    i = yy * W + xx
                    if dep <= zb[i]:
                        continue
                    zb[i] = dep
                    o = i * 3
                    px[o] = col[0]; px[o + 1] = col[1]; px[o + 2] = col[2]
    write_png(out, W, H, bytes(px))


def write_png(path, W, H, rgb):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += rgb[y * W * 3:(y + 1) * W * 3]
    def chunk(t, d):
        c = struct.pack('>I', len(d)) + t + d
        return c + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(bytes(raw), 6))
    png += chunk(b'IEND', b'')
    open(path, 'wb').write(png)


if __name__ == '__main__':
    args = sys.argv[1:]
    az, el = 35.0, 24.0
    if '--az' in args:
        i = args.index('--az'); az = float(args[i + 1]); del args[i:i + 2]
    if '--el' in args:
        i = args.index('--el'); el = float(args[i + 1]); del args[i:i + 2]
    out = args[0]
    files = args[1:]
    parts = []
    for k, f in enumerate(files):
        parts.append((read_stl(f), (k * 0.13) % 1.0, None))
    render(parts, out, az=az, el=el)
    print('写', out, os.path.getsize(out), 'bytes')

# -*- coding: utf-8 -*-
"""导出车架几何为 frame_data.js，供调试查看器使用"""
import struct, base64, array, os
SRC = r"C:\Users\田泽林\Desktop\车架.STL"
raw=open(SRC,'rb').read(); n=struct.unpack('<I',raw[80:84])[0]
idx_map,positions,indices={},[],[]
for i in range(n):
    b=84+i*50
    for k in range(3):
        x,y,z=struct.unpack('<3f', raw[b+12+k*12:b+24+k*12])
        key=(round(x,4),round(y,4),round(z,4))
        j=idx_map.get(key)
        if j is None:
            j=len(positions); idx_map[key]=j; positions.append((x,y,z))
        indices.append(j)
xs=[v[0] for v in positions]; ys=[v[1] for v in positions]; zs=[v[2] for v in positions]
cx=(min(xs)+max(xs))/2; cy=(min(ys)+max(ys))/2; cz=(min(zs)+max(zs))/2
positions=[(x-cx,y-cy,z-cz) for x,y,z in positions]
pa=array.array('f')
for v in positions: pa.extend(v)
ia=array.array('I', indices)
b64=base64.b64encode(pa.tobytes()+ia.tobytes()).decode()
js = "window.FRAME={nv:%d,ni:%d,b64:'%s'};\n" % (len(positions),len(indices),b64)
open(r"F:\格斗机器人装配台\proto\frame_data.js","w").write(js)
print("ok %.0f KB  nv=%d ni=%d  center=(%.2f,%.2f,%.2f)" % (len(js)/1024,len(positions),len(indices),cx,cy,cz))

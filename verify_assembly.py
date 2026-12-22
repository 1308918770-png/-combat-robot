# -*- coding: utf-8 -*-
"""纯几何验证：模拟装配，检查 ① 孔口圆心误差 ② 零件与车架实体重叠（穿模）。
不跑浏览器，用 numpy 风格的手写旋转矩阵。"""
import sys, io, json, math, importlib.util
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.argv = ['build_assembly.py']
spec = importlib.util.spec_from_file_location('ba', r'F:\格斗机器人装配台\build_assembly.py')
ba = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ba)

T = ba.TARGETS; PP = ba.PART_PORTS; PA = ba.parts
CEN = {n: PA[n]['c'] for n in PA}

# 车架世界 bbox
b = ba.HD['车架']['bbox']
FX = (b[0][0]-ba.CX, b[1][0]-ba.CX)
FY = (b[0][1]+ba.Y0, b[1][1]+ba.Y0)
FZ = (b[0][2]-ba.CZ, b[1][2]-ba.CZ)

# 手算 90° 档旋转矩阵（欧拉 XYZ，四元数等价用矩阵乘）
def rot(rx, ry, rz):
    def Rx(a): return [[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]
    def Ry(a): return [[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]]
    def Rz(a): return [[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]
    def mul(A,B): return [[sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mul(mul(Rz(rz),Ry(ry)),Rx(rx))
def apply(M,v): return [sum(M[i][j]*v[j] for j in range(3)) for i in range(3)]
def axis_world(M,ai):
    v=[1,0,0] if ai==0 else [0,1,0] if ai==1 else [0,0,1]
    return apply(M,v)

step=math.pi/2
def auto_pose(port_ai, seat_ai, cur_rot, axial, out):
    sa=[1,0,0] if seat_ai==0 else [0,1,0] if seat_ai==1 else [0,0,1]
    best=None;bd=1e9
    for xi in range(4):
        for yi in range(4):
            for zi in range(4):
                rx,ry,rz=xi*step,yi*step,zi*step
                M=rot(rx,ry,rz); pa=axis_world(M,port_ai)
                par=sum(pa[i]*sa[i] for i in range(3))
                if abs(par)<0.98: continue
                if axial*par*out<=0: continue      # 本体朝车外，排除穿模朝向
                diff=0
                for a,b in [(rx,cur_rot[0]),(ry,cur_rot[1]),(rz,cur_rot[2])]:
                    d=(a-b)%(2*math.pi)
                    if d>math.pi:d-=2*math.pi
                    diff+=abs(d)
                if diff<bd-1e-6:bd=diff;best=(rx,ry,rz)
    return best or cur_rot

def overlap_1d(a0,a1,b0,b1): return max(0,min(a1,b1)-max(a0,b0))

TYPE_SPEC={'轮子':'M5','侧挡':'M4','武器架':'M3','长叉子':'M2','武器模块':'M10'}
print(f'车架 bbox X[{FX[0]:.0f},{FX[1]:.0f}] Y[{FY[0]:.0f},{FY[1]:.0f}] Z[{FZ[0]:.0f},{FZ[1]:.0f}]')

for sp in ['M5','M4','M3','M2']:
    typ=[k for k,v in TYPE_SPEC.items() if v==sp][0]
    seats=[t for t in T if t['spec']==sp]
    print(f'\n== {sp} {typ} 座孔{len(seats)} 孔口{len(PP[typ])} ==')
    worst=None
    for t in seats:
        ai=t['axis']; perp=[i for i in range(3) if i!=ai]
        # 装配的目标就是让孔口圆心对齐座孔圆心，所以装配前 perp 不必相等。
        # 选孔口只看：autoPose 能找到"本体朝车外"的朝向（避免穿模）。
        # 贯穿孔两端各是一个孔口，只有一个方向的本体会朝车外 → 自动选中正确一端。
        cands=[]
        for port in PP[typ]:
            axial=-port['p'][port['axis']]
            pose=auto_pose(port['axis'],ai,(0,0,0),axial,t['out'])
            if pose is None: continue
            cands.append((port,pose))
        if not cands:
            print(f"  座{t['pos']} 无合法孔口"); continue
        best,(rx,ry,rz)=cands[0]
        M=rot(rx,ry,rz)
        pc=apply(M,best['p'])                    # 孔口圆心（旋转后，局部）
        pos=[t['pos'][i]-pc[i] for i in range(3)]  # 零件 group 世界位置
        # 孔口圆心误差
        w=[pc[i]+pos[i] for i in range(3)]
        err=math.hypot(w[0]-t['pos'][0],w[1]-t['pos'][1],w[2]-t['pos'][2])
        # 零件旋转后 bbox（用 8 角点）
        mn=PA[typ]['bmin'];mx=PA[typ]['bmax']
        corners=[]
        for x in (mn[0],mx[0]):
            for y in (mn[1],mx[1]):
                for z in (mn[2],mx[2]):
                    q=apply(M,[x,y,z]);corners.append([q[i]+pos[i] for i in range(3)])
        pbox=[(min(c[i] for c in corners),max(c[i] for c in corners)) for i in range(3)]
        fbox=[FX,FY,FZ]
        ov=[overlap_1d(pbox[i][0],pbox[i][1],fbox[i][0],fbox[i][1]) for i in range(3)]
        vol=ov[0]*ov[1]*ov[2]
        rec=(vol,err,t['pos'],pbox,[round(v,1) for v in ov],typ)
        if worst is None or vol>worst[0]: worst=rec
        print(f"  座{t['pos']} 口误差={err:.4f} 重叠={[round(v,1) for v in ov]} 体积={vol:.0f}")
    print(f"  >>> 最差: {typ} 重叠体积={worst[0]:.0f} 误差={worst[1]:.4f}")

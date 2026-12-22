# -*- coding: utf-8 -*-
"""把"铰链轮"换成库里的车辆总成。
为什么换：铰链轮在 1:7 质量比下求解器会炸（车身在 54~86mm 之间乱跳、轮子瞬间
820rad/s），调质量/迭代都只是把炸推后。车辆总成不用铰链、不用球体接触，
轮子用一条射线查地面，牵引和侧向抓地由摩擦椭圆算 —— 这才是"轮子会滚"的
正确落地方式，而且脚本只剩油门和差速两个出口。
"""
import io
P = "assembly_template_physics.html"
s = io.open(P, encoding="utf-8").read()
n = 0
def sub(o, nn, t):
    global s, n
    assert s.count(o) == 1, "命中 %d 次: %s" % (s.count(o), t)
    s = s.replace(o, nn); n += 1; print("OK  ", t)

# ---------- 1. 用车辆总成替换铰链轮 ----------
old_fn_start = "  /* 轮子：每只一个球刚体，用一根横轴装在车身上，只能绕这根轴转。"
i0 = s.index(old_fn_start)
i1 = s.index("    return c.wBodies.length>0;\n  }\n", i0) + len("    return c.wBodies.length>0;\n  }\n")
new_fn = """  /* 轮子：交给引擎自带的车辆总成。
     为什么不自己用"球 + 一根轴"：球靠铰链锁在车身上，车身 1kg、单轮 0.15kg，
     求解器撑不住这个质量差 —— 实测车身在 54~86mm 之间不停弹跳、轮子瞬间
     飙到 820rad/s、整台车被甩出去。这不是调参能救的，是结构不对。
     车辆总成不用铰链：轮子用一条向下的射线查地面，滚动、打滑、侧向抓地
     全部由它按摩擦椭圆算。脚本只剩两个出口：给油门、给左右差速。 */
  function engBuildWheels(c,i){
    var S=ENG_SCALE, b=c.body;
    if(!c.wheels||!c.wheels.length)return false;
    var veh=new CANNON.RaycastVehicle({
      chassisBody:b, indexRightAxis:0, indexUpAxis:1, indexForwardAxis:2
    });
    var restLen=0.012;                    // 1.2cm 行程：格斗机器人是硬轴，几乎没有悬挂
    c.wheels.forEach(function(w){
      var off=w.engOff;                   // 轮心在车身坐标里的位置
      veh.addWheel({
        radius:w.R*S,
        directionLocal:new CANNON.Vec3(0,-1,0),
        axleLocal:new CANNON.Vec3(1,0,0),
        /* 挂点比轮心高一个行程：静止时弹簧被压下去，轮心正好回到建模位置 */
        chassisConnectionPointLocal:new CANNON.Vec3(off.x,off.y+restLen,off.z),
        isFrontWheel:off.z<0,
        suspensionStiffness:1200,         // 硬轴：压不动，车高才不会乱变
        suspensionRestLength:restLen,
        frictionSlip:1.5,                 // 轮胎粘地程度
        dampingRelaxation:2.0,
        dampingCompression:3.0,
        maxSuspensionForce:4000,
        rollInfluence:0.01,
        customSlidingRotationalSpeed:-30
      });
    });
    veh.addToWorld(ENG.world);
    c.veh=veh;
    return true;
  }
"""
s = s[:i0] + new_fn + s[i1:]
n += 1; print("OK   轮子换成车辆总成")

# ---------- 2. 装车时不再逐个加铰链 ----------
sub("""        if(PHYS_MODE&&engBuildWheels(c,i)){
          c.wBodies.forEach(function(wb){ENG.world.addBody(wb);});
          c.wHinges.forEach(function(hg){ENG.world.addConstraint(hg);});
        }""",
"""        if(PHYS_MODE)engBuildWheels(c,i);   // 总成自己把轮子挂进世界""",
"装车流程")

# ---------- 3. 清力循环去掉轮子刚体 ----------
sub("""        if(c.wBodies)for(var q=0;q<c.wBodies.length;q++){var wbq=c.wBodies[q];wbq.force.setZero();wbq.torque.setZero();wbq.wakeUp();}
""", "", "清力循环")

# ---------- 4. 牵引力上限按真实摩擦给 ----------
sub("        var Fmax=.85*c.m*11;",
    "        var Fmax=1.20*c.m*11;              // 轮胎抓地上限 μN，四轮一起算",
    "牵引上限")

# ---------- 5. 施扭矩 → 给油门和差速 ----------
old_force = s[s.index("        /* 轮子是独立刚体，所以这里给的不是推力"):s.index("          wb.torque.vadd(axW.scale(tq),wb.torque);\n        }\n")+len("          wb.torque.vadd(axW.scale(tq),wb.torque);\n        }\n")]
new_force = """        /* 给的不是力，是油门和差速 —— 真车上也只有这两样东西在驾驶员手里。
           左右两侧一正一反就是原地转，一侧大一侧小就是行进转弯。
           轮子会不会打滑、打滑多少，由总成按摩擦自己算。 */
        var veh=c.veh; if(!veh)continue;
        var coasting=(Math.abs(c.inF)<.01&&Math.abs(c.inT)<.01);
        for(var wi=0;wi<nW;wi++){
          w=c.wheels[wi];
          var side=w.m.position.x>=0?1:-1;
          var f=per-side*perTurn;
          veh.applyEngineForce(f,wi);
          /* 松开油门＝电机被短路，轮子被自己的反电动势拖住。
             真车松油门会减速靠的就是这个，不是空气阻力。 */
          veh.setBrake(coasting?0.6:0,wi);
        }
"""
s = s.replace(old_force, new_force)
n += 1; print("OK   施扭矩改给油门")

# ---------- 6. 每个子步先让总成算轮子，再推进世界 ----------
sub("""      ENG.world.step(h);
    }
    for(i=0;i<cars.length;i++){c=cars[i];if(c.body)engSync(c);}""",
"""      /* 先让总成把轮子算一遍（射线查地面、算牵引和侧向力），再推进世界 */
      for(i=0;i<cars.length;i++){c=cars[i];if(c.veh)c.veh.updateVehicle(h);}
      ENG.world.step(h);
    }
    for(i=0;i<cars.length;i++){c=cars[i];if(c.body)engSync(c);}""",
"每步算轮子")

io.open(P, "w", encoding="utf-8").write(s)
print("--- 共 %d 处" % n)

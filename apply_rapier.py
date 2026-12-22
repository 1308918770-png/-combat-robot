# -*- coding: utf-8 -*-
"""把 assembly_template_physics.html 的物理层从 cannon 换成 Rapier。
只在副本上做，主版 assembly.html / assembly_engine.html 不碰。
"""
import io, shutil, re

SRC = "assembly_template_physics.html"
DST = "assembly_template_rapier.html"
shutil.copyfile(SRC, DST)
s = io.open(DST, encoding="utf-8").read()


def rep(old, new, tag):
    global s
    n = s.count(old)
    assert n == 1, "命中 %d 次: %s" % (n, tag)
    s = s.replace(old, new)
    print("OK", tag)


def rep_func(name, new, tag):
    """整段替换一个顶层函数（花括号配平）。"""
    global s
    i = s.index("function %s(" % name)
    j = s.index("{", i)
    depth = 0
    k = j
    while True:
        ch = s[k]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                break
        k += 1
    s = s[:i] + new + s[k + 1:]
    print("OK", tag)


# ---------------------------------------------------------------- 1. 引入 Rapier
rep("<script>__CANNON__</script>",
    "<script>__CANNON__</script>\n<script src=\"vendor/rapier.iife.js\"></script>",
    "引入 Rapier")

# ---------------------------------------------------------------- 2. 引擎常量与初始化
rep("  var ENG=null, ENG_SCALE=1/1000;              // mm → m",
    """  var ENG=null, ENG_SCALE=1/1000;              // mm → m
  /* ============ Rapier ============
     这一层的规矩只有一条：位置、姿态、速度全由引擎积分，脚本只给轮子一个目标转速。
     没有位置积分、没有姿态修正、没有横向抓地规则 —— 那些以前和引擎打架的东西全部不在。 */
  var RAP_READY=false, RAP_P=null;
  var RAP_MAXV=2.8;        // 轮子想跑多快（m/s）
  var RAP_MAXYAW=6.0;      // 想绕自己转多快（rad/s）
  var RAP_MOTORF=60;       // 马达力气上限：给到抓地吃不下时，轮子自己空转
  function rapInit(){
    if(RAP_READY)return Promise.resolve();
    if(!RAP_P){RAP_P=RAPIER.init().then(function(){RAP_READY=true;});}
    return RAP_P;
  }
  if(typeof RAPIER!=="undefined")rapInit();
  /* 四元数转一个向量（局部 → 世界，不带平移） */
  function qRot(q,v){
    var tx=2*(q.y*v.z-q.z*v.y), ty=2*(q.z*v.x-q.x*v.z), tz=2*(q.x*v.y-q.y*v.x);
    return {x:v.x+q.w*tx+(q.y*tz-q.z*ty),
            y:v.y+q.w*ty+(q.z*tx-q.x*tz),
            z:v.z+q.w*tz+(q.x*ty-q.y*tx)};
  }
  /* 每台车一个碰撞组位：同车的车身/轮子/叉子互不碰撞，异车和地面照常碰 */
  function rapGroup(i){var g=1<<(i+1);return ((g<<16)|(0xFFFF&~g))>>>0;}
  var RAP_GROUND_G=1|(0xFFFF<<16);""",
    "Rapier 常量")

# ---------------------------------------------------------------- 3. engInit
rep_func("engInit", """  function engInit(){
    if(ENG)return;
    if(!RAP_READY)return;
    var w=new RAPIER.World({x:0,y:-9.81,z:0});
    w.timestep=1/120;
    /* 关节 + 多点接触要多次迭代才收敛；默认 4 次在"轻叉子挂重车身"上会软 */
    try{w.numSolverIterations=12;}catch(e){}
    var S0=ENG_SCALE;
    /* 地面：一块厚板，顶面正好在 y=0 */
    var gb=w.createRigidBody(RAPIER.RigidBodyDesc.fixed());
    var gc=w.createCollider(RAPIER.ColliderDesc.cuboid(40,0.5,40)
      .setTranslation(0,-0.5,0).setFriction(0.9).setRestitution(0),gb);
    gc.setCollisionGroups(RAP_GROUND_G);
    /* 四面墙：和场地一致的内侧挡板 */
    var halfL=LIM*S0, hWall=WH*S0, tWall=.25;
    [[0,-(halfL+tWall)],[0,halfL+tWall],[-(halfL+tWall),0],[halfL+tWall,0]].forEach(function(p){
      var alongZ=(p[1]!==0);
      var b=w.createRigidBody(RAPIER.RigidBodyDesc.fixed()
        .setTranslation(p[0],hWall,p[1]));
      var c=w.createCollider(RAPIER.ColliderDesc.cuboid(
        alongZ?halfL+2*tWall:tWall, hWall, alongZ?tWall:halfL+2*tWall)
        .setFriction(0.4).setRestitution(0),b);
      c.setCollisionGroups(RAP_GROUND_G);
    });
    ENG={world:w};
  }""", "engInit → Rapier 世界")

# ---------------------------------------------------------------- 4. engBuildBody
rep_func("engBuildBody", """  /* 车身：一个凸包刚体 + 四个圆柱轮，轮子用引擎的转动关节挂上去。
     轮子自己不产生力 —— 力来自关节马达，而马达只知道"目标转速"。
     地面接得住多少，车就走多少；接不住，轮子空转。这就是打滑。 */
  function engBuildBody(c,i){
    var S=ENG_SCALE, w=ENG.world;
    /* 让轮胎底面正好贴地：用轮子量，不用车壳猜。
       车壳底盘通常比轮底还低，按车壳算会把四个轮子埋进地里。 */
    var wLow=1e9;
    c.wheels.forEach(function(o){
      var v=(o.m.position.y-c.pivotH-o.R)*S;
      if(v<wLow)wLow=v;
    });
    if(wLow<1e8)c.oy=-wLow/S+0.5;
    var q=c.group.quaternion;
    var pos={x:c.x*S,y:c.oy*S,z:c.z*S};
    var rot={x:q.x,y:q.y,z:q.z,w:q.w};
    var rb=w.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
      .setTranslation(pos.x,pos.y,pos.z)
      .setRotation(rot)
      .setLinearDamping(0.02)      // 只有空气，不是假刹车
      .setAngularDamping(0.15)
      .setCcdEnabled(true));

    /* 车体凸包。底盘夹到轮底以上 3mm：车壳比轮子低，坐在上面车就开不动。 */
    var pts=[], k;
    for(k=0;k<c.cp.length;k+=3)pts.push([c.cp[k]*S,c.cp[k+1]*S,c.cp[k+2]*S]);
    if(wLow<1e8){
      var floorY=wLow+0.003;
      for(k=0;k<pts.length;k++)if(pts[k][1]<floorY)pts[k][1]=floorY;
    }
    var flat=new Float32Array(pts.length*3);
    for(k=0;k<pts.length;k++){flat[k*3]=pts[k][0];flat[k*3+1]=pts[k][1];flat[k*3+2]=pts[k][2];}
    var cd=RAPIER.ColliderDesc.convexHull(flat);
    if(!cd){
      /* 凸包退化（点共面）就退回一个盒子，绝不留下没有碰撞体的车 */
      var mn=[1e9,1e9,1e9], mx=[-1e9,-1e9,-1e9];
      for(k=0;k<pts.length;k++)for(var a=0;a<3;a++){
        if(pts[k][a]<mn[a])mn[a]=pts[k][a];
        if(pts[k][a]>mx[a])mx[a]=pts[k][a];
      }
      cd=RAPIER.ColliderDesc.cuboid((mx[0]-mn[0])/2,(mx[1]-mn[1])/2,(mx[2]-mn[2])/2)
        .setTranslation((mx[0]+mn[0])/2,(mx[1]+mn[1])/2,(mx[2]+mn[2])/2);
    }
    /* 重心压到轮轴高度附近：电池、电机都在底盘上，真车重心就这么低。
       重心越低，加速时越不会翘头 —— 这不是调参，是把配重放到它该在的地方。 */
    var wheelY=0;
    if(c.wheels.length){
      c.wheels.forEach(function(o){wheelY+=(o.m.position.y-c.pivotH)*S;});
      wheelY/=c.wheels.length;
    }
    var hs=[0.0,0.0,0.0];
    for(k=0;k<3;k++){
      var lo=1e9, hi=-1e9;
      for(var m2=0;m2<pts.length;m2++){if(pts[m2][k]<lo)lo=pts[m2][k];if(pts[m2][k]>hi)hi=pts[m2][k];}
      hs[k]=Math.max(0.03,(hi-lo)/2);
    }
    var Ix=c.m/12*(4*hs[1]*hs[1]+4*hs[2]*hs[2]);
    var Iy=c.m/12*(4*hs[0]*hs[0]+4*hs[2]*hs[2]);
    var Iz=c.m/12*(4*hs[0]*hs[0]+4*hs[1]*hs[1]);
    cd.setMassProperties(c.m,
      {x:0, y:wheelY+0.010, z:0},
      {x:Ix, y:Iy, z:Iz},
      {x:0,y:0,z:0,w:1});
    cd.setFriction(0.35).setRestitution(0);
    var col=w.createCollider(cd,rb);
    col.setCollisionGroups(rapGroup(i));

    c.body=rb;
    c.rap={wheels:[],halfB:0.12,R:0.04};

    var mW=c.m*0.08;                     // 轮子自重（车身压上去才是主要正压力）
    var xs=[], zs=[];
    c.wheels.forEach(function(o){
      var R=o.R*S;
      var lx=o.m.position.x*S, ly=(o.m.position.y-c.pivotH)*S, lz=o.m.position.z*S;
      var wp=qRot(rot,{x:lx,y:ly,z:lz});
      var wrb=w.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(pos.x+wp.x,pos.y+wp.y,pos.z+wp.z)
        .setRotation(rot)
        .setLinearDamping(0.0)
        .setAngularDamping(0.02)
        .setCcdEnabled(true));
      /* 圆柱的轴默认朝 Y，绕 Z 转 90° 才躺在左右方向上 —— 它只能滚，不能横着走 */
      var TW=Math.max(0.020,R*0.75);
      var cdy=RAPIER.ColliderDesc.cylinder(TW/2,R)
        .setRotation({x:0,y:0,z:Math.SQRT1_2,w:Math.SQRT1_2})
        .setMass(mW).setFriction(1.1).setRestitution(0);
      var wc=w.createCollider(cdy,wrb);
      wc.setCollisionGroups(rapGroup(i));
      var jd=RAPIER.JointData.revolute(
        {x:lx,y:ly,z:lz},                 // 车身上的挂点
        {x:0,y:0,z:0},                    // 轮心
        {x:1,y:0,z:0});                   // 只能绕左右轴转
      var j=w.createImpulseJoint(jd,rb,wrb,true);
      j.setContactsEnabled(false);        // 轮子和自己的车壳不互碰
      try{
        j.configureMotorModel(RAPIER.MotorModel.ForceBased);
        j.configureMotorVelocity(0,RAP_MOTORF);
      }catch(e){}
      c.rap.wheels.push({rb:wrb,joint:j,R:R,lx:lx,ly:ly,lz:lz,side:lx>=0?1:-1});
      c.rap.R=R;
      xs.push(lx); zs.push(lz);
    });
    if(xs.length>1){
      c.rap.halfB=Math.max(0.05,(Math.max.apply(null,xs)-Math.min.apply(null,xs))/2);
    }
    c.bodyGround=-(c.oy*S)+ (wLow<1e8?wLow:0);
    return rb;
  }""", "engBuildBody → 车身 + 四轮")

# ---------------------------------------------------------------- 5. engBuildFork
rep_func("engBuildFork", """  /* 叉子：独立刚体，单孔铰链挂在车头。
     它有质量、有重力、有地面 —— 于是它自己会落下去贴地，
     被对方铲起来会翻，被压住会把力经铰链传给车身。这些都不需要规则。 */
  function engBuildFork(c,i){
    var S=ENG_SCALE, w=ENG.world;
    var src=(c.forkAll&&c.forkAll.length>=9)?c.forkAll:c.fork;
    if(!src||src.length<9)return null;
    var pts=[], k;
    for(k=0;k<src.length;k+=3)pts.push([src[k]*S,(src[k+1]-c.pivotH)*S,src[k+2]*S]);
    var flat=new Float32Array(pts.length*3);
    for(k=0;k<pts.length;k++){flat[k*3]=pts[k][0];flat[k*3+1]=pts[k][1];flat[k*3+2]=pts[k][2];}
    var cd=RAPIER.ColliderDesc.convexHull(flat);
    if(!cd)return null;
    var fx=c.fwd.x, fz=c.fwd.z, al=Math.hypot(fx,fz)||1; fx/=al; fz/=al;
    /* 铰链点：叉子点云里最靠近车体中心的那个点（叉根） */
    var best=0, bd=1e18;
    for(k=0;k<pts.length;k++){
      var dx=pts[k][0]-c.cgx*S, dz=pts[k][2]-c.cgz*S, d2=dx*dx+dz*dz;
      if(d2<bd){bd=d2;best=k;}
    }
    var pv=pts[best];
    var q=c.group.quaternion;
    var pos={x:c.x*S,y:c.oy*S,z:c.z*S}, rot={x:q.x,y:q.y,z:q.z,w:q.w};
    var fb=w.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
      .setTranslation(pos.x,pos.y,pos.z)
      .setRotation(rot)
      .setLinearDamping(0.05)
      .setAngularDamping(0.25)
      .setCcdEnabled(true));
    cd.setMass(c.m*0.05).setFriction(0.5).setRestitution(0);
    var fc=w.createCollider(cd,fb);
    fc.setCollisionGroups(rapGroup(i));
    var jd=RAPIER.JointData.revolute(
      {x:pv[0],y:pv[1],z:pv[2]},
      {x:pv[0],y:pv[1],z:pv[2]},
      {x:-fz,y:0,z:fx});
    var j=w.createImpulseJoint(jd,c.body,fb,true);
    j.setContactsEnabled(false);
    c.forkBody=fb; c.forkJoint=j;
    return fb;
  }""", "engBuildFork → 铰链叉子")

# ---------------------------------------------------------------- 6. engSync
rep_func("engSync", """  function engSync(c){
    var b=c.body;
    if(!b)return;
    var S=1/ENG_SCALE;
    var p=b.translation(), r=b.rotation(), v=b.linvel(), av=b.angvel();
    c.x=p.x*S; c.oy=p.y*S; c.z=p.z*S;
    c.vx=v.x*S; c.vy=v.y*S; c.vz=v.z*S;
    c.q.set(r.x,r.y,r.z,r.w);
    var f=vT3.set(c.fwd.x,0,c.fwd.z).applyQuaternion(c.q);
    c.h=Math.atan2(f.x,f.z)-Math.atan2(c.fwd.x,c.fwd.z);
    qTmp.setFromAxisAngle(upV,-c.h); c.q.premultiply(qTmp).normalize();
    c.group.quaternion.setFromAxisAngle(upV,c.h).multiply(c.q);
    c.group.position.set(c.x,c.oy,c.z);
    vT2.set(c.cgx,c.cgy,c.cgz).applyQuaternion(c.group.quaternion);
    c.gx=c.x+vT2.x; c.gy=c.oy+vT2.y; c.gz=c.z+vT2.z;
    var upv=vT1.set(0,1,0).applyQuaternion(c.q);
    c.pitch=Math.atan2(upv.z,upv.y); c.roll=Math.atan2(-upv.x,upv.y);
    c.w=av.y; c.wx=av.x; c.wz=av.z;
    c.y=c.oy+c.bodyLow;
  }""", "engSync → 从引擎读回")

# ---------------------------------------------------------------- 7. physStep
rep_func("physStep", """  /* ================= 真物理步进 =================
     一帧拆成若干 1/120 秒的子步。每个子步只做两件事：
     ① 告诉每个轮子"你想转多快"（马达自己出力，上限是抓地）
     ② 让引擎自己积分
     位置、姿态、碰撞、打滑、被挡住 —— 全部是引擎算出来的，脚本不碰。 */
  function physStep(dt){
    if(!ENG)return;
    var h=1/120, n=Math.min(5,Math.max(1,Math.round(dt/h)));
    ENG.world.timestep=h;
    var i,k,c;
    for(k=0;k<n;k++){
      for(i=0;i<cars.length;i++){
        c=cars[i];
        if(!c.rap||!c.rap.wheels.length)continue;
        var v=c.inF*RAP_MAXV;            // 前进/后退：四个轮子同向
        var yaw=c.inT*RAP_MAXYAW;        // 左右：一侧正转、一侧反转
        for(var j=0;j<c.rap.wheels.length;j++){
          var o=c.rap.wheels[j];
          /* 车绕自己中心转时，左右两侧的点本来就一前一后 —— 差速不是规则，是几何 */
          var vWant=v-yaw*c.rap.halfB*o.side;
          o.joint.configureMotorVelocity(vWant/o.R,RAP_MOTORF);
        }
      }
      ENG.world.step();
    }
    for(i=0;i<cars.length;i++){c=cars[i];if(c.body)engSync(c);}
  }""", "physStep → Rapier 驱动")

# ---------------------------------------------------------------- 8. 进场等待引擎就绪
rep("""  function enter(specs, playerIdx){
    if(!ready){build();ready=true;}""",
    """  function enter(specs, playerIdx){
    /* 引擎的 wasm 是异步初始化的。没就绪就先等它，等好了再进场，
       免得车建到一半没有物理体。 */
    if(USE_ENGINE&&!RAP_READY){
      var _args=Array.prototype.slice.call(arguments);
      tip('物理引擎加载中…');
      rapInit().then(function(){enter.apply(null,_args);});
      return false;
    }
    if(!ready){build();ready=true;}""", "进场等待引擎")

# ---------------------------------------------------------------- 9. 删车时的清理
rep("""    cars.forEach(function(c){
      root.remove(c.group);
      if(ENG){
        if(c.forkHinge)ENG.world.removeConstraint(c.forkHinge);
        if(c.forkBody)ENG.world.removeBody(c.forkBody);
        if(c.body)ENG.world.removeBody(c.body);
      }
      c.body=null; c.forkBody=null; c.forkHinge=null;
    });""",
    """    cars.forEach(function(c){
      root.remove(c.group);
      if(ENG){
        if(c.forkJoint)ENG.world.removeImpulseJoint(c.forkJoint,true);
        if(c.forkBody)ENG.world.removeRigidBody(c.forkBody);
        if(c.rap&&c.rap.wheels)for(var wi=0;wi<c.rap.wheels.length;wi++)
          ENG.world.removeImpulseJoint(c.rap.wheels[wi].joint,true);
        for(var rr=0;rr<4;rr++){}
        if(c.body)ENG.world.removeRigidBody(c.body);
      }
      c.body=null; c.forkBody=null; c.forkJoint=null; c.rap=null;
    });""", "删车清理")

# ---------------------------------------------------------------- 10. 进场建体
rep("""      if(USE_ENGINE){
        c.body=engBuildBody(c);
        c.body.position.set(c.x*ENG_SCALE,c.oy*ENG_SCALE,c.z*ENG_SCALE);
        c.body.quaternion.copy(c.group.quaternion);
        c.body.collisionFilterGroup=engGroup(i); c.body.collisionFilterMask=engMask(i);
        ENG.world.addBody(c.body);
        if(engBuildFork(c,i)){
          /* 叉子初始跟车身同姿态，位置由铰链约束在下一步收敛 */
          c.forkBody.position.copy(c.body.position);
          c.forkBody.quaternion.copy(c.body.quaternion);
          ENG.world.addBody(c.forkBody);
          ENG.world.addConstraint(c.forkHinge);
        }
      }""",
    """      if(USE_ENGINE&&ENG){
        engBuildBody(c,i);
        engBuildFork(c,i);
      }""", "进场建体")

# ---------------------------------------------------------------- 11. 复位
rep("""      if(USE_ENGINE&&c.body){
        c.body.position.set(c.x*ENG_SCALE,c.oy*ENG_SCALE,c.z*ENG_SCALE);
        c.body.quaternion.copy(c.group.quaternion);
        c.body.velocity.setZero(); c.body.angularVelocity.setZero();
        c.body.force.setZero(); c.body.torque.setZero();
        c.body.wakeUp();
        if(c.forkBody){
          c.forkBody.position.copy(c.body.position);
          c.forkBody.quaternion.copy(c.body.quaternion);
          c.forkBody.velocity.setZero(); c.forkBody.angularVelocity.setZero();
          c.forkBody.wakeUp();
        }
      }""",
    """      if(USE_ENGINE&&c.body)engResetBody(c);""", "复位")

# ---------------------------------------------------------------- 12. engResetBody 定义
rep("""  var ENG_GROUND=null;""",
    """  var ENG_GROUND=null;
  /* 把引擎里的车搬回起点：车身、四个轮子、叉子全部就位、速度清零。 */
  function engResetBody(c){
    if(!c.body)return;
    var S=ENG_SCALE, q=c.group.quaternion;
    var p={x:c.x*S,y:c.oy*S,z:c.z*S};
    var r={x:q.x,y:q.y,z:q.z,w:q.w};
    var zero={x:0,y:0,z:0};
    c.body.setTranslation(p,true); c.body.setRotation(r,true);
    c.body.setLinvel(zero,true); c.body.setAngvel(zero,true); c.body.wakeUp();
    if(c.rap&&c.rap.wheels)for(var i=0;i<c.rap.wheels.length;i++){
      var o=c.rap.wheels[i];
      var wp=qRot(r,{x:o.lx,y:o.ly,z:o.lz});
      o.rb.setTranslation({x:p.x+wp.x,y:p.y+wp.y,z:p.z+wp.z},true);
      o.rb.setRotation(r,true);
      o.rb.setLinvel(zero,true); o.rb.setAngvel(zero,true); o.rb.wakeUp();
    }
    if(c.forkBody){
      c.forkBody.setTranslation(p,true); c.forkBody.setRotation(r,true);
      c.forkBody.setLinvel(zero,true); c.forkBody.setAngvel(zero,true);
      c.forkBody.wakeUp();
    }
  }""", "engResetBody")

io.open(DST, "w", encoding="utf-8").write(s)
print("写入", DST, len(s), "字节")

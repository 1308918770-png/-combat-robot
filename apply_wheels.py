# -*- coding: utf-8 -*-
"""把"焊在车身上的死球轮"改成"真会转的轮子"。
逻辑改动，不是调参：
  1. 轮子从车身凸包里拆出来，变成独立刚体，用一根轴(铰链)装在车上
  2. 脚本给的不是推力，是让轮子转的扭矩 —— 跟真车一样
  3. 牵引、侧向抓地、滚阻全部由接触摩擦自己算
  4. 摩擦按材质分开：轮胎抓地、车壳蹭地
"""
import io, sys, os

P = "assembly_template_physics.html"
src = io.open(P, encoding="utf-8").read()
n = 0

def sub(old, new, tag):
    global src, n
    assert src.count(old) == 1, "命中 %d 次: %s" % (src.count(old), tag)
    src = src.replace(old, new)
    n += 1
    print("OK  ", tag)

# ---------- 1. 声明材质表 ----------
sub(
"""  function engMask(i){return -1 & ~engGroup(i);}""",
"""  function engMask(i){return -1 & ~engGroup(i);}
  var ENG_MAT=null;                       // 地面 / 轮胎 / 车壳三种接触材质""",
"声明材质表")

# ---------- 2. 摩擦按材质分开 ----------
sub(
"""      w.defaultContactMaterial.friction=1e-6;
      w.defaultContactMaterial.restitution=0;""",
"""      /* 摩擦不能全世界一刀切。
         上一版为了让"不会转的球轮"别被地面粘住，把全世界摩擦调成了 1e-6，
         代价是整个地板变成冰面：松油门不停、转弯侧滑、转起来像陀螺。
         现在轮子是真会转的，摩擦必须回来，而且要按部件分开：
         轮胎要抓地，车壳只是蹭地，叉子是钢贴地。 */
      var mGnd=new CANNON.Material('gnd'), mTire=new CANNON.Material('tire'), mHull=new CANNON.Material('hull');
      w.addContactMaterial(new CANNON.ContactMaterial(mTire,mGnd,{friction:1.15,restitution:0,frictionEquationStiffness:1e8,frictionEquationRelaxation:3}));
      w.addContactMaterial(new CANNON.ContactMaterial(mHull,mGnd,{friction:0.45,restitution:0}));
      w.addContactMaterial(new CANNON.ContactMaterial(mHull,mHull,{friction:0.50,restitution:0}));
      w.addContactMaterial(new CANNON.ContactMaterial(mTire,mHull,{friction:0.80,restitution:0}));
      ENG_MAT={gnd:mGnd,tire:mTire,hull:mHull};
      w.defaultContactMaterial.friction=0.45;
      w.defaultContactMaterial.restitution=0;""",
"摩擦按材质分")

# ---------- 3. 地面用地面材质 ----------
sub(
"""      gnd.collisionFilterGroup=-1; gnd.collisionFilterMask=-1;
      w.addBody(gnd);""",
"""      gnd.collisionFilterGroup=-1; gnd.collisionFilterMask=-1;
      gnd.material=mGnd;
      w.addBody(gnd);""",
"地面材质")

# ---------- 4. 轮子不再焊进车身 ----------
sub(
"""    /* 轮子：球，比圆柱稳定 */
    c.wheels.forEach(function(w){
      var p=w.m.position;
      b.addShape(new CANNON.Sphere(w.R*S),new CANNON.Vec3(p.x*S,(p.y-c.pivotH)*S,p.z*S));
    });""",
"""    /* 轮子：球，比圆柱稳定 */
    c.wheels.forEach(function(w){
      var p=w.m.position;
      if(PHYS_MODE){
        /* 真物理里轮子不能焊进车身。焊进去的球跟车身共用同一个角速度，
           它永远不会自转；不会自转的球只能在地上滑，一给摩擦就被粘死。
           这里只记下轮心的车身局部坐标，轮子刚体在装车时单独建。 */
        w.engOff=new CANNON.Vec3(p.x*S,(p.y-c.pivotH)*S,p.z*S);
        return;
      }
      b.addShape(new CANNON.Sphere(w.R*S),new CANNON.Vec3(p.x*S,(p.y-c.pivotH)*S,p.z*S));
    });""",
"轮子拆出车身")

# ---------- 5. 最低点要把轮子算进去 ----------
sub(
"""    var lowest=0;
    b.shapes.forEach(function(sh,si){""",
"""    var lowest=0;
    if(PHYS_MODE)c.wheels.forEach(function(w){var lo=w.engOff.y-w.R*S; if(lo<lowest)lowest=lo;});
    b.shapes.forEach(function(sh,si){""",
"最低点含轮子")

# ---------- 6. 建轮子刚体 + 轴 ----------
sub(
"""  /* 叉子：独立刚体 + 单孔铰链连到车身。""",
"""  /* 轮子：每只一个球刚体，用一根横轴装在车身上，只能绕这根轴转。
     这就是真车的样子：车身不转，轮子转，靠摩擦把地面往后蹬。
     轮心正好落在轴上，所以它不像叉子那样有偏心重力一直拽铰链。 */
  function engBuildWheels(c,i){
    var S=ENG_SCALE, b=c.body;
    c.wBodies=[]; c.wHinges=[];
    var mW=c.m*0.07;                      // 单轮：轮毂+胎约占车重 7%（真机量级）
    c.wheels.forEach(function(w){
      var wb=new CANNON.Body({mass:mW});
      wb.material=ENG_MAT?ENG_MAT.tire:null;
      wb.addShape(new CANNON.Sphere(w.R*S));
      wb.linearDamping=0;
      /* 轴承摩擦 + 轮胎滚阻。给一点点，松油门才会慢慢停；
         给成 0 就是在冰上滑行，永远不停。 */
      wb.angularDamping=0.12;
      wb.collisionFilterGroup=engGroup(i); wb.collisionFilterMask=engMask(i);
      var off=w.engOff;
      var wp=new CANNON.Vec3(); b.quaternion.vmult(off,wp); wp.vadd(b.position,wp);
      wb.position.copy(wp);
      wb.quaternion.copy(b.quaternion);
      /* 轮轴 = 车身的左右方向（模型 x 轴）。轮子绕它转，其余两个方向被锁死。 */
      var ax=new CANNON.Vec3(1,0,0);
      var hg=new CANNON.HingeConstraint(b,wb,{
        pivotA:off, pivotB:new CANNON.Vec3(0,0,0),
        axisA:ax, axisB:ax
      });
      w.engBody=wb; w.engHinge=hg;
      c.wBodies.push(wb); c.wHinges.push(hg);
    });
    return c.wBodies.length>0;
  }
  /* 叉子：独立刚体 + 单孔铰链连到车身。""",
"新增建轮子函数")

# ---------- 7. 装车时把轮子加进世界 ----------
sub(
"""        c.body.collisionFilterGroup=engGroup(i); c.body.collisionFilterMask=engMask(i);
        ENG.world.addBody(c.body);""",
"""        c.body.collisionFilterGroup=engGroup(i); c.body.collisionFilterMask=engMask(i);
        c.body.material=ENG_MAT?ENG_MAT.hull:null;
        ENG.world.addBody(c.body);
        if(PHYS_MODE&&engBuildWheels(c,i)){
          c.wBodies.forEach(function(wb){ENG.world.addBody(wb);});
          c.wHinges.forEach(function(hg){ENG.world.addConstraint(hg);});
        }""",
"装车时加轮子")

# ---------- 8. 叉子也用车身材质 ----------
sub(
"""    fb.collisionFilterGroup=engGroup(i); fb.collisionFilterMask=engMask(i);
    engAddHull(fb,pts);""",
"""    fb.collisionFilterGroup=engGroup(i); fb.collisionFilterMask=engMask(i);
    fb.material=ENG_MAT?ENG_MAT.hull:null;
    engAddHull(fb,pts);""",
"叉子材质")

# ---------- 9. 车身阻尼：从"硬刹车"改成"空气" ----------
sub(
"""    b.linearDamping=PHYS_MODE?.6:.05;
    b.angularDamping=PHYS_MODE?.04:.25;""",
"""    /* 0.6 是我上一版拿来"让车停得住"的假刹车，等于空气密度像水。
       真实的车是靠轮子滚阻和地面摩擦停下来的，不是靠空气。 */
    b.linearDamping=PHYS_MODE?.02:.05;
    b.angularDamping=PHYS_MODE?.06:.25;""",
"车身阻尼")

# ---------- 10. 每步清轮子的力/力矩 ----------
sub(
"""        if(c.forkBody){c.forkBody.force.setZero();c.forkBody.torque.setZero();c.forkBody.wakeUp();}""",
"""        if(c.forkBody){c.forkBody.force.setZero();c.forkBody.torque.setZero();c.forkBody.wakeUp();}
        if(c.wBodies)for(var q=0;q<c.wBodies.length;q++){var wbq=c.wBodies[q];wbq.force.setZero();wbq.torque.setZero();wbq.wakeUp();}""",
"清轮子力")

# ---------- 11. 施力改成施扭矩 ----------
sub(
"""        for(var wi=0;wi<nW;wi++){
          w=c.wheels[wi];
          var lp=new CANNON.Vec3(w.m.position.x*S,(w.m.position.y-c.pivotH)*S,w.m.position.z*S);
          b.quaternion.vmult(lp,lp); lp.vadd(b.position,lp);
          /* 只有压在地面上的轮子才吃得上驱动力。
             悬空、或者翻了轮子朝天，轮底离地很远，这里就没有力 ——
             不是「翻车后禁止加速」的规则，是轮子本来就蹬不到地面。 */
          var footY=lp.y-w.R*S;
          if(footY>0.008)continue;
          /* 推力作用在轮心，不是地面接地点。
             施在接地点等于用一根杆在地面上推滑块：地面摩擦会先吃掉一大半，
             实测 9.35N 的油门只剩 0.04m/s 的响应，车几乎不动。
             轮胎真正干的事是把扭矩变成地面的静摩擦反力，作用在轮轴上，
             大小上限就是 μN —— 这就是下面 Fmax 的来历。 */
          var rel=new CANNON.Vec3(lp.x-b.position.x,lp.y-b.position.y,lp.z-b.position.z);
          /* x>0 是车的左边（车头朝 -z）。左转要给左边减速、右边加速，
             所以左边减、右边加 —— 车头被拧向 +x，就是左转。 */
          var side=w.m.position.x>=0?1:-1;
          var f=per-side*perTurn;
          b.applyForce(new CANNON.Vec3(fw.x*f,0,fw.z*f),rel);
        }""",
"""        /* 轮子是独立刚体，所以这里给的不是推力，是「让轮子转起来的扭矩」。
           跟真车一模一样：电机拧轮子 → 轮子把地面往后蹬 → 地面把车往前送。
           到底能推出多大的力，由轮子和地面之间的摩擦自己算，不再由脚本假装知道。 */
        var axW=new CANNON.Vec3(1,0,0);
        b.quaternion.vmult(axW,axW);                  // 轮轴在世界里的方向
        for(var wi=0;wi<nW;wi++){
          w=c.wheels[wi];
          var wb=w.engBody; if(!wb)continue;
          /* 轮子自己离地就不出力：看轮子刚体自己的高度，不是看车身。
             翻车后轮子朝天，这里自然什么都不给 —— 不是规则，是蹬不到地。 */
          if(wb.position.y-w.R*S>0.010)continue;
          /* x>0 是车的左边（车头朝 -z）。左转要给左边减速、右边加速，
             所以左边减、右边加 —— 车头被拧向 +x，就是左转。 */
          var side=w.m.position.x>=0?1:-1;
          var f=per-side*perTurn;
          var tq=f*w.R;                               // 力 × 半径 = 扭矩
          /* 电机有转速上限，不是无级变速。到了上限就断油，不然轮子会越转越快。 */
          var spin=wb.angularVelocity.dot(axW);
          var wMax=6/w.R;
          if((spin>wMax&&tq>0)||(spin<-wMax&&tq<0))tq=0;
          wb.torque.vadd(axW.scale(tq),wb.torque);
        }""",
"施力改施扭矩")

io.open(P, "w", encoding="utf-8").write(src)
print("--- 共 %d 处" % n)

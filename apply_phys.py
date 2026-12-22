# -*- coding: utf-8 -*-
"""在 assembly_template_physics.html 上一次装好「真物理模式」。
每次修改都断言锚点存在，任何一条不匹配就整体不写盘，避免改坏文件。"""
import io, sys

P = 'assembly_template_physics.html'
s = io.open(P, encoding='utf-8').read()
edits = []

def rep(old, new, tag):
    global s
    if old not in s:
        print('MISS:', tag)
        sys.exit(1)
    if s.count(old) != 1:
        print('DUP:', tag, s.count(old))
        sys.exit(1)
    s = s.replace(old, new)
    edits.append(tag)

# 1. 模式开关
rep(
"var USE_ENGINE = !/[?&]engine=0(?:&|$)/.test(location.search);\n"
"(function(){var t=document.getElementById('engTag');if(t){t.textContent=USE_ENGINE?'引擎物理':'原物理';t.style.color=USE_ENGINE?'#7fd6a8':'#e0a860';t.style.borderColor=USE_ENGINE?'#3d7d5e':'#8a6a3a';}})();",
"var USE_ENGINE = !/[?&]engine=0(?:&|$)/.test(location.search);\n"
"/* 真物理模式：车的位置、姿态、速度全部由引擎积分，脚本只给力。\n"
"   ？phys=1 打开；不带参数就是原来的版本，互不影响。 */\n"
"var PHYS_MODE = /[?&]phys=1(?:&|$)/.test(location.search);\n"
"(function(){var t=document.getElementById('engTag');if(t){\n"
"  t.textContent = PHYS_MODE?'真物理':(USE_ENGINE?'引擎物理':'原物理');\n"
"  t.style.color = PHYS_MODE?'#7fd6a8':(USE_ENGINE?'#7fd6a8':'#e0a860');\n"
"  t.style.borderColor = PHYS_MODE?'#3d7d5e':(USE_ENGINE?'#3d7d5e':'#8a6a3a');}})();",
'开关')

# 2. 碰撞掩码
rep(
"  function engMask(i){return EG_ALL & ~engGroup(i);}",
"  /* 每台车占一个分组位，只排除自己那一位（同车的叉子和车身不互碰）。\n"
"     原来用「所有在场车的位并集」，单台车时并集就等于自己，掩码成了 0，\n"
"     车谁都不碰、包括地面和墙，直接穿过地板往下掉。 */\n"
"  function engMask(i){return -1 & ~engGroup(i);}",
'掩码')

# 3. engInit 的世界
rep(
"""  function engInit(){
    if(ENG)return;
    var w=new CANNON.World();
    w.gravity.set(0,0,0);                  // 车身重力由脚本管；叉子自重脚本每帧施加""",
"""  function engInit(){
    if(ENG)return;
    var w=new CANNON.World();
    if(PHYS_MODE){
      /* —— 真物理：这个世界就是唯一的世界 ——
         重力、地面、墙都在里面。车在这里是真刚体：脚本不再决定它在哪，
         只通过轮子给它力。于是「被挡住走不动」「被压住停转」「翻了就是翻了」
         都不需要规则 —— 它们本来就只能这么发生。 */
      w.gravity.set(0,-11,0);              // 与脚本同一量级（mm 制 11000 → m 制 11）
      w.solver.iterations=24;
      w.defaultContactMaterial.friction=.62;   // 泡沫胎/木地板量级
      w.defaultContactMaterial.restitution=0;
      /* cannon 0.6.2 的接触刚度是 World 级属性，Material 上那个字段它不读 */
      w.contactEquationStiffness=1e7;
      w.contactEquationRelaxation=3;
      w.frictionEquationStiffness=1e7;
      w.frictionEquationRelaxation=3;
      w.allowSleep=false;
      var S0=ENG_SCALE;
      /* 地面：无限平面，法线朝上。Plane 默认法线 +Z，绕 X 轴 -90° 才是 +Y。
         分组放到全 1：车是按「每台车一位」分组、掩码里排掉自己那一位的，
         地面若留在默认 group=1，会被车的掩码筛掉，车直接穿地。 */
      var gnd=new CANNON.Body({mass:0});
      gnd.addShape(new CANNON.Plane());
      gnd.quaternion.setFromAxisAngle(new CANNON.Vec3(1,0,0),-Math.PI/2);
      gnd.collisionFilterGroup=-1; gnd.collisionFilterMask=-1;
      w.addBody(gnd);
      ENG_GROUND=gnd;
      /* 四面墙：和场地尺寸一致的内侧挡板，质量 0 = 不动 */
      var halfL=LIM*S0, hWall=WH*S0, tWall=.25;
      [[0,-(halfL+tWall)],[0,halfL+tWall],[-(halfL+tWall),0],[halfL+tWall,0]].forEach(function(p){
        var b=new CANNON.Body({mass:0});
        var alongZ=(p[1]!==0);
        b.addShape(new CANNON.Box(new CANNON.Vec3(
          alongZ?halfL+2*tWall:tWall, hWall, alongZ?tWall:halfL+2*tWall)));
        b.position.set(p[0],hWall,p[1]);
        b.collisionFilterGroup=-1; b.collisionFilterMask=-1;
        w.addBody(b);
      });
      ENG={world:w};
      return;
    }
    w.gravity.set(0,0,0);                  // 车身重力由脚本管；叉子自重脚本每帧施加""",
'世界')

# 4. engBuildBody 阻尼 + 车壳削平
rep(
"""  function engBuildBody(c){
    var S=ENG_SCALE, b=new CANNON.Body({mass:c.m});
    b.linearDamping=.05; b.angularDamping=.25;""",
"""  function engBuildBody(c){
    var S=ENG_SCALE, b=new CANNON.Body({mass:c.m});
    b.linearDamping=PHYS_MODE?.01:.05;
    b.angularDamping=PHYS_MODE?.04:.25;""",
'阻尼')

rep(
"""    var pts=[];
    for(var i=0;i<c.cp.length;i+=3)pts.push([c.cp[i]*S,c.cp[i+1]*S,c.cp[i+2]*S]);
    engAddHull(b,pts);""",
"""    var pts=[];
    for(var i=0;i<c.cp.length;i+=3)pts.push([c.cp[i]*S,c.cp[i+1]*S,c.cp[i+2]*S]);
    if(PHYS_MODE){
      /* 站立时接地的只能是轮胎。
         车壳凸包含底盘，底盘通常比轮胎底还低一点点；只要它更低，车就是
         「车壳坐在地上、四个轮子悬空」，给油也不走。
         这里把过低的顶点夹到轮胎底面以上 3mm —— 不是整体抬高（那会让车壳
         和外观整体错位），只削平底部，凸包形状保留。
         翻车时车壳照样碰地，一点没损失。 */
      var wLow=1e9, q;
      c.wheels.forEach(function(w){var v=(w.m.position.y-w.R-c.pivotH)*S; if(v<wLow)wLow=v;});
      if(wLow<1e8){
        var floorY=wLow+0.003;
        for(q=0;q<pts.length;q++)if(pts[q][1]<floorY)pts[q][1]=floorY;
      }
    }
    engAddHull(b,pts);""",
'削平')

# 5. engDetect 分流
rep(
"""  function engDetect(dt){
    if(!ENG||!cars.length)return;
    var S=ENG_SCALE, i, c, b, ch, sh;""",
"""  function engDetect(dt){
    if(!ENG||!cars.length)return;
    if(PHYS_MODE){physStep(dt);return;}
    var S=ENG_SCALE, i, c, b, ch, sh;""",
'分流')

# 6. engStep -> physStep
rep(
"""  function engStep(dt){
    /* 固定小步长：轮子半径只有 20mm，而车最快 5.8m/s，1/60 步要走 97mm，
       一步就跨过轮子整个半径 → 穿地。用 1/300 固定步（每步 <20mm），
       每帧最多补 8 步，球轮才不会穿进地板被锁死。 */
    var h=1/300, n=Math.min(8,Math.max(1,Math.ceil(dt/h)));
    for(var i=0;i<n;i++)ENG.world.step(h);
    cars.forEach(function(c){if(c.body)engSync(c);});
  }""",
"""  var ENG_GROUND=null;
  /* ================= 真物理步进 =================
     这里只做三件事：清力、给轮子施力、让步长自己跑。
     没有位置积分、没有接触求解、没有姿态修正 —— 那些全在引擎里。
     物理上只发生一件事：轮胎接地处给地面一个推力，地面回一个反作用力。
     车会不会翘头、会不会打滑、撞墙会不会被挡住，都是这个力自然的结果。 */
  function physStep(dt){
    var S=ENG_SCALE, i, k, c, b, w;
    /* 1. 清掉上一帧的力（引擎不自动清） */
    for(i=0;i<cars.length;i++){
      c=cars[i]; b=c.body; if(!b)continue;
      b.force.setZero(); b.torque.setZero(); b.wakeUp();
      if(c.forkBody){c.forkBody.force.setZero();c.forkBody.torque.setZero();c.forkBody.wakeUp();}
    }
    /* 2. 每台车：把「油门多大、往哪拐」变成轮胎接地点上的力 */
    for(i=0;i<cars.length;i++){
      c=cars[i]; b=c.body;
      if(!b){c.fx=c.fwd.x; c.fz=c.fwd.z; continue;}
      /* 车头方向从物理姿态里取（车翻了就跟着翻，不会「头朝一边、走另一边」） */
      var fw=new CANNON.Vec3(c.fwd.x,0,c.fwd.z);
      b.quaternion.vmult(fw,fw); fw.y=0;
      var fl=Math.sqrt(fw.x*fw.x+fw.z*fw.z);
      if(fl<1e-6){fw.set(0,0,1);fl=1;}
      fw.x/=fl; fw.z/=fl;
      c.fx=fw.x; c.fz=fw.z;
      if(!c.wheels.length)continue;
      /* 想使的劲：油门 × 电机加速度 × 自重，再被抓地上限卡住。
         上限 = 轮胎摩擦系数 × 正压力；给多了就是原地打滑，多出来的轮胎吃不下。 */
      var Ftot=c.inF*(ACC/1000)*c.m;
      var Fmax=MU_TIRE*c.m*11;
      if(Ftot>Fmax)Ftot=Fmax; else if(Ftot<-Fmax)Ftot=-Fmax;
      var nW=c.wheels.length, per=Ftot/nW;
      var kS=c.inT*.9;                     // 差速转向：一侧快、一侧慢，车头被拧过去
      for(k=0;k<nW;k++){
        w=c.wheels[k];
        /* 轮心世界坐标：局部偏移按物理姿态转过去，再加车身原点 */
        var lp=new CANNON.Vec3(w.m.position.x*S,(w.m.position.y-c.pivotH)*S,w.m.position.z*S);
        b.quaternion.vmult(lp,lp); lp.vadd(b.position,lp);
        /* 接地点 = 轮心正下方一个半径。力施在这里、不是质心 ——
           力线在重心下方，前推后拽，翘头就是这个力臂自己算出来的。 */
        var gr=new CANNON.Vec3(lp.x,lp.y-w.R*S,lp.z);
        var rel=new CANNON.Vec3(gr.x-b.position.x,gr.y-b.position.y,gr.z-b.position.z);
        var side=w.m.position.x>=0?1:-1;
        var f=per*(1+side*kS);
        b.applyForce(new CANNON.Vec3(fw.x*f,0,fw.z*f),rel);
      }
    }
    /* 3. 让步长自己跑：引擎的定步长累积器，固定 1/120 秒。
       轮子半径 20mm、车速最快 3.8m/s，一帧要走 60mm，一步算完必穿地。 */
    ENG.world.step(1/120, Math.min(Math.max(dt,1/240),.034), 4);
    for(i=0;i<cars.length;i++){c=cars[i];if(c.body)engSync(c);}
  }""",
'步进')

# 7. drive 分流
rep(
"""    var spd=Math.hypot(c.vx,c.vz);

    /* 抓地：轮胎能传多少力，取决于地面实际给了轮胎多少法向支持（Nw）。""",
"""    var spd=Math.hypot(c.vx,c.vz);

    if(PHYS_MODE){
      /* 真物理：这里只声明「想使多大劲、往哪拐」，力在 physStep 里施加到接地点。
         不积分位置、不改速度 —— 车在哪、朝哪、翻不翻，全由引擎算。
         grip/Nw 只留给 HUD 和武器判定读，不参与求解。 */
      c.grip=1; c.Nw=c.m*GRAV;
    }else{

    /* 抓地：轮胎能传多少力，取决于地面实际给了轮胎多少法向支持（Nw）。""",
'drive头')

rep(
"""    rollState(c,dt);
    rigidStep(c,dt);""",
"""    rollState(c,dt);
    rigidStep(c,dt);
    }""",
'drive尾')

# 8. tick 跳过脚本碰撞
rep(
"""    crateTick(dt);
    /* 车-车位置分离要在墙之前：推到墙角时若被墙夹住，后面的 wallStep 会把位置再收回来 */
    carSep();""",
"""    crateTick(dt);
    /* 真物理下，位置分离、墙、静止吸附一律不做：它们都在直接改位置/改速度，
       而位置和速度现在只归引擎管。被墙挡住是墙给了反力，不是谁把车拉回来。 */
    if(!PHYS_MODE){
    /* 车-车位置分离要在墙之前：推到墙角时若被墙夹住，后面的 wallStep 会把位置再收回来 */
    carSep();""",
'tick头')

rep(
"""    cars.forEach(function(c){wallStep(c,dt);});
    /* 静止吸附：没有油门、也没碰到任何东西的车，不该自己慢慢滑走。""",
"""    cars.forEach(function(c){wallStep(c,dt);});
    }
    /* 静止吸附：没有油门、也没碰到任何东西的车，不该自己慢慢滑走。""",
'tick尾')

io.open(P,'w',encoding='utf-8').write(s)
print('OK:', ', '.join(edits))
print('lines:', s.count('\n')+1)

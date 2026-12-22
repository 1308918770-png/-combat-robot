/* 纯物理实验：圆柱轮 + 真实轴 + 差速
   目的：只回答三个问题
   1) 圆柱轮用引擎的轴关节能不能被约束住（不发散）
   2) 给目标转速，车能不能从静止加速、能不能收住
   3) 左右轮给相反转速，车能不能原地转；给相同转速，能不能直走
   单位用米，和页面里的毫米制无关，纯粹验证结构。
*/
var C = require('./vendor/cannon.min.js');

var world = new C.World();
world.gravity.set(0, -9.81, 0);
world.broadphase = new C.NaiveBroadphase();
world.solver.iterations = 40;
world.solver.tolerance = 0.001;
world.defaultContactMaterial.friction = 0.4;

/* 分组：地面 1 / 车身 2 / 轮子 4
   车身和轮子不互相碰撞，但都要和地面碰撞 */
var G_GROUND = 1, G_CHASSIS = 2, G_WHEEL = 4;

var ground = new C.Body({ mass: 0 });
ground.addShape(new C.Plane());
ground.quaternion.setFromAxisAngle(new C.Vec3(1, 0, 0), -Math.PI / 2);
ground.collisionFilterGroup = G_GROUND;
ground.collisionFilterMask = -1;
world.addBody(ground);

var chassis = new C.Body({ mass: 3 });
chassis.addShape(new C.Box(new C.Vec3(0.15, 0.04, 0.20)));
chassis.position.set(0, 0.10, 0);
chassis.collisionFilterGroup = G_CHASSIS;
chassis.collisionFilterMask = G_GROUND;
world.addBody(chassis);

var R = 0.04, W = 0.03, mW = 0.12;
var B = 0.32;            // 轮距
var wheelY = -0.055;     // 挂点相对车身中心
var wheels = [];

var L = 0.14;              // 前后轴距的一半
[[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(function (p) {
  var s = p[0], zz = p[1] * L;
  var w = new C.Body({ mass: mW });
  var q = new C.Quaternion();
  q.setFromAxisAngle(new C.Vec3(0, 0, 1), Math.PI / 2);
  w.addShape(new C.Cylinder(R, R, W, 14), new C.Vec3(0, 0, 0), q);
  w.position.set(chassis.position.x + s * B / 2, chassis.position.y + wheelY, zz);
  w.collisionFilterGroup = G_WHEEL;
  w.collisionFilterMask = G_GROUND | G_WHEEL;
  w.linearDamping = 0.0;
  w.angularDamping = 0.0;
  world.addBody(w);

  var hinge = new C.HingeConstraint(chassis, w, {
    pivotA: new C.Vec3(s * B / 2, wheelY, zz),
    axisA: new C.Vec3(1, 0, 0),
    pivotB: new C.Vec3(0, 0, 0),
    axisB: new C.Vec3(1, 0, 0),
    maxForce: 1e7
  });
  world.addConstraint(hinge);

  wheels.push({ body: w, side: s, z: zz, hinge: hinge });
});

var axW = new C.Vec3();
var dt = 1 / 120;

/* 驱动：速度伺服。目标转速由油门和转向合成，不是直接给扭矩。
   扭矩上限用库仑：能提供的最大切向力 = μN，力矩 = μN·R。 */
function drive(vTarget, yawTarget) {
  wheels.forEach(function (o) {
    var b = o.body;
    /* 轴在世界里的方向 */
    axW.set(1, 0, 0);
    chassis.quaternion.vmult(axW, axW);

    /* 差速：左右轮目标线速度 = 前进速度 ± 转向贡献 */
    var vSide = vTarget + yawTarget * (o.side * B / 2);
    var wTarget = vSide / R;

    var wNow = b.angularVelocity.dot(axW);
    var I = mW * R * R * 0.5;
    var tor = I * (wTarget - wNow) / dt;

    /* 库仑上限：单轮分担约一半车重 */
    var cap = 1.1 * (3 + 4 * mW) * 9.81 * 0.25 * R;
    if (tor > cap) tor = cap; else if (tor < -cap) tor = -cap;

    b.torque.vadd(axW.scale(tor), b.torque);
  });
}

function state(tag) {
  var p = chassis.position, v = chassis.velocity;
  var q = chassis.quaternion;
  var fwd = new C.Vec3(0, 0, -1);
  q.vmult(fwd, fwd);
  var yaw = Math.atan2(fwd.x, -fwd.z) * 180 / Math.PI;
  console.log(
    tag.padEnd(12) +
    ' x=' + p.x.toFixed(3) +
    ' z=' + p.z.toFixed(3) +
    ' y=' + p.y.toFixed(3) +
    ' 速度=' + Math.hypot(v.x, v.z).toFixed(2) +
    ' 朝向=' + yaw.toFixed(0) + '°' +
    ' 轮转=' + wheels.map(function (o) {
      axW.set(1, 0, 0); chassis.quaternion.vmult(axW, axW);
      return o.body.angularVelocity.dot(axW).toFixed(1);
    }).join('/')
  );
}

function run(sec, v, yaw) {
  var n = Math.round(sec / dt);
  for (var i = 0; i < n; i++) {
    drive(v, yaw);
    world.step(dt);
  }
}

console.log('=== 1) 静止 0.5 秒，看会不会自己乱动 ===');
run(0.5, 0, 0);
state('静止');

console.log('=== 2) 油门直行 1 秒 ===');
run(1.0, 1.2, 0);
state('直行1秒');

console.log('=== 3) 松油门滑行 1 秒（应明显减速） ===');
run(1.0, 0, 0);
state('滑行1秒');

console.log('=== 4) 原地左转 0.6 秒（左右轮反向） ===');
run(0.6, 0, 2.5);
state('原地转');

console.log('=== 5) 松手 0.6 秒（应停住不转） ===');
run(0.6, 0, 0);
state('松手');

console.log('=== 6) 直行 0.8 秒后左转 0.8 秒（边走边转） ===');
run(0.8, 1.2, 0);
run(0.8, 1.2, 1.5);
state('边走边转');

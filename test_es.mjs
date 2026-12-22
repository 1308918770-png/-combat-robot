/* cannon-es 实验：真正的圆柱轮 + 引擎自己的轴关节 + 电机模型
   一条原则：不写任何"抓地规则"。轮子怎么滚、怎么打滑，全由引擎接触摩擦算。
   电机只做真实电机会做的事：失速扭矩 T0，转速越高扭矩越小，到空载转速为零。
*/
import * as C from './vendor/cannon-es.mjs';

const world = new C.World({ gravity: new C.Vec3(0, -9.81, 0) });
world.broadphase = new C.SAPBroadphase(world);
world.solver.iterations = 40;
world.allowSleep = false;

const groundMat = new C.Material('ground');
const tireMat = new C.Material('tire');
const shellMat = new C.Material('shell');
world.addContactMaterial(new C.ContactMaterial(tireMat, groundMat, { friction: 0.9, restitution: 0.0 }));
world.addContactMaterial(new C.ContactMaterial(shellMat, groundMat, { friction: 0.35, restitution: 0.0 }));

const G = { ground: 1, chassis: 2, wheel: 4 };

const ground = new C.Body({ mass: 0, material: groundMat, collisionFilterGroup: G.ground, collisionFilterMask: -1 });
ground.addShape(new C.Plane());
ground.quaternion.setFromAxisAngle(new C.Vec3(1, 0, 0), -Math.PI / 2);
world.addBody(ground);

const M_CAR = 3;
const chassis = new C.Body({
  mass: M_CAR, material: shellMat,
  collisionFilterGroup: G.chassis, collisionFilterMask: G.ground,
});
chassis.addShape(new C.Box(new C.Vec3(0.15, 0.04, 0.20)));
chassis.position.set(0, 0.10, 0);
world.addBody(chassis);

const R = 0.04, W = 0.03, M_W = 0.12;
const B = 0.32, L = 0.14, WHEEL_Y = -0.055;
const wheels = [];

[[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([s, zs]) => {
  const zz = zs * L;
  const w = new C.Body({
    mass: M_W, material: tireMat,
    collisionFilterGroup: G.wheel, collisionFilterMask: G.ground | G.wheel,
  });
  const q = new C.Quaternion().setFromAxisAngle(new C.Vec3(0, 0, 1), Math.PI / 2);
  w.addShape(new C.Cylinder(R, R, W, 20), new C.Vec3(0, 0, 0), q);
  w.position.set(s * B / 2, chassis.position.y + WHEEL_Y, zz);
  w.linearDamping = 0.01;
  w.angularDamping = 0.01;
  world.addBody(w);

  world.addConstraint(new C.HingeConstraint(chassis, w, {
    pivotA: new C.Vec3(s * B / 2, WHEEL_Y, zz),
    axisA: new C.Vec3(1, 0, 0),
    pivotB: new C.Vec3(0, 0, 0),
    axisB: new C.Vec3(1, 0, 0),
    maxForce: 1e6,
  }));

  wheels.push({ body: w, side: s });
});

const T0 = 0.9;                 // 失速扭矩 N·m
const W_MAX = 6 / R;            // 空载转速（对应 6 m/s）
const axW = new C.Vec3();

function motor(cmd) {
  // cmd: 每个轮子 +1 前进 / -1 后退 / 0 断油
  wheels.forEach(o => {
    o.body.torque.setZero();
    const d = cmd(o.side);
    if (d === 0) return;
    chassis.quaternion.vmult(new C.Vec3(1, 0, 0), axW);
    const wNow = o.body.angularVelocity.dot(axW);
    const t = T0 * Math.max(0, 1 - Math.abs(wNow) / W_MAX) * d;
    o.body.torque.vadd(axW.scale(t), o.body.torque);
  });
}

const dt = 1 / 120;
function run(sec, cmd) {
  for (let i = 0; i < Math.round(sec / dt); i++) { motor(cmd); world.step(dt); }
}

function st(tag) {
  const p = chassis.position, v = chassis.velocity;
  const fwd = chassis.quaternion.vmult(new C.Vec3(0, 0, -1));
  const yaw = Math.atan2(fwd.x, -fwd.z) * 180 / Math.PI;
  const spins = wheels.map(o => {
    chassis.quaternion.vmult(new C.Vec3(1, 0, 0), axW);
    return o.body.angularVelocity.dot(axW).toFixed(1);
  }).join('/');
  console.log(tag.padEnd(12)
    + ' x=' + p.x.toFixed(3) + ' z=' + p.z.toFixed(3) + ' y=' + p.y.toFixed(3)
    + ' 速度=' + Math.hypot(v.x, v.z).toFixed(2)
    + ' 朝向=' + yaw.toFixed(0) + '°  轮转=' + spins);
}

const FWD = s => 1;
const STOP = s => 0;
const TURN_L = s => (s > 0 ? 1 : -1);
const TURN_R = s => (s > 0 ? -1 : 1);

console.log('=== 静止 0.5s ===');
run(0.5, STOP); st('静止');

console.log('=== 前进 1.5s ===');
run(1.5, FWD); st('前进');

console.log('=== 断油 1.5s ===');
run(1.5, STOP); st('断油');

console.log('=== 原地转 0.8s（一侧正一侧反）===');
run(0.8, TURN_L); st('原地转');

console.log('=== 放手 0.8s ===');
run(0.8, STOP); st('放手');

console.log('=== 边走边转 1.5s ===');
run(0.8, FWD);
run(1.5, s => (s > 0 ? 1.0 : -0.4));
st('边走边转');

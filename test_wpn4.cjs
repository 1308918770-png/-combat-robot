/* 用页面里现在这套「扭矩上限 + 转速差」的马达模型，单独跑一遍。
   目的只有一个：确认「给 1.2 N·m、0.26kg 的转鼓」能不能转起来。
   能转 → 页面里刀不转，问题在装配数据（轴心/轴向/挂点）。
   不能转 → 问题在模型本身。 */
const RAPIER = require('./vendor/rapier/rapier.cjs');

(async () => {
  await RAPIER.init();
  const W = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
  W.timestep = 1 / 120;

  const gb = W.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  W.createCollider(RAPIER.ColliderDesc.cuboid(30, 0.5, 30).setTranslation(0, -0.5, 0).setFriction(0.9), gb);

  const car = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0, 0.15, 0));
  W.createCollider(RAPIER.ColliderDesc.cuboid(0.12, 0.05, 0.15).setMass(1).setFriction(0.8), car);

  // 转鼓：118 x 65 x 50 mm，0.26kg，轴沿 X
  const mW = 0.26;
  const drum = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
    .setTranslation(0, 0.15, 0.25)
    .setLinearDamping(0.02).setAngularDamping(0.02));
  const dcol = W.createCollider(
    RAPIER.ColliderDesc.cuboid(0.059, 0.0325, 0.025).setMass(mW).setFriction(0.6), drum);
  dcol.setCollisionGroups(0);        // 什么都不碰，模拟「全关」测法

  const axis = { x: 1, y: 0, z: 0 };
  const jd = RAPIER.JointData.revolute({ x: 0, y: 0, z: 0.25 }, { x: 0, y: 0, z: 0 }, axis);
  const j = W.createImpulseJoint(jd, car, drum, true);
  j.setContactsEnabled(false);
  j.configureMotorModel(RAPIER.MotorModel.ForceBased);
  j.configureMotorVelocity(0, 0);    // 关节自带马达关掉，力全走扭矩冲量

  const KI = drum.effectiveAngularInertia();
  const Ix = KI.elements[0];          // 绕 X 的转动惯量（矩阵对角第一个）
  const tau = 0.8;
  const gain = Ix / tau;
  const Tmax = 1.2;
  const target = 2000;               // rad/s（约 19000 rpm）
  console.log('绕X惯量', Ix.toExponential(3), 'gain', gain.toExponential(3));

  const h = 1 / 120;
  const log = [0.05, 0.1, 0.2, 0.4, 0.8, 1.5];
  let t = 0;
  for (let step = 0; step < 120 * 2; step++) {
    const av = drum.angvel();
    const wNow = av.x * axis.x + av.y * axis.y + av.z * axis.z;
    let T = (target - wNow) * gain;
    if (T > Tmax) T = Tmax; if (T < -Tmax) T = -Tmax;
    drum.applyTorqueImpulse({ x: axis.x * T * h, y: axis.y * T * h, z: axis.z * T * h }, true);
    W.step();
    t += h;
    if (log.length && t >= log[0] - 1e-9) {
      const a2 = drum.angvel();
      console.log('t=' + log[0].toFixed(2) + 's  沿轴 ' + (a2.x * 60 / (2 * Math.PI)).toFixed(0) + ' rpm   扭矩 ' + T.toFixed(2));
      log.shift();
    }
  }
})();

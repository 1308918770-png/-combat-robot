/* 为什么刀停在 900 转？三种对照：
   A 不装关节，只给扭矩 —— 能不能一直加速
   B 装关节，给扭矩 —— 停在多少
   C 装关节，给扭矩，但车身固定在地面（不让车被带动） */
const RAPIER = require('./vendor/rapier/rapier.cjs');

async function run(tag, withJoint, fixCar) {
  await RAPIER.init();
  const W = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
  W.timestep = 1 / 120;
  const gb = W.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  W.createCollider(RAPIER.ColliderDesc.cuboid(30, 0.5, 30).setTranslation(0, -0.5, 0), gb);

  const carDesc = fixCar ? RAPIER.RigidBodyDesc.fixed() : RAPIER.RigidBodyDesc.dynamic();
  const car = W.createRigidBody(carDesc.setTranslation(0, 0.15, 0));
  if (!fixCar) W.createCollider(RAPIER.ColliderDesc.cuboid(0.12, 0.05, 0.15).setMass(1), car);

  const mW = 0.26;
  const drum = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
    .setTranslation(0, 0.15, 0.25).setLinearDamping(0.02).setAngularDamping(0.02));
  const dcol = W.createCollider(RAPIER.ColliderDesc.cuboid(0.059, 0.0325, 0.025).setMass(mW), drum);
  dcol.setCollisionGroups(0);

  if (withJoint) {
    const jd = RAPIER.JointData.revolute({ x: 0, y: 0, z: 0.25 }, { x: 0, y: 0, z: 0 }, { x: 1, y: 0, z: 0 });
    const j = W.createImpulseJoint(jd, car, drum, true);
    j.setContactsEnabled(false);
  }

  const Ix = drum.effectiveAngularInertia().elements[0];
  const gain = Ix / 0.8, Tmax = 1.2, target = 2000, h = 1 / 120;
  const out = [];
  let t = 0;
  for (let s = 0; s < 120 * 2; s++) {
    const av = drum.angvel();
    let T = (target - av.x) * gain;
    if (T > Tmax) T = Tmax; if (T < -Tmax) T = -Tmax;
    drum.applyTorqueImpulse({ x: T * h, y: 0, z: 0 }, true);
    W.step(); t += h;
    if (Math.abs(t - 0.1) < 1e-6 || Math.abs(t - 0.5) < 1e-6 || Math.abs(t - 1.0) < 1e-6 || Math.abs(t - 2.0) < 1e-6) {
      const a = drum.angvel(), c2 = car.isFixed ? null : car.angvel(), lv = drum.linvel();
      out.push('t=' + t.toFixed(1) + ' 鼓ω=(' + a.x.toFixed(1) + ',' + a.y.toFixed(1) + ',' + a.z.toFixed(1) + ')'
        + ' 车ω=' + (c2 ? '(' + c2.x.toFixed(1) + ',' + c2.y.toFixed(1) + ',' + c2.z.toFixed(1) + ')' : 'fixed')
        + ' 鼓线速=' + Math.hypot(lv.x, lv.y, lv.z).toFixed(3));
    }
  }
  console.log('--- ' + tag + '  Ix=' + Ix.toExponential(3) + ' gain=' + gain.toExponential(3));
  out.forEach(o => console.log('   ' + o));
}

(async () => {
  await run('A 无关节', false, false);
  await run('B 有关节', true, false);
  await run('C 有关节+车身固定', true, true);
})();

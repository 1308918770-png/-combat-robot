/* 刀做成真实体之前的验证：薄板绕一根轴用马达转起来，撞一个盒子，
   看三件事 —— 转不转得起来、撞了会不会掉速、会不会直接穿过去。 */
const RAPIER = require('./vendor/rapier/rapier.cjs');

(async () => {
  await RAPIER.init();
  const W = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
  W.timestep = 1 / 120;
  try { W.numSolverIterations = 12; } catch (e) {}

  // 地面
  const gb = W.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  W.createCollider(RAPIER.ColliderDesc.cuboid(30, 0.5, 30).setTranslation(0, -0.5, 0).setFriction(0.9), gb);

  // 车：1kg 盒子，重心在 0.15m
  const car = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
    .setTranslation(0, 0.15, 0).setCcdEnabled(true));
  W.createCollider(RAPIER.ColliderDesc.cuboid(0.12, 0.05, 0.15).setMass(1).setFriction(0.8), car);

  // 刀：薄板 0.12 x 0.10 x 0.004（半径 60mm 的方形刀），装在车前 0.2m
  const mW = 0.39, R = 0.06;
  const blade = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
    .setTranslation(0, 0.15, 0.25).setCcdEnabled(true)
    .setLinearDamping(0.02).setAngularDamping(0.02));
  const bcol = W.createCollider(
    RAPIER.ColliderDesc.cuboid(0.055, 0.045, 0.002).setMass(mW).setFriction(0.6), blade);

  // 关节：轴心在车上 (0,0,0.25)，绕 X 转
  const jd = RAPIER.JointData.revolute({ x: 0, y: 0, z: 0.25 }, { x: 0, y: 0, z: 0 }, { x: 1, y: 0, z: 0 });
  const j = W.createImpulseJoint(jd, car, blade, true);
  j.setContactsEnabled(false);
  const I = mW * R * R * 0.5;
  const tau = 0.8;
  const gain = I / tau;
  j.configureMotorModel(RAPIER.MotorModel.ForceBased);
  j.configureMotorVelocity(0, gain);
  console.log('实测惯量', blade.effectiveAngularInertia ? blade.effectiveAngularInertia() : 'n/a', '估算', I, 'gain', gain.toFixed(8));

  // 目标车：放右边 0.35m，等刀转起来再撞
  const target = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
    .setTranslation(0.30, 0.15, 0.25).setCcdEnabled(true));
  W.createCollider(RAPIER.ColliderDesc.cuboid(0.1, 0.05, 0.15).setMass(1).setFriction(0.8), target);

  const TARGET = 200; // rad/s ≈ 1900rpm
  const ax = { x: 1, y: 0, z: 0 };
  let t = 0;
  const step = () => { W.step(); t += 1 / 120; };

  // 阶段1：起转 1.5 秒
  for (let i = 0; i < 180; i++) { j.configureMotorVelocity(TARGET, gain); step(); }
  const av = blade.angvel();
  console.log(`起转 1.5s 后转速 ${(av.x).toFixed(1)} rad/s（目标 ${TARGET}）`);

  // 阶段2：继续转 2 秒，看刀有没有被自己车壳顶住、位置有没有炸
  for (let i = 0; i < 240; i++) { j.configureMotorVelocity(TARGET, gain); step(); }
  const p = blade.translation();
  const a2 = blade.angvel();
  console.log(`再 2s：刀位置 (${p.x.toFixed(3)},${p.y.toFixed(3)},${p.z.toFixed(3)}) 转速 ${a2.x.toFixed(1)}`);
  console.log(`车身位置 (${car.translation().x.toFixed(3)},${car.translation().y.toFixed(3)},${car.translation().z.toFixed(3)})`);
  const tp = target.translation();
  const tv = target.linvel();
  console.log(`目标车位置 (${tp.x.toFixed(3)},${tp.y.toFixed(3)},${tp.z.toFixed(3)}) 速度 ${Math.hypot(tv.x,tv.y,tv.z).toFixed(2)} m/s`);

  // 阶段3：把目标车挪到刀扫过的圈里（半径 0.06，放在刀尖前方）
  target.setTranslation({ x: 0.055, y: 0.15, z: 0.30 }, true);
  target.setLinvel({ x: 0, y: 0, z: 0 }, true);
  target.setAngvel({ x: 0, y: 0, z: 0 }, true);
  let minSpin = 1e9, maxKick = 0, hitAt = -1;
  for (let i = 0; i < 240; i++) {
    j.configureMotorVelocity(TARGET, gain); step();
    const o = blade.angvel();
    if (Math.abs(o.x) < minSpin) minSpin = Math.abs(o.x);
    const v = target.linvel();
    const sp = Math.hypot(v.x, v.y, v.z);
    if (sp > maxKick) { maxKick = sp; hitAt = i; }
  }
  console.log(`撞上去之后：刀最低掉到 ${minSpin.toFixed(1)} rad/s，被撞的车最高 ${maxKick.toFixed(2)} m/s`);
  const tp2 = target.translation();
  console.log(`被撞车最终位置 (${tp2.x.toFixed(3)},${tp2.y.toFixed(3)},${tp2.z.toFixed(3)})`);
  const fp = blade.translation();
  console.log(`刀最终位置 (${fp.x.toFixed(3)},${fp.y.toFixed(3)},${fp.z.toFixed(3)})  车 (${car.translation().x.toFixed(3)},${car.translation().y.toFixed(3)},${car.translation().z.toFixed(3)})`);
})();

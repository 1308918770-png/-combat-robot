const RAPIER = require('./vendor/rapier/rapier.cjs');
(async () => {
  await RAPIER.init();
  const world = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
  world.timestep = 1 / 120;

  const gb = world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  world.createCollider(RAPIER.ColliderDesc.cuboid(20, 0.1, 20).setTranslation(0, -0.1, 0).setFriction(0.95), gb);

  const R = 0.045, TW = 0.032, MW = 0.12, M = 1.5;
  const ch = world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0, R + 0.035, 0));
  world.createCollider(RAPIER.ColliderDesc.cuboid(0.15, 0.045, 0.12).setMass(M).setFriction(0.35), ch);

  const q = { x: 0, y: 0, z: Math.sin(Math.PI / 4), w: Math.cos(Math.PI / 4) };
  const w = world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0.14, R, 0));
  world.createCollider(RAPIER.ColliderDesc.ball(R).setMass(MW).setFriction(0.95), w);

  const jd = RAPIER.JointData.revolute({ x: 0.14, y: -0.035, z: 0 }, { x: 0, y: 0, z: 0 }, { x: 1, y: 0, z: 0 });
  const j = world.createImpulseJoint(jd, ch, w, true);

  for (let i = 0; i < 60; i++) world.step();
  console.log('静置后 轮位置:', JSON.stringify(w.translation()), '车位置:', JSON.stringify(ch.translation()));

  console.log('--- 直接给轮子一个绕 X 的力矩冲量 0.02 ---');
  w.applyTorqueImpulse({ x: 0.02, y: 0, z: 0 }, true);
  for (let i = 0; i < 3; i++) world.step();
  console.log('轮子角速度:', JSON.stringify(w.angvel()), ' 车速度:', JSON.stringify(ch.linvel()));

  console.log('--- 马达吸到 20 rad/s，强度 1000 ---');
  if (RAPIER.MotorModel) j.configureMotorModel(RAPIER.MotorModel.ForceBased);
  for (let i = 0; i < 120; i++) { j.configureMotorVelocity(20, 50); world.step(); }
  console.log('轮子角速度:', JSON.stringify(w.angvel()), ' 车速度:', JSON.stringify(ch.linvel()));

  console.log('--- 换成绕 Z 轴试试 ---');
})();

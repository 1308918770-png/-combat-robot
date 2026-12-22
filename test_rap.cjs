const RAPIER = require('./vendor/rapier/rapier.cjs');

(async () => {
  await RAPIER.init();
  const world = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
  world.timestep = 1 / 120;

  const gb = world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  world.createCollider(
    RAPIER.ColliderDesc.cuboid(20, 0.1, 20).setTranslation(0, -0.1, 0).setFriction(0.95),
    gb
  );

  const R = 0.045, TW = 0.032, MW = 0.12, M = 1.5, B = 0.28, L2 = 0.06;

  const ch = world.createRigidBody(
    RAPIER.RigidBodyDesc.dynamic()
      .setTranslation(0, R + 0.035, 0)
      .setLinearDamping(0.01)
      .setAngularDamping(0.05)
  );
  world.createCollider(
    RAPIER.ColliderDesc.cuboid(0.15, 0.045, 0.12).setMass(M).setFriction(0.35),
    ch
  );

  const q = { x: 0, y: 0, z: Math.sin(Math.PI / 4), w: Math.cos(Math.PI / 4) };
  const wheels = [];
  [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(([sx, sz]) => {
    const off = { x: sx * B / 2, y: -0.035, z: sz * L2 };
    const w = world.createRigidBody(
      RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(off.x, R + 0.035 + off.y, off.z)
        .setLinearDamping(0.01)
        .setAngularDamping(0.01)
    );
    world.createCollider(
      RAPIER.ColliderDesc.ball(R).setMass(MW).setFriction(0.95),
      w
    );
    const jd = RAPIER.JointData.revolute(off, { x: 0, y: 0, z: 0 }, { x: 1, y: 0, z: 0 });
    const j = world.createImpulseJoint(jd, ch, w, true);
    if (RAPIER.MotorModel) j.configureMotorModel(RAPIER.MotorModel.ForceBased);
    wheels.push({ rb: w, joint: j, off });
  });

  const MAXYAW = 20;
  function drive(v, yaw) {
    wheels.forEach(o => {
      const side = o.off.x > 0 ? 1 : -1;
      const vWant = v - yaw * (B / 2) * side;
      o.joint.configureMotorVelocity(vWant / R, 50);
    });
  }

  function yawDeg() {
    const r = ch.rotation();
    const f = { x: 2 * (r.x * r.z + r.w * r.y), z: 1 - 2 * (r.x * r.x + r.y * r.y) };
    return Math.atan2(f.x, f.z) * 180 / Math.PI;
  }

  for (let i = 0; i < 60; i++) { drive(0, 0); world.step(); }
  const p0 = ch.translation();
  console.log('静置车高:', p0.y.toFixed(4), ' 速度:', Math.hypot(ch.linvel().x, ch.linvel().z).toFixed(3));

  for (let i = 0; i < 120; i++) { drive(2.6, 0); world.step(); }
  const p1 = ch.translation();
  console.log('前进1秒: 速度', Math.hypot(ch.linvel().x, ch.linvel().z).toFixed(2),
              ' 走了', (p1.z - p0.z).toFixed(2), 'm');

  for (let i = 0; i < 60; i++) { drive(0, MAXYAW); world.step(); }
  console.log('原地转稳态角速度:', ch.angvel().y.toFixed(2), 'rad/s =', (ch.angvel().y*180/Math.PI).toFixed(0), '度/秒');

  for (let i = 0; i < 120; i++) { drive(0, 0); world.step(); }
  const v2 = ch.linvel();
  console.log('松手1秒: 速度', Math.hypot(v2.x, v2.z).toFixed(3));

  const spins = wheels.map(o => o.rb.angvel().x.toFixed(1)).join('/');
  console.log('轮子转速:', spins);
})();

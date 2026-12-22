const RAPIER = require('./vendor/rapier/rapier.cjs');
(async () => {
  await RAPIER.init();
  for (const hz of [120, 240, 600, 1200]) {
    const W = new RAPIER.World({ x: 0, y: 0, z: 0 });
    W.timestep = 1 / hz;
    const b = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0, 10, 0));
    W.createCollider(RAPIER.ColliderDesc.cuboid(0.059, 0.0325, 0.025).setMass(0.26), b);
    b.applyTorqueImpulse({ x: 5, y: 0, z: 0 }, true);
    W.step();
    const w = b.angvel().x;
    console.log('步频 ' + hz + ' Hz  冲量后一步内被限到 ' + w.toFixed(2) + ' rad/s = '
      + (w * 60 / (2 * Math.PI)).toFixed(0) + ' rpm   每步转 ' + (w / hz * 180 / Math.PI).toFixed(1) + '°');
  }
})();

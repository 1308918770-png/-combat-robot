const RAPIER = require('./vendor/rapier/rapier.cjs');
(async () => {
  await RAPIER.init();
  for (const imp of [0.001, 0.01, 0.1, 1.0]) {
    const W = new RAPIER.World({ x: 0, y: 0, z: 0 });
    W.timestep = 1 / 120;
    const b = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0, 10, 0));
    W.createCollider(RAPIER.ColliderDesc.cuboid(0.059, 0.0325, 0.025).setMass(0.26), b);
    const Ix = b.effectiveAngularInertia().elements[0];
    b.applyTorqueImpulse({ x: imp, y: 0, z: 0 }, true);
    const before = b.angvel().x;
    W.step();
    const after = b.angvel().x;
    console.log('冲量 ' + imp + '  Ix=' + Ix.toExponential(3) + '  冲量后ω=' + before.toFixed(2)
      + '  走一步后ω=' + after.toFixed(2) + '  理论=' + (imp / Ix).toFixed(1));
  }
})();

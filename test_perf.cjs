const RAPIER = require('./vendor/rapier/rapier.cjs');
const pts = require('./_wdrum.json');
(async () => {
  await RAPIER.init();
  const flat = new Float32Array(pts.length);
  for (let i=0;i<pts.length;i++) flat[i]=pts[i]*0.001;
  for (const hz of [360, 900, 1200, 1800, 2700]) {
    const h = 1/hz;
    const W = new RAPIER.World({ x:0, y:-9.81, z:0 });
    W.timestep = h; W.numSolverIterations = 12;
    const gb=W.createRigidBody(RAPIER.RigidBodyDesc.fixed());
    W.createCollider(RAPIER.ColliderDesc.cuboid(10,0.5,10).setTranslation(0,-0.5,0).setFriction(0.9), gb);
    // 4 台车：车身 + 4 轮 + 刀
    for (let ci=0; ci<4; ci++) {
      const x = (ci%2)*0.9-0.45, z = Math.floor(ci/2)*0.9-0.45;
      const car=W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(x,0.06,z));
      W.createCollider(RAPIER.ColliderDesc.cuboid(0.12,0.05,0.18).setMass(1.0).setFriction(0.7), car);
      for (let wi=0; wi<4; wi++) {
        const lx=(wi%2?1:-1)*0.10, lz=(wi<2?-1:1)*0.13;
        const wb=W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(x+lx,0.04,z+lz));
        W.createCollider(RAPIER.ColliderDesc.cylinder(0.012,0.04)
          .setRotation({x:0,y:0,z:Math.sin(Math.PI/4),w:Math.cos(Math.PI/4)})
          .setMass(0.03).setFriction(1.1), wb);
        const j=W.createImpulseJoint(RAPIER.JointData.revolute(
          {x:lx,y:-0.02,z:lz},{x:0,y:0,z:0},{x:1,y:0,z:0}), car, wb, true);
        j.configureMotorModel(RAPIER.MotorModel.ForceBased);
        j.configureMotorVelocity(40,0.008);
      }
      const drum=W.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(x,0.065,z-0.22).setCcdEnabled(true));
      W.createCollider(RAPIER.ColliderDesc.convexHull(new Float32Array(flat))
        .setMassProperties(0.26,{x:0,y:0,z:0},{x:2.85e-4,y:4e-4,z:4e-4},{x:0,y:0,z:0,w:1}), drum);
      const dj=W.createImpulseJoint(RAPIER.JointData.revolute(
        {x:0,y:0.005,z:-0.22},{x:0,y:0,z:0},{x:1,y:0,z:0}), car, drum, true);
      dj.setContactsEnabled(false);
      drum.setAngvel({x:2000*2*Math.PI/60,y:0,z:0},true);
    }
    const N = 1200;
    for (let s=0;s<120;s++) W.step();          // 预热
    const t0 = process.hrtime.bigint();
    for (let s=0;s<N;s++) W.step();
    const t1 = process.hrtime.bigint();
    const per = Number(t1-t0)/1e6/N;
    console.log(hz+' Hz  每步 '+per.toFixed(3)+' ms  一帧(' + (hz/60).toFixed(0) + '步) '+ (per*hz/60).toFixed(2)+' ms');
  }
})();

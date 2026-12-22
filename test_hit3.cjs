const RAPIER = require('./vendor/rapier/rapier.cjs');
const pts = require('./_wdrum.json');
(async () => {
  await RAPIER.init();
  const flat = new Float32Array(pts.length);
  for (let i=0;i<pts.length;i++) flat[i]=pts[i]*0.001;
  for (const Ix of [9.9e-5, 1.81e-4, 2.85e-4]) {
    for (const rpm of [2000, 2700]) {
      const W = new RAPIER.World({ x:0, y:0, z:0 });   // 无重力：只看撞击本身
      W.timestep = 1/360;
      const drum=W.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(0,0,0).setCcdEnabled(true));
      W.createCollider(RAPIER.ColliderDesc.convexHull(new Float32Array(flat))
        .setMassProperties(0.26,{x:0,y:0,z:0},{x:Ix,y:4e-4,z:4e-4},{x:0,y:0,z:0,w:1}), drum);
      drum.setAngvel({x:rpm*2*Math.PI/60,y:0,z:0},true);
      // 1kg 的方块，正对着刀刃扫过来的那一侧，等高等轴
      const car=W.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(0,0,-0.045).setLinearDamping(0).setAngularDamping(0));
      W.createCollider(RAPIER.ColliderDesc.cuboid(0.02,0.02,0.02).setMass(1.0)
        .setFriction(0).setRestitution(0), car);
      let maxv=0;
      for (let s=0;s<Math.round(0.6*360);s++){
        W.step();
        const v=Math.hypot(car.linvel().x,car.linvel().y,car.linvel().z);
        if(v>maxv)maxv=v;
      }
      console.log('I='+Ix.toExponential(2)+'  '+rpm+'rpm → 1kg 方块峰值 '+maxv.toFixed(2)+' m/s  (刀剩 '
        +(Math.abs(drum.angvel().x)*60/6.283).toFixed(0)+' rpm)');
    }
  }
})();

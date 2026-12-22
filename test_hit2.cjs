const RAPIER = require('./vendor/rapier/rapier.cjs');
const pts = require('./_wdrum.json');
(async () => {
  await RAPIER.init();
  const flat = new Float32Array(pts.length);
  for (let i=0;i<pts.length;i++) flat[i]=pts[i]*0.001;
  for (const Ix of [9.9e-5, 1.81e-4, 4.4e-4]) {
    for (const rpm of [2000, 2700]) {
      const W = new RAPIER.World({ x:0, y:-9.81, z:0 });
      W.timestep = 1/360;
      const gb=W.createRigidBody(RAPIER.RigidBodyDesc.fixed());
      W.createCollider(RAPIER.ColliderDesc.cuboid(5,0.5,5).setTranslation(0,-0.5,0).setFriction(0.9), gb);
      const drum=W.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(0,0.055,0).setCcdEnabled(true));
      W.createCollider(RAPIER.ColliderDesc.convexHull(new Float32Array(flat))
        .setMassProperties(0.26,{x:0,y:0,z:0},{x:Ix,y:4e-4,z:4e-4},{x:0,y:0,z:0,w:1}), drum);
      drum.setAngvel({x:rpm*2*Math.PI/60,y:0,z:0},true);
      const car=W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0.085,0.03,0));
      W.createCollider(RAPIER.ColliderDesc.cuboid(0.05,0.03,0.09).setMass(1.0).setFriction(0.6), car);
      let maxv=0;
      for (let s=0;s<Math.round(1.2*360);s++){
        W.step();
        const v=Math.hypot(car.linvel().x,car.linvel().y,car.linvel().z);
        if(v>maxv)maxv=v;
      }
      console.log('I='+Ix.toExponential(2)+'  '+rpm+'rpm → 1kg 车峰值 '+maxv.toFixed(2)+' m/s');
    }
  }
})();

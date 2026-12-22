const RAPIER = require('./vendor/rapier/rapier.cjs');
const pts = require('./_wdrum.json');
(async () => {
  await RAPIER.init();
  const flat = new Float32Array(pts.length);
  for (let i=0;i<pts.length;i++) flat[i]=pts[i]*0.001;
  for (const cfg of [[1/120,2],[1/240,4],[1/360,6]]) {
    const h=cfg[0], n=cfg[1];
    const W = new RAPIER.World({ x:0, y:-9.81, z:0 });
    W.timestep=h; W.numSolverIterations=12;
    // 地面
    const gb=W.createRigidBody(RAPIER.RigidBodyDesc.fixed());
    W.createCollider(RAPIER.ColliderDesc.cuboid(5,0.5,5).setTranslation(0,-0.5,0).setFriction(0.9), gb);
    // 车身：1kg，贴地
    const car=W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0,0.05,0));
    W.createCollider(RAPIER.ColliderDesc.cuboid(0.12,0.05,0.18).setMass(1.0).setFriction(0.7), car);
    // 刀：装在车身前上方，绕 X 轴
    const drum=W.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
      .setTranslation(0,0.06,-0.20).setCcdEnabled(true));
    W.createCollider(RAPIER.ColliderDesc.convexHull(new Float32Array(flat)).setMass(0.26).setFriction(0.6), drum);
    const j=W.createImpulseJoint(RAPIER.JointData.revolute(
      {x:0,y:0.01,z:-0.20},{x:0,y:0,z:0},{x:1,y:0,z:0}), car, drum, true);
    j.setContactsEnabled(false);
    const I=9.9e-5, gain=I/0.12, Tq=1.2, target=209;
    // 先空转 1.5 秒到 2000rpm，然后量车身摆动的峰峰值
    let pM=-9,pm=9,rM=-9,rm=9, yM=-9,ym=9;
    const steps = Math.round(2.0/h);
    for (let s=0;s<steps;s++){
      const av=drum.angvel();
      const dW=target-av.x;
      const Tt=Math.max(-Tq,Math.min(Tq,dW*gain));
      drum.applyTorqueImpulse({x:Tt*h,y:0,z:0},true);
      W.step();
      if (s*h>1.0){
        const r=car.rotation();
        // 用 up 向量算俯仰/侧倾
        const ux=2*(r.x*r.y - r.w*r.z), uy=1-2*(r.x*r.x+r.z*r.z), uz=2*(r.y*r.z + r.w*r.x);
        const pitch=Math.atan2(uz,uy), roll=Math.atan2(-ux,uy), y=car.translation().y;
        pM=Math.max(pM,pitch);pm=Math.min(pm,pitch);
        rM=Math.max(rM,roll);rm=Math.min(rm,roll);
        yM=Math.max(yM,y);ym=Math.min(ym,y);
      }
    }
    const w=drum.angvel().x;
    console.log('1/'+Math.round(1/h)+' 每帧'+n+'步 → 刀 '+(w*60/6.283).toFixed(0)+' rpm'
      +'  俯仰峰峰 '+((pM-pm)*57.3).toFixed(2)+'°  侧倾峰峰 '+((rM-rm)*57.3).toFixed(2)+'°'
      +'  车身高度峰峰 '+((yM-ym)*1000).toFixed(2)+'mm');
  }
})();

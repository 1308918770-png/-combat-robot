const RAPIER = require('./vendor/rapier/rapier.cjs');
(async () => {
  await RAPIER.init();
  // 同一套参数，只改「步长 / 每帧几步」，看同样的 damping 马达劲是不是变了
  for (const cfg of [[1/120,2],[1/240,4],[1/360,6]]) {
    const h = cfg[0], n = cfg[1];
    const W = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
    W.timestep = h;
    W.numSolverIterations = 12;
    const gb = W.createRigidBody(RAPIER.RigidBodyDesc.fixed());
    W.createCollider(RAPIER.ColliderDesc.cuboid(40,0.5,40).setTranslation(0,-0.5,0)
      .setFriction(0.9).setRestitution(0), gb);
    // 车身
    const body = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0,0.05,0));
    W.createCollider(RAPIER.ColliderDesc.cuboid(0.06,0.03,0.09).setMass(0.9).setFriction(0.5), body);
    // 一个轮子
    const R = 0.04;
    const wb = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0,0.04,0));
    W.createCollider(RAPIER.ColliderDesc.cylinder(0.012,R).setRotation({x:0,y:0,z:Math.sin(Math.PI/4),w:Math.cos(Math.PI/4)})
      .setMass(0.025).setFriction(1.1), wb);
    const j = W.createImpulseJoint(RAPIER.JointData.revolute({x:0,y:-0.01,z:0},{x:0,y:0,z:0},{x:1,y:0,z:0}), body, wb);
    j.configureMotorModel(RAPIER.MotorModel.ForceBased);
    j.configureMotorVelocity(20, 0.008);   // 目标 20 rad/s，damping 0.008
    const frames = 60;
    const marks = [10, 30, 60];
    let out = [];
    for (let f = 0; f < frames; f++) {
      for (let k = 0; k < n; k++) {
        j.configureMotorVelocity(20, 0.008);
        W.step();
      }
      if (marks.includes(f+1)) {
        out.push('第'+(f+1)+'帧 ω='+wb.angvel().x.toFixed(2)+' 车速='+body.linvel().z.toFixed(3));
      }
    }
    console.log('步长 1/'+Math.round(1/h)+'  每帧'+n+'步  →  '+out.join(' | '));
  }
})();

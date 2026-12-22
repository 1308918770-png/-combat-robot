const RAPIER = require('./vendor/rapier/rapier.cjs');
const pts = require('./_wdrum.json');
(async () => {
  await RAPIER.init();
  // ① 这把刀的质量分布：质心到底在不在轴上
  let W = new RAPIER.World({ x: 0, y: 0, z: 0 });
  W.timestep = 1/360;
  const b0 = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0,0,0));
  // 点云是毫米，转成米
  const flat = new Float32Array(pts.length);
  for (let i=0;i<pts.length;i++) flat[i]=pts[i]*0.001;
  const cd0 = RAPIER.ColliderDesc.convexHull(flat).setMass(0.26).setFriction(0.6);
  W.createCollider(cd0, b0);
  const com = b0.localCom();
  const I = b0.effectiveAngularInertia().elements;
  console.log('质心 ('+com.x.toFixed(2)+', '+com.y.toFixed(2)+', '+com.z.toFixed(2)+') mm');
  console.log('离转轴X的横向距离 = '+Math.hypot(com.y, com.z).toFixed(2)+' mm');
  console.log('惯量 Ix='+I[0].toExponential(3)+'  Iy='+I[5].toExponential(3)+'  Iz='+I[10].toExponential(3));
  const w=209; // 2000 rpm
  const e=Math.hypot(com.y,com.z)/1000;
  console.log('2000rpm 不平衡离心力 ≈ '+(0.26*e*w*w).toFixed(1)+' N（每秒 '+ (w/6.283).toFixed(0) +' 次）');
  console.log('可用动能 = '+(0.5*Math.abs(I[0])*w*w).toFixed(2)+' J');

  // ② 满转的刀扫过一台 1kg 车，对方能被打出多快
  for (const rpm of [900, 2000, 2700]) {
    W = new RAPIER.World({ x: 0, y: 0, z: 0 });
    W.timestep = 1/360;
    const ww = rpm*2*Math.PI/60;
    // 刀：圆心在原点，绕 X 转
    const drum = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
      .setTranslation(0, 0, 0).setCcdEnabled(true));
    const dc = RAPIER.ColliderDesc.convexHull(new Float32Array(flat)).setMass(0.26).setFriction(0.6).setRestitution(0);
    W.createCollider(dc, drum);
    drum.setAngvel({ x: ww, y: 0, z: 0 }, true);
    // 对方车：100x60x180mm，1kg，放在刀能扫到的位置
    const car = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0.030, -0.030, 0));
    W.createCollider(RAPIER.ColliderDesc.cuboid(0.05,0.03,0.09).setMass(1.0).setFriction(0.6), car);
    let maxv = 0, maxw = 0;
    for (let s=0;s<360*1.5;s++) {
      W.step();
      const v = Math.hypot(car.linvel().x, car.linvel().y, car.linvel().z);
      if (v>maxv) maxv=v;
      const a = Math.hypot(drum.angvel().x, drum.angvel().y, drum.angvel().z);
      if (maxw===0 || a>maxw) maxw=a;
    }
    console.log(rpm+' rpm 撞 1kg 车 → 对方峰值速度 '+maxv.toFixed(2)+' m/s');
  }
})();

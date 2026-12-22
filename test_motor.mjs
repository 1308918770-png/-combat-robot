import * as C from './vendor/cannon-es.mjs';

function trial(mode, label){
  const world=new C.World({gravity:new C.Vec3(0,-9.81,0)});
  world.broadphase=new C.SAPBroadphase(world);
  world.solver.iterations=40;
  world.allowSleep=false;
  const mg=new C.Material('g'), mt=new C.Material('t'), ms=new C.Material('s');
  world.addContactMaterial(new C.ContactMaterial(mt,mg,{friction:0.95,restitution:0.02}));
  world.addContactMaterial(new C.ContactMaterial(ms,mg,{friction:0.35,restitution:0}));
  const gb=new C.Body({mass:0,material:mg,collisionFilterGroup:1,collisionFilterMask:-1});
  gb.addShape(new C.Plane());
  gb.quaternion.setFromAxisAngle(new C.Vec3(1,0,0),-Math.PI/2);
  world.addBody(gb);

  const R=0.045, MW=0.12, M=1.5, B=0.28, L2=0.06;
  const ch=new C.Body({mass:M,material:ms,collisionFilterGroup:2,collisionFilterMask:1});
  ch.addShape(new C.Box(new C.Vec3(0.15,0.045,0.12)));
  ch.position.set(0,R+0.035,0);
  ch.linearDamping=0.01; ch.angularDamping=0.05;
  world.addBody(ch);

  const ws=[];
  [[-1,-1],[1,-1],[-1,1],[1,1]].forEach(([sx,sz])=>{
    const off=new C.Vec3(sx*B/2,-0.035,sz*L2);
    const w=new C.Body({mass:MW,material:mt,collisionFilterGroup:4,collisionFilterMask:1|4});
    w.addShape(new C.Sphere(R));
    w.position.set(off.x,ch.position.y+off.y,off.z);
    w.linearDamping=0.01; w.angularDamping=0.01;
    world.addBody(w);
    const hinge=new C.HingeConstraint(ch, w, {
      pivotA:off, axisA:new C.Vec3(1,0,0), pivotB:new C.Vec3(0,0,0), axisB:new C.Vec3(1,0,0), maxForce:1e6
    });
    if(mode==='motor'){ hinge.enableMotor(); }
    world.addConstraint(hinge);
    ws.push({body:w,off:off,hinge:hinge});
  });

  const MU=0.95, MAXYAW=6.0, h=1/120;
  const Nshare=M*9.81/4, cap=MU*Nshare*R, I=0.5*MW*R*R;
  const axW=new C.Vec3();
  const drive=()=>{
    ws.forEach(o=>{
      const side=o.off.x>0?1:-1;
      const wWant=(-MAXYAW*(B/2)*side)/R;
      if(mode==='motor'){
        o.hinge.setMotorSpeed(wWant);
        o.hinge.setMotorMaxForce(cap);
      }else{
        o.body.torque.setZero();
        ch.quaternion.vmult(new C.Vec3(1,0,0),axW);
        const wNow=o.body.angularVelocity.dot(axW);
        let t=I*(wWant-wNow)/h;
        if(t>cap)t=cap; else if(t<-cap)t=-cap;
        o.body.torque.vadd(axW.scale(t),o.body.torque);
      }
    });
  };

  for(let i=0;i<30;i++){drive();world.step(h);}
  const q0=ch.quaternion.clone();
  const ys=[];
  for(let i=0;i<120;i++){drive();world.step(h);ys.push(ch.position.y);}
  const f=ch.quaternion.vmult(new C.Vec3(0,0,1));
  const f0=q0.vmult(new C.Vec3(0,0,1));
  let d=(Math.atan2(f.x,f.z)-Math.atan2(f0.x,f0.z))*180/Math.PI;
  if(d>180)d-=360; if(d<-180)d+=360;
  console.log(label.padEnd(20),'1秒转 '+d.toFixed(0).padStart(4)+'°   波动 '+((Math.max(...ys)-Math.min(...ys))*1000).toFixed(1)+'mm');
}

trial('script','脚本给扭矩');
trial('motor','引擎马达');

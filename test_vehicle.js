var C=require('./vendor/cannon.min.js');
var w=new C.World(); w.gravity.set(0,-11,0); w.broadphase=new C.NaiveBroadphase(); w.solver.iterations=20;
var g=new C.Body({mass:0}); g.addShape(new C.Plane());
g.quaternion.setFromAxisAngle(new C.Vec3(1,0,0),-Math.PI/2); w.addBody(g);

var ch=new C.Body({mass:1});
ch.addShape(new C.Box(new C.Vec3(0.12,0.05,0.15)));
ch.position.set(0,0.08,0);
ch.linearDamping=0.02; ch.angularDamping=0.06;
w.addBody(ch);

var veh=new C.RaycastVehicle({chassisBody:ch,indexRightAxis:0,indexUpAxis:1,indexForwardAxis:2});
function opt(x,z){return{
  radius:0.02,
  directionLocal:new C.Vec3(0,-1,0),
  axleLocal:new C.Vec3(1,0,0),
  chassisConnectionPointLocal:new C.Vec3(x,-0.045,z),
  isFrontWheel:z<0,
  suspensionStiffness:60,
  suspensionRestLength:0.03,
  frictionSlip:1.6,
  dampingRelaxation:2.3,
  dampingCompression:4.4,
  maxSuspensionForce:1000,
  rollInfluence:0.02,
  customSlidingRotationalSpeed:-30
};}
veh.addWheel(opt(-0.095,0.11)); veh.addWheel(opt(0.095,0.11));
veh.addWheel(opt(-0.095,-0.11)); veh.addWheel(opt(0.095,-0.11));
veh.addToWorld(w);

function st(t){
  console.log(t,'vy='+ch.velocity.y.toFixed(3),'vz='+ch.velocity.z.toFixed(3),'vx='+ch.velocity.x.toFixed(3),
    'y='+ch.position.y.toFixed(4),'轮0转速='+(veh.wheelInfos[0]?veh.wheelInfos[0].deltaRotation.toFixed(2):'-'));
}
var h=1/120;
for(var i=0;i<30;i++){ veh.updateVehicle(h); w.step(h); }
st('落地  ');
for(var i=0;i<120;i++){ for(var k=0;k<4;k++)veh.applyEngineForce(3.0,k); veh.updateVehicle(h); w.step(h); }
st('油门1秒');
for(var i=0;i<120;i++){ for(var k=0;k<4;k++)veh.applyEngineForce(3.0,k); veh.updateVehicle(h); w.step(h); }
st('油门2秒');
for(var i=0;i<120;i++){ for(var k=0;k<4;k++)veh.applyEngineForce(0,k); veh.updateVehicle(h); w.step(h); }
st('松油1秒');
for(var i=0;i<120;i++){ for(var k=0;k<4;k++)veh.applyEngineForce(0,k); veh.updateVehicle(h); w.step(h); }
st('松油2秒');
// 转向
for(var i=0;i<120;i++){ for(var k=0;k<4;k++){veh.applyEngineForce(1.5,k);} veh.setSteeringValue(0.4,0); veh.setSteeringValue(0.4,1); veh.updateVehicle(h); w.step(h); }
console.log('转弯1秒 vyaw='+ch.angularVelocity.y.toFixed(3)+' 侧速='+ch.velocity.x.toFixed(3));
for(var i=0;i<120;i++){ for(var k=0;k<4;k++){veh.applyEngineForce(0,k);} veh.setSteeringValue(0,0); veh.setSteeringValue(0,1); veh.updateVehicle(h); w.step(h); }
console.log('松手1秒 vyaw='+ch.angularVelocity.y.toFixed(3)+' vz='+ch.velocity.z.toFixed(3));

module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(500);
  await api.eval(`(function(){
    var T=window.__T; T.loadGeo('vert2'); T.buildGeo();
    var cars=T.builtin(), v=null;
    for(var i=0;i<cars.length;i++) if(cars[i].tpl==='4w-vert2') v=cars[i];
    T.restoreCar(JSON.parse(JSON.stringify(v.entries)));
    window.setMode('arena');
  })()`);
  await api.sleep(1600);
  await api.eval(`(function(){var A=window.__T.arena();A.setFollow(true);A.setZoom(0.45);})()`);
  const flip = await api.eval(`(function(){
    var c=window.__T.arena().list[0];
    var t=c.body.translation(), r=c.body.rotation();
    var q0=new THREE.Quaternion(r.x,r.y,r.z,r.w);
    var dq=new THREE.Quaternion(1,0,0,0);            // 绕世界 X 翻 180°
    var q1=dq.clone().multiply(q0);
    var t1={x:t.x,y:t.y+0.10,z:t.z};
    c.body.setRotation({x:q1.x,y:q1.y,z:q1.z,w:q1.w},true);
    c.body.setTranslation(t1,true);
    c.body.setLinvel({x:0,y:0,z:0},true); c.body.setAngvel({x:0,y:0,z:0},true);
    if(c.resetBody){
      var ra=c.resetBody.translation();
      var rel=new THREE.Vector3(ra.x-t.x,ra.y-t.y,ra.z-t.z).applyQuaternion(dq);
      var qa=c.resetBody.rotation();
      var qa1=dq.clone().multiply(new THREE.Quaternion(qa.x,qa.y,qa.z,qa.w));
      c.resetBody.setTranslation({x:t1.x+rel.x,y:t1.y+rel.y,z:t1.z+rel.z},true);
      c.resetBody.setRotation({x:qa1.x,y:qa1.y,z:qa1.z,w:qa1.w},true);
      c.resetBody.setLinvel({x:0,y:0,z:0},true); c.resetBody.setAngvel({x:0,y:0,z:0},true);
    }
    return 1;
  })()`);
  const probe = async () => await api.eval(`(function(){
    var c=window.__T.arena().list[0];
    var up=new THREE.Vector3(0,1,0).applyQuaternion(c.group.quaternion);
    var bt=c.body.translation();
    return {upY:+up.y.toFixed(2), ang:+(c.resetAng||0).toFixed(2), tgt:c.resetTgt,
            y:+bt.y.toFixed(3), v:+Math.hypot(c.vx,c.vz).toFixed(1)};
  })()`);
  for (let i = 0; i < 5; i++) { await api.sleep(300); console.log('settle'+i, JSON.stringify(await probe())); }
  await api.shot('r5_a.png');
  await api.eval(`window.dispatchEvent(new KeyboardEvent('keydown',{key:'g'}))`);
  for (let i = 0; i < 12; i++) { await api.sleep(300); console.log('t'+i, JSON.stringify(await probe())); }
  await api.shot('r5_b.png');
};

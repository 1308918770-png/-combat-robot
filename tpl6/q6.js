// 静态倒扣：看复位臂包围盒、力矩方向、车有没有被撬
module.exports = async (api) => {
  await api.sleep(1700);
  await api.eval(`window.setMode('asm')`); await api.sleep(400);
  await api.eval(`(function(){var c=window.__T.builtin().filter(function(x){return x.tpl==='4w-vert2';})[0];
    loadGeo('vert2');buildGeo();restoreCar(JSON.parse(JSON.stringify(c.entries)));return 1;})()`);
  await api.sleep(500);
  await api.eval(`window.setMode('arena')`); await api.sleep(1800);
  await api.eval(`(function(){var A=window.__T.arena();A.setFollow(true);A.setZoom(0.55);})()`);

  const snap = async (tag) => {
    const r = await api.eval(`(function(){
      var c=window.__T.arena().list[0];
      var bt=c.body.translation();
      var up=new THREE.Vector3(0,1,0).applyQuaternion(c.group.quaternion);
      var ab=new THREE.Box3().setFromObject(c.resetArm.m);
      var cb=new THREE.Box3().setFromObject(c.group);
      return {upY:+up.y.toFixed(2), ang:+(c.resetAng||0).toFixed(2), sign:c.resetSign,
              tau:+(c.resetT||0).toFixed(2), carY:+bt.y.toFixed(3),
              armY:[+ab.min.y.toFixed(1),+ab.max.y.toFixed(1)],
              carYbox:[+cb.min.y.toFixed(1),+cb.max.y.toFixed(1)],
              armX:[+ab.min.x.toFixed(1),+ab.max.x.toFixed(1)],
              armZ:[+ab.min.z.toFixed(1),+ab.max.z.toFixed(1)]};
    })()`);
    console.log(tag, JSON.stringify(r));
    return r;
  };
  // 车正立基准
  for (let i = 0; i < 3; i++) { await api.sleep(200); await snap('up' + i); }
  // 静态倒扣：绕世界 X 180°，车身贴地
  await api.eval(`(function(){
    var c=window.__T.arena().list[0];
    var t=c.body.translation(), r=c.body.rotation();
    var dq=new THREE.Quaternion(1,0,0,0);
    var q0=new THREE.Quaternion(r.x,r.y,r.z,r.w);
    var q1=dq.clone().multiply(q0);
    c.body.setRotation({x:q1.x,y:q1.y,z:q1.z,w:q1.w},true);
    c.body.setTranslation({x:t.x,y:0.06,z:t.z},true);
    c.body.setLinvel({x:0,y:0,z:0},true); c.body.setAngvel({x:0,y:0,z:0},true);
    if(c.resetBody){
      var qa=c.resetBody.rotation();
      var qa1=dq.clone().multiply(new THREE.Quaternion(qa.x,qa.y,qa.z,qa.w));
      c.resetBody.setRotation({x:qa1.x,y:qa1.y,z:qa1.z,w:qa1.w},true);
      c.resetBody.setLinvel({x:0,y:0,z:0},true); c.resetBody.setAngvel({x:0,y:0,z:0},true);
    }
    return 1;
  })()`);
  for (let i = 0; i < 10; i++) { await api.sleep(200); await snap('down' + i); }
  await api.shot('q6_down.png');
  await api.eval(`(function(){var b=document.getElementById('aSwing');
    b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true}));
    setTimeout(function(){b.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,cancelable:true}));},60);return 1;})()`);
  for (let i = 0; i < 20; i++) { await api.sleep(200); await snap('press' + i); }
  await api.shot('q6_after.png');
};

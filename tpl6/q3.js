// 验证：默认车（最新重装 vd2）装配结果 + 共用按钮（复位/挥击）
module.exports = async (api) => {
  await api.sleep(1600);
  await api.eval(`window.setMode('asm')`); await api.sleep(500);
  // A. 默认车装配检查
  const asm = await api.eval(`(function(){
    try{
      loadGeo('vert2'); buildGeo();
      var c=BUILTIN_CARS.filter(function(x){return x.tpl==='4w-vert2';})[0];
      restoreCar(JSON.parse(JSON.stringify(c.entries)));
      var out=[];
      pieces.forEach(function(p){
        if(!p.target)return;
        var b=new THREE.Box3().setFromObject(p.group);
        out.push({t:p.type,k:p.target.key,
          x:[+b.min.x.toFixed(1),+b.max.x.toFixed(1)],
          y:[+b.min.y.toFixed(1),+b.max.y.toFixed(1)],
          z:[+b.min.z.toFixed(1),+b.max.z.toFixed(1)],
          r:[+p.rot.x.toFixed(2),+p.rot.y.toFixed(2),+p.rot.z.toFixed(2)]});
      });
      camYaw=0;camPitch=0.12;camZoom=0.85;camDragT=9;
      return {n:out.length, parts:out};
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log('ASM', JSON.stringify(asm, null, 0));
  await api.sleep(900); await api.shot('q3_asm.png');

  // B. 进训练场：翻车 → 点共用按钮 → 看能否翻正
  await api.eval(`window.setMode('arena')`);
  await api.sleep(1800);
  await api.eval(`(function(){var A=window.__T.arena();A.setFollow(true);A.setZoom(0.45);})()`);
  const flip = await api.eval(`(function(){
    var c=window.__T.arena().list[0];
    var t=c.body.translation(), r=c.body.rotation();
    var q0=new THREE.Quaternion(r.x,r.y,r.z,r.w);
    var dq=new THREE.Quaternion(1,0,0,0);      // 绕世界 X 翻 180°（倒扣）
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
    return {hasReset:!!c.resetBody};
  })()`);
  console.log('flip', JSON.stringify(flip));
  const probe = async () => await api.eval(`(function(){
    var c=window.__T.arena().list[0];
    var up=new THREE.Vector3(0,1,0).applyQuaternion(c.group.quaternion);
    var bt=c.body.translation();
    return {upY:+up.y.toFixed(2), ang:+(c.resetAng||0).toFixed(2), tgt:c.resetTgt,
            tau:+(c.resetT||0).toFixed(2), y:+bt.y.toFixed(3)};
  })()`);
  for (let i = 0; i < 4; i++) { await api.sleep(250); console.log('pre'+i, JSON.stringify(await probe())); }
  await api.shot('q3_flipped.png');

  // 真实点击共用按钮
  await api.eval(`(function(){
    var b=document.getElementById('aSwing');
    b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true}));
    setTimeout(function(){b.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,cancelable:true}));},60);
    return 1;
  })()`);
  for (let i = 0; i < 16; i++) { await api.sleep(300); console.log('t'+i, JSON.stringify(await probe())); }
  await api.shot('q3_reset.png');
};

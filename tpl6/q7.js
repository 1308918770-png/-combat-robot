// 三种翻姿各测一次：能不能被复位器撬回来
module.exports = async (api) => {
  await api.sleep(1700);
  await api.eval(`window.setMode('asm')`); await api.sleep(400);
  await api.eval(`(function(){var c=window.__T.builtin().filter(function(x){return x.tpl==='4w-vert2';})[0];
    loadGeo('vert2');buildGeo();restoreCar(JSON.parse(JSON.stringify(c.entries)));return 1;})()`);
  await api.sleep(500);
  await api.eval(`window.setMode('arena')`); await api.sleep(1800);
  await api.eval(`(function(){var A=window.__T.arena();A.setFollow(true);A.setZoom(0.5);})()`);

  const flipTo = async (axis, ang, label) => {
    const r = await api.eval(`(function(){
      window.__T.arena().reset();
      var c=window.__T.arena().list[0];
      var t=c.body.translation(), r0=c.body.rotation();
      var dq=new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(${axis}),${ang});
      var q0=new THREE.Quaternion(r0.x,r0.y,r0.z,r0.w);
      var q1=dq.clone().multiply(q0);
      var t1={x:t.x,y:t.y+0.09,z:t.z};
      c.body.setRotation({x:q1.x,y:q1.y,z:q1.z,w:q1.w},true);
      c.body.setTranslation(t1,true);
      c.body.setLinvel({x:0,y:0,z:0},true); c.body.setAngvel({x:0,y:0,z:0},true);
      if(c.resetBody){
        var ra=c.resetBody.translation(), rq=c.resetBody.rotation();
        var rel=new THREE.Vector3(ra.x-t.x,ra.y-t.y,ra.z-t.z).applyQuaternion(dq);
        var rq1=dq.clone().multiply(new THREE.Quaternion(rq.x,rq.y,rq.z,rq.w));
        c.resetBody.setTranslation({x:t1.x+rel.x,y:t1.y+rel.y,z:t1.z+rel.z},true);
        c.resetBody.setRotation({x:rq1.x,y:rq1.y,z:rq1.z,w:rq1.w},true);
        c.resetBody.setLinvel({x:0,y:0,z:0},true); c.resetBody.setAngvel({x:0,y:0,z:0},true);
      }
      return {sign:c.resetSign};
    })()`);
    console.log('--- ' + label, JSON.stringify(r));
    await api.sleep(1200);
    const st = async (tag) => {
      const s = await api.eval(`(function(){
        var c=window.__T.arena().list[0];
        var up=new THREE.Vector3(0,1,0).applyQuaternion(c.group.quaternion);
        var bt=c.body.translation();
        return {upY:+up.y.toFixed(2), ang:+(c.resetAng||0).toFixed(2), tau:+(c.resetT||0).toFixed(2),
                y:+bt.y.toFixed(2), v:+Math.hypot(c.vx||0,c.vz||0).toFixed(2), tgt:c.resetTgt};
      })()`);
      if(tag) console.log(label + ' ' + tag, JSON.stringify(s));
      return s;
    };
    await st('pre');
    await api.eval(`(function(){var b=document.getElementById('aSwing');
      b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true}));
      setTimeout(function(){b.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,cancelable:true}));},60);return 1;})()`);
    let last = null;
    for (let i = 0; i < 14; i++) { await api.sleep(350); last = await st(i % 7 === 0 ? 't' + i : null); }
    console.log(label + ' FINAL', JSON.stringify(last));
    await api.shot('q7_' + label + '.png');
    return last;
  };
  await flipTo('1,0,0', Math.PI, 'front180');
  await flipTo('0,0,1', Math.PI, 'side180');
  await flipTo('0,0,1', Math.PI * 0.5, 'side90');
};

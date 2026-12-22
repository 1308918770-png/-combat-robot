// 用冲量让车自然翻倒（不硬搬刚体），再按共用按钮看复位
module.exports = async (api) => {
  await api.sleep(1700);
  await api.eval(`window.setMode('asm')`); await api.sleep(400);
  await api.eval(`(function(){var c=window.__T.builtin().filter(function(x){return x.tpl==='4w-vert2';})[0];
    loadGeo('vert2');buildGeo();restoreCar(JSON.parse(JSON.stringify(c.entries)));return 1;})()`);
  await api.sleep(500);
  await api.eval(`window.setMode('arena')`); await api.sleep(1800);
  await api.eval(`(function(){var A=window.__T.arena();A.setFollow(true);A.setZoom(0.5);})()`);

  const st = async (tag) => {
    const s = await api.eval(`(function(){
      var c=window.__T.arena().list[0];
      var up=new THREE.Vector3(0,1,0).applyQuaternion(c.group.quaternion);
      var bt=c.body.translation();
      return {upY:+up.y.toFixed(2), ang:+(c.resetAng||0).toFixed(2), tau:+(c.resetT||0).toFixed(2),
              y:+bt.y.toFixed(3), v:+Math.hypot(c.vx||0,c.vz||0).toFixed(1), tgt:c.resetTgt};
    })()`);
    if (tag) console.log(tag, JSON.stringify(s));
    return s;
  };

  await api.eval(`window.__T.arena().reset()`); await api.sleep(1500);
  await st('rest');

  // 在车顶边缘给一个侧向冲量 → 自然侧翻
  const push = await api.eval(`(function(){
    var c=window.__T.arena().list[0];
    var t=c.body.translation();
    c.body.applyImpulseAtPoint({x:1.6,y:0,z:0},{x:t.x,y:t.y+0.10,z:t.z},true);
    return {t:[+t.x.toFixed(3),+t.y.toFixed(3),+t.z.toFixed(3)]};
  })()`);
  console.log('push', JSON.stringify(push));
  let last=null;
  for (let i = 0; i < 40; i++) { await api.sleep(150); last = await st(i % 6 === 0 ? 'roll' + i : null); }
  console.log('settled', JSON.stringify(last));
  await api.shot('q8_down.png');

  await api.eval(`(function(){var b=document.getElementById('aSwing');
    b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true}));
    setTimeout(function(){b.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,cancelable:true}));},60);return 1;})()`);
  for (let i = 0; i < 30; i++) { await api.sleep(200); last = await st(i % 5 === 0 ? 'r' + i : null); }
  console.log('after', JSON.stringify(last));
  await api.shot('q8_after.png');
};

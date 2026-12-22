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
  await api.sleep(1500);
  await api.eval(`(function(){var A=window.__T.arena();A.setFollow(true);A.setZoom(0.42);})()`);
  const flip = await api.eval(`(function(){
    var c=window.__T.arena().list[0];
    var t=c.body.translation();
    c.body.setRotation({x:1,y:0,z:0,w:0},true);         // 绕车体横向轴翻 180°（底朝天）
    c.body.setTranslation({x:t.x,y:t.y+0.12,z:t.z},true);
    c.body.setLinvel({x:0,y:0,z:0},true);
    c.body.setAngvel({x:0,y:0,z:0},true);
    return {y:+t.y.toFixed(3)};
  })()`);
  console.log('flip', JSON.stringify(flip));
  await api.sleep(1400);
  const probe = async () => await api.eval(`(function(){
    var c=window.__T.arena().list[0];
    var up=new THREE.Vector3(0,1,0).applyQuaternion(c.group.quaternion);
    var bt=c.body.translation();
    return {upY:+up.y.toFixed(2), ang:+(c.resetAng||0).toFixed(2), tgt:c.resetTgt,
            y:+bt.y.toFixed(3), roll:+c.roll.toFixed(2), pitch:+c.pitch.toFixed(2)};
  })()`);
  console.log('settled', JSON.stringify(await probe()));
  await api.shot('r4_a.png');
  await api.eval(`window.dispatchEvent(new KeyboardEvent('keydown',{key:'g'}))`);
  for (let i = 0; i < 10; i++) { await api.sleep(300); console.log('t'+i, JSON.stringify(await probe())); }
  await api.shot('r4_b.png');
  await api.sleep(1500);
  console.log('final', JSON.stringify(await probe()));
  await api.shot('r4_c.png');
};

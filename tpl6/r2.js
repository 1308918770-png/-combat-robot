module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(600);
  const setup = await api.eval(`(function(){
    try{
      var T=window.__T; T.loadGeo('vert2'); T.buildGeo();
      var cars=T.builtin(), v=null;
      for(var i=0;i<cars.length;i++) if(cars[i].tpl==='4w-vert2') v=cars[i];
      T.restoreCar(JSON.parse(JSON.stringify(v.entries)));
      window.setMode('arena');
      return 1;
    }catch(e){return String(e)}
  })()`);
  console.log('setup', setup);
  await api.sleep(1500);
  const probe = async () => await api.eval(`(function(){
    var c=window.__T.arena().list[0];
    var up=new THREE.Vector3(0,1,0).applyQuaternion(c.group.quaternion);
    return {ang:+(c.resetAng||0).toFixed(3), tgt:c.resetTgt, tau:+(c.resetT||0).toFixed(2),
            upY:+up.y.toFixed(2), y:+c.y.toFixed(1), roll:+c.roll.toFixed(2), pitch:+c.pitch.toFixed(2)};
  })()`);
  console.log('before', JSON.stringify(await probe()));
  await api.shot('r2_a.png');
  await api.eval(`window.dispatchEvent(new KeyboardEvent('keydown',{key:'g'}))`);
  for (let i = 0; i < 6; i++) { await api.sleep(200); console.log('t'+i, JSON.stringify(await probe())); }
  await api.shot('r2_b.png');
  await api.eval(`window.dispatchEvent(new KeyboardEvent('keyup',{key:'g'}))`);
  await api.eval(`window.dispatchEvent(new KeyboardEvent('keydown',{key:'g'}))`);
  await api.sleep(1500);
  console.log('back', JSON.stringify(await probe()));
  await api.shot('r2_c.png');
};

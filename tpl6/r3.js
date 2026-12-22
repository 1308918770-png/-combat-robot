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
  await api.eval(`(function(){var A=window.__T.arena();A.setFollow(true);A.setZoom(0.38);})()`);
  await api.sleep(900);
  await api.shot('r3_a.png');
  const b = await api.eval(`(function(){
    var c=window.__T.arena().list[0];
    var t=c.resetBody.translation();
    return {ang:+c.resetAng.toFixed(3), body:[+t.x.toFixed(1),+t.y.toFixed(1),+t.z.toFixed(1)]};
  })()`);
  console.log('A', JSON.stringify(b));
  await api.eval(`window.dispatchEvent(new KeyboardEvent('keydown',{key:'g'}))`);
  await api.sleep(120); await api.shot('r3_b.png');
  await api.sleep(120); await api.shot('r3_c.png');
  const a = await api.eval(`(function(){
    var c=window.__T.arena().list[0];
    var t=c.resetBody.translation();
    return {ang:+c.resetAng.toFixed(3), body:[+t.x.toFixed(1),+t.y.toFixed(1),+t.z.toFixed(1)]};
  })()`);
  console.log('B', JSON.stringify(a));
};

module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:390, height:844, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3000);
  const g = async(t)=> console.log(t, JSON.stringify(await api.eval(`(function(){
    var p=camera.position,t=controls.target;
    return {pos:[Math.round(p.x),Math.round(p.y),Math.round(p.z)],d:Math.round(camera.position.distanceTo(t))};
  })()`)));
  await api.eval(`window.setMode('asm')`); await api.sleep(400); await g('asm');
  await api.eval(`newCar(tplOf('4w-vert2'))`); await api.sleep(400); await g('afterNewCar');
  const r = await api.eval(`(function(){
    var loose=pieces.filter(function(p){return !p.target;})[0];
    if(!loose)return {err:'no loose'};
    var v=loose.group.position.clone().project(camera), r=canvas.getBoundingClientRect();
    return {type:loose.type,sx:Math.round((v.x+1)*r.width/2),sy:Math.round((1-v.y)*r.height/2),nloose:pieces.filter(function(p){return !p.target;}).length};
  })()`);
  console.log('proj', JSON.stringify(r));
  await api.shot('e5_asm_wide.png');
};

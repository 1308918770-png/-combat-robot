module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:390, height:844, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3000);
  const g = async(t)=> console.log(t, JSON.stringify(await api.eval(`(function(){
    var p=camera.position, t=controls.target;
    return {asp:+camera.aspect.toFixed(3), pos:[Math.round(p.x),Math.round(p.y),Math.round(p.z)],
      tgt:[Math.round(t.x),Math.round(t.y),Math.round(t.z)],
      d:Math.round(camera.position.distanceTo(t)), mode:mode, fit:(typeof fitAsmCam)};
  })()`)));
  await g('home');
  await api.eval(`window.setMode('asm')`);
  await api.sleep(600);
  await g('asm');
  await api.eval(`fitAsmCam()`);
  await api.sleep(400);
  await g('afterFit');
};

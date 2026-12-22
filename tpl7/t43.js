module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:844, height:390, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3000);
  const st = async(t)=> console.log(t, JSON.stringify(await api.eval(`(function(){return {md:mode,cls:document.body.className,f:Arena.follow};})()`)));
  await st('loaded');
  await api.eval(`(function(){
    window.__t=[];
    var _sf=Arena.setFollow;
    Arena.setFollow=function(v){window.__t.push('sf='+v);return _sf.apply(Arena,arguments);};
  })()`);
  const r = await api.eval(`(function(){try{var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');return 'opened '+car.id;}catch(e){return 'ERR '+String(e&&e.stack||e);}})()`);
  console.log('openCar ->', r);
  await api.sleep(1200);
  await st('afterOpen');
  console.log('calls', JSON.stringify(await api.eval(`window.__t`)));
  // 直接调 setMode
  await api.eval(`window.setMode('asm')`);
  await api.sleep(300); await st('asm');
  await api.eval(`window.setMode('arena')`);
  await api.sleep(1200); await st('arenaDirect');
  console.log('calls2', JSON.stringify(await api.eval(`window.__t`)));
};

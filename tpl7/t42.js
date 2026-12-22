module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:844, height:390, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3000);
  await api.eval(`(function(){
    window.__t=[];
    var _sf=Arena.setFollow;
    Arena.setFollow=function(v){window.__t.push('sf='+v+' cls='+document.body.className+' md='+mode);return _sf.apply(Arena,arguments);};
    var _zm=Arena.setZoom;
    Arena.setZoom=function(v){window.__t.push('zoom='+v);return _zm.apply(Arena,arguments);};
  })()`);
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2500);
  console.log('calls', JSON.stringify(await api.eval(`window.__t`)));
  console.log('follow', JSON.stringify(await api.eval(`(function(){return {f:Arena.follow,txt:document.getElementById('aCam').textContent};})()`)));
};

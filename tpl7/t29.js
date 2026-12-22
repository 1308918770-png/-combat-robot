module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:390, height:844, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3000);
  console.log('mode0', await api.eval(`document.body.className`));
  const r = await api.eval(`(function(){
    try{
      var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];
      if(!car)return 'no car';
      openCar(car.id,'arena');
      return 'ok '+document.body.className;
    }catch(e){return 'err '+String(e);}
  })()`);
  console.log('openCar', r);
  await api.sleep(2500);
  console.log('dbg', JSON.stringify(await api.eval(`(function(){try{return Arena.dbgInput();}catch(e){return 'err '+String(e);}})()`)));
  console.log('joyrect', JSON.stringify(await api.eval(`(function(){var j=document.getElementById('djoy'),b=j.getBoundingClientRect();return [b.left,b.top,b.width,b.height, getComputedStyle(j).display, 'hover:'+matchMedia('(hover:none)').matches, 'coarse:'+matchMedia('(pointer:coarse)').matches, 'body:'+document.body.className, 'mtp:'+navigator.maxTouchPoints];})()`)));
};

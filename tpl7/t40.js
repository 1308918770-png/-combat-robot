module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:844, height:390, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3200);
  console.log('cls', await api.eval(`document.body.className`));
  // 首页
  await api.shot('f_home.png');
  // 装配
  await api.eval(`window.setMode('asm')`);
  await api.sleep(800);
  await api.shot('f_asm.png');
  console.log('hud', await api.eval(`(function(){var r=document.getElementById('hud').getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)];})()`));
  // 训练场
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2400);
  await api.shot('f_arena.png');
  console.log('joy', await api.eval(`(function(){var r=document.getElementById('djoy').getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height),getComputedStyle(document.getElementById('djoy')).display];})()`));
  console.log('acts', await api.eval(`(function(){var r=document.querySelector('#dtouch .acts').getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height),getComputedStyle(document.querySelector('#dtouch .acts')).display];})()`));
};

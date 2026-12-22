module.exports = async (api) => {
  await api.send('Emulation.clearDeviceMetricsOverride',{});
  await api.sleep(600);
  await api.eval(`(function(){window.setMode('asm');})()`);
  await api.sleep(1200);
  await api.shot('j_desktop_asm.png');
  console.log('cls', await api.eval(`document.body.className`));
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2200);
  await api.shot('j_desktop_arena.png');
  console.log('follow', await api.eval(`Arena.follow`));
};

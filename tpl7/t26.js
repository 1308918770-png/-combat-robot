module.exports = async (api) => {
  await api.sleep(2000);
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2000);
  console.log('before', JSON.stringify(await api.eval(`Arena.dbgInput()`)));
  await api.eval(`Arena.dbgSetK(1,0,0,0)`);
  await api.sleep(300);
  console.log('set+0.3s', JSON.stringify(await api.eval(`Arena.dbgInput()`)));
  await api.eval(`Arena.dbgSetK(1,0,0,0)`);
  await api.sleep(1500);
  console.log('set+1.8s', JSON.stringify(await api.eval(`Arena.dbgInput()`)));
};

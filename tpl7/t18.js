module.exports = async (api) => {
  await api.sleep(1800);
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2000);
  const read = async ()=> await api.eval(`(function(){
    var d=Arena.gyro[0];
    return {spd:(document.body.innerText.match(/车速\\s*([\\d.]+)/)||[])[1],
            thr:(document.body.innerText.match(/实测油门\\s*(\\d+)%/)||[])[1],
            upY:d.upY, yaw:+d.yaw.toFixed(1), low:Arena.low};
  })()`);
  console.log('idle', JSON.stringify(await read()));
  await api.eval(`dispatchEvent(new KeyboardEvent('keydown',{key:'w'}))`);
  await api.sleep(2500);
  console.log('hold', JSON.stringify(await read()));
  await api.eval(`dispatchEvent(new KeyboardEvent('keyup',{key:'w'}))`);
  await api.sleep(1200);
  console.log('stop', JSON.stringify(await read()));
};

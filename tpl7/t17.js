module.exports = async (api) => {
  await api.sleep(1800);
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2000);
  await api.send('Input.dispatchKeyEvent',{type:'rawKeyDown',key:'w',code:'KeyW',text:'w',windowsVirtualKeyCode:87,nativeVirtualKeyCode:87});
  await api.sleep(2500);
  await api.shot('d3_hold.png');
  console.log('gyro', JSON.stringify(await api.eval(`Arena.gyro[0]`)));
  await api.send('Input.dispatchKeyEvent',{type:'keyUp',key:'w',code:'KeyW',windowsVirtualKeyCode:87,nativeVirtualKeyCode:87});
};

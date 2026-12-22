module.exports = async (api) => {
  await api.sleep(1800);
  await api.eval(`(function(){
    var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];
    openCar(car.id,'arena');
  })()`);
  await api.sleep(2200);
  const g = async ()=> await api.eval(`(function(){
    var s=document.body.innerText;
    var m=s.match(/车速\\s*([\\d.]+)/);
    return {speed:m?m[1]:null, gyro:Arena.gyro[0], low:Arena.low};
  })()`);
  console.log('idle', JSON.stringify(await g()));
  await api.send('Input.dispatchKeyEvent',{type:'keyDown',key:'w',code:'KeyW',windowsVirtualKeyCode:87,nativeVirtualKeyCode:87});
  await api.sleep(2200);
  console.log('thr ', JSON.stringify(await g()));
  await api.send('Input.dispatchKeyEvent',{type:'keyUp',key:'w',code:'KeyW',windowsVirtualKeyCode:87,nativeVirtualKeyCode:87});
  await api.sleep(1500);
  console.log('stop', JSON.stringify(await g()));
  await api.shot('d2_arena.png');
};

module.exports = async (api) => {
  await api.sleep(1800);
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(1500);
  console.log('K before', JSON.stringify(await api.eval(`(function(){return {k:typeof K, f:(typeof K!=='undefined')?K.f:null, mode:mode, thr:(typeof K!=='undefined'&&K.thr)||null};})()`)));
  await api.send('Input.dispatchKeyEvent',{type:'keyDown',key:'w',code:'KeyW',text:'w',windowsVirtualKeyCode:87,nativeVirtualKeyCode:87});
  await api.sleep(400);
  console.log('K during', JSON.stringify(await api.eval(`(function(){return {f:K.f, thrT:(Arena.thr||null)};})()`)));
  await api.sleep(1600);
  const d = await api.eval(`(function(){
    var t=document.body.innerText.replace(/\\s+/g,' ');
    var i=t.indexOf('实测油门');
    return {slice:t.slice(i,i+40), gyro:Arena.gyro[0], low:Arena.low};
  })()`);
  console.log('hud', JSON.stringify(d));
  await api.send('Input.dispatchKeyEvent',{type:'keyUp',key:'w',code:'KeyW',windowsVirtualKeyCode:87,nativeVirtualKeyCode:87});
};

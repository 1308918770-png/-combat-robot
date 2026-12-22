module.exports = async (api) => {
  await api.sleep(1800);
  const read = async ()=> await api.eval(`(function(){
    var d=Arena.gyro[0];
    var t=document.body.innerText.replace(/\\s+/g,' ');
    return {spd:(t.match(/车速 ([\\d.]+)/)||[])[1], thr:(t.match(/实测油门 (\\d+)%/)||[])[1],
            upY:d.upY, yaw:+d.yaw.toFixed(1), low:Arena.low};
  })()`);
  for(const tpl of ['4w-beater','2w-beater']){
    await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='${tpl}';})[0];openCar(car.id,'arena');})()`);
    await api.sleep(2200);
    const a=await read();
    await api.eval(`dispatchEvent(new KeyboardEvent('keydown',{key:'w'}))`);
    await api.sleep(2500);
    const b=await read();
    await api.eval(`dispatchEvent(new KeyboardEvent('keyup',{key:'w'}))`);
    await api.sleep(800);
    console.log(tpl,'idle',JSON.stringify(a),'hold',JSON.stringify(b));
  }
};

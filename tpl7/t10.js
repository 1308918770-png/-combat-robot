module.exports = async (api) => {
  await api.sleep(1800);
  const r = await api.eval(`(function(){
    try{
      var car=garage.cars.filter(function(c){return c.tpl==='2w-beater';})[0];
      openCar(car.id,'arena');
      return {ok:1,name:car.name,mode:document.body.className};
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log(JSON.stringify(r));
  await api.sleep(2500);
  const s = await api.eval(`(function(){
    try{
      var out={};
      out.cam=Arena.cam;
      out.gyro=Arena.gyro;
      out.frozen=(typeof frozen!=='undefined')?!!frozen:null;
      out.hud=document.getElementById('dbgEl')?document.getElementById('dbgEl').textContent.slice(0,200):'';
      return out;
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log(JSON.stringify(s));
  await api.shot('c4_arena.png');
};

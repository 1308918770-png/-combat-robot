module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:390, height:844, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.sleep(1800);
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2000);
  const rd = async (tag)=> {
    const v = await api.eval(`(function(){
      var c=(typeof cars!=='undefined')?cars[0]:null;
      if(!c)return {noCars:true};
      return {inF:c.inF,inT:c.inT,daze:c.daze,thrT:c.thrT,wheels:c.wheels.length,
        vx:+c.vx.toFixed(3),vz:+c.vz.toFixed(3),grip:c.grip,Nw:c.Nw,
        low:Arena.low, frozen:(typeof frozen!=='undefined')?frozen:null};
    })()`);
    console.log(tag, JSON.stringify(v));
  };
  const j = await api.eval(`(function(){var j=document.getElementById('djoy'),r=j.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,body:document.body.className};})()`);
  console.log('joy', JSON.stringify(j));
  await rd('idle');
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:j.x,y:j.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseMoved',x:j.x,y:j.y-Math.max(20,j.w*0.38),button:'left',buttons:1});
  await api.sleep(500);
  await rd('push');
  await api.sleep(2000);
  await rd('hold2s');
  console.log('knob', JSON.stringify(await api.eval(`document.getElementById('dknob').style.transform`)));
};

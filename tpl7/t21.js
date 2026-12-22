module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:390, height:844, deviceScaleFactor:2, mobile:true});
  await api.sleep(1800);
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2000);
  const vis = await api.eval(`(function(){try{var v=Arena.visual();return JSON.stringify(v).slice(0,600);}catch(e){return 'err '+String(e);}})()`);
  console.log('visual', vis);
  const j = await api.eval(`(function(){var r=document.getElementById('djoy').getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width};})()`);
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:j.x,y:j.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseMoved',x:j.x,y:j.y-j.w*0.38,button:'left',buttons:1});
  await api.sleep(600);
  console.log('knobT', await api.eval(`document.getElementById('dknob').style.transform`));
  console.log('vis2', await api.eval(`(function(){try{var v=Arena.visual();return JSON.stringify(v).slice(0,600);}catch(e){return 'err '+String(e);}})()`));
};

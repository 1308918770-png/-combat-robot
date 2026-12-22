module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:844, height:390, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3000);
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2400);
  // 摇杆推到前进，看 HUD 与遮挡
  const j = await api.eval(`(function(){var r=document.getElementById('djoy').getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width};})()`);
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:j.x,y:j.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseMoved',x:j.x,y:j.y-j.w*0.34,button:'left',buttons:1});
  await api.sleep(1800);
  await api.shot('k_final.png');
  console.log('spd', await api.eval(`(document.body.innerText.match(/车速 ([\\d.]+)/)||[])[1]`));
  // 复位/挥击按钮
  const sb = await api.eval(`(function(){var r=document.getElementById('dSwing').getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height/2};})()`);
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:j.x,y:j.y,button:'left'});
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:sb.x,y:sb.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:sb.x,y:sb.y,button:'left'});
  await api.sleep(700);
  console.log('resetTgt', await api.eval(`(function(){try{return Arena.dbgInput?1:0;}catch(e){return -1;}})()`));
  await api.shot('k_swing.png');
};

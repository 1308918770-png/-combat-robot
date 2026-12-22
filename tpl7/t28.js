module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:390, height:844, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3000);
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2000);
  const j = await api.eval(`(function(){var r=document.getElementById('djoy').getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width};})()`);
  const hud = async ()=> await api.eval(`(function(){var t=document.body.innerText.replace(/\\s+/g,' ');return {spd:(t.match(/车速 ([\\d.]+)/)||[])[1],rpm:(t.match(/武器转速 (\\d+)/)||[])[1],thr:(document.getElementById('dThr')||{}).textContent,arm:(function(){try{return JSON.stringify(Arena.arm).slice(0,160);}catch(e){return 'na';}})()};})()`);
  console.log('idle', JSON.stringify(await hud()));
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:j.x,y:j.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseMoved',x:j.x,y:j.y-j.w*0.30,button:'left',buttons:1});
  await api.sleep(2000);
  console.log('drive', JSON.stringify(await hud()));
  await api.shot('e3_drive.png');
  // 松开摇杆，按油门键
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:j.x,y:j.y-j.w*0.30,button:'left'});
  const tb = await api.eval(`(function(){var r=document.getElementById('dThr').getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height/2};})()`);
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:tb.x,y:tb.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:tb.x,y:tb.y,button:'left'});
  await api.sleep(1500);
  console.log('thr  ', JSON.stringify(await hud()));
  await api.shot('e3_thr.png');
  // 挥击/复位键
  const sb = await api.eval(`(function(){var r=document.getElementById('dSwing').getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height/2};})()`);
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:sb.x,y:sb.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:sb.x,y:sb.y,button:'left'});
  await api.sleep(1200);
  console.log('swing', JSON.stringify(await hud()));
  await api.shot('e3_swing.png');
};

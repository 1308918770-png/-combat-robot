module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:844, height:390, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3000);
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2400);
  const hud = async()=> await api.eval(`(function(){
    var t=document.body.innerText.replace(/\\s+/g,' ');
    return {spd:(t.match(/车速 ([\\d.]+)/)||[])[1], rpm:(t.match(/武器转速 (\\d+)/)||[])[1]};(0)})()`);
  const hud2 = async()=> await api.eval(`(function(){
    var t=document.body.innerText.replace(/\\s+/g,' ');
    return {spd:(t.match(/车速 ([\\d.]+)/)||[])[1], rpm:(t.match(/武器转速 (\\d+)/)||[])[1]};
  })()`);
  console.log('idle', JSON.stringify(await hud2()));
  const j = await api.eval(`(function(){var r=document.getElementById('djoy').getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width};})()`);
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:j.x,y:j.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseMoved',x:j.x,y:j.y-j.w*0.34,button:'left',buttons:1});
  await api.sleep(1600);
  console.log('drive', JSON.stringify(await hud2()));
  await api.shot('i_drive.png');
  // 打方向
  await api.send('Input.dispatchMouseEvent',{type:'mouseMoved',x:j.x+j.w*0.30,y:j.y-j.w*0.20,button:'left',buttons:1});
  await api.sleep(1200);
  console.log('turn', JSON.stringify(await hud2()));
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:j.x+j.w*0.30,y:j.y,button:'left'});
  // 油门键
  const tb = await api.eval(`(function(){var r=document.getElementById('dThr').getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height/2};})()`);
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:tb.x,y:tb.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:tb.x,y:tb.y,button:'left'});
  await api.sleep(1600);
  console.log('thr', JSON.stringify(await hud2()), 'btn', await api.eval(`document.getElementById('dThr').textContent`));
  await api.shot('i_thr.png');
};

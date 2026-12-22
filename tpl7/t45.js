module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:390, height:844, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3000);
  console.log('portrait hint', await api.eval(`getComputedStyle(document.getElementById('rotHint')).display`));
  await api.shot('h_portrait.png');
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:195,y:420,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:195,y:420,button:'left'});
  await api.sleep(400);
  console.log('after tap', await api.eval(`getComputedStyle(document.getElementById('rotHint')).display+' cls='+document.body.className`));

  // 换小一点的横屏（740x360）
  await api.send('Emulation.setDeviceMetricsOverride', {width:740, height:360, deviceScaleFactor:2, mobile:true});
  await api.sleep(900);
  console.log('rot back', await api.eval(`getComputedStyle(document.getElementById('rotHint')).display`));
  await api.eval(`window.setMode('home')`); await api.sleep(400);
  await api.eval(`window.setMode('asm')`); await api.sleep(900);
  console.log('asm hud', JSON.stringify(await api.eval(`(function(){var h=document.getElementById('hud');return {d:getComputedStyle(h).display,cls:document.body.className};})()`)));
  await api.shot('h_asm_closed.png');
  const hb = await api.eval(`(function(){var r=document.getElementById('hudBtn').getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height/2};})()`);
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:hb.x,y:hb.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:hb.x,y:hb.y,button:'left'});
  await api.sleep(800);
  await api.shot('h_asm_open.png');
  console.log('cam', JSON.stringify(await api.eval(`(function(){var p=camera.position,t=controls.target;return {tgt:[Math.round(t.x),Math.round(t.y),Math.round(t.z)],d:Math.round(p.distanceTo(t))};})()`)));
  // 训练场
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2600);
  await api.shot('h_arena.png');
  console.log('hudA', JSON.stringify(await api.eval(`(function(){var r=document.getElementById('ahud').getBoundingClientRect();var j=document.getElementById('djoy').getBoundingClientRect();return {hud:[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)],joy:[Math.round(j.left),Math.round(j.top),Math.round(j.width)],W:innerWidth,H:innerHeight};})()`)));
};

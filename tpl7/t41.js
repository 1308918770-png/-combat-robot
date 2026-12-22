module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:844, height:390, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3200);
  console.log('cls', await api.eval(`document.body.className`));
  await api.shot('g1_home.png');

  await api.eval(`window.setMode('asm')`);
  await api.sleep(900);
  console.log('asmCls', await api.eval(`document.body.className`));
  console.log('hudBox', await api.eval(`(function(){var h=document.getElementById('hud'),r=h.getBoundingClientRect();return {d:getComputedStyle(h).display,w:Math.round(r.width),h:Math.round(r.height),top:Math.round(r.top)};})()`));
  console.log('cam', await api.eval(`(function(){var p=camera.position,t=controls.target;return {pos:[Math.round(p.x),Math.round(p.y),Math.round(p.z)],tgt:[Math.round(t.x),Math.round(t.y),Math.round(t.z)],d:Math.round(p.distanceTo(t)),asp:+camera.aspect.toFixed(2)};})()`));
  await api.shot('g1_asm_closed.png');
  // 展开面板看排版
  const hb = await api.eval(`(function(){var r=document.getElementById('hudBtn').getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height/2};})()`);
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:hb.x,y:hb.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:hb.x,y:hb.y,button:'left'});
  await api.sleep(700);
  console.log('hudBox2', await api.eval(`(function(){var h=document.getElementById('hud'),r=h.getBoundingClientRect();return {d:getComputedStyle(h).display,w:Math.round(r.width),h:Math.round(r.height),top:Math.round(r.top)};})()`));
  await api.shot('g1_asm_open.png');

  // 训练场
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2600);
  console.log('follow', JSON.stringify(await api.eval(`(function(){return {f:Arena.follow, camTxt:document.getElementById('aCam').textContent, cen:(function(){try{return Arena.center?1:0;}catch(e){return -1;}})()};})()`)));
  console.log('hudA', await api.eval(`(function(){var h=document.getElementById('ahud'),r=h.getBoundingClientRect();return {w:Math.round(r.width),h:Math.round(r.height),top:Math.round(r.top),bottom:Math.round(r.bottom)};})()`));
  console.log('joy', await api.eval(`(function(){var r=document.getElementById('djoy').getBoundingClientRect();return {l:Math.round(r.left),t:Math.round(r.top),w:Math.round(r.width),bottom:Math.round(r.bottom)};})()`));
  await api.shot('g1_arena.png');
};

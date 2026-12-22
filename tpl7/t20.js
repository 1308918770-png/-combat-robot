module.exports = async (api) => {
  // 模拟一台手机：390x844、触屏、DPR 3
  await api.send('Emulation.setDeviceMetricsOverride', {width:390, height:844, deviceScaleFactor:3, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Emulation.setEmitTouchEventsForMouse', {enabled:false});
  await api.sleep(2200);

  const boot = await api.eval(`(function(){
    return {touch:document.body.classList.contains('touch'),
      vw:innerWidth, vh:innerHeight,
      dpr:devicePixelRatio,
      meta:(document.querySelector('meta[name=viewport]')||{}).content||'',
      joy:(function(){var j=document.getElementById('djoy');if(!j)return null;
        var r=j.getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width};})(),
      thr:(document.getElementById('dThr')||{}).textContent||null};
  })()`);
  console.log('boot', JSON.stringify(boot));

  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2200);

  const read = async () => await api.eval(`(function(){
    var t=document.body.innerText.replace(/\\s+/g,' ');
    var d=Arena.gyro[0];
    return {spd:(t.match(/车速 ([\\d.]+)/)||[])[1], thrTxt:(document.getElementById('dThr')||{}).textContent,
      upY:d.upY, yaw:+d.yaw.toFixed(1), low:Arena.low,
      joyVisible:getComputedStyle(document.getElementById('djoy')).display,
      actsVisible:getComputedStyle(document.querySelector('#dtouch .acts')).display};
  })()`);
  console.log('idle ', JSON.stringify(await read()));

  const j = await api.eval(`(function(){var r=document.getElementById('djoy').getBoundingClientRect();return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width};})()`);
  // 摇杆向上推到底（前进）
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:j.x,y:j.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseMoved',x:j.x,y:j.y-j.w*0.38,button:'left',buttons:1});
  await api.sleep(2500);
  console.log('fwd  ', JSON.stringify(await read()));
  await api.shot('e1_fwd.png');
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:j.x,y:j.y-j.w*0.38,button:'left'});
  await api.sleep(1500);
  console.log('stop ', JSON.stringify(await read()));

  // 点油门键
  const tb = await api.eval(`(function(){var r=document.getElementById('dThr').getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height/2};})()`);
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:tb.x,y:tb.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:tb.x,y:tb.y,button:'left'});
  await api.sleep(1800);
  console.log('thr  ', JSON.stringify(await read()));
  await api.shot('e1_thr.png');
};

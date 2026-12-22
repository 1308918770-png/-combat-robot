module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:390, height:844, deviceScaleFactor:2, mobile:true});
  await api.sleep(1800);
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2000);
  const info = await api.eval(`(function(){
    var j=document.getElementById('djoy'),r=j.getBoundingClientRect();
    var cx=r.left+r.width/2, cy=r.top+r.height/2;
    var el=document.elementFromPoint(cx,cy);
    var cs=getComputedStyle(j);
    return {rect:[r.left,r.top,r.width,r.height],cx:cx,cy:cy,
      hit:el?(el.id||el.tagName+'.'+el.className):null,
      pe:cs.pointerEvents, vis:cs.visibility, op:cs.opacity, z:cs.zIndex,
      bodyClass:document.body.className};
  })()`);
  console.log(JSON.stringify(info));
  await api.eval(`(function(){
    window.__log=[];
    var j=document.getElementById('djoy');
    j.addEventListener('pointerdown',function(e){window.__log.push('pd '+e.pointerType+' '+e.clientX+','+e.clientY);});
    window.addEventListener('pointerdown',function(e){window.__log.push('win pd '+(e.target.id||e.target.tagName));});
  })()`);
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:info.cx,y:info.cy,button:'left',clickCount:1});
  await api.sleep(400);
  console.log('log', JSON.stringify(await api.eval(`window.__log`)));
  console.log('knob', JSON.stringify(await api.eval(`document.getElementById('dknob').style.transform`)));
};

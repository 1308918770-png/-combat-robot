module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:844, height:390, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3200);
  // 顶部那个暗块是什么
  console.log('sliver', JSON.stringify(await api.eval(`(function(){
    var e=document.elementFromPoint(412,30);
    return {tag:e.tagName,id:e.id,cls:e.className,rect:(function(){var r=e.getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)];})()};
  })()`)));
  await api.eval(`window.setMode('asm')`);
  await api.sleep(900);
  await api.shot('g2_asm_closed.png');
  console.log('camClosed', JSON.stringify(await api.eval(`(function(){var p=camera.position,t=controls.target;return {tgt:[Math.round(t.x),Math.round(t.y),Math.round(t.z)],d:Math.round(p.distanceTo(t))};})()`)));
  const hb = await api.eval(`(function(){var r=document.getElementById('hudBtn').getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height/2,r:[Math.round(r.left),Math.round(r.top),Math.round(r.width)]};})()`);
  console.log('hudBtn', JSON.stringify(hb));
  await api.send('Input.dispatchMouseEvent',{type:'mousePressed',x:hb.x,y:hb.y,button:'left',clickCount:1});
  await api.send('Input.dispatchMouseEvent',{type:'mouseReleased',x:hb.x,y:hb.y,button:'left'});
  await api.sleep(900);
  await api.shot('g2_asm_open.png');
  console.log('camOpen', JSON.stringify(await api.eval(`(function(){var p=camera.position,t=controls.target;return {tgt:[Math.round(t.x),Math.round(t.y),Math.round(t.z)],d:Math.round(p.distanceTo(t))};})()`)));
  // 车在屏幕上的包围盒
  console.log('carBox', JSON.stringify(await api.eval(`(function(){
    var b=new THREE.Box3().setFromObject(carRoot), pts=[], mn={x:1e9,y:1e9}, mx={x:-1e9,y:-1e9};
    for(var i=0;i<8;i++){
      var v=new THREE.Vector3(i&1?b.max.x:b.min.x, i&2?b.max.y:b.min.y, i&4?b.max.z:b.min.z).project(camera);
      var sx=(v.x+1)/2*innerWidth, sy=(1-v.y)/2*innerHeight;
      mn.x=Math.min(mn.x,sx); mn.y=Math.min(mn.y,sy); mx.x=Math.max(mx.x,sx); mx.y=Math.max(mx.y,sy);
    }
    return {l:Math.round(mn.x),t:Math.round(mn.y),r:Math.round(mx.x),b:Math.round(mx.y),W:innerWidth,H:innerHeight};
  })()`)));
  // 训练场
  await api.eval(`(function(){var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];openCar(car.id,'arena');})()`);
  await api.sleep(2800);
  await api.shot('g2_arena.png');
  console.log('carBoxA', JSON.stringify(await api.eval(`(function(){
    var c=cars[0]; if(!c)return null;
    var b=new THREE.Box3(), mn={x:1e9,y:1e9}, mx={x:-1e9,y:-1e9};
    if(cr&&cr.mesh){b.setFromObject(cr.mesh);}
    for(var i=0;i<8;i++){
      var v=new THREE.Vector3(i&1?b.max.x:b.min.x, i&2?b.max.y:b.min.y, i&4?b.max.z:b.min.z).project(camera);
      var sx=(v.x+1)/2*innerWidth, sy=(1-v.y)/2*innerHeight;
      mn.x=Math.min(mn.x,sx); mn.y=Math.min(mn.y,sy); mx.x=Math.max(mx.x,sx); mx.y=Math.max(mx.y,sy);
    }
    return {l:Math.round(mn.x),t:Math.round(mn.y),r:Math.round(mx.x),b:Math.round(mx.y)};
  })()`)));
};

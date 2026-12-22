module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:390, height:844, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3000);
  await api.eval(`window.setMode('asm')`); await api.sleep(400);
  await api.eval(`newCar(tplOf('4w-vert2'))`); await api.sleep(500);
  const r = await api.eval(`(function(){
    var loose=pieces.filter(function(p){return !p.target;})[0];
    var v=loose.group.position.clone().project(camera), b=canvas.getBoundingClientRect();
    return {type:loose.type, sx:(v.x+1)*b.width/2, sy:(1-v.y)*b.height/2,
      pos:[+loose.group.position.x.toFixed(1),+loose.group.position.z.toFixed(1)]};
  })()`);
  console.log('piece', JSON.stringify(r));
  const tp=(x,y)=>({x:x,y:y,id:1,radiusX:6,radiusY:6,force:1});
  await api.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[tp(r.sx,r.sy)]});
  for(let i=1;i<=8;i++){
    await api.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[tp(r.sx+i*8, r.sy-i*4)]});
    await api.sleep(50);
  }
  await api.sleep(300);
  console.log('mid', JSON.stringify(await api.eval(`(function(){
    var s=document.getElementById('selName'),p=pieces.filter(function(q){return q===selected;})[0];
    return {sel:s.textContent, pos:p?[+p.group.position.x.toFixed(1),+p.group.position.z.toFixed(1)]:null, tgt:p&&p.target?p.target.key:null};
  })()`)));
  await api.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
  await api.shot('e5_asm_drag.png');
};

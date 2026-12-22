module.exports = async (api) => {
  await api.send('Emulation.setDeviceMetricsOverride', {width:390, height:844, deviceScaleFactor:2, mobile:true});
  await api.send('Emulation.setTouchEmulationEnabled', {enabled:true, maxTouchPoints:5});
  await api.send('Page.reload',{});
  await api.sleep(3000);
  const info = await api.eval(`(function(){
    try{
      window.setMode('asm');
      newCar(tplOf('4w-vert2'));
      var loose=pieces.filter(function(p){return !p.target;})[0];
      if(!loose)return {err:'没有散件'};
      var v=loose.group.position.clone().project(camera);
      var r=canvas.getBoundingClientRect();
      return {type:loose.type, sx:(v.x+1)*r.width/2+r.left, sy:(1-v.y)*r.height/2+r.top,
        pos:[+loose.group.position.x.toFixed(1),+loose.group.position.y.toFixed(1),+loose.group.position.z.toFixed(1)]};
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log('piece', JSON.stringify(info));
  if(info.err){return;}
  const tp=(x,y)=>({x:x,y:y,id:1,radiusX:6,radiusY:6,force:1});
  await api.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[tp(info.sx,info.sy)]});
  for(let i=1;i<=6;i++){
    await api.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[tp(info.sx+ i*10, info.sy - i*6)]});
    await api.sleep(40);
  }
  await api.sleep(200);
  const after = await api.eval(`(function(){
    var p=pieces.filter(function(q){return !q.target;})[0];
    var s=document.getElementById('selName');
    return {sel:s?s.textContent:null, pos:p?[+p.group.position.x.toFixed(1),+p.group.position.y.toFixed(1),+p.group.position.z.toFixed(1)]:null};
  })()`);
  console.log('after ', JSON.stringify(after));
  await api.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
  await api.shot('e4_asm.png');
};

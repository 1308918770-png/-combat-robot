module.exports = async (api) => {
  await api.sleep(1800);
  const r = await api.eval(`(function(){
    try{
      var car=garage.cars.filter(function(c){return c.tpl==='2w-beater';})[0];
      if(!car)return {err:'车库里没有 2w-beater 内置车'};
      openCar(car.id,'asm');
      var out=[],loose=[];
      pieces.forEach(function(p){
        if(p.target)out.push({type:p.type,key:p.target.key,spec:p.target.spec||null,
          rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)],
          seat:+p.target.pos[0].toFixed(2)+','+(+p.target.pos[1].toFixed(2))+','+(+p.target.pos[2].toFixed(2))});
        else loose.push(p.type);
      });
      var FR=PARTS['车架'];
      var bad=[];
      pieces.forEach(function(p){
        if(!p.target)return;
        var ok=multiFit(p.port,p.target,p,p.rot.x,p.rot.y,p.rot.z,true);
        if(!ok)bad.push(p.type+'@'+p.target.key);
      });
      return {name:car.name, tpl:activeTpl, nInstalled:out.length, installed:out, loose:loose,
        notFit:bad, frameY:[+(FR.bmin[1]+Y0).toFixed(2),+(FR.bmax[1]+Y0).toFixed(2)]};
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log(JSON.stringify(r, null, 1));
  await api.eval(`(function(){camYaw=Math.PI*0.78;camPitch=0.30;camDragT=9;})()`);
  await api.sleep(900);
  await api.shot('c1_iso.png');
  await api.eval(`(function(){camYaw=Math.PI*0.5;camPitch=0.06;camDragT=9;})()`);
  await api.sleep(900);
  await api.shot('c1_side.png');
};

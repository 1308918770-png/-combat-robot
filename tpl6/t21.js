module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`);
  await api.sleep(900);
  const r = await api.eval(`(function(){
    try{
      var D=window.__dbg;
      D.loadGeo('vert2'); D.buildGeo();
      var cars=D.builtin(), v=null;
      for(var i=0;i<cars.length;i++) if(cars[i].tpl==='4w-vert2') v=cars[i];
      D.restoreCar(JSON.parse(JSON.stringify(v.entries)));
      D.hideUI(true);
      var fk=D.pieces().filter(function(p){return p.type==='叉子';});
      return {fork:fk.map(function(p){
        var w=new THREE.Vector3(); p.group.getWorldPosition(w);
        return {key:p.target&&p.target.key,
          rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)],
          wpos:[+w.x.toFixed(1),+w.y.toFixed(1),+w.z.toFixed(1)]};})};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log('ASM', JSON.stringify(r));
  await api.eval(`window.__dbg.view(230,110,210, 0,30,60)`);
  await api.sleep(400); await api.shot('asm2_front.png');
  await api.eval(`window.__dbg.view(-240,90,120, 0,30,60)`);
  await api.sleep(400); await api.shot('asm2_left.png');
  await api.eval(`window.__dbg.view(0,420,180, 0,20,60)`);
  await api.sleep(400); await api.shot('asm2_top.png');
};

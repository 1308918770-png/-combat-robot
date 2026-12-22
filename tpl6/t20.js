module.exports = async (api) => {
  await api.sleep(1500);
  const boot = await api.eval(`typeof window.__dbg`);
  console.log('dbg', boot);
  if (boot !== 'object') { await api.sleep(1500); console.log('dbg2', await api.eval(`typeof window.__dbg`)); }
  const r = await api.eval(`(function(){
    try{
      var D=window.__dbg;
      D.loadGeo('vert2'); D.buildGeo();
      var cars=D.builtin(), v=null;
      for(var i=0;i<cars.length;i++) if(cars[i].tpl==='4w-vert2') v=cars[i];
      if(!v) return {err:'no builtin vd2'};
      D.restoreCar(JSON.parse(JSON.stringify(v.entries)));
      var fk=D.pieces().filter(function(p){return p.type==='叉子';});
      var rd=D.pieces().filter(function(p){return p.type==='轮档'||p.type==='轮档2';});
      return {n:fk.length,
        fork:fk.map(function(p){return {rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)],
          pos:[+p.group.position.x.toFixed(1),+p.group.position.y.toFixed(1),+p.group.position.z.toFixed(1)],
          key:p.target&&p.target.key, port:p.port&&p.port.p};}),
        rd:rd.map(function(p){return {t:p.type,key:p.target&&p.target.key,
          rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3)],
          pos:[+p.group.position.x.toFixed(1),+p.group.position.y.toFixed(1),+p.group.position.z.toFixed(1)]};})};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log('ASM', JSON.stringify(r));
  await api.eval(`window.__dbg.hideUI(true)`);
  await api.eval(`window.__dbg.view(260,120,180, 0,35,0)`);
  await api.sleep(400); await api.shot('asm_vd2.png');

  const a = await api.eval(`(function(){
    try{
      var D=window.__dbg;
      var A=D.arena();
      A.enterBench(1);
      var sc=D.scene(), hit=[];
      sc.traverse(function(o){
        if(!o.isMesh||!o.geometry||!o.geometry.attributes||!o.geometry.attributes.position)return;
        var n=o.geometry.attributes.position.count;
        if(n===300||n===676){
          var w=new THREE.Vector3(); o.getWorldPosition(w);
          hit.push({n:n,pos:[+w.x.toFixed(1),+w.y.toFixed(1),+w.z.toFixed(1)],
                    q:[+o.quaternion.x.toFixed(2),+o.quaternion.y.toFixed(2),+o.quaternion.z.toFixed(2),+o.quaternion.w.toFixed(2)]});
        }
      });
      return {cars:A.list.length, hits:hit};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log('ARENA', JSON.stringify(a));
  await api.sleep(1200); await api.shot('arena_vd2.png');
};

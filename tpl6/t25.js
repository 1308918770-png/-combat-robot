module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(800);
  const r = await api.eval(`(function(){
    try{
      var D=window.__dbg; D.loadGeo('vert2'); D.buildGeo();
      function pick(k){return D.T().filter(function(x){return x.key===k;})[0];}
      function seats(owner,spec){return D.T().filter(function(t){return t.ownerType==='part'&&t.owner===owner&&t.spec===spec;});}
      var A=D.spawn('轮档',0); D.install(A,pick('F43'));
      var B=D.spawn('轮档2',0); D.install(B,pick('F47'));
      var s1=seats(A,'M3'), s2=seats(B,'M3');
      var f1=D.spawn('叉子',0); D.install(f1,s1.filter(function(t){return /_8$/.test(t.key);})[0]);
      var f2=D.spawn('叉子',0); D.install(f2,s2.filter(function(t){return /_9$/.test(t.key);})[0]);
      function rd(p){return {rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)],
        pos:[+p.group.position.x.toFixed(1),+p.group.position.y.toFixed(1),+p.group.position.z.toFixed(1)],
        seat:p.target&&p.target.key};}
      return {A:rd(A),B:rd(B),f1:rd(f1),f2:rd(f2),
        entries:D.serializeCar().filter(function(o){return o.type==='叉子'||o.type==='轮档'||o.type==='轮档2';})};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log('ASM', JSON.stringify(r,null,1));
  await api.eval(`window.__dbg.hideUI(true)`);
  await api.eval(`window.__dbg.view(230,100,215, 0,30,60)`);
  await api.sleep(400); await api.shot('new_front.png');
  await api.eval(`window.__dbg.view(-330,70,140, -45,20,80)`);
  await api.sleep(400); await api.shot('new_left.png');

  const a = await api.eval(`(function(){
    try{
      var D=window.__dbg, A=D.arena();
      A.enterBench(1);
      var sc=D.scene(), hit=[];
      sc.traverse(function(o){
        if(!o.isMesh||!o.geometry||!o.geometry.attributes||!o.geometry.attributes.position)return;
        var n=o.geometry.attributes.position.count;
        if(n===300){var w=new THREE.Vector3();o.getWorldPosition(w);
          hit.push([+w.x.toFixed(1),+w.y.toFixed(1),+w.z.toFixed(1)]);}
      });
      return {cars:A.list.length, forkMeshes:hit};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log('ARENA', JSON.stringify(a));
  await api.sleep(1500); await api.shot('new_arena.png');
};

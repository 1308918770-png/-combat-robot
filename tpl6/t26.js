module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(800);
  const r = await api.eval(`(function(){
    try{
      var D=window.__dbg; D.loadGeo('vert2'); D.buildGeo();
      function pick(k){return D.T().filter(function(x){return x.key===k;})[0];}
      function seats(o,sp){return D.T().filter(function(t){return t.ownerType==='part'&&t.owner===o&&t.spec===sp;});}
      var A=D.spawn('轮档',0); D.install(A,pick('F43'));
      var B=D.spawn('轮档2',0); D.install(B,pick('F47'));
      var f1=D.spawn('叉子',0); D.install(f1,seats(A,'M3').filter(function(t){return /_8$/.test(t.key);})[0]);
      var f2=D.spawn('叉子',0); D.install(f2,seats(B,'M3').filter(function(t){return /_9$/.test(t.key);})[0]);
      function s(n,p){var q=p.rot,w=p.group.position;
        return n+' rot('+[q.x,q.y,q.z].map(function(v){return (v*180/Math.PI).toFixed(0);}).join(',')+
          ') pos('+[w.x,w.y,w.z].map(function(v){return v.toFixed(1);}).join(',')+') ret('+
          [p.port.p[0],p.port.p[1],p.port.p[2]].map(function(v){return v.toFixed(1);}).join(',')+')';}
      window.__f1=f1;
      return {lines:[s('A轮档',A),s('B轮档2',B),s('f1叉子',f1),s('f2叉子',f2)]};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log('ASM:', (r.lines||[r.err]).join('\n     '));
  await api.eval(`window.__dbg.hideUI(true)`);
  await api.eval(`window.__dbg.view(230,100,215, 0,30,60)`);
  await api.sleep(400); await api.shot('new_front.png');
  await api.eval(`window.__dbg.view(-330,80,150, -45,20,80)`);
  await api.sleep(400); await api.shot('new_left.png');
  await api.eval(`window.__dbg.view(330,80,150, 45,20,80)`);
  await api.sleep(400); await api.shot('new_right.png');
  const a = await api.eval(`(function(){
    try{
      var D=window.__dbg, A=D.arena(); A.enterBench(1);
      var sc=D.scene(), hit=[];
      sc.traverse(function(o){
        if(!o.isMesh||!o.geometry||!o.geometry.attributes||!o.geometry.attributes.position)return;
        if(o.geometry.attributes.position.count===300){var w=new THREE.Vector3();o.getWorldPosition(w);
          if(w.z<-50)hit.push('['+w.x.toFixed(1)+','+w.y.toFixed(1)+','+w.z.toFixed(1)+']');}
      });
      return {n:A.list.length, forks:hit};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log('ARENA:', JSON.stringify(a));
  await api.sleep(1500); await api.shot('new_arena.png');
};

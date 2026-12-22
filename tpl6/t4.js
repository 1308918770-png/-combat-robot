module.exports = async (api) => {
  await api.sleep(1200);
  await api.eval(`window.setMode('asm')`);
  await api.sleep(900);
  const r = await api.eval(`(function(){
    try{
      var D=window.__dbg;
      D.loadGeo('vert2'); D.buildGeo();
      var p=D.spawn('轮档',0);
      var t=D.T().filter(function(x){return x.key==='F43';})[0];
      D.install(p,t); D.hideUI(true);
      var bb=new (p.group.children[0].geometry.constructor===undefined?Object:Object)();
      return {rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)],
              port:[+p.port.p[0].toFixed(1),+p.port.p[1].toFixed(1),+p.port.p[2].toFixed(1)],
              gpos:[+p.group.position.x.toFixed(1),+p.group.position.y.toFixed(1),+p.group.position.z.toFixed(1)],
              tpos:[+t.pos[0].toFixed(1),+t.pos[1].toFixed(1),+t.pos[2].toFixed(1)],
              color:(p.group.children[0]&&p.group.children[0].material&&p.group.children[0].material.color.getHexString())||''};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log(JSON.stringify(r));
  if (r && !r.err) {
    const [tx,ty,tz]=r.tpos;
    await api.eval(`window.__dbg.view(${tx-300},${ty+60},${tz+60},${tx},${ty},${tz})`);
    await api.sleep(400); await api.shot('t4_out.png');
    await api.eval(`window.__dbg.view(${tx-120},${ty+260},${tz+20},${tx},${ty},${tz})`);
    await api.sleep(400); await api.shot('t4_top.png');
  }
};

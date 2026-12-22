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
      D.install(p,t);
      window.__p=p; D.hideUI(true); D.solo(p.group,true);
      return {rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)],
              port:[+p.port.p[0].toFixed(1),+p.port.p[1].toFixed(1),+p.port.p[2].toFixed(1)],
              gpos:[+p.group.position.x.toFixed(1),+p.group.position.y.toFixed(1),+p.group.position.z.toFixed(1)]};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log(JSON.stringify(r));
  if (r && !r.err) {
    const [gx,gy,gz]=r.gpos;
    await api.eval(`window.__dbg.view(${gx-170},${gy+30},${gz+40},${gx},${gy},${gz})`);
    await api.sleep(350); await api.shot('t5_a.png');
    await api.eval(`window.__dbg.view(${gx-120},${gy+120},${gz-30},${gx},${gy},${gz})`);
    await api.sleep(350); await api.shot('t5_b.png');
  }
};

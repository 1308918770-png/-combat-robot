module.exports = async (api) => {
  await api.sleep(1500);
  let boot = await api.eval(`(function(){return typeof window.__dbg;})()`);
  console.log('dbg:', boot);
  if (boot !== 'object') { await api.sleep(1500); boot = await api.eval(`typeof window.__dbg`); console.log('dbg2:', boot); }
  const r = await api.eval(`(function(){
    try{
      var D=window.__dbg;
      D.loadGeo('vert2'); D.buildGeo();
      var p=D.spawn('轮档',0);
      var t=D.T().filter(function(x){return x.key==='F43';})[0];
      D.install(p,t);
      D.hideUI(true);
      return {rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)],
              port:[+p.port.p[0].toFixed(1),+p.port.p[1].toFixed(1),+p.port.p[2].toFixed(1)],
              seat:p.target&&p.target.key,
              gpos:[+p.group.position.x.toFixed(1),+p.group.position.y.toFixed(1),+p.group.position.z.toFixed(1)],
              tpos:[+t.pos[0].toFixed(1),+t.pos[1].toFixed(1),+t.pos[2].toFixed(1)]};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log(JSON.stringify(r));
  if (r && !r.err) {
    const [gx,gy,gz] = r.gpos;
    await api.eval(`window.__dbg.view(${gx+260},${gy+90},${gz+120},${gx},${gy},${gz})`);
    await api.sleep(300); await api.shot('t2_side.png');
    await api.eval(`window.__dbg.view(${gx+40},${gy+320},${gz+140},${gx},${gy},${gz})`);
    await api.sleep(300); await api.shot('t2_top.png');
  }
};

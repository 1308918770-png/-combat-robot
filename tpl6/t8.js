module.exports = async (api) => {
  await api.sleep(1200);
  await api.eval(`window.setMode('asm')`);
  await api.sleep(800);
  const r = await api.eval(`(function(){
    try{
      var D=window.__dbg; D.loadGeo('vert2'); D.buildGeo();
      var rd=D.spawn('轮档',0);
      var t43=D.T().filter(function(x){return x.key==='F43';})[0];
      D.install(rd,t43);
      var seats=D.T().filter(function(x){return x.ownerType==='part'&&x.owner===rd;})
        .map(function(s){return {key:s.key,spec:s.spec,pos:s.pos.map(function(v){return +v.toFixed(1)})};});
      var fk=D.spawn('叉子',0);
      var tgt=D.T().filter(function(x){return x.ownerType==='part'&&x.owner===rd&&x.spec==='M3';})[0];
      D.install(fk,tgt);
      window.__fk=fk;
      return {seatCount:seats.length, seats:seats,
        forkPos:[+fk.group.position.x.toFixed(1),+fk.group.position.y.toFixed(1),+fk.group.position.z.toFixed(1)],
        forkRot:[+fk.rot.x.toFixed(3),+fk.rot.y.toFixed(3),+fk.rot.z.toFixed(3)],
        forkSeat:fk.target&&fk.target.key, vis:fk.group.visible,
        meshVis:(fk.group.children[0]&&fk.group.children[0].visible),
        inScene:(fk.group.parent&&fk.group.parent.type)};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log(JSON.stringify(r,null,1));
  if (r && !r.err) {
    await api.eval(`window.__dbg.hideUI(true)`);
    const p=r.forkPos;
    await api.eval(`window.__dbg.view(${p[0]-420},${p[1]+120},${p[2]+120},${p[0]},${p[1]},${p[2]})`);
    await api.sleep(350); await api.shot('fork_full.png');
    await api.eval(`window.__dbg.solo(window.__fk.group,false)`);
    await api.eval(`window.__dbg.view(${p[0]-200},${p[1]+60},${p[2]+60},${p[0]},${p[1]},${p[2]})`);
    await api.sleep(350); await api.shot('fork_solo.png');
  }
};

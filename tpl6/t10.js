module.exports = async (api) => {
  await api.sleep(1200);
  await api.eval(`window.setMode('asm')`); await api.sleep(700);
  const r = await api.eval(`(function(){
    var D=window.__dbg; D.loadGeo('vert2'); D.buildGeo();
    var rd=D.spawn('轮档',0);
    var t43=D.T().filter(function(x){return x.key==='F43';})[0];
    D.install(rd,t43);
    var gp=rd.group.position;
    var seats=D.T().filter(function(x){return x.ownerType==='part'&&x.owner===rd;})
      .map(function(s){return {k:s.key,pos:s.pos.map(function(v){return +v.toFixed(1)}),
                               pp:(s.port&&s.port.p||[]).map(function(v){return +v.toFixed(1)})};});
    var fk=D.spawn('叉子',0);
    var t=seats[0];
    var tg=D.T().filter(function(x){return x.key===t.k;})[0];
    D.install(fk,tg);
    return {rdPos:[+gp.x.toFixed(1),+gp.y.toFixed(1),+gp.z.toFixed(1)],
            rdRot:[+rd.rot.x.toFixed(3),+rd.rot.y.toFixed(3),+rd.rot.z.toFixed(3)],
            seats:seats,
            forkPos:[+fk.group.position.x.toFixed(1),+fk.group.position.y.toFixed(1),+fk.group.position.z.toFixed(1)],
            forkRot:[+fk.rot.x.toFixed(3),+fk.rot.y.toFixed(3),+fk.rot.z.toFixed(3)],
            forkPort:fk.port.p.map(function(v){return +v.toFixed(1)})};
  })()`);
  console.log(JSON.stringify(r));
};

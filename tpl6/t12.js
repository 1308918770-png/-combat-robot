module.exports = async (api) => {
  await api.sleep(1200);
  await api.eval(`window.setMode('asm')`); await api.sleep(700);
  const r = await api.eval(`(function(){
    var D=window.__dbg; D.loadGeo('vert2'); D.buildGeo();
    var rd=D.spawn('轮档',0);
    var t43=D.T().filter(function(x){return x.key==='F43';})[0];
    D.install(rd,t43);
    var st=D.T().filter(function(x){return x.ownerType==='part'&&x.owner===rd&&x.spec==='M3';})[0];
    var fk=D.spawn('叉子',0);
    D.install(fk,st);
    window.__a=rd; window.__b=fk; D.hideUI(true);
    return {rd:[+rd.group.position.x.toFixed(1),+rd.group.position.y.toFixed(1),+rd.group.position.z.toFixed(1)],
            fk:[+fk.group.position.x.toFixed(1),+fk.group.position.y.toFixed(1),+fk.group.position.z.toFixed(1)]};
  })()`);
  console.log(JSON.stringify(r));
  await api.eval(`window.__dbg.view(180,120,160, -20,35,40)`);
  await api.sleep(400); await api.shot('t12_a.png');
  await api.eval(`window.__dbg.view(-320,90,120, -30,35,55)`);
  await api.sleep(400); await api.shot('t12_b.png');
};

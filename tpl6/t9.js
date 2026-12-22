module.exports = async (api) => {
  await api.sleep(1200);
  await api.eval(`window.setMode('asm')`); await api.sleep(700);
  const r = await api.eval(`(function(){
    var D=window.__dbg; D.loadGeo('vert2'); D.buildGeo();
    var FR=D.FR();
    var rd=D.spawn('轮档',0);
    var t43=D.T().filter(function(x){return x.key==='F43';})[0];
    D.install(rd,t43);
    var st=D.T().filter(function(x){return x.ownerType==='part'&&x.owner===rd;})[0];
    var fk=D.spawn('叉子',0);
    var out=[];
    [[0,0,0],[0,Math.PI,0],[-Math.PI,0,-Math.PI],[Math.PI,0,0]].forEach(function(e){
      out.push({rot:e.map(function(v){return +v.toFixed(2)}),
                bb:D.bb(fk,st,e[0],e[1],e[2],fk.port||{p:[5,-1.03,28.09],axis:0})});
    });
    return {bmin:FR.bmin.map(function(v){return +v.toFixed(1)}),
            bmax:FR.bmax.map(function(v){return +v.toFixed(1)}),
            cy:+((FR.c[1]||0)).toFixed(1),
            seatPos:st.pos.map(function(v){return +v.toFixed(1)}),
            forkC:(fk.c||[]).map(function(v){return +v.toFixed(1)}),
            bb:out};
  })()`);
  console.log(JSON.stringify(r,null,1));
};

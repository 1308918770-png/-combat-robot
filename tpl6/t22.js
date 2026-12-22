module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(800);
  const r = await api.eval(`(function(){
    try{
      var D=window.__dbg;
      D.loadGeo('vert2'); D.buildGeo();
      function pick(key){return D.T().filter(function(x){return x.key===key;})[0];}
      var out={};
      // 左轮档
      var rd=D.spawn('轮档',0); D.install(rd,pick('F43'));
      out.rd=[+rd.rot.x.toFixed(3),+rd.rot.y.toFixed(3),+rd.rot.z.toFixed(3)];
      var seats=D.T().filter(function(t){return t.ownerType==='part'&&t.owner===rd&&t.spec==='M3';});
      out.seatN=seats.length;
      out.seats=seats.map(function(t){return {k:t.key,pos:t.pos.map(function(v){return +v.toFixed(1)}),
        pp:(t.port&&t.port.p||[]).map(function(v){return +v.toFixed(1)})};});
      var fk=D.spawn('叉子',0);
      var st=seats.filter(function(t){return t.key==='E_F43_8';})[0]||seats[0];
      out.pickSeat=st&&st.key;
      D.install(fk,st);
      out.fork={rot:[+fk.rot.x.toFixed(3),+fk.rot.y.toFixed(3),+fk.rot.z.toFixed(3)],
        pos:[+fk.group.position.x.toFixed(1),+fk.group.position.y.toFixed(1),+fk.group.position.z.toFixed(1)],
        seat:fk.target&&fk.target.key, port:fk.port&&fk.port.p};
      window.__fk=fk; window.__rd=rd;
      return out;
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log(JSON.stringify(r,null,1));
  await api.eval(`window.__dbg.hideUI(true)`);
  await api.eval(`window.__dbg.view(220,110,210, 0,30,60)`);
  await api.sleep(400); await api.shot('inst_front.png');
  await api.eval(`window.__dbg.view(-300,80,150, -40,20,80)`);
  await api.sleep(400); await api.shot('inst_left.png');
};

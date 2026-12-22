module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(600);
  const r = await api.eval(`(function(){
    try{
      loadGeo('beater2'); buildGeo();
      var m5=TARGETS.filter(function(t){return t.spec==='M5';});
      var m2=TARGETS.filter(function(t){return t.spec==='M2';});
      m2.sort(function(a,b){return a.pos[0]-b.pos[0];});
      var t=m2[0], p=spawn('叉',0);
      var g0=[p.group.position.x,p.group.position.y,p.group.position.z];
      install(p,t);
      var pw=new THREE.Vector3(p.port.p[0],p.port.p[1],p.port.p[2]).applyMatrix4(matrixOf(p));
      var acc=p.group.position;
      return {seat:t.pos, seatKey:t.key, g0:g0,
        gpos:[+acc.x.toFixed(2),+acc.y.toFixed(2),+acc.z.toFixed(2)],
        port:p.port.p, rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)],
        portWorld:[+(pw.x+acc.x).toFixed(2),+(pw.y+acc.y).toFixed(2),+(pw.z+acc.z).toFixed(2)],
        target:p.target&&p.target.key, turned:!!p.turned};
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log(JSON.stringify(r));
};

module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(700);
  const r = await api.eval(`(function(){
    var D=window.__dbg; D.loadGeo('vert2'); D.buildGeo();
    function pick(k){return D.T().filter(function(x){return x.key===k;})[0];}
    var A=D.spawn('轮档',0); D.install(A,pick('F43'));
    var s8=D.T().filter(function(t){return t.key==='E_F43_8';})[0];
    var fk=D.spawn('叉子',0), pp=D.ports(fk), out=[];
    pp.forEach(function(pt,i){
      var pz=D.auto(fk,s8,pt);
      out.push('port'+i+' x'+pt.p[0]+' pose('+[pz.x,pz.y,pz.z].map(function(v){return (v*180/Math.PI).toFixed(0);}).join(',')+
        ') face'+D.face(pt,s8,pz.x,pz.y,pz.z)+' pro'+D.pro(fk,s8,pz.x,pz.y,pz.z,pt).toFixed(1)+
        ' up'+D.up(pz.x,pz.y,pz.z).toFixed(2));
    });
    D.install(fk,s8);
    out.push('CHOSEN port x'+fk.port.p[0]+' rot('+[fk.rot.x,fk.rot.y,fk.rot.z].map(function(v){return (v*180/Math.PI).toFixed(0);}).join(',')+
      ') pos'+fk.group.position.x.toFixed(1));
    return out;
  })()`);
  console.log(r.join('\n'));
};

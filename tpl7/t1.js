module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(600);
  const r = await api.eval(`(function(){
    try{
      loadGeo('beater2'); buildGeo();
      var m5=TARGETS.filter(function(t){return t.spec==='M5';});
      var m10=TARGETS.filter(function(t){return t.spec==='M10';});
      var m2=TARGETS.filter(function(t){return t.spec==='M2';});
      m2.sort(function(a,b){return a.pos[0]-b.pos[0];});
      var jobs=[
        ['轮子', m5.filter(function(t){return t.pos[0]<0;})[0]],
        ['后轮', m5.filter(function(t){return t.pos[0]>0;})[0]],
        ['叉',   m2[0]],
        ['细叉子', m2[m2.length-1]],
        ['打蛋器', m10[0]]
      ];
      var out=[];
      jobs.forEach(function(j){
        var p=spawn(j[0],0);
        if(!j[1]){out.push({type:j[0],err:'no seat'});return;}
        install(p,j[1]);
        var pw=new THREE.Vector3(p.port.p[0],p.port.p[1],p.port.p[2]).applyMatrix4(matrixOf(p));
        var b=new THREE.Box3().setFromObject(p.group);
        out.push({type:j[0], seat:j[1].key, spec:j[1].spec,
          rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)],
          portErr:+Math.hypot(pw.x-j[1].pos[0],pw.y-j[1].pos[1],pw.z-j[1].pos[2]).toFixed(3),
          good:multiFit(p.port,j[1],p,p.rot.x,p.rot.y,p.rot.z,true),
          box:[+b.min.x.toFixed(1),+b.max.x.toFixed(1),+b.min.y.toFixed(1),+b.max.y.toFixed(1),+b.min.z.toFixed(1),+b.max.z.toFixed(1)]});
      });
      var FR=PARTS['车架'];
      return {y0:Y0, frameBox:[FR.bmin,FR.bmax], c:FR.c, pieces:out,
              nTargets:TARGETS.length,
              targets:TARGETS.map(function(t){return t.spec+' '+t.key+' x'+t.pos[0].toFixed(1)+' y'+t.pos[1].toFixed(1)+' z'+t.pos[2].toFixed(1)+' out'+t.out;})};
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log(JSON.stringify(r, null, 1));
  await api.eval(`(function(){camYaw=Math.PI*0.78;camPitch=0.30;camDragT=9;})()`);
  await api.sleep(900);
  await api.shot('b1_iso.png');
  await api.eval(`(function(){camYaw=Math.PI;camPitch=0.02;camDragT=9;})()`);
  await api.sleep(900);
  await api.shot('b1_side.png');
};

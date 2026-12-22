module.exports = async (api) => {
  await api.sleep(1200);
  await api.eval(`window.setMode('asm')`);
  await api.sleep(800);
  const r = await api.eval(`(function(){
    var D=window.__dbg; D.loadGeo('vert2'); D.buildGeo();
    function run(rx,ry,rz){
      var p=D.spawn('轮档',0);
      p.turned=true; p.rot.x=rx; p.rot.y=ry; p.rot.z=rz;
      p.group.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx,ry,rz,'XYZ')));
      var t=D.T().filter(function(x){return x.key==='F43';})[0];
      var before=[rx,ry,rz];
      D.install(p,t);
      return {before:before.map(function(v){return +v.toFixed(3)}),
              after:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)],
              port:[+p.port.p[0].toFixed(1),+p.port.p[1].toFixed(1),+p.port.p[2].toFixed(1)],
              gpos:[+p.group.position.x.toFixed(1),+p.group.position.y.toFixed(1),+p.group.position.z.toFixed(1)]};
    }
    return {p0:run(0,0,0), p1:run(0.35,0,0), p2:run(-0.877,0,0)};
  })()`);
  console.log(JSON.stringify(r,null,1));
};

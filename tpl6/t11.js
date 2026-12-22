module.exports = async (api) => {
  await api.sleep(1200);
  await api.eval(`window.setMode('asm')`); await api.sleep(700);
  const r = await api.eval(`(function(){
    var D=window.__dbg; D.loadGeo('vert2'); D.buildGeo();
    var p=D.spawn('轮档',0), t=D.T().filter(function(x){return x.key==='F43';})[0];
    var specs=D.specs('轮档'), ps=D.ports(p).filter(function(q){return specs.indexOf(q.spec)>=0;});
    var out=[];
    [0,1,2,3].forEach(function(xi){[0,1,2,3].forEach(function(yi){[0,1,2,3].forEach(function(zi){
      var rx=xi*Math.PI/2,ry=yi*Math.PI/2,rz=zi*Math.PI/2;
      var M=new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(rx,ry,rz,'XYZ'));
      // 只保留孔轴与座轴平行的姿态
      var ax=new THREE.Vector3(0,0,1).transformDirection(M);  // 该件孔 axis=2
      if(Math.abs(ax.dot(new THREE.Vector3(0,0,1)))<0.9) return;
      var ys=ps.map(function(q){
        var d=new THREE.Vector3(q.p[0],q.p[1],q.p[2]).applyMatrix4(M);
        return d.y;
      });
      var mn=Math.min.apply(null,ys), mx=Math.max.apply(null,ys);
      out.push({rot:[xi*90,yi*90,zi*90], minY:+mn.toFixed(1), maxY:+mx.toFixed(1)});
    });});});
    out.sort(function(a,b){return b.minY-a.minY;});
    return out.slice(0,10);
  })()`);
  console.log(JSON.stringify(r));
};

module.exports = async (api) => {
  await api.sleep(1200);
  await api.eval(`window.setMode('asm')`);
  await api.sleep(900);
  const r = await api.eval(`(function(){
    try{
      var D=window.__dbg;
      D.loadGeo('vert2'); D.buildGeo();
      var p=D.spawn('轮档',0);
      var t=D.T().filter(function(x){return x.key==='F43';})[0];
      D.install(p,t);
      window.__p=p; window.__t=t; D.hideUI(true);
      return {rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)],
              gpos:[+p.group.position.x.toFixed(1),+p.group.position.y.toFixed(1),+p.group.position.z.toFixed(1)]};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log('A', JSON.stringify(r));
  if (r && !r.err) {
    const [gx,gy,gz]=r.gpos;
    await api.eval(`window.__dbg.view(${gx-300},${gy+50},${gz+40},${gx},${gy},${gz})`);
    await api.sleep(350); await api.shot('A_assemble.png');
    // 绕孔轴转 180°，得到"另一面"
    await api.eval(`(function(){
      var p=window.__p, ax=new THREE.Vector3(p.port.axv[0],p.port.axv[1],p.port.axv[2]).normalize();
      var q0=new THREE.Quaternion().setFromEuler(new THREE.Euler(p.rot.x,p.rot.y,p.rot.z,'XYZ'));
      var q1=new THREE.Quaternion().setFromAxisAngle(ax,Math.PI).multiply(q0);
      var e=new THREE.Euler().setFromQuaternion(q1,'XYZ');
      p.rot.x=e.x;p.rot.y=e.y;p.rot.z=e.z;
      p.group.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(e.x,e.y,e.z,'XYZ')));
      var port=p.port, M=new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(e.x,e.y,e.z,'XYZ'));
      var pc=new THREE.Vector3(port.p[0],port.p[1],port.p[2]).applyMatrix4(M);
      p.group.position.set(window.__t.pos[0]-pc.x, window.__t.pos[1]-pc.y, window.__t.pos[2]-pc.z);
      window.__B={rot:[+e.x.toFixed(3),+e.y.toFixed(3),+e.z.toFixed(3)],
                  gpos:[+p.group.position.x.toFixed(1),+p.group.position.y.toFixed(1),+p.group.position.z.toFixed(1)]};
    })()`);
    const b = await api.eval(`window.__B`);
    console.log('B', JSON.stringify(b));
    const [bx,by,bz]=b.gpos;
    await api.eval(`window.__dbg.view(${bx-300},${by+50},${bz+40},${bx},${by},${bz})`);
    await api.sleep(350); await api.shot('B_flip.png');
  }
};

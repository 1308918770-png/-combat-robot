module.exports = async (api) => {
  await api.sleep(1600);
  await api.eval(`window.setMode('asm')`); await api.sleep(600);
  const r = await api.eval(`(function(){
    try{
      var tp=tplOf('2w-beater');
      pieces.slice().forEach(function(p){removePiece(p);}); curId=null;
      newCar(tp);
      pieces.slice().forEach(function(p){removePiece(p);});
      ORDER.forEach(function(n){counts[n]=0;});
      var m5=TARGETS.filter(function(t){return t.spec==='M5';});
      var m10=TARGETS.filter(function(t){return t.spec==='M10';});
      var m2=TARGETS.filter(function(t){return t.spec==='M2';});
      m2.sort(function(a,b){return a.pos[0]-b.pos[0];});
      var jobs=[['轮子',m5.filter(function(t){return t.pos[0]<0;})[0]],
                ['后轮',m5.filter(function(t){return t.pos[0]>0;})[0]],
                ['叉',m2[2]],['细叉子',m2[3]],['打蛋器',m10[0]]];
      var out=[];
      jobs.forEach(function(j){
        var p=spawn(j[0],0); install(p,j[1]);
        var pw=new THREE.Vector3(p.port.p[0],p.port.p[1],p.port.p[2]).applyMatrix4(matrixOf(p)).add(p.group.position);
        var b=new THREE.Box3().setFromObject(p.group);
        out.push({type:j[0],seat:j[1].key,rot:[+p.rot.x.toFixed(2),+p.rot.y.toFixed(2),+p.rot.z.toFixed(2)],
          err:+Math.hypot(pw.x-j[1].pos[0],pw.y-j[1].pos[1],pw.z-j[1].pos[2]).toFixed(3),
          good:multiFit(p.port,j[1],p,p.rot.x,p.rot.y,p.rot.z,true),
          ymin:+b.min.y.toFixed(2),y:+(j[1].pos[1]).toFixed(2),
          z:[+b.min.z.toFixed(1),+b.max.z.toFixed(1)]});
      });
      var q=spawn('双刀',0);
      var occ=seatOpenFor(m10[0],q);
      removePiece(q);
      var FR=PARTS['车架'], fw=new THREE.Box3(new THREE.Vector3(FR.bmin[0],FR.bmin[1]+Y0,FR.bmin[2]),
        new THREE.Vector3(FR.bmax[0],FR.bmax[1]+Y0,FR.bmax[2]));
      return {tpl:activeTpl,y0:Y0,frame:[+fw.min.y.toFixed(2),+fw.max.y.toFixed(2),
        +fw.min.z.toFixed(1),+fw.max.z.toFixed(1)],pieces:out,
        weaponBlocked:!occ, name:carNameInput.value,
        hud:document.getElementById('tplName').textContent};
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log(JSON.stringify(r, null, 1));
  await api.eval(`(function(){camYaw=Math.PI*0.78;camPitch=0.30;camDragT=9;})()`);
  await api.sleep(900);
  await api.shot('b2_iso.png');
  await api.eval(`(function(){camYaw=Math.PI*0.5;camPitch=0.06;camDragT=9;})()`);
  await api.sleep(900);
  await api.shot('b2_side.png');
};

// 翻车后逐帧看：臂尖在哪、转了多少、车翻到哪
module.exports = async (api) => {
  await api.sleep(1700);
  await api.eval(`window.setMode('asm')`); await api.sleep(400);
  await api.eval(`(function(){var c=window.__T.builtin().filter(function(x){return x.tpl==='4w-vert2';})[0];
    loadGeo('vert2');buildGeo();restoreCar(JSON.parse(JSON.stringify(c.entries)));return 1;})()`);
  await api.sleep(500);
  await api.eval(`window.setMode('arena')`); await api.sleep(1800);
  await api.eval(`(function(){var A=window.__T.arena();A.setFollow(true);A.setZoom(0.4);})()`);

  const snap = async (tag) => {
    const r = await api.eval(`(function(){
      var c=window.__T.arena().list[0];
      var bt=c.body.translation();
      var up=new THREE.Vector3(0,1,0).applyQuaternion(c.group.quaternion);
      // 臂最远顶点（零件局部顶点 → 世界；刚体原点在销轴孔，车体组坐标）
      var R=c.resetArm, far=-1, fd=0, i, n=R.pts.length/3;
      var q=new THREE.Quaternion(R.q0.x,R.q0.y,R.q0.z,R.q0.w);
      var pt=new THREE.Vector3();
      var bestY=1e9, bestP=null;
      for(i=0;i<n;i++){
        pt.set(R.pts[i*3],R.pts[i*3+1],R.pts[i*3+2]).applyQuaternion(q).add(new THREE.Vector3(R.pos0.x,R.pos0.y,R.pos0.z));
        // 车体局部 → 世界（用臂刚体姿态：原点在销轴，含整旋转）
        var rq=c.resetBody.rotation(), rt=c.resetBody.translation();
        var w=pt.clone().sub(new THREE.Vector3(c.resetP0.p.x,c.resetP0.p.y,c.resetP0.p.z)).multiplyScalar(1);
        // 简化：用当前车体的世界变换
        w.copy(pt).sub(new THREE.Vector3(c.group.position.x,c.group.position.y-c.pivotH,c.group.position.z)).applyQuaternion(c.group.quaternion).add(new THREE.Vector3(bt.x,bt.y,bt.z));
        if(w.y<bestY){bestY=w.y;bestP=[+w.x.toFixed(1),+w.y.toFixed(1),+w.z.toFixed(1)];}
      }
      return {upY:+up.y.toFixed(2), ang:+(c.resetAng||0).toFixed(2), tau:+(c.resetT||0).toFixed(2),
              carY:+bt.y.toFixed(2), armLowY:+bestY.toFixed(2), armLow:bestP};
    })()`);
    console.log(tag, JSON.stringify(r));
    return r;
  };

  // 自然翻倒：绕世界 X 给角速度 + 抬高，让它自己翻过去扣在地上
  await api.eval(`(function(){
    var c=window.__T.arena().list[0];
    var t=c.body.translation();
    c.body.setTranslation({x:t.x,y:t.y+0.12,z:t.z},true);
    c.body.setAngvel({x:9.0,y:0,z:0},true);
    return 1;
  })()`);
  for (let i = 0; i < 12; i++) { await api.sleep(200); await snap('fall' + i); }
  await api.shot('q5_down.png');

  await snap('ready');
  await api.eval(`(function(){var b=document.getElementById('aSwing');
    b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true}));
    setTimeout(function(){b.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,cancelable:true}));},60);return 1;})()`);
  for (let i = 0; i < 22; i++) { await api.sleep(150); await snap('r' + i); }
  await api.shot('q5_reset.png');
};

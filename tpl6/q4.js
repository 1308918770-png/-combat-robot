// 诊断：复位器伸出时，臂刚体到底动没动
module.exports = async (api) => {
  await api.sleep(1700);
  await api.eval(`window.setMode('asm')`); await api.sleep(400);
  await api.eval(`(function(){var c=window.__T.builtin().filter(function(x){return x.tpl==='4w-vert2';})[0];
    loadGeo('vert2');buildGeo();restoreCar(JSON.parse(JSON.stringify(c.entries)));return 1;})()`);
  await api.sleep(500);
  await api.eval(`window.setMode('arena')`); await api.sleep(1800);
  await api.eval(`(function(){var A=window.__T.arena();A.setFollow(true);A.setZoom(0.45);})()`);

  const snap = async (tag) => {
    const r = await api.eval(`(function(){
      var c=window.__T.arena().list[0];
      var bt=c.body.translation(), rt=c.body.rotation(), ra=c.resetBody.translation(), rq=c.resetBody.rotation();
      var axL=c.resetAx, ar=c.body.rotation();
      function rot(vec,q){var v=new THREE.Vector3(vec.x,vec.y,vec.z).applyQuaternion(new THREE.Quaternion(q.x,q.y,q.z,q.w));return [+v.x.toFixed(3),+v.y.toFixed(3),+v.z.toFixed(3)];}
      return {car:[+bt.x.toFixed(2),+bt.y.toFixed(2),+bt.z.toFixed(2)],
              arm:[+ra.x.toFixed(2),+ra.y.toFixed(2),+ra.z.toFixed(2)],
              axL:[+axL.x.toFixed(3),+axL.y.toFixed(3),+axL.z.toFixed(3)],
              axW:rot(axL,ar), ang:+(c.resetAng||0).toFixed(3), sign:c.resetSign,
              tgt:c.resetTgt, tau:+(c.resetT||0).toFixed(2),
              armW:[+rq.x.toFixed(3),+rq.y.toFixed(3),+rq.z.toFixed(3),+rq.w.toFixed(3)]};
    })()`);
    console.log(tag, JSON.stringify(r));
    return r;
  };
  await snap('idle');
  // 不倒车，先看臂能不能自由转（车正立时臂在空中）
  await api.eval(`(function(){window.__T.arena().list[0].resetTgt=1;return 1;})()`);
  for (let i = 0; i < 8; i++) { await api.sleep(250); await snap('air' + i); }
  await api.shot('q4_air.png');
  // 收回
  await api.eval(`(function(){window.__T.arena().list[0].resetTgt=0;return 1;})()`);
  for (let i = 0; i < 6; i++) { await api.sleep(250); await snap('back' + i); }
};

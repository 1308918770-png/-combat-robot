module.exports = async (api) => {
  await api.sleep(1600);
  await api.eval(`window.setMode('arena')`); await api.sleep(1800);
  await api.eval(`(function(){var A=window.__T.arena();A.setFollow(true);A.setZoom(0.5);})()`);
  const st = async (tag) => {
    const s = await api.eval(`(function(){
      var c=window.__T.arena().list[0];
      var up=new THREE.Vector3(0,1,0).applyQuaternion(c.group.quaternion);
      var bt=c.body.translation();
      return {upY:+up.y.toFixed(2), ang:+(c.resetAng||0).toFixed(2), tau:+(c.resetT||0).toFixed(2),
              tgt:c.resetTgt, y:+bt.y.toFixed(3)};
    })()`);
    if (tag) console.log(tag, JSON.stringify(s));
    return s;
  };
  // 自然侧翻
  await api.eval(`(function(){var c=window.__T.arena().list[0];var t=c.body.translation();
    c.body.applyImpulseAtPoint({x:1.6,y:0,z:0},{x:t.x,y:t.y+0.10,z:t.z},true);return 1;})()`);
  let last=null;
  for (let i=0;i<36;i++){await api.sleep(150);last=await st(i%9===0?'roll'+i:null);}
  console.log('settled', JSON.stringify(last));
  await api.shot('q12_down.png');

  const box = await api.eval(`(function(){var r=document.getElementById('aSwing').getBoundingClientRect();
    return {x:r.left+r.width/2,y:r.top+r.height/2};})()`);
  await api.send('Input.dispatchMouseEvent', { type: 'mousePressed', x: box.x, y: box.y, button: 'left', clickCount: 1 });
  await api.sleep(120);
  await st('press');
  await api.send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: box.x, y: box.y, button: 'left', clickCount: 1 });
  for (let i=0;i<26;i++){await api.sleep(200);last=await st(i%6===0?'r'+i:null);}
  console.log('after', JSON.stringify(last));
  await api.shot('q12_after.png');
};

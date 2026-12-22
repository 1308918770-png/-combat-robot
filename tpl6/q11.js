module.exports = async (api) => {
  await api.sleep(1600);
  await api.eval(`window.setMode('arena')`); await api.sleep(1800);
  await api.eval(`(function(){var A=window.__T.arena();A.setFollow(true);A.setZoom(0.5);})()`);
  const st = async (tag) => {
    const s = await api.eval(`(function(){
      var c=window.__T.arena().list[0];
      var up=new THREE.Vector3(0,1,0).applyQuaternion(c.group.quaternion);
      return {upY:+up.y.toFixed(2), ang:(c.resetAng===undefined?null:+c.resetAng.toFixed(2)),
              tau:(c.resetT===undefined?null:+c.resetT.toFixed(2)),
              tgt:(c.resetTgt===undefined?'undef':c.resetTgt), sign:c.resetSign};
    })()`);
    if (tag) console.log(tag, JSON.stringify(s));
    return s;
  };
  await st('idle');
  // 车正立按 F：臂应该转出去（ang → 2.45）
  await api.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'f', code: 'KeyF', windowsVirtualKeyCode: 70 });
  await api.sleep(700);
  await st('F1');
  await api.send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'f', code: 'KeyF', windowsVirtualKeyCode: 70 });
  await api.sleep(500);
  await st('F2');
  // 收回
  await api.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'f', code: 'KeyF', windowsVirtualKeyCode: 70 });
  await api.sleep(600);
  await api.send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'f', code: 'KeyF', windowsVirtualKeyCode: 70 });
  await api.sleep(600);
  await st('F3');
  await api.shot('q11_arm.png');
};

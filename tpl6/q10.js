module.exports = async (api) => {
  await api.sleep(1600);
  await api.eval(`window.setMode('arena')`); await api.sleep(1800);
  const A = await api.eval(`(function(){
    var A=window.__T.arena();
    return {listN:(A.list||[]).length, spectate:(A.spectate===undefined?'undef':A.spectate),
            hasReset:!!(A.list&&A.list[0]&&A.list[0].resetBody),
            hasArm:!!(A.list&&A.list[0]&&A.list[0].armBody),
            tgt:A.list&&A.list[0]?A.list[0].resetTgt:null,
            keys:Object.keys(A).filter(function(k){return /spect|player|list|cars|input/i.test(k);})};
  })()`);
  console.log('A', JSON.stringify(A));

  // 装个一次性监听，确认事件真的到了按钮上
  await api.eval(`(function(){window.__hit=0;var b=document.getElementById('aSwing');
    b.addEventListener('pointerdown',function(){window.__hit++;});return 1;})()`);
  // 真实鼠标按下（CDP Input）
  const box = await api.eval(`(function(){var r=document.getElementById('aSwing').getBoundingClientRect();
    return {x:r.left+r.width/2,y:r.top+r.height/2};})()`);
  console.log('btnbox', JSON.stringify(box));
  await api.send('Input.dispatchMouseEvent', { type: 'mousePressed', x: box.x, y: box.y, button: 'left', clickCount: 1 });
  await api.sleep(200);
  console.log('after press', JSON.stringify(await api.eval(`(function(){
    var A=window.__T.arena(); return {hit:window.__hit, tgt:A.list[0].resetTgt, s:A.spectate};})()`)));
  await api.send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: box.x, y: box.y, button: 'left', clickCount: 1 });
  await api.sleep(300);
  console.log('after release', JSON.stringify(await api.eval(`(function(){
    var A=window.__T.arena(); return {hit:window.__hit, tgt:A.list[0].resetTgt};})()`)));
  await api.shot('q9.png');
};

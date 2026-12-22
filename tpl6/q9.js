module.exports = async (api) => {
  await api.sleep(1700);
  const a = await api.eval(`(function(){
    var P=me();
    return {mode:mode, n:cars.length, player:player, hasP:!!P,
            arm:!!(P&&P.armBody), reset:!!(P&&P.resetBody), spectate:spectate,
            K:[K.f,K.b,K.l,K.r,K.h,K.g], tgt:P?P.resetTgt:null};
  })()`);
  console.log('state1', JSON.stringify(a));
  await api.eval(`(function(){window.setMode('arena');return 1;})()`);
  await api.sleep(2000);
  const b = await api.eval(`(function(){
    var P=me();
    return {mode:mode, n:cars.length, player:player, hasP:!!P,
            arm:!!(P&&P.armBody), reset:!!(P&&P.resetBody), spectate:spectate,
            K:[K.f,K.b,K.l,K.r,K.h,K.g], tgt:P?P.resetTgt:null,
            btn:!!document.getElementById('aSwing')};
  })()`);
  console.log('state2', JSON.stringify(b));
  // 派发按钮事件并逐帧读 K
  await api.eval(`(function(){
    var btn=document.getElementById('aSwing');
    btn.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true,pointerId:1,isPrimary:true}));
    return 1;
  })()`);
  for (let i = 0; i < 5; i++) {
    await api.sleep(80);
    console.log('k' + i, JSON.stringify(await api.eval(`(function(){
      var P=me(); return {Kg:K.g,Kh:K.h,tgt:P?P.resetTgt:null,latch:P?P._gLatch:null,spectate:spectate};
    })()`)));
  }
  await api.eval(`(function(){document.getElementById('aSwing').dispatchEvent(new PointerEvent('pointerup',{bubbles:true,cancelable:true,pointerId:1,isPrimary:true}));return 1;})()`);
  await api.sleep(300);
  console.log('after', JSON.stringify(await api.eval(`(function(){var P=me();return {Kg:K.g,tgt:P?P.resetTgt:null,latch:P?P._gLatch:null};})()`)));
};

module.exports = async (api) => {
  await api.sleep(1600);
  await api.eval(`window.setMode('asm')`); await api.sleep(500);
  const asm = await api.eval(`(function(){
    try{
      pieces.slice().forEach(function(p){removePiece(p);}); curId=null;
      newCar(tplOf('2w-beater'));
      pieces.slice().forEach(function(p){removePiece(p);});
      ORDER.forEach(function(n){counts[n]=0;});
      var m5=TARGETS.filter(function(t){return t.spec==='M5';});
      var m10=TARGETS.filter(function(t){return t.spec==='M10';});
      var m2=TARGETS.filter(function(t){return t.spec==='M2';});
      m2.sort(function(a,b){return a.pos[0]-b.pos[0];});
      [['轮子',m5.filter(function(t){return t.pos[0]<0;})[0]],
       ['后轮',m5.filter(function(t){return t.pos[0]>0;})[0]],
       ['叉',m2[2]],['细叉子',m2[3]],['打蛋器',m10[0]]].forEach(function(j){
        var p=spawn(j[0],0); install(p,j[1]); counts[j[0]]++;
      });
      refreshHUD();
      var e=serializeCar();
      return {n:e.length, entries:e};
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log('ASM', JSON.stringify(asm).slice(0, 400));
  const en = await api.eval(`(function(){try{var r=Arena.enterBench(1);return {ok:!!r};}catch(e){return {err:String(e&&e.stack||e)};}})()`);
  console.log('ENTER', JSON.stringify(en));
  await api.sleep(2500);
  await api.eval(`(function(){try{Arena.toggleDebugText();}catch(e){}})()`);
  await api.sleep(600);
  await api.shot('b3_arena.png');
  const g = await api.eval(`(function(){try{return Arena.groundImp;}catch(e){return String(e);}})()`);
  console.log('GROUND', JSON.stringify(g));
  await api.eval(`Arena.setThr(1)`);
  await api.sleep(1600);
  await api.shot('b3_drive.png');
  const g2 = await api.eval(`(function(){try{return Arena.groundImp;}catch(e){return String(e);}})()`);
  console.log('GROUND2', JSON.stringify(g2));
  await api.eval(`Arena.setThr(0)`);
};

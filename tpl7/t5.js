module.exports = async (api) => {
  await api.sleep(1600);
  await api.eval(`window.setMode('asm')`); await api.sleep(500);
  const r = await api.eval(`(function(){
    try{
      pieces.slice().forEach(function(p){removePiece(p);});curId=null;
      newCar(tplOf('4w-vert2'));
      pieces.slice().forEach(function(p){removePiece(p);});
      var c=BUILTIN_CARS[0];
      restoreCar(JSON.parse(JSON.stringify(c.entries)));
      return {name:c.name, n:c.entries.length, geo:curGeo};
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log('CTRL', JSON.stringify(r));
  console.log('ENTER', JSON.stringify(await api.eval(`(function(){try{return {ok:!!Arena.enterBench(1)};}catch(e){return {err:String(e)};}})()`)));
  await api.sleep(2500);
  await api.shot('v0_before.png');
  const g1 = await api.eval(`(function(){try{return Arena.groundImp;}catch(e){return String(e);}})()`);
  console.log('G1', JSON.stringify(g1));
  await api.eval(`Arena.setThr(1)`);
  await api.sleep(1800);
  await api.eval(`Arena.setThr(0)`);
  await api.sleep(600);
  await api.shot('v0_after.png');
  const g2 = await api.eval(`(function(){try{return Arena.groundImp;}catch(e){return String(e);}})()`);
  console.log('G2', JSON.stringify(g2));
};

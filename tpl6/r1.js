module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(600);
  const r = await api.eval(`(function(){
    try{
      var T=window.__T;
      T.loadGeo('vert2'); T.buildGeo();
      var cars=T.builtin(), v=null;
      for(var i=0;i<cars.length;i++) if(cars[i].tpl==='4w-vert2') v=cars[i];
      T.restoreCar(JSON.parse(JSON.stringify(v.entries)));
      var A=T.arena();
      A.enterBench(1);
      var c=A.list[0];
      return {hasReset:!!c.resetBody, ang:+(c.resetAng||0).toFixed(3), sign:c.resetSign,
              mass:+(c.resetMass||0).toFixed(4), I:+(c.resetI||0).toFixed(7),
              hole:c.resetHole?[+c.resetHole.x.toFixed(1),+c.resetHole.y.toFixed(1),+c.resetHole.z.toFixed(1)]:null,
              ax:c.resetAx?[+c.resetAx.x.toFixed(2),+c.resetAx.y.toFixed(2),+c.resetAx.z.toFixed(2)]:null,
              tgt:c.resetTgt};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log(JSON.stringify(r));
  await api.sleep(1200);
  await api.shot('r1_enter.png');
};

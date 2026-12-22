module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(700);
  await api.eval(`(function(){
    var D=window.__dbg; D.loadGeo('vert2'); D.buildGeo();
    function pick(k){return D.T().filter(function(x){return x.key===k;})[0];}
    function seats(o){return D.T().filter(function(t){return t.ownerType==='part'&&t.owner===o&&t.spec==='M3';});}
    var A=D.spawn('轮档',0); D.install(A,pick('F43'));
    var B=D.spawn('轮档2',0); D.install(B,pick('F47'));
    var f1=D.spawn('叉子',0); D.install(f1,seats(A).filter(function(t){return /_8$/.test(t.key);})[0]);
    var f2=D.spawn('叉子',0); D.install(f2,seats(B).filter(function(t){return /_9$/.test(t.key);})[0]);
    var wm=D.spawn('武器模块',0); D.install(wm,pick('F1'));
    return 1;
  })()`);
  const r = await api.eval(`(function(){ var A=window.__dbg.arena(); A.enterBench(1); A.setCam(230); return A.list.length; })()`);
  console.log('cars', r);
  await api.sleep(1800); await api.shot('arena_close.png');
  await api.eval(`window.__dbg.arena().setCam(140)`);
  await api.sleep(700); await api.shot('arena_close2.png');
};

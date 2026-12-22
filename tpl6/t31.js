module.exports = async (api) => {
  await api.sleep(1800);
  const a = await api.eval(`(function(){ try{ window.setMode('asm'); return document.getElementById('hud')?'asm-ok':'no-hud'; }catch(e){return 'ERR '+e} })()`);
  console.log('asm:', a);
  await api.sleep(600); await api.shot('smoke_asm.png');
  const b = await api.eval(`(function(){ try{ window.setMode('arena'); return document.body.className; }catch(e){return 'ERR '+e} })()`);
  console.log('arena:', b);
  await api.sleep(900); await api.shot('smoke_arena.png');
  const c = await api.eval(`(function(){ try{ window.setMode('home'); return 'home-ok'; }catch(e){return 'ERR '+e} })()`);
  console.log('home:', c);
};

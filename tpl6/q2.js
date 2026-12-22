module.exports = async (api) => {
  await api.sleep(1800);
  const r = await api.eval(`(function(){
    var out={cur:localStorage.getItem('garage_cur'), curId:(typeof curId!=='undefined'?curId:null),
      name:(document.getElementById('carName')||{}).value, tpl:(typeof activeTpl!=='undefined'?activeTpl:null),
      pieces:pieces.length, installed:pieces.filter(function(p){return !!p.target;}).length};
    try{ out.live=serializeCar(); }catch(e){ out.err=String(e); }
    return out;
  })()`);
  console.log('cur', r.cur, 'curId', r.curId, 'name', r.name, 'tpl', r.tpl, 'pieces', r.pieces, 'installed', r.installed);
  if (r.live) console.log(JSON.stringify(r.live));
  if (r.err) console.log('ERR', r.err);
  await api.shot('cur_state.png');
};

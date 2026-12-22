module.exports = async (api) => {
  await api.sleep(2200);
  const r = await api.eval(`(function(){
    var g=JSON.parse(localStorage.getItem('garage_v1')||'{}');
    var vd2=(g.cars||[]).filter(function(c){return c.tpl==='4w-vert2';});
    var out=vd2.map(function(c){
      var ears=c.entries.filter(function(e){return e.type==='耳朵';}).map(function(e){return e.rot.map(function(x){return +x.toFixed(2);});});
      var forks=c.entries.filter(function(e){return e.type==='叉子';}).map(function(e){return [e.key,e.port&&e.port.p?+e.port.p[0]:null];});
      return {id:c.id,name:c.name,n:c.entries.length,upd:c.updated,ears:ears,forks:forks};
    });
    return {cur:localStorage.getItem('garage_cur'), cars:out,
            mig:localStorage.getItem('wbBuiltinV6'),
            loaded:(document.getElementById('carName')||{}).value,
            pieces:pieces.length, installed:pieces.filter(function(p){return !!p.target;}).length};
  })()`);
  console.log(JSON.stringify(r, null, 1));
  await api.shot('q13_default.png');
};

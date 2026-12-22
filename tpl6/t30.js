module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(700);
  const r = await api.eval(`(function(){
    try{
      var D=window.__dbg, out=[];
      var cars=D.builtin();
      var geos={};
      cars.forEach(function(c){
        if(!c.geo){ /* 内置车没有 geo 字段：按 tpl 找 */
          var tp=null; for(var i=0;i<TEMPLATES.length;i++) if(TEMPLATES[i].id===c.tpl) tp=TEMPLATES[i];
          c.geo=tp&&tp.geo;
        }
      });
      cars.forEach(function(c){
        var tp=null; for(var i=0;i<TEMPLATES.length;i++) if(TEMPLATES[i].id===c.tpl) tp=TEMPLATES[i];
        var geo=tp?tp.geo:'v2';
        D.loadGeo(geo); D.buildGeo();
        D.restoreCar(JSON.parse(JSON.stringify(c.entries)));
        var ent=c.entries.length, got=D.serializeCar().filter(function(o){return o.key;}).length;
        var lost=[]; c.entries.forEach(function(e){ if(!e.key)return;
          var p=D.pieces().filter(function(q){return q.target&&q.target.key===e.key;});
          if(!p.length)lost.push(e.type+':'+e.key);
        });
        out.push(c.name+' ['+geo+'] entries '+ent+' 落位 '+got+(lost.length?(' 缺 '+lost.join(',')):''));
      });
      return out;
    }catch(e){return ['ERR '+String(e&&e.stack||e)]}
  })()`);
  console.log(r.join('\n'));
};

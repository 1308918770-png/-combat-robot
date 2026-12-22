module.exports = async (api) => {
  const r = await api.eval(`(function(){
    try{
      loadGeo('vert2'); buildGeo();
      function one(type,key){
        var p=spawn(type,0);
        var t=TARGETS.filter(function(x){return x.key===key;})[0];
        if(!t) return {type:type,key:key,err:'no target'};
        install(p,t);
        return {type:type,key:key,
          rot:[+p.rot.x.toFixed(4),+p.rot.y.toFixed(4),+p.rot.z.toFixed(4)],
          port:[+p.port.p[0].toFixed(2),+p.port.p[1].toFixed(2),+p.port.p[2].toFixed(2)],
          seat:p.target&&p.target.key,
          gpos:[+p.group.position.x.toFixed(2),+p.group.position.y.toFixed(2),+p.group.position.z.toFixed(2)]};
      }
      return {a:one('轮档','F43'), b:one('轮档2','F47')};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log(JSON.stringify(r,null,1));
  await api.sleep(200);
  await api.shot('t1.png');
};

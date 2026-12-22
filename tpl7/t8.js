module.exports = async (api) => {
  await api.sleep(2000);
  const r = await api.eval(`(function(){
    try{
      var mig={}; ['wbBuiltinV4','wbBuiltinV5','wbBuiltinV6','wbBuiltinV7'].forEach(function(k){mig[k]=!!localStorage.getItem(k);});
      var list=garage.cars.map(function(c){return c.name+'|'+c.tpl+'|'+(c.entries||[]).length;});
      var nb=garage.cars.filter(function(c){return c.tpl==='2w-beater';});
      var det=nb.map(function(c){
        return {name:c.name,n:(c.entries||[]).length,
          installed:(c.entries||[]).filter(function(e){return e.key;}).length};
      });
      return {mig:mig, n:garage.cars.length, list:list, beater2:det};
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log(JSON.stringify(r, null, 1));
};

module.exports = async (api) => {
  await api.sleep(1800);
  const r = await api.eval(`(function(){
    try{
      var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];
      openCar(car.id,'asm');
      var out=[];
      pieces.forEach(function(p){
        if(!p.target)return;
        var b=new THREE.Box3().setFromObject(p.group);
        out.push({t:p.type,key:p.target.key,
          x:[+b.min.x.toFixed(1),+b.max.x.toFixed(1)],
          y:[+b.min.y.toFixed(1),+b.max.y.toFixed(1)],
          z:[+b.min.z.toFixed(1),+b.max.z.toFixed(1)],
          w:+(b.max.x-b.min.x).toFixed(1)});
      });
      return {name:car.name,n:out.length,loose:pieces.filter(function(p){return !p.target;}).length,items:out};
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log(JSON.stringify(r, null, 0));
};

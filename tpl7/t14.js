module.exports = async (api) => {
  await api.sleep(1800);
  const r = await api.eval(`(function(){
    try{
      var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];
      openCar(car.id,'asm');
      var p=pieces.filter(function(q){return q.target&&q.type==='后轮'&&q.target.key==='F28';})[0];
      var out={rot:[p.rot.x,p.rot.y,p.rot.z],children:[]};
      p.group.traverse(function(o){
        if(o.isMesh){
          var b=new THREE.Box3().setFromObject(o);
          out.children.push({n:o.name||'(mesh)',vis:o.visible,
            min:[+b.min.x.toFixed(1),+b.min.y.toFixed(1),+b.min.z.toFixed(1)],
            max:[+b.max.x.toFixed(1),+b.max.y.toFixed(1),+b.max.z.toFixed(1)]});
        }
      });
      out.grpPos=[+p.group.position.x.toFixed(1),+p.group.position.y.toFixed(1),+p.group.position.z.toFixed(1)];
      return out;
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log(JSON.stringify(r,null,1));
};

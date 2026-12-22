// 对比车库两台 vd2：渲染 + 数值（叉子位置/轮档铰链座相对关系）
const fs = require('fs');
const path = require('path');
const dump = JSON.parse(fs.readFileSync(path.resolve('_garage_dump.json'), 'utf8'));
const cars = dump.cars.filter(c => c.tpl === '4w-vert2');

module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(700);
  await api.eval(`(function(){try{loadGeo('vert2');buildGeo();}catch(e){return String(e);}return 1;})()`);
  await api.sleep(400);

  for (let i = 0; i < cars.length; i++) {
    const c = cars[i];
    const r = await api.eval(`(function(){
      var c=${JSON.stringify({ id: c.id, name: c.name, entries: c.entries })};
      try{
        restoreCar(JSON.parse(JSON.stringify(c.entries)));
        camYaw=0; camPitch=0.10; camZoom=0.85; camDragT=9;
        return {name:c.name, n:c.entries.length};
      }catch(e){return {err:String(e&&e.stack||e)};}
    })()`);
    console.log('car', i, JSON.stringify(r));
    await api.sleep(1100);
    await api.shot('q' + i + '_front.png');
    await api.eval(`(function(){camYaw=Math.PI*0.72;camPitch=0.42;camDragT=9;})()`);
    await api.sleep(900);
    await api.shot('q' + i + '_iso.png');

    const geo = await api.eval(`(function(){
      var out=[];
      pieces.forEach(function(p){
        if(!p.target)return;
        var b=new THREE.Box3().setFromObject(p.group);
        out.push({type:p.type, key:p.target.key,
          pos:[+p.group.position.x.toFixed(2),+p.group.position.y.toFixed(2),+p.group.position.z.toFixed(2)],
          rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)],
          box:[+b.min.x.toFixed(1),+b.max.x.toFixed(1),+b.min.y.toFixed(1),+b.max.y.toFixed(1),+b.min.z.toFixed(1),+b.max.z.toFixed(1)]});
      });
      return out;
    })()`);
    console.log(JSON.stringify(geo));
  }
};

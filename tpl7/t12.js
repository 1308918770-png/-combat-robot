module.exports = async (api) => {
  await api.sleep(1800);
  const r = await api.eval(`(function(){
    try{
      var car=garage.cars.filter(function(c){return c.tpl==='4w-vert2';})[0];
      openCar(car.id,'asm');
      var out={rots:[]};
      pieces.forEach(function(p){
        if(p.target&&(p.type==='后轮'||p.type==='轮子'))
          out.rots.push({t:p.type,key:p.target.key,
            rot:[+p.rot.x.toFixed(3),+p.rot.y.toFixed(3),+p.rot.z.toFixed(3)]});
      });
      return out;
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log(JSON.stringify(r));
  async function drag(dx, dy){
    await api.send('Input.dispatchMouseEvent', {type:'mousePressed', x:1000, y:180, button:'left', clickCount:1});
    for(let i=1;i<=8;i++){
      await api.send('Input.dispatchMouseEvent', {type:'mouseMoved', x:1000+dx*i/8, y:180+dy*i/8, button:'left', buttons:1});
      await api.sleep(30);
    }
    await api.send('Input.dispatchMouseEvent', {type:'mouseReleased', x:1000+dx, y:180+dy, button:'left', clickCount:1});
    await api.sleep(600);
  }
  await drag(0, 0);
  await api.shot('d1_top.png');
  await drag(340, 0);
  await api.shot('d1_side.png');
  await drag(340, 0);
  await api.shot('d1_back.png');
  await drag(0, -90);
  await api.shot('d1_low.png');
};

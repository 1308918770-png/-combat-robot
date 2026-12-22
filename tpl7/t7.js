module.exports = async (api) => {
  await api.sleep(1800);
  const r = await api.eval(`(function(){
    try{
      var car=garage.cars.filter(function(c){return c.tpl==='2w-beater';})[0];
      openCar(car.id,'asm');
      return {ok:1,name:car.name,n:pieces.filter(function(p){return !!p.target;}).length,
        loose:pieces.filter(function(p){return !p.target;}).length};
    }catch(e){return {err:String(e&&e.stack||e)};}
  })()`);
  console.log(JSON.stringify(r));
  // 真实鼠标拖拽转视角：按下-移动-松开
  async function drag(dx, dy){
    await api.send('Input.dispatchMouseEvent', {type:'mousePressed', x:1000, y:200, button:'left', clickCount:1});
    const steps = 8;
    for(let i=1;i<=steps;i++){
      await api.send('Input.dispatchMouseEvent', {type:'mouseMoved', x:1000+dx*i/steps, y:200+dy*i/steps, button:'left', buttons:1});
      await api.sleep(30);
    }
    await api.send('Input.dispatchMouseEvent', {type:'mouseReleased', x:1000+dx, y:200+dy, button:'left', clickCount:1});
    await api.sleep(700);
  }
  await drag(0, -60);
  await api.shot('c3_view1.png');
  await drag(320, 0);
  await api.shot('c3_view2.png');
  await drag(320, 0);
  await api.shot('c3_view3.png');
};

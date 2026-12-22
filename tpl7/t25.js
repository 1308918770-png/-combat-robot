module.exports = async (api) => {
  await api.sleep(2000);
  console.log(JSON.stringify(await api.eval(`(function(){
    try{
      return {type:typeof Arena, isEl:!!(Arena&&Arena.tagName), keys:(Arena&&Object.keys(Arena)||[]).slice(0,40),
        dbg:(typeof Arena.dbg), gyro:(typeof Arena.gyro)};
    }catch(e){return {err:String(e)};}
  })()`)));
};

module.exports = async (api) => {
  await api.sleep(800);
  const r = await api.eval(`(function(){
    var out={n:localStorage.length,keys:[]};
    for(var i=0;i<localStorage.length;i++){var k=localStorage.key(i);out.keys.push(k+'('+(localStorage.getItem(k)||'').length+')');}
    return out;
  })()`);
  console.log(JSON.stringify(r));
};

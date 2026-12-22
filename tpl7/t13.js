module.exports = async (api) => {
  await api.sleep(1600);
  const r = await api.eval(`(function(){
    var tp=tplOf('4w-vert2'); switchGeo(tp.geo);
    var out={};
    ['后轮','轮子'].forEach(function(k){
      out[k]={geo:GEOS[curGeo].parts[k]?{bmin:GEOS[curGeo].parts[k].bmin,bmax:GEOS[curGeo].parts[k].bmax,c:GEOS[curGeo].parts[k].c}:null};
    });
    return out;
  })()`);
  console.log(JSON.stringify(r));
};

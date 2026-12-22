module.exports = async (api) => {
  await api.sleep(1600);
  const r = await api.eval(`(function(){
    var tp=tplOf('2w-beater');
    switchGeo(tp.geo);
    var out={};
    ['M2','M5','M10'].forEach(function(sp){
      var ts=TARGETS.filter(function(t){return t.spec===sp;});
      ts.sort(function(a,b){return a.pos[0]-b.pos[0];});
      out[sp]=ts.map(function(t){return [t.key,+t.pos[0].toFixed(1),+t.pos[1].toFixed(1),+t.pos[2].toFixed(1)];});
    });
    var FR=PARTS['车架'];
    out.frameY=[+(FR.bmin[1]+Y0).toFixed(2),+(FR.bmax[1]+Y0).toFixed(2)];
    out.frameZ=[+(FR.bmin[2]+Y0*0).toFixed(1),+FR.bmax[2].toFixed(1)];
    return out;
  })()`);
  console.log(JSON.stringify(r));
};

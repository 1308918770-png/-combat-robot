module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(700);
  const r = await api.eval(`(function(){
    try{
      var D=window.__dbg; D.loadGeo('vert2'); D.buildGeo();
      function pick(k){return D.T().filter(function(x){return x.key===k;})[0];}
      function seats(o){return D.T().filter(function(t){return t.ownerType==='part'&&t.owner===o&&t.spec==='M3';});}
      var A=D.spawn('轮档',0); D.install(A,pick('F43'));
      var B=D.spawn('轮档2',0); D.install(B,pick('F47'));
      var fk=D.spawn('叉子',0);
      var pp=D.ports(fk);
      function line(t){return t.key+' pos['+t.pos.map(function(v){return v.toFixed(1);}).join(',')+
        '] fo['+(t.fo?t.fo.map(function(v){return v.toFixed(2);}).join(','):'null')+'] out'+t.out;}
      var sA=seats(A), sB=seats(B);
      var out={nA:sA.length,nB:sB.length, A:sA.map(line), B:sB.map(line)};
      var s8=sA.filter(function(t){return /_8$/.test(t.key);})[0];
      var s9=sB.filter(function(t){return /_9$/.test(t.key);})[0];
      function fcheck(s){return pp.map(function(pt,i){
        return 'port'+i+'(x'+pt.p[0]+') face'+(D.face(pt,s,0,Math.PI,0))+' pro'+
          D.pro(fk,s,0,Math.PI,0,pt).toFixed(1)+' legal'+D.legal(pt,s,fk);});}
      out.s8=line(s8); out.s9=line(s9);
      out.f8=fcheck(s8); out.f9=fcheck(s9);
      return out;
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log(JSON.stringify(r,null,1));
};

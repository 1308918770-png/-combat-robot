module.exports = async (api) => {
  await api.sleep(1500);
  await api.eval(`window.setMode('asm')`); await api.sleep(800);
  const r = await api.eval(`(function(){
    try{
      var D=window.__dbg;
      D.loadGeo('vert2'); D.buildGeo();
      function pick(key){return D.T().filter(function(x){return x.key===key;})[0];}
      var FR=PARTS['车架'];
      var oy=(FR.c[1]||0)+Y0;
      var bx={x0:FR.bmin[0],x1:FR.bmax[0],y0:FR.bmin[1]+oy,y1:FR.bmax[1]+oy,z0:FR.bmin[2],z1:FR.bmax[2]};
      var rd=D.spawn('轮档',0); D.install(rd,pick('F43'));
      var st=D.T().filter(function(t){return t.key==='E_F43_8';})[0];
      var fp=PARTS['叉子'], vs=fp.vs, out=[];
      [[0,0,0],[0,Math.PI,0]].forEach(function(e){
        var M=new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(e[0],e[1],e[2],'XYZ'));
        [0,1].forEach(function(pi){
          var port=PART_PORTS['叉子'][pi];
          var q=new THREE.Quaternion().setFromEuler(new THREE.Euler(e[0],e[1],e[2],'XYZ'));
          var pc=new THREE.Vector3(port.p[0],port.p[1],port.p[2]).applyQuaternion(q);
          var pos=new THREE.Vector3(st.pos[0]-pc.x,st.pos[1]-pc.y,st.pos[2]-pc.z);
          var inside=0,n=0,miny=1e9,maxz=-1e9;
          var vv=vs||[];
          for(var i=0;i<vv.length;i+=3){
            var w=new THREE.Vector3(vv[i],vv[i+1],vv[i+2]).applyQuaternion(q).add(pos);
            n++;
            if(w.y<miny)miny=w.y; if(w.z>maxz)maxz=w.z;
            if(w.x>bx.x0&&w.x<bx.x1&&w.y>bx.y0&&w.y<bx.y1&&w.z>bx.z0&&w.z<bx.z1)inside++;
          }
          out.push({rot:e.map(function(v){return Math.round(v*180/Math.PI)}),port:pi,
            pos:[+pos.x.toFixed(1),+pos.y.toFixed(1),+pos.z.toFixed(1)],
            insideFrac:+(inside/n).toFixed(2),minY:+miny.toFixed(1),maxZ:+maxz.toFixed(1)});
        });
      });
      return {frame:bx, vsLen:(vs||[]).length, cand:out};
    }catch(e){return {err:String(e&&e.stack||e)}}
  })()`);
  console.log(JSON.stringify(r,null,1));
};

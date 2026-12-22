# -*- coding: utf-8 -*-
"""碰撞壳预览页：从已构建好的 assembly_rapier.html 复制，只加显示代码。

关键：建车、建刚体、建碰撞壳全部复用场地页原来的代码，一行都不重写。
这里读的是引擎 collider 自己存的 shape.vertices / shape.indices —— 就是
Rapier 真正拿去和地面解算接触的那套点和面，不是脚本另算的外形。

预览页和场地页是两个文件，互不干扰。每次都从干净产物重建，可重复。
"""
import os, io, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "assembly_rapier.html")
OUT = os.path.join(HERE, "hull_view.html")
BAK = os.path.join(HERE, "bak_before_hull_view_page_20261204.tpl.bak")

s = io.open(SRC, encoding="utf-8").read()

def sub(old, new, tag):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit("锚点 %s 出现 %d 次（应为 1），停止" % (tag, n))
    s = s.replace(old, new, 1)

# 1) 从 Arena 闭包里暴露一个只读出口：拿到场上车的刚体、模型组、姿态。
#    只读引用，不改任何物理数据。
sub(
    "return {enter:enter,exit:exit,tick:tick,reset:resetCar,setThr:setThr,setCam:setCam,setPlayer:setPlayer,",
    "return {get hullCars(){return cars;},enter:enter,exit:exit,tick:tick,reset:resetCar,setThr:setThr,setCam:setCam,setPlayer:setPlayer,",
    "Arena 出口",
)

# 2) 场地自动镜头会每帧覆盖相机，预览页要能自由转视角：给它一个开关。
#    默认 false，所以场地页行为完全不变；只有预览页把它设 true。
sub(
    "    camTick(dt);",
    "    if(!window.__hvFreeCam)camTick(dt);",
    "镜头开关",
)

# 3) 主循环里加一个预览钩子，跟着渲染帧刷新壳的位置姿态。
sub(
    "  else controls.update();\n  renderer.render(scene,camera);",
    "  else controls.update();\n  if(window.__hvTick)window.__hvTick();\n  renderer.render(scene,camera);",
    "渲染钩子",
)

# 4) 预览控制界面与壳绘制。插在 </script> 之前，和主程序同一作用域。
PREVIEW = r"""
/* ================= 碰撞壳预览（独立页面，不进场地） =================
   画的顶点/面直接来自引擎 collider：shape.vertices / shape.indices。
   翻车后壳跟着刚体姿态走，看到的始终是引擎此刻在解算的那块形状。
   车模型变半透明，只是让你能看见壳，不碰物理。 */
window.__hvFreeCam = true;
(function(){
  var S = 1000;                       // 引擎里是 m，场景是 mm
  var HV = {cars:[], panel:null};
  var MAT_Body = new THREE.LineBasicMaterial({color:0x00e5ff,transparent:true,opacity:.95,depthTest:false});
  var MAT_Wpn  = new THREE.LineBasicMaterial({color:0xff9a2f,transparent:true,opacity:.95,depthTest:false});
  var DOT_Body = new THREE.MeshBasicMaterial({color:0x00e5ff,depthTest:false});
  var DOT_Wpn  = new THREE.MeshBasicMaterial({color:0xff9a2f,depthTest:false});

  function shapesOf(c, which){
    var b = which==='body' ? c.body : c.wpnBody;
    if(!b)return [];
    var out=[], n=0, i, col, sh;
    try{n=b.numColliders();}catch(e){n=1;}
    if(!n)n=1;
    for(i=0;i<n;i++){
      col=null; try{col=b.collider(i);}catch(e){}
      sh=col&&col.shape;
      if(sh&&sh.vertices)out.push(sh);
    }
    return out;
  }
  function shapeOf(c, which){var a=shapesOf(c,which);return a.length?a[0]:null;}
  /* Rapier 当前 convex hull shape 只保证 vertices，indices 可能是 null。
     预览页仍用同一批引擎顶点求线框，纯显示；不写回物理。 */
  function convexFaces(points){
    var pts=points;
    if(pts.length>40){
      var dirs=[], da,db,dc;
      for(da=-1;da<=1;da++)for(db=-1;db<=1;db++)for(dc=-1;dc<=1;dc++){
        if(!da&&!db&&!dc)continue;
        var dl=Math.sqrt(da*da+db*db+dc*dc);dirs.push([da/dl,db/dl,dc/dl]);
      }
      var picked={}, keep=[];
      for(var di=0;di<dirs.length;di++){
        var d3=dirs[di], bi=-1, bv=-1e18;
        for(var pi=0;pi<pts.length;pi++){
          var pv=pts[pi][0]*d3[0]+pts[pi][1]*d3[1]+pts[pi][2]*d3[2];
          if(pv>bv){bv=pv;bi=pi;}
        }
        if(bi<0)continue;
        var key=Math.round(pts[bi][0]/.008)+'_'+Math.round(pts[bi][1]/.008)+'_'+Math.round(pts[bi][2]/.008);
        if(picked[key])continue; picked[key]=1; keep.push(pts[bi]);
      }
      pts=keep;
    }
    var n=pts.length, normals=[], faces=[], i,j,k,m;
    for(i=0;i<n;i++)for(j=i+1;j<n;j++)for(k=j+1;k<n;k++){
      var a=pts[i],b=pts[j],c=pts[k];
      var ux=b[0]-a[0],uy=b[1]-a[1],uz=b[2]-a[2];
      var vx=c[0]-a[0],vy=c[1]-a[1],vz=c[2]-a[2];
      var nx=uy*vz-uz*vy, ny=uz*vx-ux*vz, nz=ux*vy-uy*vx;
      var len=Math.sqrt(nx*nx+ny*ny+nz*nz); if(len<1e-12)continue;
      nx/=len;ny/=len;nz/=len;
      var pos=0,neg=0;
      for(m=0;m<n;m++){
        var d=(pts[m][0]-a[0])*nx+(pts[m][1]-a[1])*ny+(pts[m][2]-a[2])*nz;
        if(d>2e-6)pos++; else if(d<-2e-6)neg++;
        if(pos&&neg)break;
      }
      if(pos&&neg)continue;
      if(pos>0){nx=-nx;ny=-ny;nz=-nz;}
      var dup=false;
      for(m=0;m<normals.length;m++){
        var q2=normals[m];
        if(q2[0]*nx+q2[1]*ny+q2[2]*nz>0.9999){dup=true;break;}
      }
      if(dup)continue;
      var ring=[], cx=0,cy=0,cz=0;
      for(m=0;m<n;m++){
        if(Math.abs((pts[m][0]-a[0])*nx+(pts[m][1]-a[1])*ny+(pts[m][2]-a[2])*nz)<2e-5){
          ring.push(m);cx+=pts[m][0];cy+=pts[m][1];cz+=pts[m][2];
        }
      }
      if(ring.length<3)continue;
      cx/=ring.length;cy/=ring.length;cz/=ring.length;
      var t1=Math.abs(nx)>.9?[0,1,0]:[1,0,0];
      var dd=t1[0]*nx+t1[1]*ny+t1[2]*nz;
      t1=[t1[0]-dd*nx,t1[1]-dd*ny,t1[2]-dd*nz];
      var tl=Math.sqrt(t1[0]*t1[0]+t1[1]*t1[1]+t1[2]*t1[2]); if(tl<1e-9)continue;
      t1=[t1[0]/tl,t1[1]/tl,t1[2]/tl];
      var t2=[ny*t1[2]-nz*t1[1],nz*t1[0]-nx*t1[2],nx*t1[1]-ny*t1[0]];
      var ang=function(idx){var p=pts[idx];return Math.atan2((p[1]-cy)*t2[1]+(p[2]-cz)*t2[2]+(p[0]-cx)*t2[0],
        (p[0]-cx)*t1[0]+(p[1]-cy)*t1[1]+(p[2]-cz)*t1[2]);};
      ring.sort(function(x,y){return ang(x)-ang(y);});
      normals.push([nx,ny,nz]); faces.push(ring);
    }
    return {v:pts,f:faces};
  }
  function faceData(sh){
    if(sh.indices&&sh.indices.length){
      var idx=[]; for(var q=0;q<sh.indices.length;q++)idx.push(sh.indices[q]);
      return {v:sh.vertices,idx:idx};
    }
    var pts=[], i;
    for(i=0;i<sh.vertices.length;i+=3)pts.push([sh.vertices[i],sh.vertices[i+1],sh.vertices[i+2]]);
    var h=convexFaces(pts), flat=new Float32Array(h.v.length*3), idx2=[];
    for(i=0;i<h.v.length;i++){flat[i*3]=h.v[i][0];flat[i*3+1]=h.v[i][1];flat[i*3+2]=h.v[i][2];}
    h.f.forEach(function(face){
      for(var j=1;j+1<face.length;j++)idx2.push(face[0],face[j],face[j+1]);
    });
    return {v:flat,idx:idx2};
  }
  function buildGroup(shapes, matL, matP){
    var g=new THREE.Group();
    var list=Array.isArray(shapes)?shapes:[shapes], si, sh, i, k;
    var lines=[], totalV=0, totalF=0;
    list.forEach(function(sh){
      if(!sh||!sh.vertices)return;
      var dots=new Float32Array(sh.vertices.length);
      for(i=0;i<sh.vertices.length;i++)dots[i]=sh.vertices[i]*S;   // m → mm
      var fd=faceData(sh), lv=new Float32Array(fd.v.length), j;
      for(i=0;i<fd.v.length;i++)lv[i]=fd.v[i]*S;
      for(i=0;i<fd.idx.length;i+=3){
        var a=fd.idx[i]*3, b=fd.idx[i+1]*3, c=fd.idx[i+2]*3;
        if(a<0||b<0||c<0||a+2>=lv.length||b+2>=lv.length||c+2>=lv.length)continue;
        lines.push(lv[a],lv[a+1],lv[a+2], lv[b],lv[b+1],lv[b+2]);
        lines.push(lv[b],lv[b+1],lv[b+2], lv[c],lv[c+1],lv[c+2]);
        lines.push(lv[c],lv[c+1],lv[c+2], lv[a],lv[a+1],lv[a+2]);
      }
      var pg=new THREE.SphereGeometry(2.6,8,6);
      for(i=0;i<dots.length;i+=3){
        var dot=new THREE.Mesh(pg,matP);
        dot.position.set(dots[i],dots[i+1],dots[i+2]);
        dot.renderOrder=11;
        g.add(dot);
      }
      totalV+=dots.length/3; totalF+=fd.idx.length/3;
    });
    var lg=new THREE.BufferGeometry();
    lg.setAttribute('position',new THREE.Float32BufferAttribute(lines,3));
    var lw=new THREE.LineSegments(lg,matL);
    lw.renderOrder=10; g.add(lw);
    g.userData.vcount=totalV;
    g.userData.fcount=totalF;
    return g;
  }
  function syncGroup(g, body){
    if(!g||!body)return;
    var p=body.translation(), q=body.rotation();
    g.position.set(p.x*S,p.y*S,p.z*S);
    g.quaternion.set(q.x,q.y,q.z,q.w);
  }

  function makePanel(){
    var p=document.createElement('div');
    p.style.cssText='position:fixed;right:16px;top:16px;width:270px;padding:12px 14px;'
      +'background:rgba(255,255,255,.96);border:1px solid #d7d2c8;border-radius:10px;'
      +'box-shadow:0 6px 22px rgba(40,36,30,.15);font:12px "Microsoft YaHei",system-ui,sans-serif;z-index:99';
    p.innerHTML='<b style="font-size:14px">碰撞壳预览</b>'
      +'<div style="color:#666;line-height:1.7;margin:6px 0 10px">'
      +'青色 = 车身壳　橙色 = 武器壳<br>小圆点 = 壳顶点，线 = 壳的面<br>'
      +'画的都是引擎 collider 里存的真实点，不是另算的外形。</div>'
      +'<div id="hvInfo" style="font-variant-numeric:tabular-nums;line-height:1.7"></div>'
      +'<div style="margin-top:10px;display:flex;gap:6px;flex-wrap:wrap">'
      +'<button id="hvFlip">翻车 180°</button>'
      +'<button id="hvReset">摆正</button>'
      +'<button id="hvSpin">武器 开/停</button>'
      +'<button id="hvSolid">车模型 显示/隐藏</button></div>'
      +'<div style="color:#888;margin-top:8px;font-size:11px">鼠标拖动转视角 · 滚轮缩放</div>';
    document.body.appendChild(p);
    HV.panel=p;
    document.getElementById('hvFlip').onclick=flipCar;
    document.getElementById('hvReset').onclick=resetCar2;
    document.getElementById('hvSpin').onclick=toggleSpin;
    document.getElementById('hvSolid').onclick=toggleSolid;
  }
  function setTip(txt){var e=document.getElementById('hvInfo');if(e)e.innerHTML=txt;}
  function flipCar(){
    var c=HV.cars[0]; if(!c||!c.body)return;
    var q=c.body.rotation();
    /* 绕世界 X 轴翻 180°：四元数左乘 (1,0,0,0) */
    c.body.setRotation({x:q.w,y:-q.z,z:q.y,w:-q.x},true);
    c.body.setTranslation({x:c.body.translation().x,y:c.body.translation().y+0.04,z:c.body.translation().z},true);
    c.body.setLinvel({x:0,y:0,z:0},true);
    c.body.setAngvel({x:0,y:0,z:0},true);
  }
  function resetCar2(){
    var c=HV.cars[0]; if(!c||!c.body)return;
    c.body.setRotation({x:0,y:0,z:0,w:1},true);
    c.body.setTranslation({x:0,y:0.06,z:0},true);
    c.body.setLinvel({x:0,y:0,z:0},true);
    c.body.setAngvel({x:0,y:0,z:0},true);
  }
  function toggleSpin(){HV.spin=!HV.spin; setTip('武器马达：'+(HV.spin?'开':'停'));}

  function toggleSolid(){
    HV.solid=!HV.solid;
    HV.cars.forEach(function(c){
      if(!c.group)return;
      c.group.traverse(function(o){
        if(o.isMesh&&o.material){
          var m=o.material;
          if(HV.solid){ if(o.userData.__op!==undefined){m.transparent=o.userData.__tr;
            m.opacity=o.userData.__op; m.depthWrite=o.userData.__dw;} }
          else { if(o.userData.__op===undefined){o.userData.__op=m.opacity;
            o.userData.__tr=m.transparent; o.userData.__dw=m.depthWrite;}
            m.transparent=true; m.opacity=.16; m.depthWrite=false; }
          m.needsUpdate=true;
        }
      });
    });
    setTip('车模型：'+(HV.solid?'显示':'半透明'));
  }

  function setup(){
    var all=Arena.hullCars;
    if(!all||!all.length)return false;
    var c=all[0];
    if(!c.body)return false;
    HV.cars=all;
    /* 车模型半透明，壳才看得见 */
    HV.solid=true; toggleSolid();
    /* 建壳：读引擎 collider 真正存的顶点和面 */
    all.forEach(function(cc){
      var e={body:null,wpn:null,shB:[],shW:[]};
      var shB=shapesOf(cc,'body');
      if(shB.length){e.shB=shB;e.body=buildGroup(shB,MAT_Body,DOT_Body);scene.add(e.body);}
      var shW=shapesOf(cc,'wpn');
      if(shW.length){e.shW=shW;e.wpn=buildGroup(shW,MAT_Wpn,DOT_Wpn);scene.add(e.wpn);}
      HV.shells=HV.shells||[]; HV.shells.push(e);
    });
    /* 镜头：绕着这台车看，能翻到下边 */
    var p=c.body.translation();
    controls.enabled=true;
    controls.target.set(p.x*S,p.y*S,p.z*S);
    camera.position.set(p.x*S+260,p.y*S+180,p.z*S+320);
    controls.update();
    makePanel();
    return true;
  }

  window.__hvTick=function(){
    if(!HV.shells){
      if(!setup())return;
    }
    HV.shells.forEach(function(e,i){
      var c=HV.cars[i]; if(!c)return;
      syncGroup(e.body,c.body);
      syncGroup(e.wpn,c.wpnBody);
    });
    var e=HV.shells[0]; if(!e)return;
    var nb=e.body?e.body.userData.vcount:0, fb=e.body?e.body.userData.fcount:0;
    var nw=e.wpn?e.wpn.userData.vcount:0, fw=e.wpn?e.wpn.userData.fcount:0;
    var nc=e.shB?e.shB.length:0;
    var c=HV.cars[0], q=c.body?c.body.rotation():null;
    setTip('车身壳：<b>'+nc+'</b> 块 / '+nb+' 点 / '+fb+' 面<br>武器壳：<b>'+nw+'</b> 点 / '+fw+' 面'
      +(q?'<br>车身姿态：'+[q.x,q.y,q.z,q.w].map(function(v){return (+v.toFixed(3));}).join(', '):''));
  };

  /* 自动进场一台内置两轮转鼓车，走的是场地同一条 buildCar → engBuildBody 路 */
  window.addEventListener('load',function(){
    setTimeout(function(){
      var car=null;
      for(var i=0;i<BUILTIN_CARS.length;i++)if(BUILTIN_CARS[i].name.indexOf('转鼓')>=0){car=BUILTIN_CARS[i];break;}
      if(!car)car=BUILTIN_CARS[0];
      var tp=tplOf(car.tpl);
      var spec={id:car.name,name:car.name,geo:tp?tp.geo:car.tpl,entries:car.entries};
      mode='arena';
      document.body.classList.add('arena');
      var hud=document.getElementById('hud'),legend=document.getElementById('legend');
      var ahud=document.getElementById('ahud'),akeys=document.getElementById('akeys');
      if(hud)hud.style.display='none'; if(legend)legend.style.display='none';
      if(ahud)ahud.style.display='none'; if(akeys)akeys.style.display='none';
      var mb=document.getElementById('modebar'); if(mb)mb.style.display='none';
      Arena.enter([spec],0);
    },60);
  });
})();
"""

sub("</script></body></html>", PREVIEW + "\n</script></body></html>", "预览代码注入")

io.open(OUT, "w", encoding="utf-8").write(s)
print("生成", OUT, "大小", len(s))

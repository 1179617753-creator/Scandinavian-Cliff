"use strict";
const meshVS=`#version 300 es
precision highp float;
layout(location=0) in vec3 p;
layout(location=1) in vec3 tint;
layout(location=2) in vec4 pose;
layout(location=3) in vec4 info;
uniform mat4 m;
uniform int ground;
out vec3 world;
out vec3 color;
flat out int ident;
void main(){
  if(ground==1){world=p;color=tint;ident=0;}
  else{
    world=vec3(pose.x+p.x*pose.z-p.z*pose.w,p.y*info.x,pose.y+p.z*pose.z+p.x*pose.w);
    color=tint*(.80+info.z*.36);
    if(tint.g>tint.b*1.25 && tint.g>tint.r*.95){
      float warmth=smoothstep(.58,.93,info.w);
      color*=mix(vec3(.78+info.z*.23,1.,.95),vec3(1.48,.76,.49),warmth);
    }
    ident=int(info.y);
  }
  gl_Position=m*vec4(world,1.);
}`;
const meshFS=`#version 300 es
precision highp float;
precision highp int;
in vec3 world;
in vec3 color;
flat in int ident;
uniform int ground, ids;
uniform sampler2D paint;
uniform float terrain;
out vec4 outColor;
void main(){
  vec3 n=normalize(cross(dFdx(world),dFdy(world)));
  if(ids==1){
    outColor=vec4(float(ident&255),float((ident>>8)&255),float((ident>>16)&255),255.)/255.;
  }else if(ground==1){
    vec4 soil=texture(paint,world.xz/terrain+.5);
    outColor=vec4(soil.rgb*mix(vec3(.10,.17,.24),vec3(1.),soil.a),1.);
  }else{
    float light=clamp(dot(n,normalize(vec3(-.66,1.,-.39))),0.,1.);
    vec3 rgb=color*(vec3(.61,.69,.78)+vec3(.48,.40,.27)*light);
    rgb*=.88+.12*clamp(world.y*.6,0.,1.);
    outColor=vec4(rgb,1.);
  }
}`;
const cardVS=`#version 300 es
precision highp float;
layout(location=0) in vec2 corner;
layout(location=2) in vec4 centerRadius;
uniform mat4 m;
uniform vec2 viewport;
uniform float ppm,trim;
flat out vec3 local;
void main(){
  vec4 q=m*vec4(centerRadius.xyz,1.);
  float r=centerRadius.w*ppm;
  local=vec3((q.xy*.5+.5)*viewport,r);
  gl_Position=q+vec4(corner*r*trim*2./viewport,0.,0.);
}`;
const cardFS=`#version 300 es
precision highp float;
flat in vec3 local;
uniform sampler2D paint;
uniform int mode;
out vec4 fc;
void main(){
  vec2 uv=(gl_FragCoord.xy-local.xy)/local.z*.5+.5;
  vec4 c=textureLod(paint,uv,0.);
  if(mode==1)fc=vec4(1.,float(c.a>0.),float(c.a>=.5),0.)/255.;
  else if(mode==2||mode==3){
    if(c.a<.5)discard;
    fc=mode==2?vec4(c.rgb,1.):vec4(1.,0.,0.,0.)/255.;
  }else fc=vec4(c.rgb,c.a*.54);
}`;
function makeRenderer(c) {
  let canvas=document.createElement('canvas');canvas.width=c.width;canvas.height=c.height;
  const g=canvas.getContext('webgl2',{alpha:false,antialias:false,depth:true,stencil:false,
    premultipliedAlpha:false,preserveDrawingBuffer:false});
  if(!g)throw Error('WebGL 2 required');
  const W=c.width,H=c.height,dbg=g.getExtension('WEBGL_debug_renderer_info');
  const environment={vendor:g.getParameter(g.VENDOR),renderer:g.getParameter(g.RENDERER),
    unmaskedVendor:dbg&&g.getParameter(dbg.UNMASKED_VENDOR_WEBGL),
    unmaskedRenderer:dbg&&g.getParameter(dbg.UNMASKED_RENDERER_WEBGL),
    webgl:g.getParameter(g.VERSION),glsl:g.getParameter(g.SHADING_LANGUAGE_VERSION),
    context:g.getContextAttributes(),extensions:g.getSupportedExtensions(),ua:navigator.userAgent,
    logicalCpuHint:navigator.hardwareConcurrency,timing:'performance.now(); issue, finish and synchronous 1-pixel RGBA readback; no presentation'};
  const check=()=>{const e=g.getError();if(e!==g.NO_ERROR||g.isContextLost())throw Error('GL error '+e)};
  g.disable(g.DITHER);g.disable(g.CULL_FACE);g.enable(g.DEPTH_TEST);g.depthFunc(g.LESS);
  g.viewport(0,0,W,H);g.pixelStorei(g.UNPACK_ALIGNMENT,1);
  function program(v,f,names){
    const p=g.createProgram();
    for(let [typ,source] of [[g.VERTEX_SHADER,v],[g.FRAGMENT_SHADER,f]]){
      let shader=g.createShader(typ);g.shaderSource(shader,source);g.compileShader(shader);
      if(!g.getShaderParameter(shader,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(shader));
      g.attachShader(p,shader);g.deleteShader(shader);
    }
    g.linkProgram(p);
    if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));
    g.useProgram(p);
    let u={p};
    for(const name of names.split(' ')){
      u[name]=g.getUniformLocation(p,name);if(u[name]===null)throw Error('Missing '+name);
    }
    g.uniform1i(u.paint,0);
    return u;
  }
  const solid=program(meshVS,meshFS,'m ground ids paint terrain');
  const sprite=program(cardVS,cardFS,'m viewport ppm trim mode paint');
  // Offscreen single-sample RGBA8 + float depth. No canvas scaling or color-management in readPixels.
  const fb=g.createFramebuffer();g.bindFramebuffer(g.FRAMEBUFFER,fb);
  function attach(slot,fmt) {
    const r=g.createRenderbuffer();g.bindRenderbuffer(g.RENDERBUFFER,r);
    g.renderbufferStorage(g.RENDERBUFFER,fmt,W,H);
    g.framebufferRenderbuffer(g.FRAMEBUFFER,slot,g.RENDERBUFFER,r);
  }
  attach(g.COLOR_ATTACHMENT0,g.RGBA8);attach(g.DEPTH_ATTACHMENT,g.DEPTH_COMPONENT32F);
  if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('FBO incomplete');
  let texLedger=[];
  function texture(name,n,data){
    const obj=g.createTexture(),levels=Math.floor(Math.log2(n))+1;
    g.bindTexture(g.TEXTURE_2D,obj);
    g.texStorage2D(g.TEXTURE_2D,levels,g.RGBA8,n,n);
    g.texSubImage2D(g.TEXTURE_2D,0,0,0,n,n,g.RGBA,g.UNSIGNED_BYTE,data);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR);
    g.generateMipmap(g.TEXTURE_2D);check();
    texLedger.push({name,width:n,height:n,format:'RGBA8',levels,baseUploadBytes:data.byteLength});
    return obj;
  }
  const {rows,hero}=makeScene(c);
  const soil=texture('bank',c.terrainTexels,groundTex(c,rows)),bloom=texture('bloom',128,bloomTex());
  function buffer(t,bytes,dynamic=false) {
    const h=g.createBuffer();g.bindBuffer(t,h);g.bufferData(t,bytes,dynamic?g.DYNAMIC_DRAW:g.STATIC_DRAW);
    const n=g.getBufferParameter(t,g.BUFFER_SIZE);
    if(n!==(typeof bytes==='number'?bytes:bytes.byteLength))throw Error('buffer size');
    return {h,n};
  }
  function attrib(loc,n,stride,offset,divisor=0){
    g.enableVertexAttribArray(loc);g.vertexAttribPointer(loc,n,g.FLOAT,false,stride,offset);
    g.vertexAttribDivisor(loc,divisor);
  }
  let meshes={},meshLedger=[];
  function mesh(name,{verts,indices},card=false){
    const stride=card?2:6;
    const vao=g.createVertexArray();g.bindVertexArray(vao);
    const vbo=buffer(g.ARRAY_BUFFER,verts),ibo=buffer(g.ELEMENT_ARRAY_BUFFER,indices);
    attrib(0,card?2:3,stride*4,0);
    if(!card)attrib(1,3,stride*4,12);
    if(indices.length%3!==0||Math.max(...indices)>=verts.length/stride)throw Error('bad geometry');
    const bounds=card?null:box(Array.from({length:verts.length/6},(_,i)=>verts.slice(i*6,i*6+3)));
    meshes[name]={vao,bounds,count:indices.length,bytes:vbo.n+ibo.n};
    meshLedger.push({name,vertices:verts.length/stride,vertexStride:stride*4,indices:indices.length,
      indexStride:2,triangles:indices.length/3,vertexBytes:vbo.n,indexBytes:ibo.n,bounds});
  }
  const S=c.terrainMetres*.5;
  mesh('ground',{verts:new Float32Array([[-S,-S],[S,-S],[S,S],[-S,S]].flatMap(([x,z])=>[x,0,z,1,1,1])),
    indices:new Uint16Array([0,2,1,2,0,3])});
  mesh('card',{verts:new Float32Array([-1,-1,1,-1,1,1,-1,1]),indices:new Uint16Array([0,1,2,2,3,0])},true);
  for(const species of ['alder','fir','rush','slate'])for(let level of [0,1])
    mesh(species+level,originalMesh(species,!!level));
  for(const o of rows)o.bounds=objBounds(o,meshes[o.species+'0']);
  const catalog=()=>rows.map(o=>({id:o.id,key:o.key,species:o.species,pose:[...o.a],bounds:o.bounds}));
  const pack=objs=>{const f=new Float32Array(objs.length*8);objs.forEach((o,i)=>f.set(o.a,i*8));return f};
  function tileKey(o,n){return n?Math.floor(o.a[0]/n)+','+Math.floor(o.a[1]/n):'all'}
  function buildCell(key,objs,plan){
    let ordered=[],groups=[],bxs=[],countLo=0;
    const by=new Map;
    for(const o of objs){
      const low=plan.lod>0&&plan.cam.size(o.bounds)<plan.lod;
      let name=o.species+(low?'1':'0');
      if(low)countLo++;
      if(!by.has(name))by.set(name,[]);
      by.get(name).push(o);
      bxs.push(low?objBounds(o,meshes[name]):o.bounds);
    }
    for(let name of [...by.keys()].sort()){
      let sub=by.get(name);
      groups.push({name,start:ordered.length,n:sub.length,objs:sub});
      ordered.push(...sub);
    }
    let data=pack(ordered),vbo=null;
    if(plan.mode!=='individual')vbo=buffer(g.ARRAY_BUFFER,data,plan.mode==='compact');
    return {key,objs,groups,bounds:box(bxs),countLo,vbo,data};
  }
  function plan(mode,cam,lod=0,selection=rows){
    const n=mode.startsWith('tile')?Number(mode.slice(4)):mode==='wrong'?c.mainTileMetres:0;
    if(!['individual','global','micro','compact','wrong'].includes(mode)&&!(n>0))throw Error(mode);
    const cells=new Map(),p={mode,n,cam,lod,cells,selection,
      scratch:mode==='compact'?new Float32Array(selection.length*8):null};
    let map=new Map();
    for(const o of selection){
      const key=tileKey(o,n);
      if(!map.has(key))map.set(key,[]);
      map.get(key).push(o);
    }
    for(const [key,objs] of map)cells.set(key,buildCell(key,objs,p));
    p.bytes=Array.from(cells.values()).reduce((s,b)=>s+(b.vbo?.n||0),0);
    check();return p;
  }
  function release(p){
    for(const b of p.cells.values())if(b.vbo)g.deleteBuffer(b.vbo.h);
    p.cells.clear();
  }
  function rawBuffer(b){
    g.bindBuffer(g.ARRAY_BUFFER,b.vbo.h);
    let a=new Uint8Array(b.vbo.n);g.getBufferSubData(g.ARRAY_BUFFER,0,a);check();return a;
  }
  function replace(p,id,species){
    const target=p.selection.find(o=>o.id===id);
    const key=tileKey(target,p.n),cell=p.cells.get(key),old=target.species;
    target.species=species;target.bounds=objBounds(target,meshes[species+'0']);
    const updated=buildCell(key,cell.objs,p);
    p.cells.set(key,updated);
    g.deleteBuffer(cell.vbo.h);check();
    return {key,old,species,id,changedKey:target.key,uploadBytes:updated.vbo.n,cellInstanceCount:cell.objs.length};
  }
  function attrStream(b,off){
    g.bindBuffer(g.ARRAY_BUFFER,b.h);
    attrib(2,4,32,off*32,1);attrib(3,4,32,off*32+16,1);
  }
  function clear(){
    g.clearColor(0,0,0,1);g.clearDepth(1);
    g.depthMask(true);g.disable(g.BLEND);g.enable(g.DEPTH_TEST);g.depthFunc(g.LESS);
    g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT);
  }
  function stats(){
    return {calls:0,regularCalls:0,instancedCalls:0,triangles:0,submitted:0,drawnLod1:0,
      cellsTested:0,cellsPassed:0,objectTests:0,streamedBytes:0,byMesh:{}};
  }
  function issue(s,name,n,instanced){
    const count=meshes[name].count;
    if(instanced)g.drawElementsInstanced(g.TRIANGLES,count,g.UNSIGNED_SHORT,0,n);
    else g.drawElements(g.TRIANGLES,count,g.UNSIGNED_SHORT,0);
    s.calls++;s.triangles+=n*count/3;
    if(instanced)s.instancedCalls++;else s.regularCalls++;
    s.byMesh[name]=(s.byMesh[name]||0)+n;
    if(name!=='ground'&&name!=='card')s.submitted+=n;
    if(name.endsWith('1'))s.drawnLod1+=n;
  }
  function render(p,cam,ids=false){
    const s=stats();clear();
    g.useProgram(solid.p);g.uniformMatrix4fv(solid.m,false,cam.m);g.uniform1i(solid.ids,+ids);
    g.uniform1f(solid.terrain,c.terrainMetres);g.bindTexture(g.TEXTURE_2D,soil);
    g.uniform1i(solid.ground,1);g.bindVertexArray(meshes.ground.vao);issue(s,'ground',1,false);
    g.uniform1i(solid.ground,0);
    for(const cell of p.cells.values()){
      if(p.n){
        s.cellsTested++;
        if(!cam.sees(cell.bounds,p.mode==='wrong'))continue;
        s.cellsPassed++;
      }
      let offset=0;
      for(let {name,start,n,objs} of cell.groups){
        g.bindVertexArray(meshes[name].vao);
        if(p.mode==='individual'){
          g.disableVertexAttribArray(2);g.disableVertexAttribArray(3);
          g.vertexAttribDivisor(2,0);g.vertexAttribDivisor(3,0);
          for(const o of objs){
            let a=o.a;
            g.vertexAttrib4f(2,a[0],a[1],a[2],a[3]);g.vertexAttrib4f(3,a[4],a[5],a[6],a[7]);
            issue(s,name,1,false);
          }
        }else if(p.mode==='micro'){
          for(let j=0;j<n;j++){attrStream(cell.vbo,start+j);issue(s,name,1,true)}
        }else if(p.mode==='compact'){
          let begin=offset;
          for(const o of objs){
            s.objectTests++;
            if(cam.sees(o.bounds))p.scratch.set(o.a,offset++*8);
          }
          if(begin===offset)continue;
          attrStream(cell.vbo,begin);
          g.bufferSubData(g.ARRAY_BUFFER,begin*32,p.scratch,begin*8,(offset-begin)*8);
          s.streamedBytes+=(offset-begin)*32;
          issue(s,name,offset-begin,true);
        }else{
          attrStream(cell.vbo,start);issue(s,name,n,true);
        }
      }
    }
    return s;
  }
  const one=new Uint8Array(4);
  const sync=()=>{g.finish();g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,one)};
  function read(){
    let a=new Uint8Array(W*H*4);
    g.readPixels(0,0,W,H,g.RGBA,g.UNSIGNED_BYTE,a);check();return a;
  }
  // The card order is fixed far-to-near for blending. Masked uses near-to-far with depth writes.
  function cards(cam,rep,reverse=false,calibrate=false){
    let list=[];
    if(calibrate){
      for(let i=0;i<7;i++)list.push([cam.q.x,0,cam.q.z,1.1]);
    }else for(let i=0;i<c.overlayCards;i++){
      const r=l=>hash01(c.seed+145,i,l);
      const z=(r(0)-.5)*40;
      const center=9+Math.sin(z*.105)*6+Math.cos(.24*z)*2.8+Math.sin(z*.035)*11;
      for(let j=0;j<rep;j++)list.push([center+(r(1)-.5)*8,.35+r(2)*.92,z,1.35+r(3)*1.9]);
    }
    const depth=q=>q[0]*cam.m[2]+q[1]*cam.m[6]+q[2]*cam.m[10]+cam.m[14];
    list.sort((a,b)=>depth(b)-depth(a));if(reverse)list.reverse();
    let data=new Float32Array(list.flat());
    return {vbo:buffer(g.ARRAY_BUFFER,data),n:list.length};
  }
  function overlay(inst,cam,trim,mode,s){
    g.useProgram(sprite.p);
    g.uniformMatrix4fv(sprite.m,false,cam.m);g.uniform1f(sprite.ppm,cam.ppm);
    g.uniform2f(sprite.viewport,W,H);g.uniform1f(sprite.trim,trim);g.uniform1i(sprite.mode,mode);
    g.bindTexture(g.TEXTURE_2D,bloom);g.bindVertexArray(meshes.card.vao);
    g.bindBuffer(g.ARRAY_BUFFER,inst.vbo.h);attrib(2,4,16,0,1);
    g.depthMask(mode===2||mode===3);
    if(mode===2)g.disable(g.BLEND);
    else{
      g.enable(g.BLEND);
      if(mode===0)g.blendFuncSeparate(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA,g.ZERO,g.ONE);
      else g.blendFunc(g.ONE,g.ONE);
    }
    issue(s,'card',inst.n,true);
    g.depthMask(true);g.disable(g.BLEND);
  }
  function captureDeck(p,cam,name,trim,rep,masked=false){
    const inst=cards(cam,rep,masked);
    let s=render(p,cam);
    overlay(inst,cam,trim,masked?2:0,s);let color=read();
    render(p,cam);
    g.clearColor(0,0,0,0);g.clear(g.COLOR_BUFFER_BIT);
    overlay(inst,cam,trim,1,stats());let cover=read();
    let depthWrite=null;
    if(masked){
      render(p,cam);g.clearColor(0,0,0,0);g.clear(g.COLOR_BUFFER_BIT);
      overlay(inst,cam,trim,3,stats());depthWrite=read();
    }
    let bytes=inst.vbo.n;g.deleteBuffer(inst.vbo.h);
    return {name,trim,rep,masked,cardBytes:bytes,s,color,cover,depthWrite};
  }
  function calibration(cam){
    const inst=cards(cam,1,false,true);clear();
    overlay(inst,cam,1,1,stats());let a=read();g.deleteBuffer(inst.vbo.h);
    const mid=(W*H/2+W/2)*4;
    return {expected:7,center:[...a.slice(mid,mid+3)],corner:[...a.slice(0,3)]};
  }
  check();
  return {environment,meshLedger,texLedger,rows,hero,catalog,plan,release,rawBuffer,replace,render,read,
    sync,check,captureDeck,calibration};
}

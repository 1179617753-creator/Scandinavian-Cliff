// Original low-poly estuary. Every placement is keyed by plot coordinates. No imported assets.
"use strict";
const TAU=Math.PI*2;
const hash01=(seed,i,lane=0)=>{
  let h=(seed^Math.imul(i,0x9e3779b1)^Math.imul(lane,0x85ebca6b))>>>0;
  h=Math.imul(h^(h>>>16),0x7feb352d);
  h=Math.imul(h^(h>>>15),0x846ca68b);
  return ((h^(h>>>16))>>>0)/4294967296;
};
function noise(seed,x,z) {
  const i=Math.floor(x),j=Math.floor(z),u=x-i,v=z-j,a=u*u*(3-2*u),b=v*v*(3-2*v);
  return ((1-a)*hash01(seed,i,j)+a*hash01(seed,i+1,j))*(1-b)+
         ((1-a)*hash01(seed,i,j+1)+a*hash01(seed,i+1,j+1))*b;
}
function bankDist(x,z) {
  const channel=9+Math.sin(z*.105)*6+Math.cos(.24*z)*2.8+Math.sin(z*.035)*11;
  return Math.abs(x-channel)-(3.3+1.2*Math.sin(.15*z+.05*x)+.55*Math.sin(.68*z-.24*x));
}
function makeScene(c) {
  const rows=[],[nx,nz]=c.grid;
  if(nx>256||nz>256)throw Error('fixture grid must fit the stable key');
  const hero=Math.floor(nz/2)*256+Math.floor(nx/2)+1;
  for(let gz=0;gz<nz;gz++)for(let gx=0;gx<nx;gx++){
    const id=gz*256+gx+1,r=l=>hash01(c.seed,id,l);
    let x=(gx-Math.floor(nx/2)+.76*(r(0)-.5))*c.spacing;
    let z=(gz-Math.floor(nz/2)+.76*(r(1)-.5))*c.spacing;
    let d=bankDist(x,z),n=noise(18,x*.079,z*.079),roll=r(2);
    if(id!==hero&&(d< -2.2 || (r(8)<.11 && d>3)))continue;
    let species=d<.8?(roll<.73?'rush':'slate'):
      d<2.7?(roll<.48?'rush':roll<.85?'slate':'alder'):
      roll<.13?'slate':roll<.27?'rush':(n>.55 ? (roll<.85?'fir':'alder') :
      (roll<.72?'alder':n<.3?'rush':'fir'));
    let scale=.58+r(4)*.63;
    if(d<-.3)scale*=.7;
    if(id===hero){x=0;z=0;species='alder';scale=1.46}
    let spin=TAU*r(3);
    const a=new Float32Array([x,z,Math.cos(spin)*scale,Math.sin(spin)*scale,scale,id,
      r(5)*.52+noise(91,x*.043,z*.043)*.48,id===hero?1:r(6)]);
    rows.push({id,key:'delta/v1/'+gx+'/'+gz,species,a});
  }
  return {hero,rows};
}
function originalMesh(name,lo=false) {
  const v=[],ix=[];
  const col=(hex,k=1)=>[0,1,2].map(i=>parseInt(hex.slice(2*i,2*i+2),16)*k/255);
  const vert=(x,y,z,rgb)=>{v.push(x,y,z,...rgb);return v.length/6-1};
  function strip(cx,cy,cz,n,rings,hex,seed,aspect=1) {
    let prev;
    for(let ri=0;ri<rings.length;ri++){
      const [y,rad,brightness,wobble=0,phase=0,dx=0,dz=0]=rings[ri];
      let ring=[];
      for(let j=0;j<(rad?n:1);j++){
        const a=TAU*j/n+phase;
        const b=hash01(379,seed+ri*19,j)-.5;
        const r=rad*(1+b*wobble*.52);
        ring.push(vert(cx+dx+r*Math.cos(a),cy+y+b*rad*wobble*.37,cz+dz+r*aspect*Math.sin(a),
          col(hex,brightness*(1+b*.095))));
      }
      if(prev)for(let j=0;j<n;j++){
        const l=prev[j%prev.length],m=prev[(j+1)%prev.length],
              a=ring[j%ring.length],b=ring[(j+1)%ring.length];
        if(l!==m)ix.push(l,a,m);
        if(a!==b)ix.push(a,b,m);
      }
      prev=ring;
    }
  }
  function trunk(h) {
    strip(0,0,0,lo?4:7,[[0,.24,.73,.32],[h,.105,1.08,.1,0,.09]],'74462c',333);
  }
  if(name==='alder'){
    trunk(3.3);
    const shapes=[[.04,3.54,-.08,1.18],[-.83,2.95,.05,1.03],[.82,2.84,.36,.98],
      [.05,2.73,-.86,.95],[-.18,2.88,.95,.87]];
    shapes.forEach(([x,y,z,s],i)=>{
      let rings=lo?[[-.96*s,0,.5],[0,s,1,.27,0],[.94*s,0,1.21]]:
        [[-.96*s,0,.45],[-.51*s,s*.83,.74,.49,.23],[.13*s,s,1,.42],
        [.61*s,s*.73,1.09,.41,.4],[.94*s,0,1.17]];
      strip(x,y,z,lo?5:8,rings,i%2?'b7bc55':'bfcc61',32+i,.92);
    });
  }else if(name==='fir'){
    trunk(4.52);
    for(let i=0;i<4;i++){
      const r=1.45-i*.235;
      let rings=lo?[[.15,0,.51],[.02,r,.91,.48,.43*i],[2.11,0,1.27]]:
        [[.11,0,.49],[0,r,.77,.74,.41*i],[.46,r*.83,1,.38,.25+.47*i],
         [1.37,r*.31,1.13,.3,.1],[2.11,0,1.23]];
      strip(0,.66+i*.96,0,lo?6:10,rings,['1f6556','267660','288369','339176'][i],71+i);
    }
  }else if(name==='slate'){
    const shapes=[[.13,.03,.02,1.17],[-.67,.01,-.58,.66],[.35,0,.87,.54],[-.77,0,.55,.37]];
    shapes.slice(0,lo?3:4).forEach(([x,y,z,s],i)=>{
      strip(x,y,z,lo?5:7,lo?[[0,s,.73,.31],[s,.58*s,1,.24,.16],[1.03*s,0,1.02]]:
        [[-.05,s,.67,.38],[.56*s,.87*s,.85,.5,.19],[.93*s,.66*s,1.03,.32,-.07],[s,0,1.09]],
        i%2?'94a398':'a4b0a4',10+i,.81);
    });
  }else if(name==='rush'){
    for(let k=0;k<(lo?8:18);k++){
      const ang=k*2.39996,s=Math.sin(ang),t=Math.cos(ang);
      const r=.44+hash01(0,k,7)*.48,h=.66+hash01(0,k,3)*.69;
      const w=lo?.21:.135,hex=k%4?'94b44a':'e5b742';
      const p=vert(.11*t+w*s,0,.11*s-w*t,col(hex,.52));
      const q=vert(.11*t-w*s,0,.11*s+w*t,col(hex,.58));
      const tip=vert(r*t,h,r*s,col(hex,1.25));
      if(lo)ix.push(p,q,tip);
      else{
        const u=vert(r*t*.5+w*s,h*.74,r*s*.5-w*t,col(hex,.97));
        const m=vert(r*t*.5-w*s,h*.74,r*s*.5+w*t,col(hex,.91));
        ix.push(p,q,u,q,m,u,u,m,tip);
      }
    }
  }else throw Error('unknown species');
  return {verts:new Float32Array(v),indices:new Uint16Array(ix)};
}
// A shared, static, painted contact tone is part of the ground. It is identical for all substitutions.
function groundTex(c,rows){
  let S=c.terrainTexels,span=c.terrainMetres,out=new Uint8Array(S*S*4);
  for(let j=0;j<S;j++)for(let i=0;i<S;i++){
    const x=((i+.5)/S-.5)*span,z=((j+.5)/S-.5)*span,k=4*(j*S+i);
    const l=noise(49,x*.065,z*.065),m=noise(25,x*.36,z*.36),g=hash01(102,i,j);
    const d=bankDist(x,z)+(m-.5)*.9+(g-.5)*.4;
    let rgb;
    if(d<-.4){
      const t=Math.exp(d*.54),w=g*7+Math.sin(z*4.5+x*2.5)*2;
      rgb=[24+w+t*42,88+w+t*88,105+w+t*61];
    }else if(d<.06)rgb=[164+g*19,200+g*21,174+g*26];
    else if(d<1.02+l*1.4)rgb=[177+m*48,147+g*34,94+l*44];
    else{
      const f=(m-.5)*32+(g-.5)*14;
      rgb=[72+66*l+f,111+51*l+f,66+18*l+.4*f];
    }
    out[k]=rgb[0];out[k+1]=rgb[1];out[k+2]=rgb[2];out[k+3]=255;
  }
  for(const {species,a} of rows){
    const [x,z,,,s]=a,tree=['fir','alder'].includes(species);
    const cx=(x/span+.5)*S,cz=(z/span+.5)*S;
    const rad=(tree?1.85:1.05)*s*S/span,range=Math.ceil(rad*2.5);
    for(let j=Math.floor(cz)-range;j<=cz+range;j++)for(let i=Math.floor(cx)-range;i<=cx+range;i++){
      const u=(i+.5-cx)/rad,v=(j+.5-cz)/rad;
      const dist=(u-.54)**2*.69+(v-.42)**2*.91;
      const factor=1-(tree?.31:.19)*Math.max(0,1-dist*.79)-.21*Math.max(0,1-(u*u+v*v)*1.85);
      if(j>=0&&i>=0&&j<S&&i<S)out[(j*S+i)*4+3]*=factor;
    }
  }
  return out;
}
function bloomTex(){
  const n=128,t=new Uint8Array(n*n*4);
  for(let i=0;i<n*n;i++){
    const u=((i%n)+.5)/64-1,v=(Math.floor(i/n)+.5)/64-1;
    const a=Math.atan2(v,u),r=Math.hypot(u,v);
    const petal=.37+.105*Math.sin(5*a+.4)+.025*Math.cos(3*a);
    const y=Math.min(1,Math.max(0,(petal-r)*10+.2));
    t.set([255,Math.round(147+Math.min(1,r*4)*80),Math.round(60+Math.min(1,r*4)*96),Math.round(255*y)],i*4);
  }return t;
}
function camera(c,q) {
  let a=q.yaw*TAU/360,e=q.elevation*TAU/360;
  const ca=Math.cos(a),sa=Math.sin(a),ce=Math.cos(e),se=Math.sin(e);
  const X=[ca,0,-sa],Y=[-sa*se,ce,-ca*se],D=[-sa*ce,-se,-ca*ce],h=q.width*c.height/c.width;
  const vec=(v,k)=>[v[0]*k,v[1]*k,v[2]*k,-(v[0]*q.x+v[2]*q.z)*k];
  const rows=[vec(X,2/q.width),vec(Y,2/h),vec(D,1/240)];
  const m=new Float32Array([0,1,2,3].flatMap(j=>[...rows.map(r=>r[j]),+(j===3)]));
  // Support-function test of the entire 3D AABB in clip space; guard by one output pixel.
  function sees(b,wrong=false){
    const [x,y,z,dx,dy,dz]=b;
    for(let k=0;k<3;k++){
      let radius=wrong?0:Math.abs(m[k])*dx+Math.abs(m[k+4])*dy+Math.abs(m[k+8])*dz;
      let mid=m[k]*x+m[k+4]*(wrong?0:y)+m[k+8]*z+m[k+12];
      if(Math.abs(mid)>1+radius+(wrong?0:(k===0?2/c.width:k===1?2/c.height:1e-5)))return false;
    }return true;
  }
  const size=b=>Math.max(...[0,1].map(k=>(Math.abs(m[k])*b[3]+Math.abs(m[k+4])*b[4]+Math.abs(m[k+8])*b[5])*(k?c.height:c.width)));
  return {sees,size,m,q,ppm:c.width/q.width};
}
function box(points){
  const lo=[Infinity,Infinity,Infinity],hi=lo.map(()=>-Infinity);
  for(const p of points)for(let j=0;j<3;j++){
    let h=p[j+3]||0;
    lo[j]=Math.min(lo[j],p[j]-h);hi[j]=Math.max(hi[j],p[j]+h);
  }
  return [...lo.map((v,j)=>(v+hi[j])*.5),...lo.map((v,j)=>(hi[j]-v)*.5)];
}
function objBounds(o,mesh){
  const [x,z,cs,sn,scale]=o.a,[bx,by,bz,hx,hy,hz]=mesh.bounds;
  return [x+cs*bx-sn*bz,by*scale,z+cs*bz+sn*bx,
    hx*Math.abs(cs)+hz*Math.abs(sn),hy*scale,hx*Math.abs(sn)+hz*Math.abs(cs)];
}

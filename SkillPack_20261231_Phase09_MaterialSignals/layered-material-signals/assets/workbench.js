'use strict';
const $=id=>document.getElementById(id);
const W=768,H=512,N=W*H*4,canvas=$('view');
const caption=['R 只定义釉漆覆盖。擦除会露出钢底，相关表面属性一起切换。','G 只在边缘或螺栓周围、且满足接触条件时露出钢底。','B 在左侧与右下角的允许区域生成氧化污斑。','A 只改粗糙度和法线。左侧灯塔区域已锁定。'];
let gl,program,images,textures,actors,instance=0,channel=3,tool=0,scope=1,drag=null;
let lastEdit=null;
const current=()=>actors[instance];
function note(msg,warn=false){$('state').textContent=msg;$('state').className=warn?'panel warn':'panel';}
const hex=x=>x.toString(16).toUpperCase().padStart(2,'0');
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const join=list=>{
  const arr=new Uint8Array(list.reduce((s,p)=>s+p.length,0));
  let i=0;for(const p of list){arr.set(p,i);i+=p.length;}return arr;
};
const asBytes=b64=>Uint8Array.from(atob(b64),c=>c.charCodeAt(0));
async function inflate(input,max){
  const dec=new Blob([input]).stream().pipeThrough(new DecompressionStream('deflate')).getReader();
  let size=0;const pieces=[];
  for(;;){
    const {done,value}=await dec.read();if(done)break;
    size+=value.byteLength;
    if(size>max){await dec.cancel();throw Error('解压尺寸超限');}
    pieces.push(value);
  }return join(pieces);
}
const crcLUT=Array.from({length:256},(_,i)=>{
  let a=i;for(let k=0;k<8;k++)a=(a>>>1)^((a&1)?0xedb88320:0);return a>>>0;
});
const crc=p=>{let n=0xffffffff;for(const x of p)n=(n>>>8)^crcLUT[(n^x)&255];return (n^0xffffffff)>>>0;};
const u32=n=>new Uint8Array([n>>>24,n>>>16,n>>>8,n]);
const magic=new Uint8Array([137,80,78,71,13,10,26,10]);
function chunk(name,data){
  const body=join([new TextEncoder().encode(name),data]);
  return join([u32(data.length),body,u32(crc(body))]);
}
async function encodePNG(raw,depth=8,type=6){
  const stride=W*(type===6?4:type===2?3:2),rows=new Uint8Array(stride*H+H);
  if(raw.length!==stride*H)throw Error('输出缓冲长度不匹配');
  for(let y=0;y<H;y++)rows.set(raw.subarray(y*stride,(y+1)*stride),y*(stride+1)+1);
  const zip=await new Response(new Blob([rows]).stream().pipeThrough(new CompressionStream('deflate'))).arrayBuffer();
  return new Blob([magic,chunk('IHDR',join([u32(W),u32(H),new Uint8Array([depth,type,0,0,0])])),
    chunk('IDAT',new Uint8Array(zip)),chunk('IEND',new Uint8Array())],{type:'image/png'});
}
async function decodePNG(file){
  if(!file || file.size>3*1024*1024)throw Error('仅接收不超过 3 MiB 的本规格 PNG');
  const src=new Uint8Array(await file.arrayBuffer()),buf=new DataView(src.buffer);
  if(!magic.every((x,i)=>src[i]===x))throw Error('文件头不是 PNG');
  let p=8,header=false,end=false;const ids=[];
  while(p+12<=src.length){
    const n=buf.getUint32(p),tag=String.fromCharCode(...src.slice(p+4,p+8));
    if(p+12+n>src.length||crc(src.subarray(p+4,p+8+n))!==buf.getUint32(p+n+8))throw Error('数据截断或 CRC 错误');
    const q=p+8;
    if(tag==='IHDR'){
      if(p!==8||n!==13||buf.getUint32(q)!==W||buf.getUint32(q+4)!==H||
         ![8,6,0,0,0].every((x,j)=>src[q+8+j]===x))throw Error('需要非交错、768 × 512 的 RGBA8 PNG');
      header=true;
    }else if(!header)throw Error('缺少图像头');
    else if(tag==='IDAT')ids.push(src.subarray(q,q+n));
    else if(tag==='IEND'){end=n===0&&p+12===src.length;break;}
    else if(tag==='acTL'||tag==='tRNS'||(tag[0]===tag[0].toUpperCase()&&tag!=='PLTE'))throw Error('不支持的 PNG 区块');
    p+=12+n;
  }
  if(!header||!end||!ids.length)throw Error('PNG 内容不完整');
  const data=await inflate(join(ids),N+H);
  if(data.length!==N+H)throw Error('扫描行长度不匹配');
  const dst=new Uint8Array(N),stride=W*4;
  let off=0;
  for(let y=0;y<H;y++){
    const flag=data[off++];if(flag>4)throw Error('未知 PNG 滤波器');
    for(let x=0;x<stride;x++){
      const i=y*stride+x,a=x>=4?dst[i-4]:0,b=y?dst[i-stride]:0,c=y&&x>=4?dst[i-stride-4]:0;
      let adjust=0;
      if(flag===1)adjust=a;
      if(flag===2)adjust=b;
      if(flag===3)adjust=(a+b)>>1;
      if(flag===4){
        const pa=Math.abs(b-c),pb=Math.abs(a-c),pc=Math.abs(a+b-2*c);
        adjust=(pa<=pb&&pa<=pc)?a:pb<=pc?b:c;
      }
      dst[i]=data[off++]+adjust;
    }
  }return dst;
}
function shader(type,src){
  const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);
  if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;
}
const uni=k=>gl.getUniformLocation(program,k);
function initialize(){
  gl=canvas.getContext('webgl2',{alpha:false,depth:false,stencil:false,antialias:false,premultipliedAlpha:false,preserveDrawingBuffer:true});
  if(!gl)throw Error('需要启用 WebGL2 的浏览器');
  gl.disable(gl.DITHER);gl.disable(gl.BLEND);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);
  program=gl.createProgram();
  gl.attachShader(program,shader(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){vec2 v=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(v*2.-1.,0.,1.);}'));
  gl.attachShader(program,shader(gl.FRAGMENT_SHADER,$('frag').textContent));
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const info=gl.getExtension('WEBGL_debug_renderer_info');
  const renderer=info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER);
  $('device').textContent='WebGL2 · '+renderer;
  textures=Object.keys(images).map((key,i)=>{
    const t=gl.createTexture();gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,t);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,W,H,0,gl.RGBA,gl.UNSIGNED_BYTE,images[key]);
    gl.uniform1i(uni(key),i);return t;
  });
}
function upload(){
  gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,textures[0]);
  gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,current().data);
}
function draw(pass=+$('pass').value){
  if(pass<20){
    const capable=!!gl.getExtension('EXT_color_buffer_float');
    const standard=!+$('variant').value&&scope===1&&!+$('split').value;
    $('pbr').disabled=!(capable&&standard);
    $('pbrhelp').textContent=!capable?'当前设备缺少浮点颜色缓冲。仍可导出 RGBA。':!standard?
      '导出 PBR 前，请选标准算法、局部湿润、左侧对照 0%。':'含底色、ORM、GL 与 DX 法线、相对高度和独立遮罩。';
  }
  gl.uniform1i(uni('uPass'),pass);
  gl.uniform1i(uni('uChannel'),channel);gl.uniform1i(uni('uWet'),scope);
  gl.uniform1i(uni('uVariant'),+$('variant').value);
  gl.uniform1f(uni('uLight'),+$('light').value/100);
  gl.uniform1f(uni('uSplit'),+$('split').value/100);
  gl.viewport(0,0,W,H);gl.drawArrays(gl.TRIANGLES,0,3);
}
function surface(pass){
  // Float readback is optional for the user interface and required by the test.
  if(!gl.getExtension('EXT_color_buffer_float'))throw Error('需要 EXT_color_buffer_float 才能复验');
  const fb=gl.createFramebuffer(),tex=gl.createTexture();
  gl.activeTexture(gl.TEXTURE0+8);gl.bindTexture(gl.TEXTURE_2D,tex);
  gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,W,H);
  gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,0);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('浮点缓冲区不可用');
  draw(pass);
  const arr=new Float32Array(N);
  gl.readPixels(0,0,W,H,gl.RGBA,gl.FLOAT,arr);
  const error=gl.getError();
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(fb);gl.deleteTexture(tex);
  draw();
  if(error!==gl.NO_ERROR)throw Error('WebGL readPixels '+error);
  return arr;
}
const groupValue=(id,x)=>$(id).querySelectorAll('button').forEach(el=>el.setAttribute('aria-pressed',String(+el.dataset.v===x)));
function group(id,cb){
  $(id).querySelectorAll('button').forEach(el=>el.onclick=()=>{
    if(drag)return;
    const x=+el.dataset.v;groupValue(id,x);cb(x);draw();
  });
}
function historyState(){
  $('undo').disabled=current().undo.length===0;$('redo').disabled=current().redo.length===0;
  const z=current().selection;
  $('selectinfo').textContent=z?'选区 '+(z[2]-z[0])+' × '+(z[3]-z[1])+' px':'未框选';
  $('box').style.display=z?'block':'none';
  if(z)Object.assign($('box').style,{left:z[0]/W*100+'%',top:z[1]/H*100+'%',width:(z[2]-z[0])/W*100+'%',height:(z[3]-z[1])/H*100+'%'});
}
function commit(before,msg){
  const a=current();let n=0;
  for(let i=0;i<N;i++)if(before[i]!==a.data[i])n++;
  if(n){
    a.revision++;a.undo.push(before);if(a.undo.length>12)a.undo.shift();a.redo.length=0;
    note(msg+' · '+n.toLocaleString('en-US')+' 个通道字节发生变化');
  }else note('本次未写入。检查框选、允许范围或当前通道是否已达到目标值。',true);
  lastEdit={n,channel,instance};historyState();upload();draw();
}
function travel(from,to){
  if(drag)return;const a=current();if(!a[from].length)return;
  a.revision++;a[to].push(a.data);a.data=a[from].pop();historyState();upload();draw();
  note((from==='undo'?'已撤销':'已重做')+'本实例的一次遮罩修改。');
}
function gates(i,c){
  const d=images.uLimits;
  return c===0||c===1&&d[i]&&d[i+1]||c===2&&d[i+2]||c===3&&d[i+3];
}
function dab(cx,cy){
  const {c,r,s,erase}=drag,a=current(),bound=a.selection||[0,0,W,H];
  const left=Math.max(bound[0],Math.floor(cx-r)),right=Math.min(bound[2],Math.ceil(cx+r));
  const top=Math.max(bound[1],Math.floor(cy-r)),bottom=Math.min(bound[3],Math.ceil(cy+r));
  for(let y=top;y<bottom;y++)for(let x=left;x<right;x++){
    const i=(y*W+x)*4;if(!gates(i,c))continue;
    const d=Math.hypot(x+.5-cx,y+.5-cy)/r;
    const f=s*clamp((1-d)*2.3,0,1);
    if(f>0)a.data[i+c]=Math.round(a.data[i+c]*(1-f)+(erase?0:255)*f);
  }
}
function coords(e){
  const r=canvas.getBoundingClientRect();
  return [clamp((e.clientX-r.x)*W/r.width,0,W-.001),clamp((e.clientY-r.y)*H/r.height,0,H-.001)];
}
function cursor(x,y){
  const rad=+$('radius').value;
  Object.assign($('ring').style,{display:tool===2?'none':'block',left:x/W*100+'%',top:y/H*100+'%',
    width:2*rad/W*100+'%',height:2*rad/H*100+'%'});
  const i=(Math.floor(y)*W+Math.floor(x))*4;
  $('probe').textContent='['+Math.floor(x)+', '+Math.floor(y)+']　RGBA '+Array.from(current().data.slice(i,i+4)).join(' · ')+(gates(i,channel)?'　可写':'　锁定');
}
function down(e){
  if(e.button!==0||drag)return;
  e.preventDefault();canvas.setPointerCapture(e.pointerId);
  const [x,y]=coords(e);
  drag={id:e.pointerId,c:channel,r:+$('radius').value,s:+$('strength').value/100,erase:tool===1,
    start:[x,y],last:[x,y],before:current().data.slice(),prev:current().selection};
  if(tool!==2){dab(x,y);upload();draw();}cursor(x,y);
}
function move(e){
  const [x,y]=coords(e);cursor(x,y);if(!drag||drag.id!==e.pointerId)return;
  if(tool===2){
    const [a,b]=drag.start;
    current().selection=[Math.floor(Math.min(a,x)),Math.floor(Math.min(b,y)),Math.ceil(Math.max(a,x)),Math.ceil(Math.max(b,y))];
    historyState();return;
  }
  const [a,b]=drag.last;const l=Math.hypot(x-a,y-b),steps=Math.ceil(l/Math.max(.9,drag.r*.22));
  for(let i=1;i<=steps;i++)dab(a+(x-a)*i/steps,b+(y-b)*i/steps);
  drag.last=[x,y];upload();draw();
}
function finish(e){
  if(!drag||drag.id!==e.pointerId)return;
  if(e.type==='pointercancel'||e.type==='lostpointercapture'){
    current().selection=drag.prev;current().data=drag.before;note('已回滚被中断的笔触。');historyState();upload();draw();
  }else{
    move(e);
    if(tool===2){
      note('框选只限制本实例后续笔触，不更改已有遮罩。');
      tool=0;groupValue('tool',0);
    }else commit(drag.before,'实例 0'+(instance+1)+' · '+('RGBA'[channel])+' 通道');
  }
  drag=null;
}
async function boot(){
  if(typeof DecompressionStream==='undefined'||typeof CompressionStream==='undefined')throw Error('需要支持 Compression Streams 的现代浏览器');
  const payload=JSON.parse($('payload').textContent);
  images={};for(const [key,b64] of Object.entries(payload)){
    const data=await inflate(asBytes(b64),N);
    if(data.length!==N)throw Error('数据尺寸错误');images[key]=data;
  }
  actors=[0,1].map(i=>{
    const bytes=images.uEffects.slice();if(i)for(let j=3;j<N;j+=4)bytes[j]=0;
    return {data:bytes,initial:bytes.slice(),undo:[],redo:[],selection:null,revision:0};
  });
  initialize();upload();draw();historyState();$('loading').style.display='none';
  group('target',v=>{instance=v;historyState();upload();note('实例 0'+(v+1)+' · 遮罩与撤销记录相互独立。');});
  group('channel',v=>{channel=v;$('channelhint').textContent=caption[v];});
  group('scope',v=>{scope=v;note(v===2?'整板仅预览全部湿润，导出数据不变。':v===0?'湿润强度预览已归零。':'湿润强度来自独立 A 通道与允许范围。',v===2);});
  group('tool',v=>{tool=v;$('ring').style.display='none';});
  for(const id of ['radius','strength','light','split'])$(id).oninput=()=>{
    $('radiusValue').textContent=$('radius').value+' px';$('strengthValue').textContent=$('strength').value+'%';
    $('lightValue').textContent=(+$('light').value/100).toFixed(2);$('splitValue').textContent=$('split').value+'%';
    $('cut').style.display=+$('split').value>0?'block':'none';$('cut').style.left=$('split').value+'%';draw();
  };
  $('pass').onchange=()=>draw();
  $('variant').onchange=()=>{note(+$('variant').value?'当前对照仅改变解算结果与预览，不会改写原始字节。':'标准分层已恢复。',!!+$('variant').value);draw();};
  $('clear').onclick=()=>{if(!drag){current().selection=null;historyState();note('已取消本实例框选。通道数据不变。');}};
  $('reset').onclick=()=>{if(!drag){const old=current().data;current().data=current().initial.slice();commit(old,'已还原本实例');}};
  $('undo').onclick=()=>travel('undo','redo');$('redo').onclick=()=>travel('redo','undo');
  canvas.onpointerdown=down;canvas.onpointermove=move;canvas.onpointerup=finish;
  canvas.onpointercancel=finish;canvas.onlostpointercapture=finish;
  canvas.onpointerleave=()=>{$('ring').style.display='none';};
  $('pbr').onclick=async()=>{
    if(drag||$('pbr').disabled)return;
    try{await packPBR();}catch(e){note(e.message,true);}
  };
  $('save').onclick=async()=>{
    try{
      if(drag)return;
      const id=instance,blob=await encodePNG(current().data.slice()),href=URL.createObjectURL(blob);
      const link=document.createElement('a');link.download='NorthQuay_0'+(id+1)+'_effects.png';link.href=href;link.click();
      setTimeout(()=>URL.revokeObjectURL(href),5000);note('已交给浏览器下载 · RGBA8 独立数据 PNG。');
    }catch(e){note(e.message,true);}
  };
  $('load').onchange=async()=>{
    const id=instance,version=current().revision,snapshot=current().data,filename=$('load').files[0];
    $('load').value='';if(!filename)return;
    try{
      const next=await decodePNG(filename);
      if(id!==instance||version!==current().revision||snapshot!==current().data||drag)throw Error('实例或笔触已改变，请重新导入');
      current().data=next;commit(snapshot,'已导入整张遮罩，可撤销');
    }catch(e){note(e.message,true);}
  };
  window.P09={read:surface,bytes:()=>current().data.slice(),lastEdit:()=>lastEdit,selection:()=>current().selection,
    capabilities:()=>({renderer:$('device').textContent,float:!!gl.getExtension('EXT_color_buffer_float'),
    unpack:gl.getParameter(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL),error:gl.getError()})};
}
boot().catch(e=>{$('loading').textContent='工作台未启动 · '+e.message;window.failed=e.message;console.error(e);});


// ZIP STORE keeps already-deflated PNGs intact and requires no online dependency.
function zipStore(files){
  const le2=n=>new Uint8Array([n,n>>>8]),le4=n=>new Uint8Array([n,n>>>8,n>>>16,n>>>24]);
  const entries=[],central=[];let pos=0;
  for(const [name,bytes] of files){
    const filename=new TextEncoder().encode(name);
    const data=join([le2(20),le2(0),le2(0),le2(0),le2(33),le4(crc(bytes)),le4(bytes.length),le4(bytes.length),le2(filename.length),le2(0)]);
    const item=join([le4(0x04034b50),data,filename,bytes]);
    entries.push(item);
    central.push(join([le4(0x02014b50),le2(20),data,le2(0),le2(0),le2(0),le4(0),le4(pos),filename]));
    pos+=item.length;
  }
  const index=join(central);
  return new Blob([...entries,index,join([le4(0x06054b50),le2(0),le2(0),le2(files.length),le2(files.length),le4(index.length),le4(pos),le2(0)])],{type:'application/zip'});
}
let packing=false;
async function packPBR(){
  if(packing)return;
  packing=true;
  try{
    note('正在从浮点着色结果导出 PBR 贴图…');
    const id=instance,mask=current().data.slice(),rmh=surface(22),n=surface(23),bc=surface(24);
    const color=new Uint8Array(W*H*3),orm=color.slice(),glN=color.slice(),dxN=color.slice(),relief=new Uint8Array(W*H*2);
    const byte=x=>Math.round(255*clamp(x,0,1));
    const srgb=x=>x<=.0031308?x*12.92:1.055*Math.pow(x,1/2.4)-.055;
    for(let i=0;i<W*H;i++){
      const j=((H-1-Math.floor(i/W))*W+(i%W))*4;
      for(let k=0;k<3;k++){
        color[i*3+k]=byte(srgb(bc[j+k]));glN[i*3+k]=byte(n[j+k]);
        dxN[i*3+k]=k===1?255-glN[i*3+k]:glN[i*3+k];
      }
      orm.set([255,byte(rmh[j]),byte(rmh[j+1])],3*i);
      const h=Math.round(65535*clamp(rmh[j+2]/.26,0,1));relief[2*i]=h>>>8;relief[2*i+1]=h;
    }
    const files=[];
    for(const [name,data,d,t] of [['BaseColor_sRGB',color,8,2],['ORM_linear',orm,8,2],['Normal_GL',glN,8,2],
      ['Normal_DX',dxN,8,2],['Relief_U16',relief,16,0],['Effects_RGBA8',mask,8,6]]){
      const png=await encodePNG(data,d,t);
      files.push([name+'.png',new Uint8Array(await png.arrayBuffer())]);
    }
    const meta={schema:1,asset:'NorthQuay_07',instance:id+1,resolution:[W,H],scope:'local',variant:'standard',
      uv:'unique, top-down image rows',BaseColor:'sRGB',ORM:['constant white placeholder, no AO bake','roughness','metallic'],
      Normal_GL:'tangent +Y, linear',Normal_DX:'tangent -Y, linear, G8 = 255 - GL.G8',
      Relief_U16:'0..65535 = 0..0.26 nominal mm, no geometry displacement',
      Effects_RGBA8:['enamel','wear','stain','rain'],alpha_is_data:true};
    files.push(['material.json',new TextEncoder().encode(JSON.stringify(meta,null,2)+'\n')]);
    const href=URL.createObjectURL(zipStore(files)),link=document.createElement('a');
    link.href=href;link.download='NorthQuay_0'+(id+1)+'_PBR.zip';link.click();
    setTimeout(()=>URL.revokeObjectURL(href),5000);
    note('实例 0'+(id+1)+' 的贴图包已交给浏览器下载。ORM 红通道为常量白，未烘焙 AO。');
  }finally{packing=false;}
}


() => {
  // Original and edited A through real WebGL2 mip generation. Quad samples
  // map the coarse measurements back to base texels for leakage counts.
  const w=768,h=512,box=P09.selection(),cv=document.createElement('canvas');
  cv.width=w;cv.height=h;
  const g=cv.getContext('webgl2',{alpha:false,antialias:false});
  g.disable(g.BLEND);g.disable(g.DITHER);
  g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);
  const program=g.createProgram();
  function shader(kind,source){
    const s=g.createShader(kind);g.shaderSource(s,source);g.compileShader(s);
    if(!g.getShaderParameter(s,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(s));
    g.attachShader(program,s);
  }
  shader(g.VERTEX_SHADER,"#version 300 es\nvoid main(){vec2 v=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(v*2.-1.,0.,1.);}");
  shader(g.FRAGMENT_SHADER,"#version 300 es\n"+
    "precision highp float;precision highp int;precision highp sampler2D;"+
    "uniform sampler2D beforeTex,afterTex;uniform ivec4 roi;uniform int level,filterMode;out vec4 result;"+
    "void main(){ivec2 p=ivec2(gl_FragCoord.xy);ivec2 c=p/(1<<level);vec2 uv=gl_FragCoord.xy/vec2(textureSize(beforeTex,0));"+
    "float b=filterMode==0?texelFetch(beforeTex,c,level).a:textureLod(beforeTex,uv,float(level)).a;"+
    "float a=filterMode==0?texelFetch(afterTex,c,level).a:textureLod(afterTex,uv,float(level)).a;"+
    "bool ok=all(greaterThanEqual(p,roi.xy))&&all(lessThan(p,roi.zw));result=vec4(b,a,ok?a:b,1.);}");
  g.linkProgram(program);if(!g.getProgramParameter(program,g.LINK_STATUS))throw Error(g.getProgramInfoLog(program));
  g.useProgram(program);g.uniform4iv(g.getUniformLocation(program,'roi'),box);
  for(const [k,a] of [window.p09Before,P09.bytes()].entries()){
    const t=g.createTexture();g.activeTexture(g.TEXTURE0+k);g.bindTexture(g.TEXTURE_2D,t);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_NEAREST);
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);
    for(const s of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,s,g.CLAMP_TO_EDGE);
    g.texImage2D(g.TEXTURE_2D,0,g.RGBA8,w,h,0,g.RGBA,g.UNSIGNED_BYTE,a);
    g.generateMipmap(g.TEXTURE_2D);g.uniform1i(g.getUniformLocation(program,k?'afterTex':'beforeTex'),k);
  }
  const data=new Uint8Array(w*h*4),results=[];
  for(const mode of [0,1])for(const lod of [0,1,2,3,4]){
    g.uniform1i(g.getUniformLocation(program,'level'),lod);
    g.uniform1i(g.getUniformLocation(program,'filterMode'),mode);
    g.drawArrays(g.TRIANGLES,0,3);g.readPixels(0,0,w,h,g.RGBA,g.UNSIGNED_BYTE,data);
    let inside=0,spill=0,guard=0,badInside=0,peak=0;
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      const base=(y*w+x)*4,delta=Math.abs(data[base+1]-data[base]);
      if(x>=box[0]&&x<box[2]&&y>=box[1]&&y<box[3]){
        if(delta>0)inside++;if(data[base+1]!==data[base+2])badInside++;
      }else{
        if(delta>0)spill++;if(data[base]!==data[base+2])guard++;peak=Math.max(peak,delta);
      }
    }
    results.push({lod,mode:mode?'bilinear':'nearest',inside,spill,guard,badInside,peak});
  }
  if(g.getError()!==g.NO_ERROR)throw Error('WebGL mip operation failed');
  return results;
}

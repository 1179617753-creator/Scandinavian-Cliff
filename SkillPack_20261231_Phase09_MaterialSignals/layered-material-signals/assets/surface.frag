#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
uniform sampler2D uEffects,uLimits,uSurface,uSteel,uEnamel,uSteelN,uEnamelN,uDetailN;
uniform int uPass,uChannel,uWet,uVariant;
uniform float uLight,uSplit;
out vec4 pixel;
const vec3 UP=vec3(0.,0.,1.);
const float PI=3.14159265358979;

vec3 lin(vec3 c){
  return mix(pow((c+.055)/1.055,vec3(2.4)),c/12.92,lessThanEqual(c,vec3(.04045)));
}
vec3 srgb(vec3 c){
  return mix(1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,c*12.92,lessThanEqual(c,vec3(.0031308)));
}
vec3 readN(sampler2D tex,ivec2 p){return normalize(texelFetch(tex,p,0).rgb*2.-1.);}
vec3 reorient(vec3 base,vec3 grain){
  vec3 axis=base+UP, reflected=grain*vec3(-1.,-1.,1.);
  return normalize(axis*dot(axis,reflected)-reflected*axis.z);
}
vec3 lightTerm(vec3 b,float r,float m,vec3 n,vec3 p,vec3 pos,vec3 radiance){
  vec3 l=normalize(pos-p),v=UP,h=normalize(l+v);
  float nl=max(dot(n,l),.00001),nv=max(n.z,.00001),nh=max(dot(n,h),0.);
  float a2=max(r*r*r*r,.0001),z=nh*nh*(a2-1.)+1.;
  float D=a2/(PI*z*z);
  float G=.5/(nl*sqrt(a2+(1.-a2)*nv*nv)+nv*sqrt(a2+(1.-a2)*nl*nl));
  vec3 f0=mix(vec3(.04),b,m);
  vec3 F=f0+(1.-f0)*pow(1.-clamp(dot(v,h),0.,1.),5.);
  return radiance*nl*((1.-m)*(1.-F)*b/PI+F*D*G);
}
void main(){
  ivec2 dim=textureSize(uEffects,0);
  ivec2 p=ivec2(int(gl_FragCoord.x),dim.y-1-int(gl_FragCoord.y));
  vec4 m=texelFetch(uEffects,p,0),gate=texelFetch(uLimits,p,0),s=texelFetch(uSurface,p,0);
  vec4 stored=m;
  vec2 uv=gl_FragCoord.xy/vec2(dim);
  if(uVariant==1)m.rgb=lin(m.rgb);
  float shift=clamp((s.g-s.r)/.30,-1.,1.);
  float cov=smoothstep(0.,1.,(m.r-.5+.26*shift)/.40+.5);
  if(uVariant==2)cov=m.r;
  float chip=m.g*(uVariant==3?1.:gate.r*gate.g);
  float coat=cov*(1.-chip), oxide=m.b*(uVariant==4?1.:gate.b);
  vec3 steel=lin(texelFetch(uSteel,p,0).rgb),enamel=lin(texelFetch(uEnamel,p,0).rgb);
  vec3 bc=mix(mix(steel,enamel,coat),vec3(.075,.031,.012),oxide);
  float metallic=(1.-coat)*(1.-oxide);
  float heightMM=mix(.20*s.r,.20*s.g+.06,coat);
  float dry=mix(mix(s.b,s.a,coat),.84,oxide);
  vec3 base=normalize(mix(readN(uSteelN,p),readN(uEnamelN,p),coat));
  vec3 grain=readN(uDetailN,p);
  vec3 n=uVariant==5?normalize(base+grain):reorient(base,grain);
  if(uVariant==6)n.y=-n.y;
  float wet=uWet==0?0.:uWet==2?1.:m.a*(uVariant==7?1.:gate.a);
  if(uv.x<uSplit)wet=0.;
  float r=mix(dry,.125,wet);
  n=normalize(mix(n,UP,.84*wet));
  if(uPass==20){pixel=stored;return;}
  if(uPass==21){pixel=vec4(cov,coat,chip,oxide);return;}
  if(uPass==22){pixel=vec4(r,metallic,heightMM,wet);return;}
  if(uPass==23){pixel=vec4(n*.5+.5,1.);return;}
  if(uPass==24){pixel=vec4(bc,1.);return;}
  vec3 c=vec3(0.);
  if(uPass==0){
    vec3 pos=vec3((uv-.5)*vec2(1.5,1.),0.);
    vec3 lit=bc*mix(.23,.40,metallic)
      +lightTerm(bc,r,metallic,n,pos,vec3(uLight,-.06,.87),vec3(1.62,1.86,2.1))
      +lightTerm(bc,r,metallic,n,pos,vec3(-1.56,1.,1.35),vec3(1.88,1.49,1.24));
    c=srgb(lit/(1.+lit));
  }else if(uPass==1)c=srgb(bc);
  else if(uPass==2)c=vec3(r);
  else if(uPass==3)c=vec3(metallic);
  else if(uPass==4)c=n*.5+.5;
  else if(uPass==5)c=vec3(heightMM/.26);
  else if(uPass==6)c=vec3(stored[uChannel]);
  else if(uPass==7)c=vec3(vec4(coat,chip,oxide,wet)[uChannel]);
  else if(uPass==8)c=vec3(vec4(1.,gate.r*gate.g,gate.b,gate.a)[uChannel]);
  pixel=vec4(c,1.);
}

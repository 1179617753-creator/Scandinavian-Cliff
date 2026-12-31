/* Read GLBs with the actual three.js GLTFLoader and AnimationMixer.
   Native Blender XYZ float32 triples (frames x gids) arrive on stdin. */
'use strict';
const fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const {resolve,dirname}=require('node:path');
const localImport=path=>import(pathToFileURL(path).href);
async function main(){
  const [file,ns,nv]=process.argv.slice(2);
  const samples=Number(ns),count=Number(nv);
  const root=resolve(dirname(require.resolve('three')),'..');
  const T=await localImport(resolve(root,'build','three.module.js'));
  const {GLTFLoader}=await localImport(resolve(root,'examples/jsm/loaders/GLTFLoader.js'));
  const buf=fs.readFileSync(file);
  const ref=fs.readFileSync(0);
  const floats=new Float32Array(ref.buffer.slice(ref.byteOffset,ref.byteOffset+ref.byteLength));
  if(floats.length!==samples*count*3 || require('node:os').endianness()!=='LE') throw Error('Bad stdin dimensions or byte order.');
  const model=await new GLTFLoader().parseAsync(buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.byteLength),'');
  if(model.animations.length!==1) throw Error('Expected one clip.');
  const scene=model.scene,clip=model.animations[0],meshes=[];
  scene.traverse(o=>{if(o.isSkinnedMesh)meshes.push(o);});
  if(!meshes.length) throw Error('Missing skin');
  const mixer=new T.AnimationMixer(scene);
  const action=mixer.clipAction(clip);
  action.setLoop(T.LoopOnce,1);
  action.clampWhenFinished=true;
  action.play();
  const v=new T.Vector3();
  let max=0,rss=0,tests=0,worst={},maxSumError=0;
  const unique=new Set(),profile=[];
  for(const o of meshes){
    const a=o.geometry.attributes;
    const nb=o.skeleton.bones.length;
    if(nb!==14 || !a._gid || !a.skinWeight) throw Error('Unexpected skin layout');
    profile.push({rows:a.position.count,bones:nb});
    for(let i=0;i<a.position.count;i++){
      const w=a.skinWeight;
      maxSumError=Math.max(maxSumError,Math.abs(w.getX(i)+w.getY(i)+w.getZ(i)+w.getW(i)-1));
      unique.add(a._gid.getX(i));
    }
  }
  if(unique.size!==count || Math.min(...unique)!==0 || Math.max(...unique)!==count-1) throw Error('GID coverage');
  const peaks=[];
  for(let f=0;f<samples;f++){
    let peak=0;
    mixer.setTime(Math.min(f/60,clip.duration));
    scene.updateMatrixWorld(true);
    for(const o of meshes){
      const a=o.geometry.attributes;
      for(let i=0;i<a.position.count;i++){
        v.fromBufferAttribute(a.position,i);
        o.applyBoneTransform(i,v);
        v.applyMatrix4(o.matrixWorld);
        const id=a._gid.getX(i),idx=(f*count+id)*3;
        const dx=v.x-floats[idx],dy=v.y-floats[idx+2],dz=v.z+floats[idx+1];
        const err=dx*dx+dy*dy+dz*dz;
        if(!Number.isFinite(err)) throw Error('Nonfinite error');
        if(err>max){max=err;worst={gid:id,frame:f/2};}
        peak=Math.max(peak,err);
        rss+=err;
        tests++;
      }
    }
    peaks.push(Math.sqrt(peak));
  }
  process.stdout.write(JSON.stringify({node:process.version,revision:T.REVISION,clip:clip.name,duration_s:clip.duration,
    tracks:clip.tracks.length,meshes:meshes.length,gids:unique.size,profile,post_load_sum_error:maxSumError,
    tests,max_m:Math.sqrt(max),rms_m:Math.sqrt(rss/tests),worst,peak_per_sample_m:peaks}));
}
main().catch(e=>{console.error(e);process.exitCode=1;});

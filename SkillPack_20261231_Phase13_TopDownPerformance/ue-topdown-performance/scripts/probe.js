"use strict";
// Batch and compress raw, unmodified readPixels payloads for the local driver.
async function zipRaw(bytes){
  let stream=new Blob([bytes]).stream().pipeThrough(new CompressionStream("gzip"));
  const data=new Uint8Array(await new Response(stream).arrayBuffer());
  let chunks=[];
  for(let i=0;i<data.length;i+=24576)chunks.push(String.fromCharCode(...data.subarray(i,i+24576)));
  return btoa(chunks.join(''));
}
function newProbe(c){
  const r=makeRenderer(c),cams=c.cameras.map(q=>camera(c,q)),main=cams[0];
  const modes=['individual','global',...c.tileMetres.map(n=>'tile'+n),'compact','wrong','micro'];
  function capture(p,cam){
    const s=r.render(p,cam,false),color=r.read(),b=r.render(p,cam,true),ids=r.read();
    if(JSON.stringify(s)!==JSON.stringify(b))throw Error('submission changed during ID capture');
    return {s,color,ids};
  }
  function meta(){
    return {environment:r.environment,meshes:r.meshLedger,textures:r.texLedger,scene:r.catalog(),
      hero:r.hero,calibration:r.calibration(main),cameras:cams.map(cam=>({name:cam.q.name,matrix:[...cam.m],
        conservativeCandidates:r.rows.filter(o=>cam.sees(o.bounds)).map(o=>o.id),
        projectedPx:r.rows.map(o=>cam.size(o.bounds))}))};
  }
  async function captureCam(i){
    const cam=cams[i],entries=[];
    for(let method of modes){
      const p=r.plan(method,cam);
      const {s,color,ids}=capture(p,cam);
      entries.push({method,stats:s,instanceBytes:p.bytes,cells:p.cells.size,
        color:await zipRaw(color),ids:await zipRaw(ids)});
      r.release(p);
    }
    for(let t of [...c.lodThresholdsPx,1e6]){
      let p=r.plan('tile'+c.mainTileMetres,cam,t);
      const {s,color,ids}=capture(p,cam);
      entries.push({method:t===1e6?'forceLow':'lod'+t,stats:s,instanceBytes:p.bytes,cells:p.cells.size,
        chosenLow:[...p.cells.values()].reduce((n,b)=>n+b.countLo,0),
        color:await zipRaw(color),ids:await zipRaw(ids)});
      r.release(p);
    }
    r.check();return entries;
  }
  async function replacement(){
    let p=r.plan('tile'+c.mainTileMetres,main),entries=[];
    const snapshots=async(name,operation)=>{
      const buffers={};
      for(const [key,b] of p.cells)buffers[key]={bytes:await zipRaw(r.rawBuffer(b)),
        groups:b.groups.map(g=>[g.name,g.start,g.n])};
      const views={};
      for(let cam of cams){
        const {s,color,ids}=capture(p,cam);
        views[cam.q.name]={s,color:await zipRaw(color),ids:await zipRaw(ids)};
      }
      entries.push({name,operation,buffers,views,scene:r.catalog()});
    };
    await snapshots('before',null);
    await snapshots('after',r.replace(p,r.hero,'fir'));
    await snapshots('rollback',r.replace(p,r.hero,'alder'));
    r.release(p);r.check();return entries;
  }
  async function transparency(){
    const p=r.plan('tile'+c.mainTileMetres,main),entries=[];
    for(const args of [['loose',1,1],['tight',.56,1],['stress',1,c.stressLayers],['mask',.56,1,true]]){
      let a=r.captureDeck(p,main,...args);
      for(let k of ['color','cover','depthWrite'])if(a[k])a[k]=await zipRaw(a[k]);
      entries.push(a);
    }
    r.release(p);return entries;
  }
  function measure(session){
    const q=c.timing;
    const plans=q.methods.map(name=>{
      const start=performance.now(),p=r.plan(name,main);r.sync();
      return {name,p,oneSetupMs:performance.now()-start,instanceBytes:p.bytes};
    });
    const out=[],warm=[];
    const n=plans.length;
    // Balanced Latin rotations. Reverse alternate cycles to vary predecessor effects.
    for(let k=-q.warmups;k<q.rounds;k++){
      const round=k<0?k+q.warmups:k;
      const dir=(Math.floor(round/n)+session)%2===0?1:-1;
      for(let j=0;j<n;j++){
        const {p,name}=plans[(dir*j+round+session*2+n)%n];
        let t=performance.now();
        const s=r.render(p,main);
        let issued=performance.now();
        r.sync();
        let done=performance.now();
        r.check();
        (k<0?warm:out).push({session,round:k,position:j,method:name,
          issueMs:issued-t,syncMs:done-issued,wallMs:done-t,calls:s.calls,triangles:s.triangles,
          submitted:s.submitted,streamedBytes:s.streamedBytes});
      }
    }
    plans.forEach(a=>r.release(a.p));
    return {setup:plans.map(({p,...a})=>a),samples:out,warmups:warm};
  }
  async function singleSpecies(){
    const entries=[],selection=r.rows.filter(o=>o.species==='fir');
    for(let method of ['individual','global','tile'+c.mainTileMetres,'compact']){
      let p=r.plan(method,main,0,selection);
      let {s,color,ids}=capture(p,main);
      entries.push({method,total:selection.length,stats:s,instanceBytes:p.bytes,
        color:await zipRaw(color),ids:await zipRaw(ids)});
      r.release(p);
    }
    return entries;
  }
  function travel(){
    const route=[];
    const ref=r.plan('global',main),tile=r.plan('tile'+c.mainTileMetres,main);
    for(let i=0;i<13;i++){
      const t=i/12;
      let q={x:(t-.5)*31,z:8*Math.sin(t*TAU),width:36+t*49,yaw:44+(t-.5)*58,elevation:48+14*t};
      let cam=camera(c,q);
      const a=capture(ref,cam),b=capture(tile,cam);
      let deltaRGB=0,deltaID=0,seen=new Set;
      for(let j=0;j<a.color.length;j+=4){
        const id=a.ids[j]+256*a.ids[j+1]+65536*a.ids[j+2];
        if(id)seen.add(id);
        if(a.color[j]!==b.color[j]||a.color[j+1]!==b.color[j+1]||a.color[j+2]!==b.color[j+2])deltaRGB++;
        if(a.ids[j]!==b.ids[j]||a.ids[j+1]!==b.ids[j+1]||a.ids[j+2]!==b.ids[j+2])deltaID++;
      }
      route.push({step:i,...q,deltaRGB,deltaID,visible:seen.size,submitted:b.s.submitted,triangles:b.s.triangles,
        calls:b.s.calls,cellCount:b.s.cellsPassed,globalCalls:a.s.calls,globalTriangles:a.s.triangles});
    }
    r.release(ref);r.release(tile);r.check();return route;
  }
  return {meta,captureCam,replacement,transparency,measure,singleSpecies,travel};
}

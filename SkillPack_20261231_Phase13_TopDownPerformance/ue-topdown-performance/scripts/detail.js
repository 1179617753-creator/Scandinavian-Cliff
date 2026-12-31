"use strict";
// Follow-up on the unchanged fixture. Reuse the exact tile buffers and their offsets;
// each non-empty (tile,mesh) gets its own conservative bound instead of the whole tile's.
function detail(c){
  const r=makeRenderer(c),cams=c.cameras.map(q=>camera(c,q)),cam=cams[0],n=c.mainTileMetres;
  const coarse=r.plan('tile'+n,cam),k='group'+n;
  const groups={...coarse,mode:k,cells:new Map()};
  for(const [tile,cell] of coarse.cells)for(const g of cell.groups){
    groups.cells.set(tile+'/'+g.name,{key:tile+'/'+g.name,vbo:cell.vbo,groups:[g],
      bounds:box(g.objs.map(o=>o.bounds))});
  }
  const global=r.plan('global',cam),compact=r.plan('compact',cam);
  const plans=[global,coarse,groups,compact];r.sync();r.check();
  async function capture(i){
    const cam=cams[i],s=r.render(groups,cam);
    let a=r.read();const u=r.render(groups,cam,true),b=r.read();
    if(JSON.stringify(s)!==JSON.stringify(u))throw Error('ID and beauty diverged');
    return {method:k,stats:s,instanceBytes:groups.bytes,cells:groups.cells.size,
      color:await zipRaw(a),ids:await zipRaw(b)};
  }
  function timing(sid,rounds,warmups){
    let samples=[],pre=[],num=plans.length;
    let schedule=['main','near','far'];
    if(sid%2)schedule.reverse();
    for(const name of schedule){
      const cam=cams.find(a=>a.q.name===name);
      if(!cam)continue;
      for(let round=-warmups;round<rounds;round++){
        let dir=(Math.floor(round/num)+sid)%2===0?1:-1;
        for(let j=0;j<num;j++){
          const p=plans[(dir*j+round+sid+num*4)%num];
          let t=performance.now();
          const st=r.render(p,cam);
          let issued=performance.now();r.sync();let done=performance.now();
          r.check();
          (round<0?pre:samples).push({session:sid,camera:name,method:p.mode,round,position:j,
            calls:st.calls,triangles:st.triangles,submitted:st.submitted,streamedBytes:st.streamedBytes,
            issueMs:issued-t,syncMs:done-issued,wallMs:done-t});
        }
      }
    }
    return {samples,warmups:pre};
  }
  function travel(route){
    return route.map(({step,x,z,width,yaw,elevation})=>{
      let cam=camera(c,{x,z,width,yaw,elevation}),deltaRGB=0,deltaID=0,stats;
      for(const ids of [false,true]){
        r.render(global,cam,ids);let a=r.read();
        stats=r.render(groups,cam,ids);let b=r.read();
        for(let j=0;j<a.length;j+=4)if(a[j]!==b[j]||a[j+1]!==b[j+1]||a[j+2]!==b[j+2]){
          if(ids)deltaID++;else deltaRGB++;
        }
      }
      return {step,x,z,width,yaw,elevation,deltaRGB,deltaID,calls:stats.calls,triangles:stats.triangles,
        submitted:stats.submitted,groupTests:stats.cellsTested,groupHits:stats.cellsPassed};
    });
  }
  return {environment:r.environment,timing,capture,travel,calibration:r.calibration(cam),
    tileCount:coarse.cells.size,groupCount:groups.cells.size};
}

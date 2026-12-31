// Pure data layout regression, not Houdini Engine. Run: node module_fixture.js
function layout(length, modules) {
  if (!Number.isSafeInteger(length)||length<=0||length>100000) throw Error("length");
  if (!Array.isArray(modules)||modules.some(x=>!x.id||!Number.isSafeInteger(x.width)||x.width<=0)||new Set(modules.map(x=>x.id)).size!==modules.length) throw Error("invalid module");
  const bySize=[...modules].sort((a,b)=>b.width-a.width||a.id.localeCompare(b.id));
  let parts=[], pos=0;
  // Fixture uses explicit ordered parts; no auto scale.
  for(const m of bySize){parts.push({id:m.id,start:pos,end:pos+m.width});pos+=m.width;}
  if(pos!==length)throw Error("incompatible module lengths");
  return parts;
}
function descendants(dag,root){
 let visiting=new Set(),done=new Set(),out=[];
 function walk(n){if(visiting.has(n))throw Error("cycle");if(done.has(n))return;visiting.add(n);for(const x of dag[n]||[])walk(x);visiting.delete(n);done.add(n);if(n!==root)out.push(n);}
 walk(root);return out.sort();
}
const parts=[{id:"a",width:400},{id:"b",width:200},{id:"c",width:200}];
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function assert(x,msg){if(!x)throw Error(msg); }
function reject(fn){try{fn()}catch{return true}return false}
const tests=[
()=>assert(eq(layout(800,parts).map(x=>x.end),[400,600,800]),"join"),
()=>assert(reject(()=>layout(820,parts)),"wrong length rejected"),
()=>assert(eq(layout(820,[...parts,{id:"filler",width:20}]).map(x=>x.end),[400,600,800,820]),"explicit filler"),
()=>assert(reject(()=>layout(800,[...parts,{id:"a",width:20}])),"duplicate rejected"),
()=>assert(reject(()=>layout(800,[{id:"a",width:-10}])),"negative rejected"),
()=>assert(eq(descendants({layout:["room","facade"],facade:["trim"],room:["props"]},"facade"),["trim"]),"only dependent branch"),
()=>assert(reject(()=>descendants({a:["b"],b:["a"]},"a")),"cycle rejected")
];for(const t of tests)t();console.log("7 synthetic tests PASS; native engine not tested.");
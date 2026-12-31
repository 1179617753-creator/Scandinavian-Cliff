/* Node-only unit test of review logic with a small in-memory DOM substitute.
   This does not instantiate a browser or test browser layout. Run on the included generated page only. */
const fs=require("node:fs"), vm=require("node:vm"), assert=require("node:assert/strict");
const html=fs.readFileSync(process.argv[2],"utf8");
const body=html.split("<script>")[1].split("</script>")[0];
class Element {
  constructor(tag){this.tag=tag;this.attrs={};this.children=[];this.value="";this.style={}}
  setAttribute(k,v){this.attrs[k]=String(v)}
  getAttribute(k){return this.attrs[k]}
  add(o){if(!this.children.length)this.value=o.value;this.children.push(o)}
  append(...items){this.children.push(...items)}
  replaceChildren(){this.children=[]}
  addEventListener(k,f){this["on"+k]=f}
  querySelectorAll(query){
    let id=query.match(/data-island='(\d+)'/)[1];
    return this.children.filter(c=>c.tag==="polygon"&&c.getAttribute("data-island")===id)
  }
}
const ids={};
for(let m of html.matchAll(/<(\w+)[^>]*\bid="([^"]+)"[^>]*>/g)){
  let e=ids[m[2]]=new Element(m[1]);
  let val=m[0].match(/\bvalue="([^"]+)"/);
  if(val)e.value=val[1]
}
ids.mode.value="status";ids.channel.value="texture";ids.fill.value="12";ids.zoom.setAttribute("aria-pressed","false");
const document={getElementById:n=>ids[n],createElementNS:(s,t)=>new Element(t),createElement:t=>new Element(t)};
class Option {constructor(label,value){this.label=label;this.value=value}}
vm.runInNewContext(body,{document,Option},{timeout:4000,contextCodeGeneration:{strings:false,wasm:false}});
const text=k=>ids[k].textContent;
function select(k,v){ids[k].value=v;ids[k].onchange()}
assert.equal(ids.pick.children.length,19);
assert.equal(text("td"),"512.00");
assert.match(text("measurement"),/0\.39%/);
select("fill","0");
assert.match(text("measurement"),/70\.98%/);
ids.lod.value=8;ids.lod.oninput();
assert.match(text("measurement"),/78\.43%/);
let views=0,clicked=0;
for(let option of ids.pick.children){
 const name=option.value;
 select("pick",name);
 for(let layer of ["texture","lightmap"]){
   select("channel",layer);
   for(let mode of ["status","density","shape"]){
     select("mode",mode);
     for(let zoom of [true,false]){
       ids.zoom.onclick();
       assert.equal(ids.zoom.getAttribute("aria-pressed"),String(zoom));
       const polys=ids.atlas.children.filter(t=>t.tag==="polygon");
       const missing=name==="F_lightmap_missing"&&layer==="lightmap";
       assert.equal(polys.length,missing?0:name==="A_Arc"?212:72);
       if(!missing){polys[17].onclick();assert.match(text("read"),/三角形 17/);clicked++}
       else assert.equal(text("td"),"—");
       views++;
     }
   }
 }
}
select("pick","F_thin_sliver");assert.ok(Number(text("hits"))>0);
select("pick","F_gap_only");assert.equal(text("gap"),"1.500");assert.equal(text("hits"),0);
select("pick","F_equal_area");assert.equal(text("ratio"),"4.00000");
select("pick","F_lightmap_stack");assert.equal(ids.channel.value,"lightmap");assert.ok(Number(text("hits"))>0);
select("pick","B_Trim");assert.equal(text("hits"),0);assert.match(text("near"),/许可复用 36/);
console.log(JSON.stringify({node:process.version,method:"logic only, synthetic DOM, no browser layout",views,clicked,pass:true}));

// Use Khronos gltf-validator pinned package. Install in isolated environment;
// run with NODE_PATH pointing to that environment's node_modules.
const fs=require('node:fs'), path=require('node:path');
const validator=require('gltf-validator');
(async()=>{
 for(const name of ['baseline.glb','local_edit.glb','local_uv_patch.glb']){
    const report=await validator.validateBytes(new Uint8Array(fs.readFileSync(path.join(process.argv[2],name))),{uri:name});
    console.log(name,JSON.stringify(report.issues));
    if(report.issues.numErrors || report.issues.numWarnings) throw new Error('Validation problem');
 }
})().catch(e=>{console.error(e);process.exitCode=1});

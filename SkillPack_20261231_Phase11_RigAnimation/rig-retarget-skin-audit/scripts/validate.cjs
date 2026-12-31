/* Use a separately installed Khronos npm gltf-validator, no remote resources. */
'use strict';
const fs=require('node:fs'),path=require('node:path');
const validator=require('gltf-validator');
const [base,output]=process.argv.slice(2);
if(!base || !output) throw Error('Usage: node validate.cjs Results new_report.json');
if(fs.existsSync(output)) throw Error('Use a new result filename.');
async function run(){
  const checks=[];
  for(const stage of ['GLB','reexport','negative']){
    const root=path.join(base,stage);
    const files=fs.readdirSync(root).filter(n=>n.endsWith('.glb')).sort();
    if(files.length!==(stage==='negative'?5:6)) throw Error('Unexpected fixture count for '+stage);
    for(const name of files){
      const data=fs.readFileSync(path.join(root,name));
      const report=await validator.validateBytes(new Uint8Array(data),{uri:name,maxIssues:100});
      const issues=report.issues;
      console.log(stage,name,issues.numErrors,issues.numWarnings,issues.messages.map(x=>x.code).join(','));
      checks.push({stage,name,report});
    }
  }
  const success=checks.filter(x=>x.stage!=='negative').every(x=>{
    const {issues,info}=x.report;
    return issues.numErrors===0 && issues.numWarnings===0 && info.hasSkins===true && info.animationCount===1;
  });
  const negative=checks.find(x=>x.name==='NEG_WeightSum.glb').report.issues;
  const caught=negative.numErrors>0 && negative.messages.some(x=>x.code.includes('WEIGHTS_NON_NORMALIZED'));
  const verdict={validator:validator.version(),positivePass:success,weightErrorDetected:caught,checks};
  fs.writeFileSync(output,JSON.stringify(verdict,null,2)+'\n',{flag:'wx'});
  if(!success || !caught) process.exitCode=1;
}
run().catch(err=>{console.error(err);process.exitCode=1;});

/* Artifact-only missingness repair. Never edits the sealed Python runtime or scientific records. */
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const directory=path.resolve(process.argv[2]);
const sha=value=>crypto.createHash('sha256').update(value).digest('hex');
const records=[];
const before="const visits=w.visits.filter(r=>r.role===i+1&&r.start<=t);text+='\\nPost-state visit records: observed entries='+visits.filter(r=>!r.initially_inside).length+'; repeated='+visits.filter(r=>r.repeated_visit).length+'; initially inside='+visits.filter(r=>r.initially_inside).length+'; active='+visits.filter(r=>r.end===null||r.end>t).map(r=>r.object_id).join(',');";
const after="/* coverage-repaired */ const visits=w.visits.filter(r=>r.role===i+1&&r.start<=t);if(row.object_diagnostics){text+='\\nPost-state visit records: observed entries='+visits.filter(r=>!r.initially_inside).length+'; repeated='+visits.filter(r=>r.repeated_visit).length+'; initially inside='+visits.filter(r=>r.initially_inside).length+'; active='+visits.filter(r=>r.end===null||r.end>t).map(r=>r.object_id).join(',');}else{text+='\\nVisit status unavailable beyond the collected early diagnostic window.';}";
for(const name of fs.readdirSync(directory).filter(n=>/^case_\d+\.html$/.test(n))){
 const file=path.join(directory,name),original=fs.readFileSync(file,'utf8');
 const already=original.includes(after);
 const frozen=already?original.replace(after,before):original;
 if(!frozen.includes(before))throw Error('unexpected frozen renderer output: '+name);
 const corrected=frozen.replace(before,after);
 if(!already){const temporary=file+'.repair.tmp';fs.writeFileSync(temporary,corrected);fs.renameSync(temporary,file);}
 records.push({file:name,original_sha256:sha(frozen),corrected_sha256:sha(corrected)});
}
if(records.length)fs.writeFileSync(path.join(directory,'view_repair.json'),JSON.stringify({
 reason:'Artifact-only coverage repair: early censored visit status must not carry beyond t=128.',
 scientific_records_changed:false,sealed_runtime_changed:false,
 script_sha256:sha(fs.readFileSync(__filename)),records},null,2));
process.stdout.write(JSON.stringify({repaired_pages:records.length})+'\n');

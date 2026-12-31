const assert=require('node:assert/strict');
const source=require('fs').readFileSync('turnkit.js','utf8');
const body=source.slice(source.indexOf('  let archived=false'),source.indexOf('  }finally{finishProgress()'));
const run=new Function('m','ask','fail',`return (async()=>{
 const index=0,show=()=>{},others=[],id='test',request={},token=1,keep=[],entries=[],retained={},empty=[],picked=new Map(),renderTray=()=>{},reopenAfterWrite=async()=>true,list=()=>[],verifyItems=()=>[],reconcile=()=>{};

 ${body}
 }
})()`);
(async()=>{
 for(const scenario of ['normal','sharing','loaded','active','already','blocked','writeLock','restoreBusy','lostArchiveReply','lostRestoreReply']){
 let n=0,r=0,u=0,attempts=0,commits=0,arch=false,guard=false,err=null;
 const m={async sendRequest(op){
 if(op==='thread/archive'){
  n++;
  if((n===1&&scenario==='sharing')||scenario==='blocked')throw Error('os error 32');
  arch=true;
  if(scenario==='already')throw Error('os error 32');
  if(scenario==='lostArchiveReply')throw Error('no reply')
 }
 if(op==='thread/unarchive'){
  u++;
  if(scenario==='restoreBusy'&&u===1)throw Error('os error 32');
  if(!arch)throw Error('already restored');
  arch=false;
  if(scenario==='lostRestoreReply')throw Error('no reply')
 }
 if(op==='thread/read')return {thread:{id:'test',status:{type:scenario==='active'?'active':scenario==='loaded'&&++r<3?'idle':'notLoaded'}}};
 if(op==='thread/loaded/list')return {data:[]};
 }};
 async function ask(op){
  if(op==='location')return {archived:arch};
  if(op==='guard')guard=true;
  if(op==='writeArchived'){
   assert(guard&&arch);attempts++;
   if(scenario==='writeLock')throw Error('writer');
   commits++
  }
  if(op==='restored'){assert(!arch);guard=false}
 }
 try{await run(m,ask,e=>{throw Error(e)})}catch(e){err=e}
 const stopped=['active','blocked','writeLock','lostArchiveReply'].includes(scenario);
 assert.equal(commits,stopped?0:1);assert(attempts<=1);
 assert.equal(!!err,stopped);
 assert(!arch&&!guard);if(scenario==='lostRestoreReply')assert.equal(u,1);assert.equal(n,scenario==='blocked'?4:scenario==='sharing'?2:1);
 console.log('PASS',scenario)
 }
})()

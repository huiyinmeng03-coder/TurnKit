import sys,os,json,uuid,threading,queue,time,subprocess,sqlite3,atexit
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
sys.path.insert(0,os.getcwd())
import single as tk
lab=Path(os.environ['TEMP']).resolve()/'tk-backend';lab.mkdir(exist_ok=True)
h=lab/uuid.uuid4().hex
h.mkdir()
print(h.name)
class Fake(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_POST(self):
  self.rfile.read(int(self.headers.get('Content-Length',0)))
  msg={'type':'message','id':'msg_'+uuid.uuid4().hex,'role':'assistant','content':[{'type':'output_text','text':'mock answer'}]}
  events=[dict(type='response.created',response=dict(id='res1')),dict(type='response.output_item.done',item=msg),dict(type='response.completed',response=dict(id='res1',status='completed',output=[msg]))]
  data=''.join('event: '+e['type']+'\ndata: '+json.dumps(e)+'\n\n' for e in events).encode()
  self.send_response(200);self.send_header('Content-Type','text/event-stream');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
http=ThreadingHTTPServer(('127.0.0.1',0),Fake)
threading.Thread(target=http.serve_forever,daemon=True).start()
(h/'config.toml').write_text(f'''model_provider="mock"
model="gpt-5.4"
analytics.enabled=false
[model_providers.mock]
name="Mock"
base_url="http://127.0.0.1:{http.server_port}/v1"
wire_api="responses"
request_max_retries=0
stream_max_retries=0
''')
env={k:v for k,v in os.environ.items() if not k.upper().startswith(('CODEX','OPENAI'))}
env.update(CODEX_HOME=str(h),TMP=str(lab/'tmp'),TEMP=str(lab/'tmp'),NO_PROXY="127.0.0.1,localhost",HTTP_PROXY="http://127.0.0.1:1",HTTPS_PROXY="http://127.0.0.1:1")
(lab/'tmp').mkdir(exist_ok=True)
p=subprocess.Popen([sys.argv[1],'app-server'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=(h/'err').open('wb'),cwd=h,env=env)
atexit.register(p.terminate)
q=queue.Queue()
def log():
 for line in p.stdout:
  v=json.loads(line);q.put(v)
  if v.get('method')=='error':print(str(v)[:380])
 q.put(None)
threading.Thread(target=log,daemon=True).start()
seq=0
def call(method,**params):
 global seq
 seq+=1
 obj=dict(method=method,params=params,id=seq)
 if method=='initialized':obj.pop('id')
 p.stdin.write(json.dumps(obj).encode()+b'\n');p.stdin.flush()
 if method=='initialized':return
 while True:
  v=q.get(timeout=50)
  if not v:raise Exception((h/'err').read_text()[-500:])
  if v.get('id')==seq:
   if 'error' in v:raise Exception(method,v['error'])
   return v['result']
call('initialize',clientInfo=dict(name='turnkit_test',version='1'),capabilities=dict(experimentalApi=True))
call('initialized')
params=dict(model='gpt-5.4',modelProvider='mock',cwd=str(h),approvalPolicy='never',sandbox='read-only')
t=call('thread/start',historyMode='paginated',**params)['thread']
i=t['id'];print('thread',t.get('source'),i)
def turn(text):
 r=call('turn/start',threadId=i,input=[dict(type='text',text=text)])
 while True:
  ev=q.get(timeout=50)
  if ev.get('method')=='turn/completed':
   assert ev['params']['turn']['status']=='completed',str(ev)[:500]
   break
def sql(db,s):
 with sqlite3.connect((h/db).as_uri()+'?mode=ro',uri=True) as c:return c.execute(s,(i,)).fetchall()
def path():return Path(sql('state_5.sqlite','select rollout_path from threads where id=?')[0][0].removeprefix('\\\\?\\'))
def show():
 f=path()
 print(f.relative_to(h),f.stat().st_size,sql('thread_history_1.sqlite','select next_rollout_byte_offset from thread_history_projection_state where thread_id=?'),call('thread/loaded/list'))
def lock():
 f=path()
 with tk.no_writer(f):print('locked ok')
def op(m):return call('thread/'+m,threadId=i)
def resume():return call('thread/resume',threadId=i,excludeTurns=True,**params)
def targets(n):
 ids=[r[0] for r in sql('thread_history_1.sqlite','select turn_id from thread_turns where thread_id=? order by rollout_ordinal')]
 items=sql('thread_history_1.sqlite','select turn_id,item_id,item_type from thread_items where thread_id=? order by rollout_ordinal')
 return dict(id=i,ids=ids,targets=[dict(turn=t,user=k=='userMessage',item=key) for turn in ids for t,key,k in items if t==turn and k in ('userMessage','agentMessage')][:n])
from start import Pipe
def run_ui():
 from tempfile import mkdtemp
 edge=Pipe(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',['--headless','--disable-background-networking','--no-first-run','--window-size=1100,900','--user-data-dir='+mkdtemp(dir=lab),'about:blank'])
 try:
  sid=edge.call('Target.attachToTarget',targetId=next(t['targetId'] for t in edge.call('Target.getTargets')['targetInfos'] if t['type']=='page'),flatten=True)['sessionId']
  def ev(s):
   r=edge.call('Runtime.evaluate',sid,expression=s,awaitPromise=True,returnByValue=True)
   if 'exceptionDetails'in r:raise Exception(r['result']['description'])
   return r['result'].get('value')
  def click(sel,j=0):
   x,y=ev(f"(()=>{{let b=document.querySelectorAll('{sel}')[{j}].getBoundingClientRect();return [b.x+7,b.y+7]}})()")
   for t in ['mousePressed','mouseReleased']:edge.call('Input.dispatchMouseEvent',sid,type=t,x=x,y=y,button='left',clickCount=1)
  js=Path('turnkit.js').read_text(encoding='utf8')
  js=js[:js.index(' const scripts')]+' const host=window.mock;'+js[js.index(' if(!host)'):]
  ev('window.id='+json.dumps(i)+';true')
  ev("""document.documentElement.lang='zh';crypto.randomUUID=()=>Math.random().toString();
   window.draw=rows=>{
    document.querySelectorAll('.row').forEach(e=>e.remove());
    for(const r of rows){
     const el=document.createElement('div');el.className='row';el.textContent='test';
     Object.assign(el.dataset,{responseUpdateThread:id,responseUpdateTurn:r.turn,responseUpdateItem:r.item})
     if(r.user)el.dataset.localConversationUserAnchor='yes';document.body.append(el)
    }
   };
   window.queue=[];window.resolvers=[];
   const rpc=(method,params)=>new Promise((resolve,reject)=>{queue.push({method,params});resolvers.push(resolve)});
   const m={getHostId:()=>'local',getConversation:()=>({id,resumeState:'resumed',threadRuntimeStatus:{type:'idle'}}),hasLocalHistorySubscription:()=>true,getTurnCoordinator:()=>({deferAutomaticTurns(){}}),getLoadedConversationHistory:()=>rpc('history',{}),sendRequest:rpc};
   window.mock={appServerManagers:{open:()=>({status:'ready',manager:m})}};true""")
  ev('draw('+json.dumps(targets(50)['targets'])+')')
  assert ev(js)=='installed'
  ev('window.__turnKit.allow([id]);document.querySelector(".tk-msg")?.remove()')
  ed=tk.Editor();ed.home=h
  for n in [4,1,1]:
   x=targets(n);before=path().read_bytes()
   ev('draw('+json.dumps(targets(50)['targets'])+')')
   time.sleep(.45)
   if n>1:
    for j in range(n):click('.row+.tk-bar button:nth-child(4)',j)
    click('.tk-tray button',1)
   else:click('.row+.tk-bar button:nth-child(2)')
   steps=[];started=None
   deadline=time.monotonic()+35
   while time.monotonic()<deadline:
    time.sleep(.02)
    r=ev("({q:queue.shift(),state:window.__turnKit.sync('zh',false),dialog:!!document.querySelector('dialog'),error:document.querySelector('.tk-msg')?.textContent})")
    assert not r.get('error') or r['error'].startswith('已删除 '),(r['error'],steps)
    if r['dialog']:
     started=time.monotonic();click('.tk-dialog button',1);continue
    if r.get('q'):
     method=r['q']['method'];params2=r['q']['params'];steps.append(method)
     if method=='history':
      result={'turns':[{'turnId':t,'items':[z['item'] for z in call('thread/items/list',threadId=i,turnId=t,limit=100)['data']]} for t in targets(50)['ids']]}
     elif method=='thread/resume':
      result=resume()
     else:result=call(method,**params2)
     if method=='thread/unarchive':
      # Simulate a desktop client that reopens the thread immediately.
      resume()
     ev('resolvers.shift()('+json.dumps(result)+');true')
    elif r['state'].get('request'):
     req=r['state']['request'];steps.append(req['op'])
     if req['op']=='preview':assert req['x']==x
     reply=ed.request(req)
     assert 'error' not in reply,reply
     ev('window.__turnKit.reply('+json.dumps(req['seq'])+','+json.dumps(reply)+')')
    elif not r['state']['busy']:break
   else:raise Exception(steps)
   assert r.get('error','').startswith(f'已删除 {n} 条'),r.get('error')
   ev('document.querySelector(".tk-msg")?.remove()')
   print(n,steps)
   assert steps.index('thread/archive')<steps.index('writeArchived')<steps.index('thread/unarchive')
   assert steps.count('history')>=2 and steps.count('writeArchived')==1
   after=path().read_bytes()
   bak=next(b for b in tk.directory(h,i).glob('*.bak') if b.read_bytes()==before)
   assert after!=before
   turn('test continued');op('archive');op('unarchive');resume()
   assert path().read_bytes().startswith(after) and bak.read_bytes()==before
   assert not any(row in targets(50)['targets'] for row in x['targets'])
   print('PASS UI/real backend',n)
 finally:edge.call('Browser.close')
for j in range(4):turn('test'+str(j))
run_ui()

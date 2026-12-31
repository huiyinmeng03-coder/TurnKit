"""Windows-only local regression. Run in repo: python -B test_acceptance.py <codex.exe>.
No access to an existing profile. The only model is an in-process HTTP fixture.
"""
from pathlib import Path
import os, sys, hashlib, copy, random
from start import Pipe

if not __debug__ or Path.cwd().resolve()!=Path(__file__).resolve().parent:
    raise RuntimeError('Run from the repository with assertions enabled')
# Require an explicitly chosen, disposable workspace. Never use a default profile.
root = Path(os.environ['TURNKIT_TEST_ROOT']).resolve(strict=True)
if root != Path(os.environ['TEMP']).resolve(strict=True) or root.parent == root:
    raise RuntimeError('Point TEMP and TURNKIT_TEST_ROOT to the same dedicated test directory')
# Reuse the app-server transport and local provider from the original smoke test.
setup = Path('test_backend.py').read_text(encoding='utf8').split('from start import Pipe')[0]
setup = setup.replace("  events=[dict(type='response.created'", """  msg['phase']='final_answer'
  outputs=[dict(msg,id='msg_'+uuid.uuid4().hex,phase='commentary',content=[dict(type='output_text',text='same progress '+str(n%2))]) for n in range(5)]+[msg]
  events=[dict(type='response.created'""").replace("dict(type='response.output_item.done',item=msg),dict(type='response.completed'", "*[dict(type='response.output_item.done',item=x) for x in outputs],dict(type='response.completed'").replace('output=[msg]','output=outputs')
exec(compile(setup,'test_backend.py','exec'))
assert h.parent==lab and h.name==uuid.UUID(h.name).hex and Path(env['CODEX_HOME'])==h
editor=tk.Editor()
editor.home=h
backups={}
removed_ids=set()
removed_turns=set()
aliases={}
mkid=lambda: str(uuid.uuid4())
def db_snapshot():
    return targets(5000)['targets']

def file_rows():
    assert path().resolve().is_relative_to(h.resolve())
    return [json.loads(l) for l in path().read_bytes().splitlines()]

def add_interleavings():
    # Seed two real app-server turns with delayed command results. No commands run.
    op('archive')
    assert path().resolve().is_relative_to(h/'archived_sessions')
    rows=file_rows()
    turns=targets(5000)['ids']
    assert len(turns)==12 and len(db_snapshot())==84
    out=[]
    delayed=[]
    for r in rows:
        z=r['payload']
        obj=z.get('item') or {}
        if obj.get('type')=='UserMessage':
            obj['client_id']=mkid()
            aliases[obj['id']]=obj['client_id']
        out.append(r)
        if obj.get('type')=='AgentMessage' and z.get('turn_id') in (turns[1],turns[2]) and z['turn_id'] not in delayed:
            delayed.append(z['turn_id'])
            source=turns[turns.index(z['turn_id'])-1]
            tool=dict(type='CommandExecution',id='call_'+uuid.uuid4().hex,process_id='23',
                      command=['echo','fixture'],cwd=h.as_uri(),parsed_cmd=[],source='unified_exec_startup',
                      status='completed',aggregated_output='fixture',exit_code=0,duration=dict(secs=0,nanos=300))
            event=copy.deepcopy(r)
            event['payload'].update(turn_id=source,item=tool)
            out.append(event)
    assert len(delayed)==2
    for n,r in enumerate(out):
        r['ordinal']=n
    path().write_bytes(b''.join((json.dumps(r,separators=(',',':'))+'\n').encode() for r in out))
    # Force a projection from the fixture in this disposable home only.
    with sqlite3.connect(h/'thread_history_1.sqlite') as c:
        for table in ('thread_items','thread_turns','thread_history_projection_state'):
            c.execute('delete from '+table+' where thread_id=?',(i,))
    op('unarchive')
    resume()
    assert len(db_snapshot())==84 and len(aliases)==12
    assert sql('thread_history_1.sqlite',"select count(*) from thread_items where thread_id=? and item_type='commandExecution'")==[(2,)]
    print('fixture: 12 turns, 84 messages, 2 late commands, 12 client IDs')

def restart():
    global p,q
    p.terminate()
    p.wait(timeout=12)
    q=queue.Queue()
    p=subprocess.Popen([sys.argv[1],'app-server'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                       stderr=(h/('restart-'+mkid()+'.log')).open('wb'),cwd=h,env=env)
    atexit.register(p.terminate)
    threading.Thread(target=log,daemon=True).start()
    call('initialize',clientInfo=dict(name='turnkit_test',version='1'),capabilities=dict(experimentalApi=True))
    call('initialized')
    resume()

def history():
    return {'turns':[{'turnId':t,'items':[z['item'] for z in call('thread/items/list',threadId=i,turnId=t,limit=100)['data']]} for t in targets(5000)['ids']]}

def check(expected):
    now=db_snapshot()
    assert now==expected, ('unexpected index',len(now),len(expected))
    assert path().resolve().is_relative_to(h/'sessions')
    raw=path().read_bytes()
    rows=file_rows()
    by_ord={r['ordinal']:r for r in rows}
    assert len(by_ord)==len(rows) and list(by_ord)==sorted(by_ord)
    events=[(r['payload']['turn_id'],r['payload']['item']['id']) for r in rows
            if r['type']=='event_msg' and r['payload'].get('type')=='item_completed'
            and r['payload']['item']['type'] in ('UserMessage','AgentMessage')]
    assert events==[(r['turn'],r['item']) for r in expected]
    replies=[r['payload']['id'] for r in rows if r['type']=='response_item'
             and r['payload'].get('type')=='message' and r['payload'].get('role')=='assistant']
    assert replies==[r['item'] for r in expected if not r['user']]
    assert not any(tk.owner(r) in removed_turns and r['payload'].get('role') not in ('developer','system') for r in rows)
    api=history()
    assert [(t['turnId'],z['id']) for t in api['turns'] for z in t['items']
            if z['type'] in ('userMessage','agentMessage')]==events
    assert not removed_ids.intersection(replies)
    dbname='thread_history_1.sqlite'
    assert sql(dbname,'select next_rollout_byte_offset from thread_history_projection_state where thread_id=?')==[(len(raw),)]
    for t,key,ordinal in sql(dbname,'select turn_id,item_id,rollout_ordinal from thread_items where thread_id=?'):
        evt=by_ord[ordinal]['payload']
        assert evt['turn_id']==t and evt['item']['id']==key
    offsets={};pos=0
    for r,line in zip(rows,raw.splitlines(True)):
        offsets[r['ordinal']]=(pos,pos+len(line))
        pos+=len(line)
    for t,start,end,first,last in sql(dbname,'select turn_id,rollout_ordinal,rollout_end_ordinal,rollout_byte_offset,rollout_end_byte_offset from thread_turns where thread_id=?'):
        assert (first,last)==(offsets[start][0],offsets[end][1])
        assert by_ord[start]['payload']['turn_id']==by_ord[end]['payload']['turn_id']==t
    for b,digest in backups.items():
        assert tk.digest(b.read_bytes())==digest
    assert not list(tk.directory(h,i).glob('*.pending'))
    assert not (tk.directory(h,i)/'archive.guard').exists()
    return raw

def select_rows(rows,batch,n):
    ids=targets(5000)['ids']
    # Whole turns, scattered partial turns, identical text, final messages and progress.
    focus=[ids[1],ids[3]][:1 if n==10 else 2]
    chosen=[r for r in rows if r['turn'] in focus]
    remaining=[r for r in rows if r not in chosen and r['turn']!=ids[0]]
    rng=random.Random(20261230+batch)
    rng.shuffle(remaining)
    chosen+=remaining[:n-len(chosen)]
    rng.shuffle(chosen)
    assert len(chosen)==n
    return chosen

def run():
    import tempfile
    edge=Pipe(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
              ['--headless','--disable-background-timer-throttling','--disable-background-networking','--no-first-run','--window-size=1200,1100',
               '--user-data-dir='+tempfile.mkdtemp(dir=lab),'about:blank'])
    try:
        sid=edge.call('Target.attachToTarget',targetId=next(t['targetId'] for t in edge.call('Target.getTargets')['targetInfos'] if t['type']=='page'),flatten=True)['sessionId']
        def evaluate(js):
            result=edge.call('Runtime.evaluate',sid,expression=js,awaitPromise=True,returnByValue=True)
            if 'exceptionDetails' in result:raise RuntimeError(result['result']['description'])
            return result['result'].get('value')
        def click(selector,num=0):
            x,y=evaluate("(()=>{let btn=document.querySelectorAll("+json.dumps(selector)+")["+str(num)+"];btn.scrollIntoView({block:'center'});let b=btn.getBoundingClientRect();if(document.elementFromPoint(b.x+6,b.y+6)!==btn)throw Error('covered control');return [b.x+6,b.y+6]})()")
            for event in ['mousePressed','mouseReleased']:
                edge.call('Input.dispatchMouseEvent',sid,type=event,x=x,y=y,button='left',clickCount=1)
        ui=Path('turnkit.js').read_text(encoding='utf8')
        ui=ui[:ui.index(' const scripts')]+' const host=window.mock;'+ui[ui.index(' if(!host)'):]
        evaluate('window.id='+json.dumps(i)+';window.aliases='+json.dumps(aliases)+';true')
        evaluate("""document.documentElement.lang='zh';crypto.randomUUID=()=>Math.random().toString();
        window.errors=[];window.onerror=m=>errors.push(String(m));window.draw=rows=>{
          document.querySelectorAll('.row').forEach(e=>e.remove());
          for(const r of rows){
            const el=document.createElement('div');el.className='row';el.textContent='fixture';
            Object.assign(el.dataset,{responseUpdateThread:id,responseUpdateTurn:r.turn,responseUpdateItem:r.item});
            if(r.user){
              el.dataset.localConversationUserAnchor='yes';
              if(aliases[r.item])el.__reactFiber$fixture={memoizedProps:{children:{props:{conversationId:id,turnId:r.turn,item:{type:'user-message',id:r.item,searchItemId:r.item,steeringItemId:aliases[r.item]}}}}};
            }
            document.body.append(el)
          }
        };
        window.queue=[];window.resolvers=[];
        const rpc=(method,params)=>new Promise(resolve=>{queue.push({method,params});resolvers.push(resolve)});
        const m={getHostId:()=>'local',getConversation:()=>({id,resumeState:'resumed',threadRuntimeStatus:{type:'idle'}}),
         hasLocalHistorySubscription:()=>true,getTurnCoordinator:()=>({deferAutomaticTurns(){}}),
         getLoadedConversationHistory:()=>rpc('history',{}),sendRequest:rpc,
         hydrateBackgroundThreads:()=>rpc('hydrate',{}),discardConversationFromCache:()=>rpc('discard',{})};
        window.mock={appServerManagers:{open:()=>({status:'ready',manager:m})}};true""")
        assert evaluate(ui)=='installed'
        evaluate("window.__turnKit.allow([id]);document.querySelector('.tk-msg')?.remove()")
        for batch,n in enumerate([10,20,10,20],1):
            rows=db_snapshot()
            selected=select_rows(rows,batch,n)
            expected=[z for z in rows if z not in selected]
            before=check(rows)
            old=history()
            evaluate('draw('+json.dumps(rows)+');true')
            for retry in range(80):
                if evaluate('document.querySelectorAll(".row+.tk-bar").length')==len(rows):break
                time.sleep(.05)
            else:raise AssertionError(evaluate('({errors,rows:document.querySelectorAll(".row").length,bars:document.querySelectorAll(".tk-bar").length,active:window.__turnKit.sync("zh",false)})'))
            for picked_count,r in enumerate(selected,1):
                click('.row+.tk-bar button:nth-child(4)',rows.index(r))
                for retry in range(80):
                    if evaluate('document.querySelectorAll(".row+.tk-bar button[aria-pressed=true]").length')==picked_count:break
                    time.sleep(.02)
            pressed=evaluate('document.querySelectorAll(".row+.tk-bar button[aria-pressed=true]").length')
            assert pressed==n,(batch,n,pressed,evaluate('({errors,bars:document.querySelectorAll(".row+.tk-bar").length,buttons:document.querySelectorAll(".row+.tk-bar button[aria-pressed=true]").length})'))
            click('.tk-tray button',1)
            steps=[];dialogs=0;refresh=False;visible=None;cached=None;aliased=0
            deadline=time.monotonic()+40
            while time.monotonic()<deadline:
                time.sleep(.015)
                state=evaluate("""({q:queue.shift(),state:window.__turnKit.sync('zh',false),
                 dialog:!!document.querySelector('dialog'),msg:document.querySelector('.tk-msg')?.textContent})""")
                if state.get('msg') and not state['msg'].startswith('已删除 '):
                    raise AssertionError((batch,state['msg'],steps))
                if state['dialog']:
                    dialogs+=1
                    assert dialogs==1 and evaluate("document.querySelectorAll('.tk-dialog p').length")==n
                    click('.tk-dialog footer button',1)
                elif state.get('q'):
                    request=state['q'];method=request['method'];params2=request['params'];steps.append(method)
                    if method=='thread/resume':
                        result=resume()
                    elif method=='history':
                        if cached is None:cached=history()
                        # Simulate both a stale first view and a late stale notification.
                        if not refresh and batch in (2,4) and (batch==2 or steps.count('history')>1):
                            result=old
                        else:result=cached
                        visible=result
                    elif method in ('hydrate','discard'):
                        refresh=True;result={}
                    else:
                        result=call(method,**params2)
                        if method=='thread/unarchive':resume()
                    evaluate('resolvers.shift()('+json.dumps(result)+');true')
                elif state['state'].get('request'):
                    req=state['state']['request'];steps.append(req['op'])
                    reply=editor.request(req)
                    assert 'error' not in reply,(steps,reply)
                    if req['op']=='preview':
                        assert [v['item'] for v in reply['entries']]==[v['item'] for v in selected]
                        aliased=sum(v.get('item') in aliases.values() for v in req['x']['targets'])
                    evaluate('window.__turnKit.reply('+json.dumps(req['seq'])+','+json.dumps(reply)+')')
                elif not state['state']['busy']:break
            else:raise TimeoutError(steps)
            assert state.get('msg','').startswith(f'已删除 {n} 条'),(state.get('msg'),steps)
            assert dialogs==1 and all(steps.count(k)==1 for k in ('preview','guard','thread/archive','writeArchived','thread/unarchive','restored'))
            assert steps.index('thread/archive')<steps.index('writeArchived')<steps.index('thread/unarchive')
            assert visible==history() and refresh==(batch in (2,4))
            evaluate("document.querySelector('.tk-msg')?.remove()")
            removed_ids.update(r['item'] for r in selected)
            removed_turns.update({r['turn'] for r in selected}-{r['turn'] for r in expected})
            backups_now=set(tk.directory(h,i).glob('*.bak'))-set(backups)
            assert len(backups_now)==1
            backups[backups_now.pop()]=tk.digest(before)
            after=check(expected)
            turn('continue after batch '+str(batch))
            continued=db_snapshot()
            assert len(continued)==len(expected)+7 and continued[:len(expected)]==expected
            data=check(continued)
            assert data.startswith(after)
            restart()
            assert check(continued).startswith(data)
            print(f'PASS batch {batch}: {len(rows)} - {n} = {len(expected)}; +7 => {len(continued)} on restart; client IDs {aliased}; stale cache {refresh}; dialogs {dialogs}; writes 1')
        assert len(removed_ids)==60 and len(backups)==4
        print('PASS 60 unique messages, four confirmations, four cold starts, all backups exact')
    finally:
        try:edge.call('Browser.close')
        except (EOFError,OSError):pass

for j in range(12):turn('fixture '+str(j))
add_interleavings()
run()

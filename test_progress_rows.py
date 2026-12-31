"""Two collapsed progress groups, ten assistant messages. Disposable home only."""
import os,sys,tempfile,sqlite3,json,time,uuid,subprocess
from pathlib import Path
from start import Pipe
import single
uid=lambda:str(uuid.uuid4())
def run(home, thread, turns, keys):
    assert home.is_relative_to(Path(os.environ['TEMP']).resolve()) and home.name.startswith('progress-')
    assert len(keys)==10 and len(turns)==2
    db=sqlite3.connect(home/'thread_history_1.sqlite')
    db.executescript('create table thread_history_projection_state(thread_id,next_rollout_byte_offset,items_revision,items_revision_byte_offset);create table thread_turns(thread_id,turn_id,rollout_ordinal,rollout_byte_offset,rollout_end_byte_offset,first_user_item_id,final_agent_item_id);create table thread_items(thread_id,turn_id,item_type,item_id,rollout_ordinal);')
    raw=[]
    def add(kind,**payload):
        raw.append((json.dumps(dict(ordinal=len(raw),type=kind,payload=payload))+'\n').encode())
    add('session_meta',id=thread)
    labels={}
    for t,group in zip(turns,[keys[:8],keys[8:]]):
        start=sum(map(len,raw))
        pos=len(raw)
        add('event_msg',type='task_started',turn_id=t)
        for n,key in enumerate(group):
            txt='progress '+str(n)
            labels[key]=txt
            db.execute('insert into thread_items values (?,?,?,?,?)',(thread,t,'agentMessage',key,len(raw)))
            add('event_msg',type='item_completed',turn_id=t,item=dict(type='AgentMessage',phase='commentary',id=key,content=[dict(type='Text',text=txt)]))
            add('response_item',type='message',role='assistant',id=key,content=[dict(type='output_text',text=txt)],internal_chat_message_metadata_passthrough=dict(turn_id=t))
        add('event_msg',type='task_complete',turn_id=t,last_agent_message=None)
        db.execute('insert into thread_turns values (?,?,?,?,?,?,?)',(thread,t,pos,start,sum(map(len,raw)),None,None))
    f=home/'sessions'/(thread+'.jsonl')
    f.parent.mkdir()
    f.write_bytes(b''.join(raw))
    db.execute('insert into thread_history_projection_state values (?,?,NULL,NULL)',(thread,f.stat().st_size))
    db.commit()
    state=sqlite3.connect(home/'state_5.sqlite')
    state.execute('create table threads(id,rollout_path,history_mode,archived,source)')
    state.execute('insert into threads values (?,?,?,?,?)',(thread,str(f),'paginated',0,'vscode'))
    state.commit()
    def current():
        return [dict(turnId=t,items=[dict(id=k,type='agentMessage') for k, in db.execute('select item_id from thread_items where turn_id=? order by rollout_ordinal',(t,))]) for t, in db.execute('select turn_id from thread_turns order by rollout_ordinal')]
    def rebuild_index():
        # The production write invalidates this thread's projection. Codex
        # rebuilds it from JSONL; reproduce that in the disposable fixture.
        recs=[json.loads(l) for l in f.read_bytes().splitlines()]
        turns=[];items=[]
        for j,r in enumerate(recs):
            q=r['payload'];o=q.get('item') or {}
            if r['type']=='event_msg' and q.get('type')=='task_started':
                turns.append((thread,q['turn_id'],r['ordinal'],0,0,None,None))
            if r['type']=='event_msg' and q.get('type')=='item_completed' and o.get('type')=='AgentMessage':
                items.append((thread,q['turn_id'],'agentMessage',o['id'],r['ordinal']))
        db.execute('delete from thread_history_projection_state where thread_id=?',(thread,))
        db.execute('delete from thread_turns where thread_id=?',(thread,))
        db.execute('delete from thread_items where thread_id=?',(thread,))
        db.executemany('insert into thread_turns values (?,?,?,?,?,?,?)',turns)
        db.executemany('insert into thread_items values (?,?,?,?,?)',items)
        db.execute('insert into thread_history_projection_state values (?,?,NULL,NULL)',(thread,len(f.read_bytes())))
        db.commit()
    editor=single.Editor();editor.home=home
    edge=Pipe(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',['--headless','--disable-background-networking','--disable-background-timer-throttling','--no-first-run','--window-size=1100,950','--user-data-dir='+str(home/'edge'),'about:blank'])
    try:
        sid=edge.call('Target.attachToTarget',targetId=next(t['targetId'] for t in edge.call('Target.getTargets')['targetInfos'] if t['type']=='page'),flatten=True)['sessionId']
        def ev(code):
            r=edge.call('Runtime.evaluate',sid,expression=code,awaitPromise=True,returnByValue=True)
            if 'exceptionDetails' in r:raise AssertionError(r['result']['description'][:180])
            return r['result'].get('value')
        def click(sel,n=0):
            x,y=ev(f"(()=>{{let e=document.querySelectorAll('{sel}')[{n}];e.scrollIntoView({{block:'center'}});let b=e.getBoundingClientRect();return [b.x+5,b.y+5]}})()")
            for event in ['mousePressed','mouseReleased']:
                edge.call('Input.dispatchMouseEvent',sid,type=event,x=x,y=y,button='left',clickCount=1)
        ev('window.id='+json.dumps(thread)+';window.data='+json.dumps(current())+';true')
        ev("""document.documentElement.lang='zh';crypto.randomUUID=()=>Math.random().toString();
        window.draw=(old=false)=>{
          const els=[...document.querySelectorAll('.row')];
          if(!data.length)els.forEach(el=>el.remove());
          data.forEach((t,n)=>{
            const e=els[n]||document.createElement('div');e.className='row';
            const key=old?'previous-'+n:t.items[0].id;
            Object.assign(e.dataset,{responseUpdateThread:id,responseUpdateTurn:t.turnId,responseUpdateItem:key,completedResponseItem:key});
            if(!els[n]){e.textContent='progress';document.body.append(e)}
          })
        };
        draw(true);window.hydrates=0;
        const m={getHostId:()=>'local',getConversation:()=>({id,resumeState:'resumed',threadRuntimeStatus:{type:'idle'}}),hasLocalHistorySubscription:()=>true,getTurnCoordinator:()=>({deferAutomaticTurns(){}}),
        getLoadedConversationHistory:()=>({turns:data}),hydrateBackgroundThreads:()=>{hydrates++;draw()},
        sendRequest(method,p){
          if(method==='thread/turns/list')return {data:data.map(t=>({id:t.turnId}))};
          if(method==='thread/read')return {thread:{id,status:{type:'notLoaded'}}};
          if(method==='thread/loaded/list')return {data:[]};
          if(method==='thread/items/list')return {data:data.find(t=>t.turnId===p.turnId).items.map(item=>({turnId:p.turnId,item}))};
          return {}
        }};
        window.mock={appServerManagers:{open:()=>({status:'ready',manager:m})}};true""")
        def install(js):
            js=js[:js.index(' const scripts')]+' const host=window.mock;'+js[js.index(' if(!host)'):]
            assert ev(js)=='installed'
            ev("window.__turnKit.allow([id]);document.querySelector('.tk-msg')?.remove()")
            time.sleep(.55)
        if os.getenv('TK_COMPARE_FIX1'):
            install(subprocess.check_output(['git','show','f70f945:turnkit.js']).decode('utf8'))
            ev('draw()')
            time.sleep(.3)
            click('.row+.tk-bar button:nth-child(4)')
            print('Fix1 selected after row reuse:',ev("document.querySelectorAll('.tk-tray').length"))
            ev("window.__turnKit.sync('zh',true);draw(true)")
        install(Path('turnkit.js').read_text('utf8'))
        ev('draw()')
        for batch in [1,2]:
            before=current()
            selected=[t['items'][0]['id'] for t in before]
            for j in range(2):click('.row+.tk-bar button:nth-child(4)',j)
            click('.tk-tray button',1)
            dialogs=writes=0
            for step in range(240):
                time.sleep(.02)
                r=ev("""({state:window.__turnKit.sync('zh',false),dialog:!!document.querySelector('dialog'),msg:document.querySelector('.tk-msg')?.textContent})""")
                if r.get('msg'):assert r['msg'].startswith('已删除 '),r['msg']
                if r['dialog']:
                    dialogs+=1
                    assert ev("document.querySelector('.tk-all-progress').checked") is False
                    if batch==2:click('.tk-all-progress')
                    click('.tk-dialog footer button',1)
                elif r['state'].get('request'):
                    req=r['state']['request']
                    if req['op']=='writeArchived':
                        arch=home/'archived_sessions'/f.name;arch.parent.mkdir(exist_ok=True);f.rename(arch)
                        state.execute('update threads set archived=1,rollout_path=?',(str(arch),));state.commit()
                        writes+=1
                    result=editor.request(req)
                    assert 'error' not in result,result.get('error')
                    if req['op']=='preview':
                        assert [e['item'] for e in result['entries']][:2]==selected
                    if req['op']=='writeArchived':
                        arch.rename(f);state.execute('update threads set archived=0,rollout_path=?',(str(f),));state.commit()
                        rebuild_index()
                        ev('window.data='+json.dumps(current())+';true')
                    ev('window.__turnKit.reply('+json.dumps(req['seq'])+','+json.dumps(result)+')')
                elif not r['state']['busy']:break
            assert dialogs==writes==1 and ev('hydrates')==batch,(dialogs,writes,ev('hydrates'))
            actual=[item['id'] for t in current() for item in t['items']]
            expected=[k for k in keys if k not in selected] if batch==1 else []
            assert actual==expected
            assert all((key.encode() in f.read_bytes())==(key in expected) for key in keys)
            assert ev("Array.from(document.querySelectorAll('.row'),e=>e.dataset.responseUpdateItem)")==[t['items'][0]['id'] for t in current()]
            print('PASS',sum(len(t['items']) for t in before),'->',len(actual),'selected',[v[-6:] for v in selected],'one confirmation, one write, stale view refreshed')
            ev("document.querySelector('.tk-msg')?.remove()")
            time.sleep(.4)
    finally:
        edge.call('Browser.close')
        db.close();state.close()
if __name__=='__main__':
    run(Path(tempfile.mkdtemp(prefix='progress-')).resolve(),uid(),[uid(),uid()],['msg_'+uid() for _ in range(10)])

import sys
import tempfile,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
profile=tempfile.mkdtemp(prefix='turnkit-test-')
from start import *
p=Pipe(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',['--headless','--disable-background-networking','--no-first-run','--user-data-dir='+profile,'about:blank'])
try:
 sid=p.call('Target.attachToTarget',targetId=next(t['targetId'] for t in p.call('Target.getTargets')['targetInfos'] if t['type']=='page'),flatten=True)['sessionId']
 def ev(s):
  r=p.call('Runtime.evaluate',sid,expression=s,awaitPromise=True,returnByValue=True)
  if 'exceptionDetails'in r:raise Exception(r['result']['description'])
  return r['result'].get('value')
 js=Path('turnkit.js').read_text(encoding='utf8')
 ev("""window.confirm=()=>true;crypto.randomUUID=()=> '01234567-0123-0123-0123-'+String(Math.random()).slice(2,14).padEnd(12,'0');let id=crypto.randomUUID(),ids=[crypto.randomUUID(),crypto.randomUUID(),crypto.randomUUID()],active=false;
 document.body.innerHTML=ids.map(t=>'<div data-response-update-thread="'+id+'" data-response-update-turn="'+t+'" data-response-update-item="'+t+'">answer</div>').join('');
 const m={getHostId:()=>'local',getConversation:()=>({id,resumeState:'resumed',threadRuntimeStatus:{type:active?'active':'idle'}}),hasLocalHistorySubscription:()=>true,getTurnCoordinator:()=>({deferAutomaticTurns(){}}),getLoadedConversationHistory:()=>({turns:ids.map(turnId=>({turnId}))}),sendRequest(method,p){if(method==='thread/turns/list')return {data:ids.map(id=>({id}))};if(method!=='thread/revert'||p.threadId!==id)throw Error();ids=ids.slice(0,ids.indexOf(p.beforeTurnId));return {thread:{id}}}};
 window.mock={appServerManagers:{open:()=>({status:'ready',manager:m})}}""")
 js=js[:js.index(' const scripts')]+' const host=window.mock;'+js[js.index(' if(!host)'):]
 ev('document.documentElement.lang='+json.dumps(os.getenv('TEST_LANG','en')))
 js=js.replace(' let stopPrevious=', ' window.testWatch=watchChat;window.testPosition=remember; let stopPrevious=')
 assert ev(js)=='installed' 
 assert ev("document.querySelectorAll('.tk-bar').length")==0
 ev("window.__turnKit.allow([crypto.randomUUID()])")
 assert ev("document.querySelectorAll('.tk-bar').length")==0
 ev("window.__turnKit.allow([id])")
 assert ev("window.__turnKit.sync('en',false).ids[0]===id")
 ev('window.__turnKit.allow([])')
 assert ev("document.querySelectorAll('.tk-bar').length")==0
 ev("window.__turnKit.allow([id])")
 ev("window.__turnKit.sync(document.documentElement.lang,false)")
 assert ev("document.querySelectorAll('.tk-bar button')[1].textContent")=={'zh':'删除单条','ja':'削除','ko':'삭제','es':'Eliminar'}.get(os.getenv('TEST_LANG'),'Delete')
 for language,label in [('zh','删除单条'),('en','Delete'),('ja','削除'),('es','Eliminar'),('ko','삭제'),('zh','删除单条')]:
  assert ev("window.__turnKit.sync("+json.dumps(language)+",false)")['alive']
  assert ev("document.querySelectorAll('.tk-bar button')[1].textContent")==label
  assert ev("document.querySelectorAll('.tk-bar').length")==3
 def click(i,sel='.tk-bar button'):
  x,y=ev(f"(()=>{{let b=document.querySelectorAll('{sel}')[{i}].getBoundingClientRect();return [b.x+5,b.y+5]}})()")
  for t in ['mousePressed','mouseReleased']:p.call('Input.dispatchMouseEvent',sid,type=t,x=x,y=y,button='left',clickCount=1)
  time.sleep(.15)
 print(ev("document.querySelectorAll('.tk-bar').length"))
 click(1)
 q=ev("window.__turnKit.poll()")
 assert q['op']=='preview' and q['x']['targets'][0]['turn']==ev('ids[0]')
 ev("window.__turnKit.reply("+json.dumps(q['seq'])+",{token:'demo',entries:[{text:'demo',num:1,role:'user'}],summary:true})")
 time.sleep(.15)
 assert ev("/摘要|Summaries|要約|요약|resumen/.test(document.querySelector('.tk-dialog small').textContent)")
 click(0,'.tk-dialog button')
 assert ev('ids.length')==3
 ev('active=true');click(6);assert ev('ids.length')==3
 ev('active=false');click(6);click(1,'.tk-dialog button');assert ev('ids.length')==2
 click(4);click(1,'.tk-dialog button');assert ev('ids.length')==1
 ev("""document.body.innerHTML='<div id="box" style="height:220px;overflow:auto"><div style="height:400px"></div><div data-response-update-thread="'+id+'" data-response-update-turn="'+ids[0]+'" data-response-update-item="fixed">remaining</div><div style="height:600px"></div></div>';window.box=document.querySelector('#box');box.scrollTop=350""")
 time.sleep(.32)
 ev("""window.endHold=window.testPosition(id,[]);box.querySelector('[data-response-update-turn]').replaceWith(box.querySelector('[data-response-update-turn]').cloneNode(true));box.firstChild.style.height='250px';box.scrollTop=0;endHold()""")
 time.sleep(.4)
 print('restored',ev("box.scrollTop"))
 assert abs(ev('box.scrollTop')-200)<2
 ev("window.dispatchEvent(new WheelEvent('wheel'));box.scrollTop=85")
 time.sleep(.15)
 assert ev("box.scrollTop")==85
 # Simulate two deleted messages, losing the scroll offset during DOM replacement.
 ev("""window.tids=[crypto.randomUUID(),crypto.randomUUID(),ids[0]];
 box.innerHTML='<div style="height:400px"></div>'+tids.map((t,j)=>'<div data-response-update-thread="'+id+'" data-response-update-turn="'+t+'" data-response-update-item="'+t+'">line '+j+'</div>').join('')+'<div style="height:600px"></div>';box.scrollTop=400""")
 time.sleep(.45)
 ev("""window.rows=[...box.querySelectorAll('[data-response-update-turn]')];window.y0=rows[2].getBoundingClientRect().top;
 window.releaseHold=window.testPosition(id,tids.slice(0,2).map(turn=>({turn,role:'assistant'})));
 rows[0].remove();rows[1].remove();rows[2].replaceWith(rows[2].cloneNode(true));box.scrollTop=0;releaseHold()""")
 time.sleep(.65)
 assert ev("Math.abs(box.querySelector('[data-response-update-turn]').getBoundingClientRect().top-y0)<2")
 print('PASS multi-select scroll anchor')
 ev("""window.reopens=[];window.testRoot={tag:3,stateNode:{}};testRoot.stateNode.current=testRoot;
 window.testLoc={pathname:'/local/'+id};window.fakeEl={__reactFiber$test:{return:testRoot,memoizedProps:{value:{location:testLoc,navigator:{push(){},replace(r){reopens.push(r.pathname)}}}}}};true""")
 for target,manual,ok,want in [('/',False,True,1),('/new',False,True,1),('/settings',False,True,0),('/',True,True,0),('/',False,False,0),('/local/other',False,True,0)]:
  ev("reopens=[];testLoc.pathname='/local/'+id;window.finishWatch=testWatch(fakeEl,id)")
  if manual:ev("window.dispatchEvent(new Event('pointerdown'))")
  ev('testLoc.pathname='+json.dumps(target)+';finishWatch('+json.dumps(ok)+')')
  assert ev("reopens.length")==want,(target,ev('reopens'))
  if want:assert ev("reopens[0]==='/local/'+id")
 ev("testLoc.pathname='/local/'+id;reopens=[];window.finishWatch=testWatch(fakeEl,id);finishWatch(true)")
 assert ev('reopens.length')==0
 ev("testLoc.pathname='/'")
 time.sleep(.32)
 assert ev('reopens.length')==1
 print('PASS homepage recovery, delayed redirect, manual switch, other chat, failed restore')
 ev("""window.dispatchEvent(new Event('pointerdown'));box.remove();
 window.makeRow=(value,on)=>{
 const row=document.createElement('div');
 row.textContent='same title';row.setAttribute('role','button');
 for(const [k,v] of Object.entries({id:'local:'+value,active:String(on),kind:'local','host-id':'local'}))row.setAttribute('data-app-action-sidebar-thread-'+k,v);
 row.onclick=()=>{window.clickedRows.push(value);row.setAttribute('data-app-action-sidebar-thread-active','true')};
 document.body.append(row);return row};
 window.clickedRows=[];window.other=makeRow(crypto.randomUUID(),false);window.orig=makeRow(id,true);
 window.doneSide=testWatch({},id);orig.remove();doneSide(true);true""")
 time.sleep(.36)
 assert ev("clickedRows.length")==0
 ev("window.orig=makeRow(id,false);true")
 time.sleep(.65)
 assert ev("clickedRows.length===1&&clickedRows[0]===id")
 ev("""window.dispatchEvent(new Event('pointerdown'));clickedRows=[];
 orig.onclick=()=>{clickedRows.push(performance.now()-window.startTime);orig.setAttribute('data-app-action-sidebar-thread-active','true')};
 window.doneSide=testWatch({},id);orig.setAttribute('data-app-action-sidebar-thread-active','false');
 window.startTime=performance.now();doneSide(true);true""")
 time.sleep(.5)
 assert ev("clickedRows.length===1")
 print("sidebar ready to click ms",ev("clickedRows[0]"))
 for reason in ['beforeinput','switch','keep']:
  ev("clickedRows=[];orig.setAttribute('data-app-action-sidebar-thread-active','true');other.setAttribute('data-app-action-sidebar-thread-active','false');window.doneSide=testWatch({},id);true")
  if reason!='keep':ev("orig.setAttribute('data-app-action-sidebar-thread-active','false')")
  if reason=='beforeinput':ev("window.dispatchEvent(new Event('beforeinput'))")
  if reason=='switch':ev("other.setAttribute('data-app-action-sidebar-thread-active','true')")
  ev('doneSide(true)')
  time.sleep(.45)
  assert ev("clickedRows.length")==0,reason
  ev("window.dispatchEvent(new Event('pointerdown'))")
 print('PASS exact local sidebar key, remount, same title, input, switch, still open')
 assert ev("window.__turnKit.sync('zh',true)")['stopped']
 assert ev("document.querySelectorAll('.tk-bar').length")==0
 print('PASS')
finally:p.call('Browser.close')




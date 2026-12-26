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
 js=js.replace(' let stopPrevious=', ' window.testPosition=remember; let stopPrevious=')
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
 ev("window.__turnKit.reply("+json.dumps(q['seq'])+",{error:'cancelled'})")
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
 assert ev("window.__turnKit.sync('zh',true)")['stopped']
 assert ev("document.querySelectorAll('.tk-bar').length")==0
 print('PASS')
finally:p.call('Browser.close')



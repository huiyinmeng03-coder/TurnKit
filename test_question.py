from pathlib import Path
s=Path('test_backend.py').read_text(encoding='utf8').split('from start import Pipe')[0]
s=s.replace("  events=[dict(type='response.created'", """  global calls
  calls+=1
  if calls==1:
   msg=dict(type='function_call',id='fc_'+uuid.uuid4().hex,call_id=key,name='request_user_input_async',arguments=json.dumps(dict(questions=[dict(title='Choose a colour?',options=['Blue','Green'])])))
  events=[dict(type='response.created'""")
s=s.replace("if v.get('method')=='error':", "if 'id' in v and 'method' in v:print('server request',v.get('method'))\n  if v.get('method')=='error':")
calls=0
key='call_123456789test'
exec(s)
turn('question test')
op('archive')
f=path()
assert f.resolve().is_relative_to(h.resolve()/'archived_sessions') and h.parent==lab and len(h.name)==32
items=list(map(json.loads,f.read_bytes().splitlines()))
j=next(j for j,r in enumerate(items) if r['payload'].get('name')=='request_user_input_async')
t=targets(10)['ids'][0]
template=next(r for r in items if r['payload'].get('item',{}).get('type')=='AgentMessage')
import copy
question=copy.deepcopy(template)
questions=json.loads(items[j]['payload']['arguments'])['questions']
text='Choose a colour?\n- Blue\n- Green'
question['payload']['item'].update(id=key,phase='final_answer',delivery='async',questions=questions,content=[dict(type='Text',text=text)])
out=next(r for r in items if r['payload'].get('type')=='function_call_output' and r['payload']['call_id']==key)
out['payload']['output']='{"accepted":true}'
items.insert(j+1,question)
for row in items[j+1:]:row['ordinal']+=1
question['ordinal']=items[j]['ordinal']+1
f.write_bytes(b''.join((json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n').encode() for r in items))
with sqlite3.connect(h/'thread_history_1.sqlite') as c:
 for tab in ('thread_items','thread_turns','thread_history_projection_state'):
  c.execute('delete from '+tab+' where thread_id=?',(i,))
op('unarchive');resume()
page=call('thread/items/list',threadId=i,turnId=t,limit=100)
print('rebuilt',[(r['item']['type'],r['item'].get('delivery')) for r in page['data']])
assert any(r['item']['id']==key for r in page['data'])

compound=json.dumps(['request_user_input_async',key,0],separators=(',',':'))
# Wrong subquestion, wrong identity or duplicate selection must fail before archive.
base=dict(id=i,ids=[t]);agent=dict(turn=t,user=False,item=compound)
original=path().read_bytes()
for bad in [compound.replace(',0]',',1]'),compound.replace(key,'other'),compound[:-1],json.dumps(['request_user_input_async',targets(5)['targets'][-1]['item'],0])]:
 try:tk.prepare(h,dict(base,targets=[dict(agent,item=bad)]))
 except ValueError:pass
 else:raise AssertionError('bad question accepted')
try:tk.prepare(h,dict(base,targets=[agent,dict(agent,item=key)]))
except ValueError:pass
else:raise AssertionError('duplicate')
assert original==path().read_bytes()
print('PASS mismatched IDs and duplicate selection')
reply='<send_user_message_question_reply>\n'+json.dumps([dict(questionItemId=compound,question='Choose a colour?',answer='Blue')])+'\n</send_user_message_question_reply>\n'
turn(reply)
before_targets=targets(50)['targets']
assert len(before_targets)>=5
from start import Pipe
ui=Path('test_backend.py').read_text(encoding='utf8').split('from start import Pipe')[1].split('for j in range(4):turn')[0]
ui=ui.replace('for n in [4,1,1]:','for n in [1]:').replace('x=targets(n);before=',"""x=targets(50);x['targets']=[agent];before=""")
ui=ui.replace("   else:click('.row+.tk-bar button:nth-child(2)')", """   else:
    ev('''const questionElement=document.querySelectorAll('.row')[1];
    questionElement.dataset.responseUpdateItem='''+json.dumps(compound)+''';
    questionElement.dataset.completedResponseItem=questionElement.dataset.responseUpdateItem;
    questionElement.textContent='Choose a colour? 07:24';true''')
    time.sleep(.45)
    click('.row+.tk-bar button:nth-child(2)',1)""")
ui=ui.replace("     started=time.monotonic();click", """     assert ev("document.querySelector('dialog p').textContent.includes('交互提问') && document.querySelector('dialog p').textContent.includes('Choose a colour?')")
     assert ev("document.querySelector('dialog small').textContent.includes('回答会保留')")
     started=time.monotonic();click""")
exec(ui)
run_ui()
after_targets=targets(50)['targets']
assert all(row in after_targets for row in before_targets if row['item']!=key)
assert all(row['item']!=key for row in after_targets)
payloads=[json.loads(l)['payload'] for l in path().read_bytes().splitlines()]
assert all(r.get('call_id')!=key and r.get('item',{}).get('id')!=key for r in payloads)
assert any(reply in str(v.get('text','')) for r in payloads if r.get('role')=='user' for v in r.get('content',[]))
print('PASS async question, UI compound key, reply preserved, continued and reopened')

from test_images import test,uid,json,sqlite3
from single import prepare,apply

def check(home,i,f,x,editor):
 t,other=x['ids'][1:3]
 db=sqlite3.connect(home/'thread_history_1.sqlite')
 def agent(turn):
  key=db.execute("select item_id from thread_items where turn_id=? and item_type='agentMessage'",(turn,)).fetchone()[0]
  event=dict(type='event_msg',payload=dict(type='item_completed',turn_id=turn,item=dict(id=key,type='AgentMessage',phase='commentary',content=[dict(type='text',text='same')])))
  reply=dict(type='response_item',payload=dict(type='message',role='assistant',id=key,content=[dict(type='output_text',text='same')]))
  return key,event,reply
 key,event,reply=agent(t)
 _,foreign,body=agent(other)
 def tool(turn):
  return dict(type='event_msg',payload=dict(type='item_completed',turn_id=turn,item=dict(id=uid(),type='CommandExecution')))
 keep=tool(other);late=tool(t)
 a=list(map(json.loads,f.read_bytes().splitlines()))
 idx=next(j for j,r in enumerate(a) if r['payload'].get('turn_id')==t and r['payload']['type']=='task_complete')
 a[idx:idx]=[event,keep,reply,foreign,body]
 a.append(late)
 def save():
  raw=b''.join((json.dumps(r)+'\n').encode() for r in a)
  f.write_bytes(raw)
  db.execute('update thread_history_projection_state set next_rollout_byte_offset=?',(len(raw),))
  db.commit()
  return raw
 raw=save()
 user=x['targets'][0]
 x['targets']=[dict(turn=t,item=key,user=False)]
 plan=prepare(home,x)
 rows=list(map(json.loads,plan[2].splitlines()))
 assert event not in rows and reply not in rows and all(r in rows for r in (keep,late,foreign,body))
 x['targets'].append(user)
 body['payload']['id']=uid()
 bad=save()
 try:prepare(home,x)
 except ValueError:pass
 else:raise AssertionError('mismatched id')
 assert f.read_bytes()==bad
 body['payload']['id']=foreign['payload']['item']['id']
 assert save()==raw
 plan=prepare(home,x)
 assert apply(home,plan).read_bytes()==raw
 rows=list(map(json.loads,f.read_bytes().splitlines()))
 assert all(r in rows for r in (keep,foreign,body)) and reply not in rows
 assert not any(r['payload'].get('turn_id')==t for r in rows)
 assert not db.execute('select * from thread_items where turn_id=?',(t,)).fetchall()
 db.close()
test(False,check)
print('PASS interleaved commentary, same text, wrong ID, late tool, backup and index')

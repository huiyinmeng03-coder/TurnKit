from test_images import *
from single import prepare,apply
def check(home,i,f,x,editor):
 ids=x['ids'];lines=f.read_bytes().splitlines(True)
 t=ids[1];owner=ids[0]
 event=dict(type='event_msg',payload=dict(type='item_completed',turn_id=owner,item=dict(id=uid(),type='McpToolCall')))
 extra=(json.dumps(event)+'\n').encode()
 idx=next(j for j,l in enumerate(lines) if json.loads(l)['payload'].get('turn_id')==t and json.loads(l)['payload']['type']=='task_complete')
 lines.insert(idx,extra)
 raw=b''.join(lines)+extra;f.write_bytes(raw)
 db=sqlite3.connect(home/'thread_history_1.sqlite')
 db.execute("delete from thread_items where item_type='agentMessage'")
 db.execute('update thread_history_projection_state set next_rollout_byte_offset=?',(len(raw),))
 for tid in ids:
  indexes=[j for j,l in enumerate(lines) if json.loads(l)['payload'].get('turn_id')==tid and json.loads(l)['payload'].get('type') in ('task_started','task_complete')]
  db.execute('update thread_turns set rollout_byte_offset=?,rollout_end_byte_offset=? where turn_id=?',(sum(map(len,lines[:indexes[0]])),sum(map(len,lines[:indexes[1]+1])),tid))
 other=uid()
 for table in ('thread_items','thread_turns','thread_history_projection_state'):
  db.execute('insert into '+table+' (thread_id) values (?)',(other,))
 db.commit()
 plan=prepare(home,x)
 assert plan[2].count(extra)==2 and t in plan[8]
 with f.open('ab') as held:
  try:apply(home,plan)
  except ValueError as e:assert '写入' in str(e)
  else:raise AssertionError()
 assert f.read_bytes()==raw
 backup=apply(home,plan)
 assert backup.read_bytes()==raw and f.read_bytes()==plan[2]
 # RC6 invalidates the edited thread and lets the app server rebuild its index.
 for table in ('thread_items','thread_turns','thread_history_projection_state'):
  assert not db.execute('select 1 from '+table+' where thread_id=?',(i,)).fetchall()
  assert db.execute('select count(*) from '+table+' where thread_id=?',(other,)).fetchone()==(1,)
 kept=[json.loads(line)['payload'] for line in f.read_bytes().splitlines()]
 assert [v['turn_id'] for v in kept if v.get('type')=='task_started']==[tid for tid in ids if tid not in plan[8]]
 assert f.read_bytes().count(extra)==2
 db.close()
 with f.open('ab') as stream:stream.write(b'{}\n')
 assert backup.read_bytes()==raw
for batch in (False,True):test(batch,check)
print('PASS last item, late MCP, single and batch, index isolation, lock, append')

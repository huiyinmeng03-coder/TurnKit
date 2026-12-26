from test_images import test,uid,json,sqlite3
from contextlib import closing

def run():
 for case in ['summary','rollback','mixed','whole','invalid','stale','after']:
  def probe(home,i,f,x,ed):
   lines=f.read_bytes().splitlines(True)
   def row(k,**p):return (json.dumps(dict(type=k,payload=p))+'\n').encode()
   summary=row('compacted',message='keep original summary',replacement_history=[dict(type='message',role='user',content=['test1'])])
   markers=[]
   spot=next(j for j,l in enumerate(lines) if x['ids'][2].encode() in l)
   if case!='rollback':
    markers.extend([summary,row('event_msg',type='context_compacted')])
   if case not in ('summary','after'):
    for _ in range(2):
     ghost=uid()
     markers.extend([row('event_msg',type='task_started',turn_id=ghost),row('event_msg',type='task_complete',turn_id=ghost),row('event_msg',type='thread_rolled_back',num_turns=99 if case=='invalid' else 1)])
   if case=='after':spot=1
   if case=='whole':lines.insert(spot-1,summary);spot+=1
   lines[spot:spot]=markers
   raw=b''.join(lines);f.write_bytes(raw)
   with closing(sqlite3.connect(home/'thread_history_1.sqlite')) as d:
    d.execute('update thread_history_projection_state set next_rollout_byte_offset=?',(len(raw),))
    if case=='whole':d.execute("delete from thread_items where turn_id=? and item_type='agentMessage'",(x['ids'][1],))
    d.commit()
   result=ed.request(dict(op='preview',x=x))
   assert case=='invalid' or 'summary' in result,(case,result)
   if case=='invalid':
    assert 'error' in result and f.read_bytes()==raw;return
   assert result['summary']==(case not in ('rollback','after')),result
   if case=='stale':f.write_bytes(raw+b'\n')
   reply=ed.request(dict(op='write',token=result['token'],x=x))
   if case=='stale':
    assert 'error' in reply and f.read_bytes()==raw+b'\n';return
   assert reply=={'ok':True},reply
   new=f.read_bytes()
   assert b''.join(markers) in new and new.count(summary)==raw.count(summary)
   assert b'test0' in new and b'"text": "test1"' not in new
   assert next((home/'turnkit-recovery'/i).glob('*.bak')).read_bytes()==raw
   with closing(sqlite3.connect(home/'thread_history_1.sqlite')) as d:
    assert d.execute('select next_rollout_byte_offset from thread_history_projection_state').fetchone()==(len(new),)
    assert d.execute('select count(*) from thread_turns').fetchone()==(3 if case=='whole' else 4,)
  test(case=='mixed',probe)
if __name__=='__main__':
 run()
 print('PASS summary, consecutive rollback, mixed batch, whole turn, invalid, stale, after')



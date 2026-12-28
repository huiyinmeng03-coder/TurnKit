from pathlib import Path
import tempfile,sqlite3,sys,json,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from single import Editor
def uid():return str(uuid.uuid4())
def test(batch,probe=None):
 with tempfile.TemporaryDirectory() as root:
  home=Path(root);i=uid();ids=[uid() for _ in range(4)]
  f=home/'sessions'/(i+'.jsonl');f.parent.mkdir()
  d=sqlite3.connect(home/'state_5.sqlite')
  d.execute('create table threads(id,rollout_path,history_mode,archived,source)')
  d.execute('insert into threads values (?,?,?,?,?)',(i,str(f),'paginated',0,'vscode'));d.commit();d.close()
  d=sqlite3.connect(home/'thread_history_1.sqlite')
  d.executescript('create table thread_history_projection_state(thread_id,next_rollout_byte_offset,items_revision,items_revision_byte_offset);create table thread_turns(thread_id,turn_id,rollout_ordinal,rollout_byte_offset,rollout_end_byte_offset,first_user_item_id,final_agent_item_id);create table thread_items(thread_id,turn_id,item_type,item_id,rollout_ordinal);')
  a=[];targets=[];expected=[]
  def add(kind,keep=True,**kw):
   row=dict(type=kind,payload=kw);a.append(row)
   if keep:expected.append(row)
  add('session_meta',id=i)
  for j,t in enumerate(ids):
   d.execute('insert into thread_turns values (?,?,?,0,NULL,NULL,NULL)',(i,t,j))
   add('event_msg',type='task_started',turn_id=t)
   item=uid();txt='test'+str(j);parts=[dict(type='text',text=txt)];data=[dict(type='input_text',text=txt)]
   for k in range(j if j<3 else 0):
    path=f'example-{j}-{k}.png'
    parts.append(dict(type='local_image',path=path))
    data.extend([dict(type='input_text',text=f'<image name=[Image #{k+1}] path="{path}">'),dict(type='input_image',image_url='data:image/png;base64,AAAA'),dict(type='input_text',text='</image>')])
   delete=j in ([1,2,3] if batch else [1])
   if delete:targets.append(dict(user=True,item=item,turn=t))
   add('response_item',not delete,type='message',role='user',content=data)
   if j==2:add('response_item',type='message',role='developer',content=[dict(type='input_text',text='keep')])
   d.execute('insert into thread_items values (?,?,?,?,?)',(i,t,'userMessage',item,len(a)))
   add('event_msg',not delete,type='item_completed',turn_id=t,item=dict(type='UserMessage',id=item,content=parts))
   d.execute('insert into thread_items values (?,?,?,?,?)',(i,t,'agentMessage',uid(),len(a)))
   add('event_msg',type='task_complete',turn_id=t)
  f.write_bytes(b''.join((json.dumps(v)+'\n').encode() for v in a))
  d.execute('insert into thread_history_projection_state values (?,?,NULL,NULL)',(i,f.stat().st_size));d.commit();d.close()
  ed=Editor();ed.home=home;x=dict(id=i,ids=ids,targets=targets)
  if probe:return probe(home,i,f,x,ed)
  res=ed.request(dict(op='preview',x=x));assert 'token' in res,res
  assert '1 张图片' in res['entries'][0]['text']
  if batch:assert '2 张图片' in res['entries'][1]['text']
  def request(op):return ed.request(dict(op=op,x=x,token=res['token']))
  assert request('guard')=={'ok':True}
  def move(src,dst,archive):
   dst.parent.mkdir(exist_ok=True)
   src.rename(dst)
   db=sqlite3.connect(home/'state_5.sqlite')
   db.execute('update threads set archived=?,rollout_path=?',(archive,str(dst)));db.commit();db.close()
  arch=home/'archived_sessions'/f.name
  move(f,arch,1)
  assert request('writeArchived')=={'ok':True}
  move(arch,f,0)
  assert request('restored')=={'ok':True}
  assert [json.loads(l) for l in f.read_bytes().splitlines()]==expected
if __name__=='__main__':
 for mode in (False,True):test(mode)
 print('PASS single image and mixed batch')

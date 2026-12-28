"""Single-message edit for local paginated history. No model or network calls."""
import hashlib,json,sqlite3,os,uuid,ctypes
from pathlib import Path
from contextlib import closing

def require(ok,msg='记录格式不匹配，未修改'):
 if not ok:raise ValueError(msg)

def dbfile(home,name):
 prefix=name.rsplit('_',1)[0]
 versions={f.name for f in home.glob(prefix+'_*.sqlite') if f.stem.split('_')[-1].isdigit()}
 require(versions=={name},'数据库版本未知或冲突，已停止')
 p=(home/name).resolve(strict=True)
 require(p.parent==home)
 return p.as_uri()

def match_message(a,n,msg,user,item):
 role='user' if user else 'assistant'
 parts=msg['content']
 images=[v for v in parts if v['type'] in ('local_image','image')]
 texts=[v['text'] for v in parts if v['type'].lower()=='text']
 require(len(images)+len(texts)==len(parts) and len(texts)<=1 and (user or not images),'仅支持文字及用户发送的图片消息')
 text=texts[0] if texts else ''
 require(text.strip() or images,'空消息无法定位')
 z=n-1 if user else n+1
 if user and a[z]['type']=='response_item' and a[z]['payload'].get('role')=='developer':
  z-=1
 rep=a[z]['payload']
 require(a[z]['type']=='response_item' and rep['type']=='message' and rep['role']==role and (user or rep.get('id')==item),'无法匹配模型输入，已停止')
 data=rep['content']
 idx=0
 if data and data[0]['type'] in ('input_text','output_text') and data[0].get('text')==text:idx=1
 else:require(not text and images,'消息文本不匹配')
 for j,img in enumerate(images,1):
  require(idx<len(data),'图片数量不匹配')
  wrapped=data[idx]['type']=='input_text'
  if wrapped:
   label=data[idx]['text']
   require(label.startswith('<image name=[Image #'+str(j)+']') and label.endswith('>'),'图片标记无法验证')
   idx+=1
  require(idx<len(data) and data[idx]['type']=='input_image' and data[idx].get('image_url'),'图片输入记录不完整')
  if img['type']=='local_image':
   require(wrapped and img.get('path') and img['path'] in label,'图片路径无法核对')
  else:require(img.get('url')==data[idx]['image_url'],'图片内容无法匹配')
  idx+=1
  if wrapped:
   require(idx<len(data) and data[idx].get('text')=='</image>','图片结束标记缺失')
   idx+=1
 require(idx==len(data),'存在未识别的附件，已停止')
 return z,('【含 '+str(len(images))+' 张图片，整条删除】'+text if images else text)

import time,shutil
def columns(db,table,fields):
 require(db.execute("select 1 from sqlite_master where type='table' and name=?",(table,)).fetchone(),'缺少记录表')
 actual={r[1] for r in db.execute('pragma table_info('+table+')')}
 require(set(fields.split())<=actual,'数据库结构不兼容')

def source(home,i,archived=False):
 require(str(uuid.UUID(i))==i)
 with closing(sqlite3.connect(dbfile(home,'state_5.sqlite')+'?mode=ro',uri=True,timeout=.3)) as db:
  columns(db,'threads','id rollout_path history_mode archived source')
  rows=db.execute("select rollout_path from threads where id=? and history_mode='paginated' and archived=? and source in ('vscode','cli','appServer')",(i,int(archived))).fetchall()
 require(len(rows)==1,'仅支持本地分页聊天')
 f=Path(rows[0][0].removeprefix("\\\\?\\")).resolve(strict=True)
 require(f.is_relative_to(home/('archived_sessions' if archived else 'sessions')) and f.name.endswith(i+'.jsonl') and f.is_file() and f.stat().st_nlink==1 and 0<f.stat().st_size<128*1024**2)
 return f

def digest(data):return hashlib.sha256(data).hexdigest()
def save(p,data):
 tmp=p.with_suffix('.'+uuid.uuid4().hex+'.tmp')
 with tmp.open('x',encoding='utf8') as f:
  json.dump(data,f);f.flush();os.fsync(f.fileno())
 os.replace(tmp,p)

def directory(home,i):
 require(str(uuid.UUID(i))==i)
 d=home/'turnkit-recovery'/i
 require(d.resolve()==d)
 return d

def eligible(home,i):
 try:
  d=directory(home,i)
  if any(d.glob('*.pending')) or (d/'archive.guard').exists():return False
  f=source(home,i)
  with f.open('rb') as stream:meta=json.loads(stream.readline(1048576))
  require(meta['type']=='session_meta' and meta['payload']['id']==i)
  with closing(sqlite3.connect(dbfile(home,'thread_history_1.sqlite')+'?mode=ro',uri=True,timeout=.2)) as db:
   check_schema(db)
   return db.execute('select 1 from thread_turns where thread_id=? limit 1',(i,)).fetchone() is not None
 except Exception:return False

def recover(home):
 # Runs only before launching Codex. Never overwrite divergent history.
 issues=[]
 for guard in (home/'turnkit-recovery').glob('*/*.pending'):
  try:
   i=guard.parent.name;d=directory(home,i)
   require(guard.resolve()==guard and uuid.UUID(guard.stem).hex==guard.stem)
   m=json.loads(guard.read_text(encoding='utf8'))
   f=source(home,i);backup=guard.with_suffix('.bak')
   require(backup.resolve()==backup)
   with closing(sqlite3.connect(dbfile(home,'thread_history_1.sqlite')+'?mode=rw',uri=True,timeout=1)) as db:
    db.execute('begin immediate');check_schema(db)
    status=db.execute('select next_rollout_byte_offset from thread_history_projection_state where thread_id=?',(i,)).fetchone()
    now=f.read_bytes();h=digest(now)
    if h==m['after']:
     require(backup.is_file() and digest(backup.read_bytes())==m['before'])
     if status==(m['size'],):
      # File replaced but index transaction rolled back.
      tmp=f.with_name('.turnkit-'+uuid.uuid4().hex+'.tmp')
      try:
       shutil.copyfile(backup,tmp)
       require(f.read_bytes()==now and digest(tmp.read_bytes())==m['before'])
       os.replace(tmp,f)
      finally:tmp.unlink(missing_ok=True)
     else:
      require(status is None or status==(len(now),))
    else:require(h==m['before'] and status==(len(now),))
    db.rollback()
   guard.unlink()
  except Exception:issues.append(guard.parent.name)
 for guard in (home/'turnkit-recovery').glob('*/archive.guard'):
  try:
   i=guard.parent.name;directory(home,i);source(home,i)
   require(guard.resolve()==guard and guard.read_bytes()==b'TurnKit 062')
   guard.unlink()
  except Exception:issues.append(guard.parent.name)
 return issues

def cleanup(home,now=None,limit=500*1024**2):
 now=time.time() if now is None else now
 files=[]
 for meta in (home/'turnkit-recovery').glob('*/*.managed'):
  try:
   d=directory(home,meta.parent.name);f=meta.with_suffix('.bak')
   if any(d.glob('*.pending')) or (d/'archive.guard').exists():continue
   require(uuid.UUID(meta.stem).hex==meta.stem and f.resolve()==f and meta.resolve()==meta and f.stat().st_nlink==1)
   m=json.loads(meta.read_text(encoding='utf8'))
   require(m['size']==f.stat().st_size and 0<m['size']<=128*1024**2)
   files.append((m['time'],f,meta,m))
  except Exception:continue
 total=sum(r[3]['size'] for r in files)
 for stamp,f,meta,m in sorted(files):
  if now-stamp<7*86400 and total<=limit:break
  try:
   if now-stamp<86400 or any(f.parent.glob('*.pending')) or (f.parent/'archive.guard').exists():continue
   if digest(f.read_bytes())!=m['before']:continue
   f.unlink();meta.unlink();total-=m['size']
  except OSError:continue

def check_schema(db):
 columns(db,'thread_turns','thread_id turn_id rollout_ordinal rollout_byte_offset rollout_end_byte_offset first_user_item_id final_agent_item_id')
 columns(db,'thread_items','thread_id turn_id item_type item_id rollout_ordinal')
 columns(db,'thread_history_projection_state','thread_id next_rollout_byte_offset items_revision items_revision_byte_offset')
 require(not db.execute("pragma foreign_key_list(thread_items)").fetchall() or all(r[2]=='thread_turns' for r in db.execute("pragma foreign_key_list(thread_items)")),'索引关联未知')
 allowed="CREATE TRIGGER thread_realtime_items_projection_cleanup AFTER DELETE ON thread_history_projection_state BEGIN DELETE FROM thread_realtime_items WHERE thread_id = OLD.thread_id; END"
 for sql, in db.execute("select sql from sqlite_master where type='trigger' and tbl_name in ('thread_turns','thread_items','thread_history_projection_state')"):
  require(' '.join(sql.split())==allowed,'索引结构未知')

QUESTION_TOOL='request_user_input_async'
def request_key(target,hint):
 key=target.get('item')
 if target['user'] or not isinstance(key,str) or not key.startswith('['):return key,False
 try:parts=json.loads(key)
 except ValueError:parts=None
 require(isinstance(parts,list) and len(parts)==3 and parts[0]==QUESTION_TOOL and isinstance(parts[1],str)
         and parts[1] and type(parts[2]) is int and parts[2]==0,hint+'问题编号或子问题不支持，整批未删')
 return parts[1],True

def question_records(a,n,msg,tid,key,db,i):
 # One rendered question is backed by a call, a display event and a receipt.
 # The user's later answer is a separate message, even if it quotes the question.
 err='交互提问与发送回执无法核对，整批未删'
 qs=msg.get('questions')
 require(msg.get('type')=='AgentMessage' and msg.get('delivery')=='async' and msg.get('phase')=='final_answer'
         and isinstance(qs,list) and len(qs)==1,'只支持单个、已发送的交互提问，整批未删')
 title=qs[0].get('title');options=qs[0].get('options',[])
 require(isinstance(title,str) and title.strip() and isinstance(options,list) and all(isinstance(v,str) for v in options),err)
 text=title+''.join('\n- '+v for v in options)
 require(msg['content']==[dict(type='Text',text=text)],err)
 indexed=db.execute("select item_json from thread_items where thread_id=? and turn_id=? and item_id=? and item_type='agentMessage'",(i,tid,key)).fetchone()
 require(indexed,err)
 data=json.loads(indexed[0])
 require(data.get('type')=='agentMessage' and data.get('id')==key and data.get('delivery')=='async'
         and data.get('questions')==qs and data.get('text')==text,err)
 found=[(k,r['payload']) for k,r in enumerate(a) if r['type']=='response_item' and r['payload'].get('call_id')==key]
 require(len(found)==2,err)
 (start,call),(end,receipt)=found
 require(start+1==n<end and call.get('type')=='function_call' and call.get('name')==QUESTION_TOOL and
         receipt.get('type')=='function_call_output' and json.loads(call['arguments'])==dict(questions=qs)
         and json.loads(receipt['output'])==dict(accepted=True),err)
 for part in (call,receipt):
  require((part.get('internal_chat_message_metadata_passthrough') or {}).get('turn_id')==tid,err)
 require(not any(r['type']=='event_msg' and r['payload'].get('type') in ('task_started','task_complete','turn_aborted') for r in a[start:end]),err)
 return start,end,text

def linked_answer(a,j,msg,questions):
 # Only offer standalone replies quoting exactly one selected question.
 _,txt=match_message(a,j,msg,True,msg['id'])
 tag='<send_user_message_question_reply>';end='</send_user_message_question_reply>'
 clean=txt.strip()
 if not clean.startswith(tag) or not clean.endswith(end):return
 data=json.loads(clean[len(tag):-len(end)])
 if not isinstance(data,list) or len(data)!=1 or not isinstance(data[0],dict):return
 row=data[0]
 if set(row)!={'questionItemId','question','answer'} or not isinstance(row['answer'],str):return
 source,compound=request_key(dict(user=False,item=row['questionItemId']),'')
 if not compound or source not in questions or questions[source]!=row['question']:return
 return row['answer']

def excerpt(text):
 return text if len(text)<=340 else text[:240]+'\n…\n'+text[-88:]

def prepare(home,x,archived=False,details=None):
 i=x['id']; targets=x.get('targets') or [x]
 require(1<=len(targets)<=50,'一次最多选择 50 条')
 turn=targets[0]['turn']
 require(all(str(uuid.UUID(v))==v for v in [i,turn]))
 f=source(home,i,archived)
 require(not any(directory(home,i).glob('*.pending')),'存在未完成恢复')
 raw=f.read_bytes()
 lines=raw.splitlines(keepends=True)
 require(raw.endswith(b'\n'))
 a=[json.loads(l) for l in lines]
 require('history_base' not in a[0]['payload'],'历史已分段，未修改')
 require(a[0]['type']=='session_meta' and a[0]['payload']['id']==i)
 with closing(sqlite3.connect(dbfile(home,'thread_history_1.sqlite')+'?mode=ro',uri=True)) as db:
  check_schema(db)
  proj=db.execute('select next_rollout_byte_offset from thread_history_projection_state where thread_id=?',(i,)).fetchone()
  require(proj==(len(raw),),'会话索引正在更新，请稍后重试')
  ids=[r[0] for r in db.execute('select turn_id from thread_turns where thread_id=? order by rollout_ordinal',(i,))]
  require(ids==x['ids'] and turn in ids,'会话已变化，请重试')
  removed=set();messages=[];counts={};empty=set();questions={}
  for target in targets:
   turn=target['turn']
   require(turn in ids and isinstance(target['user'],bool))
   x=target
   role='user' if x['user'] else 'assistant'
   kind='userMessage' if x['user'] else 'agentMessage'
   rows=db.execute('select rollout_ordinal,item_id from thread_items where thread_id=? and turn_id=? and item_type=?',(i,turn,kind)).fetchall()
   hint=f'第 {ids.index(turn)+1} 轮，第 {len(messages)+1} 个选择：'
   source_key,compound=request_key(x,hint)
   found=[r for r in rows if r[1]==source_key]
   if not found and not x.get('item') and len(rows)==1 and x.get('visible'):found=rows
   require(len(found)==1,hint+'没有匹配的普通消息编号，未删除。系统提示不支持单删。')
   _,item=found[0]
   indices=[j for j,r in enumerate(a) if r['type']=='event_msg' and r['payload'].get('type')=='item_completed' and r['payload'].get('turn_id')==turn and r['payload']['item'].get('id')==item]
   require(len(indices)==1)
   n=indices[0]
   evt=a[n]['payload'];msg=evt['item']
   require(evt['type']=='item_completed' and evt['turn_id']==turn and msg['id']==item and msg['type'].lower()==kind.lower())
   if compound or msg.get('questions'):
    require(source_key==item and not x['user'],hint+'无法确认提问编号，未修改')
    z,receipt,text=question_records(a,n,msg,turn,item,db,i)
    removed.add(receipt)
    questions[item]=msg['questions'][0]['title']
   else:
    z,text=match_message(a,n,msg,x['user'],item)
   if not x.get('item'):
    require(' '.join(text.split())==' '.join(x['visible'].split()) and text.strip(),hint+'正文无法核对，未删除')
   require(not any(r['type']=='compacted' or r['payload'].get('type') in ('thread_rolled_back','context_compacted','compaction') for r in a[min(z,n):]),'后续有压缩或回退记录，无法保证彻底移除')
   for k in range(n+1,len(a)):
    e=a[k]['payload']
    if e.get('type')=='task_started':break
    if e.get('type')=='task_complete' and e.get('turn_id')==turn and not x['user'] and e.get('last_agent_message')==text and db.execute('select final_agent_item_id from thread_turns where thread_id=? and turn_id=?',(i,turn)).fetchone()==(item,):
     e['last_agent_message']=None
     lines[k]=(json.dumps(a[k],ensure_ascii=False,separators=(',',':'))+'\n').encode()
   require(n not in removed,'重复选择了同一条消息')
   counts[turn]=counts.get(turn,0)+1
   total=db.execute("select count(*) from thread_items where thread_id=? and turn_id=? and item_type in ('userMessage','agentMessage')",(i,turn)).fetchone()[0]
   if counts[turn]==total:empty.add(turn)
   removed.update([z,n])
   messages.append((turn,item,text,role,ids.index(turn)+1))
  if details is not None:
   # Only offer extra messages from the same turns, with both a stable index
   # identity and a matching model history entry. Never infer a selection.
   chosen={(t,k) for t,k,*_ in messages}
   candidates={(t,k) for t in counts for k, in db.execute("select item_id from thread_items where thread_id=? and turn_id=? and item_type='agentMessage'",(i,t))}
   phases={};others=[];seen=set();answers={}
   for j,r in enumerate(a):
    p=r['payload']
    if r['type']!='event_msg' or p.get('type')!='item_completed':continue
    obj=p.get('item') or {};t=p.get('turn_id');key=obj.get('id')
    pair=(t,key)
    if questions and t in ids and obj.get('type')=='UserMessage' and key:
     try:answer=linked_answer(a,j,obj,questions)
     except (ValueError,IndexError,TypeError,KeyError):continue
     if answer is not None and db.execute("select 1 from thread_items where thread_id=? and turn_id=? and item_id=? and item_type='userMessage'",(i,t,key)).fetchone():
      answers[pair]=answer;phases[pair]='answer'
      if pair not in chosen and pair not in seen:
       seen.add(pair)
       others.insert(0,dict(turn=t,item=key,num=ids.index(t)+1,phase='answer',role='user',text=excerpt(answer)))
     continue
    if pair not in candidates or obj.get('type')!='AgentMessage':continue
    phase='question' if obj.get('questions') else obj.get('phase')
    phases[pair]=phase
    if pair in chosen or pair in seen or phase not in ('commentary','final_answer','question'):continue
    seen.add(pair)
    try:
     if phase=='question':_,_,body=question_records(a,j,obj,t,key,db,i)
     else:_,body=match_message(a,j,obj,False,key)
    except (ValueError,KeyError,IndexError,TypeError):continue
    others.append(dict(turn=t,item=key,num=ids.index(t)+1,phase=phase,role='assistant',text=excerpt(body)))
   details.update(others=others,phases=phases,answers=answers)
  def late_tool(r):
   p=r['payload'];item=p.get('item') or {}
   return (r['type']=='event_msg' and p.get('type')=='item_completed'
           and item.get('type')=='McpToolCall' and bool(item.get('id')))
  for tid in empty:
   starts=[k for k,r in enumerate(a) if r['type']=='event_msg' and r['payload'].get('type')=='task_started' and r['payload'].get('turn_id')==tid]
   require(len(starts)==1,'无法确认整轮起点')
   start=starts[0]
   end=next((k for k in range(start+1,len(a)) if a[k]['type']=='event_msg' and a[k]['payload'].get('type') in ('task_started','task_complete','turn_aborted')),None)
   require(end is not None and a[end]['payload'].get('type')!='task_started' and a[end]['payload'].get('turn_id')==tid,'无法确认整轮终点')
   # Late tool events may land inside a later turn, even after its owner finished.
   # Keep foreign events byte-for-byte unless their owner is also being removed.
   for k in range(start,end+1):
    r=a[k];p=r['payload'];owner=p.get('turn_id')
    if owner in (None,tid):continue
    require(owner in ids and late_tool(r),'交错记录归属无法核实，未修改')

   for k in range(start,end+1):
    rec=a[k];payload=rec['payload']
    if payload.get('turn_id') not in (None,tid):continue
    if rec['type']=='response_item' and (payload.get('role') in ('system','developer') or payload.get('type')=='additional_tools'):continue
    removed.add(k)
  if empty:
   for k,r in enumerate(a):
    if k not in removed and r['payload'].get('turn_id') in empty and late_tool(r):removed.add(k)
 new=b''.join(l for j,l in enumerate(lines) if j not in removed)
 return (f,raw,new,i,messages[0][0],messages[0][1],messages,removed,empty)

from contextlib import contextmanager
@contextmanager
def no_writer(path):
 # Allow readers and atomic rename, deny any overlapping writer including an append-only handle.
 kernel=ctypes.WinDLL('kernel32',use_last_error=True)
 create=kernel.CreateFileW
 create.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p]
 create.restype=ctypes.c_void_p
 deadline=time.monotonic()+3
 while True:
  handle=create(str(path),0x80000000,5,None,3,0x80,None)
  if handle!=ctypes.c_void_p(-1).value:break
  code=ctypes.get_last_error()
  if code!=32:raise ctypes.WinError(code)
  if time.monotonic()>=deadline:raise ValueError('写入锁冲突（32），本次未修改。')
  time.sleep(.05)
 try:yield
 finally:kernel.CloseHandle(ctypes.c_void_p(handle))


def apply(home,plan,*,archived=False):
 with no_writer(plan[0]):
  require(source(home,plan[3],archived)==plan[0],'会话路径已变化')
  return apply_locked(home,plan)

def apply_locked(home,plan):
 f,raw,new,i,turn,item,*_=plan
 require(f.read_bytes()==raw,'聊天已更新，未修改')
 stamp=uuid.uuid4().hex
 backup=home/'turnkit-recovery'/i/(stamp+'.bak')
 require(backup.parent.resolve()==backup.parent and not backup.exists(),'备份目录不安全')
 backup.parent.mkdir(parents=True,exist_ok=True)
 tmp=f.with_name('.turnkit-'+stamp+'.tmp')
 with closing(sqlite3.connect(dbfile(home,'thread_history_1.sqlite')+'?mode=rw',uri=True,timeout=1)) as db:
  try:
   db.execute('PRAGMA trusted_schema=OFF')
   check_schema(db)
   with tmp.open('xb') as stream:
    stream.write(new);stream.flush();os.fsync(stream.fileno())
   db.execute('begin immediate')
   require(db.execute('select next_rollout_byte_offset from thread_history_projection_state where thread_id=?',(i,)).fetchone()==(len(raw),))
   require(db.execute('select 1 from thread_items where thread_id=? and turn_id=? and item_id=?',(i,turn,item)).fetchone())
   require(f.read_bytes()==raw,'聊天已更新，未修改')
   offsets={0:0};old=pos=0
   lines=iter(new.splitlines(keepends=True))
   for j,line in enumerate(raw.splitlines(keepends=True)):
    old+=len(line)
    if j not in plan[7]:pos+=len(next(lines))
    offsets[old]=pos
   require(pos==len(new))
   turns=db.execute('select turn_id,rollout_byte_offset,rollout_end_byte_offset,first_user_item_id,final_agent_item_id from thread_turns where thread_id=?',(i,)).fetchall()
   require(turns)
   for tid,key,*_ in plan[6]:
    require(db.execute('delete from thread_items where thread_id=? and turn_id=? and item_id=?',(i,tid,key)).rowcount==1)
   for tid,start,end,first,last in turns:
    if tid in plan[8]:
     require(not db.execute("select 1 from thread_items where thread_id=? and turn_id=? and item_type in ('userMessage','agentMessage')",(i,tid)).fetchone())
     db.execute('delete from thread_items where thread_id=? and turn_id=?',(i,tid))
     require(db.execute('delete from thread_turns where thread_id=? and turn_id=?',(i,tid)).rowcount==1)
     continue
    require(start in offsets and (end is None or end in offsets),'索引偏移不兼容')
    keys={m[1] for m in plan[6] if m[0]==tid}
    if first in keys:
     row=db.execute("select item_id from thread_items where thread_id=? and turn_id=? and item_type='userMessage' order by rollout_ordinal limit 1",(i,tid)).fetchone()
     first=row[0] if row else None
    if last in keys:last=None
    db.execute('update thread_turns set rollout_byte_offset=?,rollout_end_byte_offset=?,first_user_item_id=?,final_agent_item_id=? where thread_id=? and turn_id=?',(offsets[start],offsets.get(end),first,last,i,tid))
   require(db.execute('update thread_history_projection_state set next_rollout_byte_offset=?,items_revision=?,items_revision_byte_offset=? where thread_id=?',(len(new),uuid.uuid4().hex.upper(),len(new),i)).rowcount==1)
   journal=backup.with_suffix('.pending')
   record=dict(before=digest(raw),after=digest(new),time=time.time(),size=len(raw))
   save(journal,record)
   # ReplaceFileW saves the previous file in the same atomic operation.
   replace=ctypes.WinDLL('kernel32',use_last_error=True).ReplaceFileW
   # A rename to a different location invalidates the plan, even with identical bytes.
   require(f.exists() and f.stat().st_nlink==1 and f.read_bytes()==raw,'提交前记录已变化')
   if not replace(str(f),str(tmp),str(backup),0,None,None):raise ctypes.WinError(ctypes.get_last_error())
   try:
    require(backup.read_bytes()==raw,'文件同时发生变化，已停止')
    db.commit()
   except BaseException:
    if f.read_bytes()==new:os.replace(backup,f)
    raise
  finally:tmp.unlink(missing_ok=True)
 try:
  os.replace(journal,backup.with_suffix('.managed'))
 except OSError:pass
 return backup


class Editor:
 def __init__(self):
  self.pending=None
  self.guard=None
  self.home=Path(os.getenv('CODEX_HOME') or Path.home()/'.codex').resolve()
 def request(self,q):
  import time
  try:
   x=q['x'];op=q['op']
   if op in ('location','restored','writeArchived'):
    require(self.guard is not None and self.guard==(q['token'],x),'操作已失效')
   if op=='location':
    with closing(sqlite3.connect(dbfile(self.home,'state_5.sqlite')+'?mode=ro',uri=True)) as db:
     rows=db.execute('select archived,rollout_path from threads where id=?',(x['id'],)).fetchall()
    require(len(rows)==1 and rows[0][0] in (0,1),'无法核对归档状态')
    archived,path=rows[0]
    path=source(self.home,x['id'],bool(archived))
    require(path.is_relative_to(self.home/('archived_sessions' if archived else 'sessions')) and path.name.endswith(x['id']+'.jsonl') and path.is_file(),'归档路径未同步')
    return dict(archived=bool(archived))
   if op=='guard':
    require(self.pending and self.pending[0]==q['token'] and self.pending[1]==x)
    d=directory(self.home,x['id']);d.mkdir(exist_ok=True,parents=True)
    with (d/'archive.guard').open('xb') as f:f.write(b'TurnKit 062');f.flush();os.fsync(f.fileno())
    self.guard=(q['token'],x)
    return dict(ok=True)
   if op=='restored':
    source(self.home,x['id'])
    (directory(self.home,x['id'])/'archive.guard').unlink(missing_ok=True)
    self.pending=None
    self.guard=None
    return dict(ok=True)
   if op=='preview':
    if self.guard and not (directory(self.home,self.guard[1]['id'])/'archive.guard').exists():self.guard=None
    require(not self.guard,'上次会话尚未恢复')
    self.pending=None
    details={}
    plan=prepare(self.home,x,details=details)
    token=uuid.uuid4().hex
    self.pending=(token,x,plan[6],time.monotonic(),hashlib.sha256(plan[1]).digest())
    return dict(token=token,empty=list(plan[8]),others=details['others'],entries=[dict(turn=t,item=m,text=excerpt(details['answers'].get((t,m),txt)),role=r,num=num,phase=details['phases'].get((t,m))) for t,m,txt,r,num in plan[6]])
   if op=='writeArchived':
    pending,self.pending=self.pending,None
    require(pending and pending[0]==q['token'] and pending[1]==x and time.monotonic()-pending[3]<180,'确认已过期')
    guard=directory(self.home,x['id'])/'archive.guard'
    require(guard.read_bytes()==b'TurnKit 062','临时归档未核实')
    plan=prepare(self.home,x,archived=True)
    require(pending[2]==plan[6] and pending[4]==hashlib.sha256(plan[1]).digest(),'选中的消息已变化')
    apply(self.home,plan,archived=True)
    return dict(ok=True)
   raise ValueError('请求未知')
  except ValueError as e:return dict(error=str(e)[:120])
  except OSError as e:return dict(error='系统文件操作失败，错误码 '+str(getattr(e,'winerror',None) or e.errno))
  except Exception as e:return dict(error='本地记录暂不可用，请重新打开聊天核对。'+type(e).__name__)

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

def source(home,i):
 require(str(uuid.UUID(i))==i)
 with closing(sqlite3.connect(dbfile(home,'state_5.sqlite')+'?mode=ro',uri=True,timeout=.3)) as db:
  columns(db,'threads','id rollout_path history_mode archived source')
  rows=db.execute("select rollout_path from threads where id=? and history_mode='paginated' and archived=0 and source in ('vscode','cli','appServer')",(i,)).fetchall()
 require(len(rows)==1,'仅支持本地分页聊天')
 f=Path(rows[0][0].removeprefix("\\\\?\\")).resolve(strict=True)
 require(f.is_relative_to(home/'sessions') and f.name.endswith(i+'.jsonl') and f.is_file() and f.stat().st_nlink==1 and 0<f.stat().st_size<128*1024**2)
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

def summary_record(r):
 p=r['payload']
 return (r['type']=='compacted' or p.get('type') in ('context_compacted','compaction')
         or (p.get('item') or {}).get('type') in ('ContextCompaction','contextCompaction','context_compaction'))

def rollback_record(r):
 return r['payload'].get('type')=='thread_rolled_back'

def replay_turns(records,removed):
 # Native rollback counts turns from the tail. Verify both histories against the index.
 live=[]
 for j,r in enumerate(records):
  if j in removed:continue
  p=r['payload']
  if rollback_record(r):
   count=p.get('num_turns')
   require(r['type']=='event_msg' and type(count) is int and 0<count<=len(live),'无法核对回退数量，未修改')
   del live[-count:]
  elif r['type']=='event_msg' and p.get('type')=='task_started':
   require(p.get('turn_id'),'无法核对轮次，未修改')
   live.append(p['turn_id'])
 return live

def prepare(home,x):
 i=x['id']; targets=x.get('targets') or [x]
 require(1<=len(targets)<=50,'一次最多选择 50 条')
 turn=targets[0]['turn']
 require(all(str(uuid.UUID(v))==v for v in [i,turn]))
 f=source(home,i)
 require(not any(directory(home,i).glob('*.pending')),'存在未完成恢复')
 raw=f.read_bytes()
 lines=raw.splitlines(keepends=True)
 require(raw.endswith(b'\n'))
 a=[json.loads(l) for l in lines]
 require(a[0]['type']=='session_meta' and a[0]['payload']['id']==i)
 with closing(sqlite3.connect(dbfile(home,'thread_history_1.sqlite')+'?mode=ro',uri=True)) as db:
  check_schema(db)
  proj=db.execute('select next_rollout_byte_offset from thread_history_projection_state where thread_id=?',(i,)).fetchone()
  require(proj==(len(raw),),'会话索引正在更新，请稍后重试')
  ids=[r[0] for r in db.execute('select turn_id from thread_turns where thread_id=? order by rollout_ordinal',(i,))]
  require(ids==x['ids'] and turn in ids,'会话已变化，请重试')
  last_summary=max((j for j,r in enumerate(a) if summary_record(r)),default=-1)
  last_rollback=max((j for j,r in enumerate(a) if rollback_record(r)),default=-1)
  earliest=len(a)
  removed=set();messages=[];counts={};empty=set()
  for target in targets:
   turn=target['turn']
   require(turn in ids and isinstance(target['user'],bool))
   x=target
   role='user' if x['user'] else 'assistant'
   kind='userMessage' if x['user'] else 'agentMessage'
   rows=db.execute('select rollout_ordinal,item_id from thread_items where thread_id=? and turn_id=? and item_type=?',(i,turn,kind)).fetchall()
   found=[r for r in rows if r[1]==x.get('item')]
   if not found and len(rows)==1 and not x.get('item'):found=rows
   require(len(found)==1,'这一轮包含多条同类消息，无法唯一定位')
   _,item=found[0]
   indices=[j for j,r in enumerate(a) if r['type']=='event_msg' and r['payload'].get('type')=='item_completed' and r['payload'].get('turn_id')==turn and r['payload']['item'].get('id')==item]
   require(len(indices)==1)
   n=indices[0]
   evt=a[n]['payload'];msg=evt['item']
   require(evt['type']=='item_completed' and evt['turn_id']==turn and msg['id']==item and msg['type'].lower()==kind.lower())
   z,text=match_message(a,n,msg,x['user'],item)
   earliest=min(earliest,z,n)
   for k in range(n+1,len(a)):
    e=a[k]['payload']
    if e.get('type')=='task_started':break
    if e.get('type')=='task_complete' and e.get('turn_id')==turn and not x['user'] and e.get('last_agent_message')==text:
     e['last_agent_message']=None
     lines[k]=(json.dumps(a[k],ensure_ascii=False,separators=(',',':'))+'\n').encode()
   require(n not in removed,'重复选择了同一条消息')
   counts[turn]=counts.get(turn,0)+1
   total=db.execute("select count(*) from thread_items where thread_id=? and turn_id=? and item_type in ('userMessage','agentMessage')",(i,turn)).fetchone()[0]
   if counts[turn]==total:empty.add(turn)
   removed.update([z,n])
   messages.append((turn,item,text,role,ids.index(turn)+1))
  for tid in empty:
   starts=[k for k,r in enumerate(a) if r['type']=='event_msg' and r['payload'].get('type')=='task_started' and r['payload'].get('turn_id')==tid]
   require(len(starts)==1,'无法确认整轮起点')
   start=starts[0]
   end=next((k for k in range(start+1,len(a)) if a[k]['type']=='event_msg' and a[k]['payload'].get('type') in ('task_started','task_complete','turn_aborted')),None)
   require(end is not None and a[end]['payload'].get('type')!='task_started' and a[end]['payload'].get('turn_id')==tid,'无法确认整轮终点')
   require(all(a[k]['payload'].get('turn_id') in (None,tid) for k in range(start,end+1)),'轮次交错，已停止')
   for k in range(start,end+1):
    rec=a[k];payload=rec['payload']
    if summary_record(rec) or rollback_record(rec):continue
    if rec['type']=='response_item' and (payload.get('role') in ('system','developer') or payload.get('type')=='additional_tools'):continue
    removed.add(k)
 if earliest<last_rollback:
  require(replay_turns(a,set())==ids,'回退历史与当前轮次不一致，未修改')
  require(replay_turns(a,removed)==[t for t in ids if t not in empty],'删除会改变回退范围，未修改')
 new=b''.join(l for j,l in enumerate(lines) if j not in removed)
 return (f,raw,new,i,messages[0][0],messages[0][1],messages,removed,empty,earliest<last_summary)

def apply(home,plan):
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
  self.home=Path(os.getenv('CODEX_HOME') or Path.home()/'.codex').resolve()
 def request(self,q):
  import time
  try:
   x=q['x'];op=q['op']
   if op=='guard':
    require(self.pending and self.pending[0]==q['token'] and self.pending[1]==x)
    d=directory(self.home,x['id']);d.mkdir(exist_ok=True,parents=True)
    with (d/'archive.guard').open('xb') as f:f.write(b'TurnKit 062');f.flush();os.fsync(f.fileno())
    return dict(ok=True)
   if op=='restored':
    require(self.pending and self.pending[0]==q['token'] and self.pending[1]==x)
    source(self.home,x['id'])
    (directory(self.home,x['id'])/'archive.guard').unlink(missing_ok=True)
    return dict(ok=True)
   if op=='preview':
    self.pending=None
    plan=prepare(self.home,x)
    token=uuid.uuid4().hex
    self.pending=(token,x,plan[6],time.monotonic(),hashlib.sha256(plan[1]).digest())
    return dict(token=token,summary=plan[9],empty=list(plan[8]),entries=[dict(turn=t,item=m,text=txt[:200],role=r,num=num) for t,m,txt,r,num in plan[6]])
   if op=='write':
    pending,self.pending=self.pending,None
    require(pending and pending[0]==q['token'] and pending[1]==x and time.monotonic()-pending[3]<180,'确认已过期')
    plan=prepare(self.home,x)
    require(pending[2]==plan[6] and pending[4]==hashlib.sha256(plan[1]).digest(),'选中的消息已变化')
    apply(self.home,plan)
    return dict(ok=True)
   raise ValueError('请求未知')
  except ValueError as e:return dict(error=str(e)[:120])
  except Exception as e:return dict(error='本地记录暂不可用，请重新打开聊天核对。'+type(e).__name__)

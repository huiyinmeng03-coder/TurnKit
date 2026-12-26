from single import *
from test_images import test

def safety(home,i,f,x,editor):
 assert eligible(home,i) and not eligible(home,str(uuid.uuid4()))
 unknown=home/'state_6.sqlite';unknown.touch()
 assert not eligible(home,i)
 unknown.unlink()
 history=home/'thread_history_1.sqlite'
 d=sqlite3.connect(history)
 d.execute('create trigger unexpected after delete on thread_items begin select 1; end')
 assert not eligible(home,i)
 d.execute('drop trigger unexpected')
 d.execute('alter table thread_items rename column item_id to unknown')
 assert not eligible(home,i)
 d.execute('alter table thread_items rename column unknown to item_id')
 d.close()
 assert eligible(home,i)
 r=editor.request(dict(op='preview',x=x))
 assert editor.request(dict(op='guard',token=r['token'],x=x))=={'ok':True}
 assert not eligible(home,i)
 assert recover(home)==[] and eligible(home,i)
 plan=prepare(home,x)
 _,raw,new,*_=plan
 d=directory(home,i);bak=d/(uuid.uuid4().hex+'.bak');bak.write_bytes(raw)
 j=bak.with_suffix('.pending')
 record=dict(before=digest(raw),after=digest(new),size=len(raw),time=time.time())
 save(j,record)
 f.write_bytes(new+b'extra')
 assert recover(home)==[i] and f.read_bytes()==new+b'extra' and j.exists()
 f.write_bytes(new)
 assert not recover(home) and f.read_bytes()==raw and not j.exists()
 backup=apply(home,plan)
 meta=backup.with_suffix('.managed')
 meta.rename(backup.with_suffix('.pending'))
 assert not recover(home) and f.read_bytes()==new
 assert backup.exists()
 for age in [1,2,10]:
  b=d/(uuid.uuid4().hex+'.bak');b.write_bytes(raw)
  save(b.with_suffix('.managed'),dict(record,time=time.time()-age*86400))
 cleanup(home,limit=2*len(raw))
 assert len(list(d.glob('*.managed')))==2 and backup.exists()
 cleanup(home,limit=len(raw))
 assert len(list(d.glob('*.managed')))==1
 cleanup(home,now=time.time()+8*86400)
 assert not list(d.glob('*.managed')) and backup.exists() and bak.exists()

if __name__=='__main__':
 test(True,safety)
 print('PASS schema, local gate, recovery, retention')

from pathlib import Path
s=Path('test_backend.py').read_text(encoding='utf8')
s=s.replace("  events=[dict(type='response.created'", """  msg['phase']='final_answer'
  seqs=[dict(msg,id='msg_'+uuid.uuid4().hex,phase='commentary',content=[dict(type='output_text',text='progress '+str(n))]) for n in [1,2]]+[msg]
  events=[dict(type='response.created'""").replace("dict(type='response.output_item.done',item=msg),dict(type='response.completed'", "*[dict(type='response.output_item.done',item=x) for x in seqs],dict(type='response.completed'").replace('output=[msg]','output=seqs')
s=s.replace('for n in [4,1,1]:','for n in [1]:').replace('x=targets(n);before=',"""x=targets(50);x['targets']=x['targets'][1:2];first=x['targets'][0];previewed=False;chosen=None;before=""").replace("else:click('.row+.tk-bar button:nth-child(2)')","else:click('.row+.tk-bar button:nth-child(2)',1)")
s=s.replace("     started=time.monotonic();click('.tk-dialog button',1);continue","""     if not previewed:
      assert ev("document.querySelectorAll('.tk-dialog details input:checked').length")==0
      assert ev("document.querySelectorAll('.tk-dialog details input').length")==2
      assert ev("document.querySelector('.tk-all-progress').checked") is False
      click('.tk-all-progress')
      assert ev("document.querySelectorAll('.tk-dialog details input:checked').length")==1
      assert ev("document.querySelector('.tk-dialog footer button:last-child').textContent.includes('2')")
      previewed=True
      x['targets'].append(dict(turn=chosen['turn'],item=chosen['item'],user=False))
     else:
      raise AssertionError("Unexpected second confirmation")
     click('.tk-dialog button',1);continue""")
s=s.replace("     assert 'error' not in reply,reply","""     assert 'error' not in reply,reply
     if req['op']=='preview' and not previewed:
      assert [z['phase'] for z in reply['others']]==['commentary','final_answer'],reply
      chosen=reply['others'][0]
      assert chosen['text']=='progress 2'
      keep=reply['others'][1]['item']""")
s=s.replace("f'已删除 {n} 条'","'已删除 2 条。另有 1 条'").replace("   print('PASS UI/real backend',n)","""   assert any(row['item']==keep for row in targets(50)['targets'])
   print('PASS selected two progress updates, preserved final answer')""").replace('for j in range(4):turn','for j in range(2):turn')
exec(compile(s,'test_backend_extra.py','exec'))

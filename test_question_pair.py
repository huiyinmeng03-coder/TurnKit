from pathlib import Path
s=Path('test_question.py').read_text(encoding='utf8')
s=s.replace("exec(ui)",'''ui=ui.replace("     started=time.monotonic();click('.tk-dialog button',1);continue","""     if len(x['targets'])==1:
      assert ev("document.querySelector('dialog input:checked')===null")
      assert ev("document.querySelector('dialog label').textContent.includes('你的关联回答')")
      click('dialog summary')
      click('dialog input')
      x['targets'].append(before_targets[3])
     else:
      assert ev("document.querySelectorAll('dialog p')[1].textContent.includes('Blue')")
     click('.tk-dialog button',1);continue""").replace("f'已删除 {n} 条'","'已删除 2 条'")
exec(ui)''')
s=s.replace("if row['item']!=key)","if row['item']!=key and row!=before_targets[3])").replace("assert any(reply","assert not any(reply").replace("reply preserved","reply explicitly included")
exec(s)

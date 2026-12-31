import os,subprocess,json,threading,queue,msvcrt,time,sys,ctypes
from pathlib import Path
class Pipe:
 def __init__(self,exe,extra=()):
  a,self.w=os.pipe()
  self.r,b=os.pipe()
  si=subprocess.STARTUPINFO()
  handles=[msvcrt.get_osfhandle(x) for x in (a,b)]
  for h in handles:os.set_handle_inheritable(h,True)
  si.lpAttributeList={'handle_list':handles}
  try:
   self.p=subprocess.Popen([str(exe),'--remote-debugging-pipe','--remote-debugging-io-pipes=%s,%s'%tuple(handles),*extra],startupinfo=si)
  finally:
   os.close(a);os.close(b)
  self.n=0;self.q=queue.Queue()
  threading.Thread(target=self.read,daemon=True).start()
 def read(self):
  data=b''
  try:
   while chunk:=os.read(self.r,65536):
    *messages,data=(data+chunk).split(b'\0')
    for m in messages:
     r=json.loads(m)
     if 'id' in r:self.q.put(r)
  finally:self.q.put(None)
 def call(self,method,sessionId=None,**params):
  self.n+=1
  d=dict(id=self.n,method=method,params=params)
  if sessionId:d['sessionId']=sessionId
  raw=json.dumps(d).encode()+b'\0'
  while raw:raw=raw[os.write(self.w,raw):]
  while True:
   r=self.q.get(timeout=5)
   if not r:raise EOFError()
   if r['id']==self.n:
    if 'error'in r:raise RuntimeError(r['error']['message'])
    return r['result']
def alert(msg):
 ctypes.windll.user32.MessageBoxW(None,msg,'TurnKit',64)
def main():
 if len(sys.argv)>1 and sys.argv[1]=='--check-windows':
  import windows_check
  sys.exit(windows_check.run())
 if sys.argv[1:]==['--selftest']:
  import tray,single
  base=Path(__file__).resolve().parent
  assert (base/'turnkit.ico').is_file()
  js=(base/'turnkit.js').read_text(encoding='utf8')
  assert js.index("move('thread/archive'") < js.index("ask('writeArchived'") < js.index("move('thread/unarchive'")
  assert 'returnStarted' not in js and 'reopenAfterWrite' in js and '请点击左侧这个聊天，核对更新后的内容' in js
  assert '0.6.9 Batch RC6' in js and 'writeArchived' in single.Editor.request.__code__.co_consts
  assert '折叠在“用时”中的助手进度' in js and '未选的最终回复保留' in js
  assert any(isinstance(c,tuple) and 'thread_history_projection_state' in c for c in single.apply_locked.__code__.co_consts)
  assert callable(single.no_writer)
  return
 if sys.argv[1:]==['--test-tray']:
  import test_tray
  return
 # Both portable shortcuts enter here. Keep the handle until this process exits.
 kernel=ctypes.WinDLL('kernel32',use_last_error=True)
 create=kernel.CreateMutexW
 create.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p]
 create.restype=ctypes.c_void_p
 instance=create(None,False,r'Local\TurnKit.SingleInstance')
 if not instance:raise ctypes.WinError(ctypes.get_last_error())
 if ctypes.get_last_error()==183:return  # ERROR_ALREADY_EXISTS
 base=Path(__file__).resolve().parent
 js=(base/'turnkit.js').read_text(encoding='utf-8-sig')
 zh=ctypes.windll.kernel32.GetUserDefaultUILanguage() & 1023 == 4
 def info(cn,en):alert(cn if zh else en)
 if sys.getwindowsversion().major<10 or sys.maxsize<2**32:
  return info('需要 64 位 Windows 10 或 11。','Requires 64-bit Windows 10 or 11.')
 folder=Path(os.environ['LOCALAPPDATA'])/'Microsoft/WindowsApps'
 exe=next((d/'chatgpt-desktop.exe' for d in (folder,folder/'OpenAI.Codex_2p2nqsd0c76g0') if (d/'chatgpt-desktop.exe').exists()),None)
 if exe is None:return info('未找到 Codex，请检查 Windows 应用执行别名 chatgpt-desktop.exe。','Enable the chatgpt-desktop.exe alias for Codex in Windows settings.')
 tasks=subprocess.check_output([str(Path(os.environ['SystemRoot'])/'System32/tasklist.exe'),'/FI','IMAGENAME eq ChatGPT.exe','/NH'],creationflags=0x08000000)
 if b'chatgpt.exe' in tasks.lower():return info('请先从托盘退出 Codex，再打开 TurnKit。','Quit Codex from the system tray before starting TurnKit.')
 from single import Editor,recover,cleanup
 editor=Editor()
 if editor.home.is_dir():
  issues=recover(editor.home)
  if issues:info('检测到未完成的操作。请检查已归档的聊天和备份。相关会话已禁用。','Interrupted edit found. Check archived chats and recovery files. Affected chats are disabled.')
  cleanup(editor.home)
 try:p=Pipe(exe)
 except OSError:return info('无法启动 Codex，请检查应用执行别名。','Cannot launch Codex. Check the Windows execution alias.')

 from tray import Tray
 tray=Tray(editor.home)
 tray.start()
 try:monitor(p,js,tray,editor,info)
 finally:tray.close()

def monitor(p,js,tray,editor,info):
 from single import eligible
 sessions={};loaded=False;allowed={}
 for cycle in range(10000000):
  if p.p.poll()!=None:return
  pages={t['targetId'] for t in p.call('Target.getTargets')['targetInfos'] if t['type']=='page' and t['url'].split('?')[0].split('#')[0]=='app://-/index.html'}
  alive=busy=False
  for t in pages:
   try:
    if t not in sessions:sessions[t]=p.call('Target.attachToTarget',targetId=t,flatten=True)['sessionId']
    sid=sessions[t]
    def evaluate(expr):
     return p.call('Runtime.evaluate',sid,expression=expr,awaitPromise=True,returnByValue=True)['result'].get('value')
    lang=json.dumps(tray.lang)
    status=evaluate("location.protocol==='app:'&&location.hostname==='-'&&location.pathname==='/index.html'&&document.readyState!=='loading'&&(window.__turnKit?.sync?.("+lang+","+json.dumps(tray.stop)+")||'ready')")
    if status=='ready' and not tray.stop:
     allowed.pop(t,None)
     alive=evaluate("((initialLanguage)=>"+js.strip()+")("+lang+")")=='installed' or alive
    elif isinstance(status,dict):
     alive=alive or bool(status.get('alive'))
     busy=busy or bool(status.get('busy'))
     candidates=tuple(v for v in status.get('ids',[]) if isinstance(v,str) and len(v)==36)
     cached=allowed.get(t)
     if not busy and (not cached or candidates!=cached[0] or time.monotonic()>cached[1]):
      local=[i for i in candidates if eligible(editor.home,i)]
      evaluate('window.__turnKit?.allow?.('+json.dumps(local)+')')
      allowed[t]=(candidates,time.monotonic()+10)
     q=status.get('request')
     if isinstance(q,dict):
      result=editor.request(q)
      evaluate('window.__turnKit?.reply?.('+json.dumps(q.get('seq'))+','+json.dumps(result)+')')
   except (RuntimeError,queue.Empty):sessions.pop(t,None)
  tray.busy=busy;tray.connected=alive;loaded=loaded or alive
  if tray.stop and not busy:
   if alive:tray.stop=False
   else:
    tray.close()
    # Keep the anonymous pipe alive until the desktop app exits.
    p.p.wait();return
  if cycle==35 and not loaded:info('此版本的本地接口未就绪。','Local Codex interfaces unavailable. Check compatibility.')
  time.sleep(.02 if busy else .09 if loaded else 1)
if __name__=='__main__':
 if sys.argv[1:]==['--selftest']:
  try:main()
  except Exception:sys.exit(1)
  sys.exit(0)
 try:main()
 except (EOFError,BrokenPipeError):pass
 except Exception as e:alert('TurnKit startup error / 启动失败 '+type(e).__name__)

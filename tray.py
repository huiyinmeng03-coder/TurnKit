import ctypes,json,os,threading
from pathlib import Path
import win32gui as gui,win32api as api,win32con as wc

LANGS=['auto','zh','en','ja','ko','es']
NAMES=['简体中文','English','日本語','한국어','Español']
WORDS={
 'zh':['跟随 Windows','语言 / Language','已连接 Codex','等待连接','打开备份目录','退出 TurnKit','无法保存语言设置','无法打开备份目录','操作进行中，请稍后退出'],
 'en':['Use Windows language','Language','Connected to Codex','Waiting for Codex','Open backup folder','Exit TurnKit','Cannot save language','Cannot open backups','Finish the current action first'],
 'ja':['Windows に合わせる','言語 / Language','Codex に接続済み','接続待ち','バックアップを開く','TurnKit を終了','保存できません','開けません','操作完了後に終了してください'],
 'ko':['Windows 언어 사용','언어 / Language','Codex 연결됨','연결 대기 중','백업 폴더 열기','TurnKit 종료','저장 실패','열기 실패','작업 완료 후 종료하세요'],
 'es':['Idioma de Windows','Idioma / Language','Conectado a Codex','Esperando a Codex','Abrir copias de seguridad','Salir de TurnKit','No se pudo guardar','No se pudo abrir','Termina la operación en curso']}
def system_lang():
 return {4:'zh',9:'en',17:'ja',18:'ko',10:'es'}.get(ctypes.windll.kernel32.GetUserDefaultUILanguage()&1023,'en')

class Tray:
 def __init__(self,home,settings=None):
  self.file=settings or Path(os.environ['LOCALAPPDATA'])/'TurnKit'/'settings.json'
  self.folder=home/'turnkit-recovery'
  try:self.mode=json.loads(self.file.read_text(encoding='utf8'))['language']
  except (OSError,ValueError,TypeError,KeyError):self.mode='auto'
  if self.mode not in LANGS:self.mode='auto'
  self.connected=False;self.stop=False;self.busy=False;self.hwnd=None
  self.ready=threading.Event()
 @property
 def lang(self):return system_lang() if self.mode=='auto' else self.mode
 def choose(self,mode):
  if mode not in LANGS:raise ValueError()
  self.file.parent.mkdir(parents=True,exist_ok=True)
  tmp=self.file.with_suffix('.tmp')
  tmp.write_text(json.dumps({'language':mode}),encoding='utf8')
  os.replace(tmp,self.file);self.mode=mode
 def menu(self):
  w=WORDS[self.lang];menu=gui.CreatePopupMenu();sub=gui.CreatePopupMenu()
  gui.AppendMenu(menu,wc.MF_GRAYED,0,'TurnKit  0.6.9 Batch RC6   ·   '+w[2 if self.connected else 3])
  gui.AppendMenu(menu,wc.MF_SEPARATOR,0,'')
  for i,title in enumerate([w[0]]+NAMES):
   gui.AppendMenu(sub,wc.MF_CHECKED if LANGS[i]==self.mode else 0,100+i,title)
  gui.AppendMenu(menu,wc.MF_POPUP,sub,w[1])
  gui.AppendMenu(menu,0,200,w[4])
  gui.AppendMenu(menu,wc.MF_SEPARATOR,0,'')
  gui.AppendMenu(menu,wc.MF_GRAYED if self.busy else 0,201,w[5])
  return menu
 def popup(self,h,msg,a,b):
  if b not in (wc.WM_RBUTTONUP,wc.WM_LBUTTONUP):return 0
  menu=self.menu()
  try:
   x,y=gui.GetCursorPos()
   try:gui.SetForegroundWindow(h)
   except gui.error:pass
   cmd=ctypes.windll.user32.TrackPopupMenu(ctypes.c_void_p(menu),wc.TPM_RETURNCMD|wc.TPM_RIGHTBUTTON,x,y,0,ctypes.c_void_p(h),None)
   gui.PostMessage(h,wc.WM_NULL,0,0)
  finally:gui.DestroyMenu(menu)
  self.action(cmd or 0)
  return 0
 def action(self,cmd):
  w=WORDS[self.lang]
  try:
   if 100<=cmd<106:self.choose(LANGS[cmd-100])
   elif cmd==200:
    self.folder.mkdir(parents=True,exist_ok=True)
    os.startfile(str(self.folder))
   elif cmd==201:
    if self.busy:gui.MessageBox(self.hwnd,w[8],'TurnKit',64)
    else:self.stop=True
  except OSError:gui.MessageBox(self.hwnd,w[7 if cmd==200 else 6],'TurnKit',48)
 def add(self,*args):
  gui.Shell_NotifyIcon(gui.NIM_ADD,(self.hwnd,1,gui.NIF_ICON|gui.NIF_MESSAGE|gui.NIF_TIP,wc.WM_APP+5,self.icon,'TurnKit 0.6.9 Batch RC6'))
  return 0
 def destroy(self,h,*args):
  try:gui.Shell_NotifyIcon(gui.NIM_DELETE,(h,1))
  finally:gui.PostQuitMessage(0)
  return 0
 def run(self):
  cls=gui.WNDCLASS();cls.hInstance=api.GetModuleHandle(None);cls.lpszClassName='TurnKitTray061'
  cls.lpfnWndProc={wc.WM_APP+5:self.popup,wc.WM_DESTROY:self.destroy,gui.RegisterWindowMessage('TaskbarCreated'):self.add}
  gui.RegisterClass(cls)
  self.hwnd=gui.CreateWindow(cls.lpszClassName,'TurnKit',0,0,0,0,0,0,0,cls.hInstance,None)
  self.icon=gui.LoadImage(0,str(Path(__file__).with_name('turnkit.ico')),wc.IMAGE_ICON,0,0,wc.LR_LOADFROMFILE|wc.LR_DEFAULTSIZE)
  self.add();self.ready.set()
  try:gui.PumpMessages()
  finally:gui.DestroyIcon(self.icon);gui.UnregisterClass(cls.lpszClassName,cls.hInstance)
 def start(self):
  self.thread=threading.Thread(target=self.run,daemon=True);self.thread.start()
  if not self.ready.wait(4):raise RuntimeError('Tray unavailable')
 def close(self):
  if self.hwnd and self.thread.is_alive():
   gui.PostMessage(self.hwnd,wc.WM_CLOSE,0,0);self.thread.join(2)

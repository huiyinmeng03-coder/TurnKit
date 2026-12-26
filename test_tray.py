from tray import Tray,gui,system_lang,LANGS
from pathlib import Path
import tempfile,ctypes
u=ctypes.windll.user32
u.GetSubMenu.restype=ctypes.c_void_p
with tempfile.TemporaryDirectory() as d:
 path=Path(d)/'test.json'
 t=Tray(Path(d),path)
 print('default',t.lang)
 assert t.lang==system_lang()
 t.start()
 try:
  for k,lang in enumerate(LANGS):
   t.action(k+100)
   m=t.menu();sub=u.GetSubMenu(ctypes.c_void_p(m),2)
   assert u.GetMenuItemCount(ctypes.c_void_p(sub))==6
   assert u.GetMenuState(ctypes.c_void_p(sub),k+100,0)&8
   assert Tray(Path(d),path).mode==lang
   gui.DestroyMenu(m)
  t.action(201);assert t.stop
 finally:t.close()
 assert not t.thread.is_alive()
print('tray pass')

import os,sys,ctypes,tempfile
from pathlib import Path
def run():
 build=sys.getwindowsversion().build
 result=['TurnKit 0.6.6 Fix 3','Windows build '+str(build)]
 if build<22000:result.append('Windows 10 / 非 Windows 11 环境')
 result.append('Codex alias: '+str((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WindowsApps/chatgpt-desktop.exe').exists()))
 for label,fn in [('Storage / 存储',storage),('Tray / 托盘',tray),('UI simulation / 模拟界面',ui)]:
  try:
   fn()
   result.append(label+'    PASS')
  except Exception as e:result.append(label+'    FAIL '+type(e).__name__)
 result.append('模拟测试不代表真实 Codex 会话已验证。')
 if '--silent-test' not in sys.argv:ctypes.windll.user32.MessageBoxW(None,'\n'.join(result),'TurnKit Windows Check',64)
 return int(any('FAIL' in line for line in result))
def storage():
 from test_images import test
 from test_safety import safety
 from test_history import run as history_tests
 history_tests()
 test(True,safety);test(True);test(False)
def tray():
 import test_tray
def ui():
 import test_ui
if __name__=='__main__':sys.exit(run())


"""Exercise the real player off-screen. The only core command is --selftest."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from build import HERE, MOVIE, MOVIE_SHA, compile_intro, digest


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(old)
    return source.replace(old, new)


def main(folder):
    if not __debug__ or digest(folder / MOVIE) != MOVIE_SHA:
        raise ValueError("Need original movie and assertions")
    work = Path(tempfile.mkdtemp(prefix="TurnKit 测试 "))
    core = folder / "TurnKit.exe"
    # Only instrument a temporary copy. Never start desktop Codex in these checks.
    text = (HERE / "Intro.cs").read_text("utf8")
    text = replace(text, "if(Running())", 'if(Environment.GetEnvironmentVariable("TURNKIT_CASE")==null)')
    text = replace(text, "new ProcessStartInfo(Exe)", 'new ProcessStartInfo(Exe,"--selftest")')
    text = replace(text, "if(core==null) throw new InvalidOperationException();", '''
                if(core==null || !core.WaitForExit(60000) || core.ExitCode!=0)
                    Environment.Exit(90);
                File.WriteAllText(Path.Combine(Home,"passed"),"core");''')
    text = text.replace("MessageBox(IntPtr.Zero,", "Environment.Exit(91);MessageBox(IntPtr.Zero,")
    text = replace(text, "WindowStartupLocation.CenterScreen", "WindowStartupLocation.Manual,Left=-30000,Top=-30000,ShowActivated=false")
    text = replace(text, "ShowInTaskbar=true", "ShowInTaskbar=false")
    # Reproduce a normal desktop window being raised two seconds into the film.
    # Verify actual Win32 stacking order without activating either test window.
    text = replace(text, "internal static class Player {", """
internal static class Player {
    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern IntPtr GetWindow(IntPtr h, uint command);
    [System.Runtime.InteropServices.DllImport("user32.dll")]
    static extern bool SetWindowPos(IntPtr h,IntPtr after,int x,int y,int w,int hgt,uint flags);
    static bool Above(IntPtr film, IntPtr other) {
        for(int i=0;i<2048 && other!=IntPtr.Zero;i++){
            other=GetWindow(other,3); // GW_HWNDPREV
            if(other==film)return true;
        }
        return false;
    }""")
    text = replace(text, "Rect desktop=SystemParameters.WorkArea;", """
        Window other=null;
        double verifiedAt=0;
        window.Closed+=delegate {
            if(other!=null)other.Close();
            if(scenario=="normal" && verifiedAt<18.0) Environment.Exit(98);
        };
        Rect desktop=SystemParameters.WorkArea;""")
    text = replace(text, "film.Source=new Uri(Movie);film.Play();", '''
                if(scenario=="hang")Thread.Sleep(Timeout.Infinite);
                if(scenario=="timeout")return;
                film.Source=new Uri(Movie);film.Play();''')
    text = replace(text, "int result=0;", '''
        int result=0;
        string scenario=Environment.GetEnvironmentVariable("TURNKIT_CASE");
        bool acted=false;''')
    text = replace(text, "stage.Children.Add(film);", "film.IsMuted=true;stage.Children.Add(film);")
    text = replace(text, "if(at>=Handoff)", '''
            if(scenario=="normal" && at>=2.0) {
                if(other==null) {
                    other=new Window{Width=window.Width,Height=window.Height,
                        Left=window.Left,Top=window.Top,ShowActivated=false,ShowInTaskbar=false,
                        WindowStartupLocation=WindowStartupLocation.Manual};
                    other.Show();
                }
                var rival=new System.Windows.Interop.WindowInteropHelper(other).Handle;
                var intro=new System.Windows.Interop.WindowInteropHelper(window).Handle;
                if(verifiedAt==0 || (verifiedAt<10 && at>=10)) {
                    // HWND_TOP, SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE
                    if(!SetWindowPos(rival,IntPtr.Zero,0,0,0,0,0x13))Environment.Exit(96);
                }
                if(window.Opacity!=1 || !Above(intro,rival))Environment.Exit(97);
                verifiedAt=at;
            }
            if(opened && at>0.35 && !acted) {
                acted=true;
                if(scenario=="stall")film.Pause();
                if(scenario=="esc" || scenario=="click"){
                    var src=PresentationSource.FromVisual(window);
                    Action<Key> send=k=>window.RaiseEvent(new KeyEventArgs(Keyboard.PrimaryDevice,src,0,k) {RoutedEvent=Keyboard.PreviewKeyDownEvent});
                    film.Volume=0;film.IsMuted=false;
                    send(Key.M);
                    if(!film.IsMuted||!muted)Environment.Exit(92);
                    send(Key.M);
                    if(film.IsMuted||muted)Environment.Exit(93);
                    film.IsMuted=true;
                    if(scenario=="esc")send(Key.Escape);
                    else window.RaiseEvent(new MouseButtonEventArgs(Mouse.PrimaryDevice,0,MouseButton.Left){RoutedEvent=UIElement.MouseLeftButtonDownEvent});
                    if(!done)Environment.Exit(94);
                    return;
                }
            }
            if(at>=Handoff)''')
    text = replace(text, "film.MediaEnded+=delegate {stop();};", "film.MediaEnded+=delegate {if(!acted)Environment.Exit(95);stop();};")
    shutil.copyfile(core, work / core.name)
    launcher = compile_intro(work, work, text)
    for case, code in [("missing",0),("corrupt",13),("failed",13),("timeout",18),("stall",18),
                       ("esc",0),("click",0),("normal",0),("hang",18)]:
        if sys.argv[2:] and case not in sys.argv[2:]: continue
        path = work / case
        path.mkdir()
        exe = path / launcher.name
        shutil.copyfile(launcher, exe)
        shutil.copyfile(core, path / core.name)
        if case=="corrupt":
            (path / MOVIE).write_bytes(b"broken")
        elif case=="failed":
            data=(folder / MOVIE).read_bytes()
            assert b"avc1" in data and b"mp4a" in data
            (path / MOVIE).write_bytes(data.replace(b"avc1",b"zzzz").replace(b"mp4a",b"xxxx"))
        elif case!="missing":
            shutil.copyfile(folder / MOVIE, path / MOVIE)
        env = dict(os.environ, TURNKIT_CASE=case, CODEX_HOME=str(work / "isolated"))
        start = time.monotonic()
        proc = subprocess.Popen([exe], cwd=work, env=env)
        while not (path / "passed").exists() and proc.poll() is None and time.monotonic()-start<65:
            time.sleep(.02)
        assert (path / "passed").read_text()=="core", case
        play = time.monotonic()
        if case=="normal":
            assert subprocess.run([exe],cwd=work,env=env,timeout=10).returncode==3
        rc = proc.wait(42)
        elapsed = time.monotonic()-play
        # Some Windows media stacks time out on unknown codecs instead of raising MediaFailed.
        if case=="failed":
            assert rc in (13,18) and elapsed<9,(case,rc,elapsed)
        else:
            assert rc==code,(case,rc,elapsed)
        if case=="normal": assert 18<elapsed<25
        if case in ("timeout","stall"): assert 3.8<elapsed<9
        if case in ("esc","click"): assert elapsed<4
        if case=="hang": assert 25<elapsed<30
        print("PASS",case,rc,round(elapsed,2),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve())

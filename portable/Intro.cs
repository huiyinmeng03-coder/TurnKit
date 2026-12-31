using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
[assembly: AssemblyTitle("TurnKit · 引月")]
[assembly: AssemblyDescription("TurnKit 可选启动画面")]
[assembly: AssemblyCompany("回音工作室")]
[assembly: AssemblyVersion("1.0.0.0")]
// Keep the bootstrap free of WPF references. Only load the player after starting the core.
internal static class Intro {
    static readonly string Home = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Exe = Path.Combine(Home, "TurnKit.exe");
    static readonly string Movie = Path.Combine(Home, "引月开场动画.mp4");
    const string Digest = "@CORE_SHA256@";
    [System.Runtime.InteropServices.DllImport("user32.dll", CharSet=System.Runtime.InteropServices.CharSet.Unicode)]
    static extern int MessageBox(IntPtr owner, string message, string title, uint flags);
    static bool Running() {
        using (var process=Process.GetCurrentProcess()) {
            foreach (var p in Process.GetProcessesByName("ChatGPT"))
                using(p) { if (p.SessionId==process.SessionId) return true; }
        }
        Mutex current;
        if (!Mutex.TryOpenExisting(@"Local\TurnKit.SingleInstance", out current)) return false;
        current.Dispose();
        return true;
    }
    static void StartCore() {
        using(var input=File.OpenRead(Exe))
        using(var hash=SHA256.Create()) {
            if(BitConverter.ToString(hash.ComputeHash(input)).Replace("-","")!=Digest)
                throw new InvalidDataException();
            var info=new ProcessStartInfo(Exe) { WorkingDirectory=Home, UseShellExecute=false };
            using(var core=Process.Start(info)) {
                if(core==null) throw new InvalidOperationException();
            }
        }
    }
    [STAThread] public static int Main(string[] args) {
        bool check=args.Length==1 && args[0]=="--check-media";
        if(!check && args.Length!=0) return 2;
        bool first;
        using(var guard=new Mutex(false,@"Local\TurnKit.Intro.RC6",out first)) {
            if(!first) return 3;
            if(!check) {
                try {
                    if(Running()) {
                        MessageBox(IntPtr.Zero,"请先从托盘退出 TurnKit 和 Codex。\nQuit TurnKit and Codex from the system tray first.","TurnKit",64);
                        return 4;
                    }
                    StartCore();
                } catch(Exception) {
                    MessageBox(IntPtr.Zero,"无法启动匹配的 TurnKit.exe。请核对校验值并完整解压便携包。\nCheck the archive checksum and extract all files together.","TurnKit",16);
                    return 5;
                }
            }
            // A blocked decoder or UI thread cannot hold the user's desktop indefinitely.
            // This timer owns only this process. It never kills the core.
            using(var watchdog=new Timer(_=>Environment.Exit(18),null,check?41000:26000,Timeout.Infinite)) {
                try {
                    if(!File.Exists(Movie)) return check?11:0;
                    return check?Player.Check(Movie):Player.Play(Movie);
                } catch(Exception) { return 13; }
            }
        }
    }
}
internal static class Player {
    const double Handoff=19.0;
    public static int Check(string file) {
        if(!File.Exists(file))return 11;
        var dp=new DispatcherFrame();var media=new MediaPlayer();
        var timer=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(70)};
        var clock=Stopwatch.StartNew();int rc=12, samples=0, visuals=0;
        bool open=false;double high=0,prev=-1,span=0;
        media.Volume=0;media.IsMuted=true;
        media.MediaFailed+=delegate {rc=13;dp.Continue=false;};
        media.MediaOpened+=delegate{
            if(!media.NaturalDuration.HasTimeSpan||Math.Abs(media.NaturalDuration.TimeSpan.TotalSeconds-19)>.15
                ||!media.HasAudio||!media.HasVideo||media.NaturalVideoWidth<900||media.NaturalVideoHeight<500){
                rc=14;dp.Continue=false;return;
            }
            if((media.NaturalVideoWidth!=1920||media.NaturalVideoHeight!=1080)){rc=15;dp.Continue=false;return;}
            open=true;
        };
        media.MediaEnded+=delegate {
            rc=(high>18.2&&samples>40&&visuals>1&&span>1.0)?0:(visuals<2?16:17);
            dp.Continue=false;
        };
        timer.Tick+=delegate{
            if(clock.Elapsed.TotalSeconds>37){rc=18;dp.Continue=false;return;}
            if(!open)return;
            double t=media.Position.TotalSeconds;
            if(t>high+.018){samples++;high=t;}
            if(t>1.05&&t-prev>2.40) {
                prev=t;
                var v=new DrawingVisual();
                using(var dc=v.RenderOpen()){dc.DrawVideo(media,new Rect(0,0,96,54));}
                var bm=new RenderTargetBitmap(96,54,96,96,PixelFormats.Pbgra32);
                bm.Render(v);
                byte[] pixels=new byte[96*54*4];bm.CopyPixels(pixels,96*4,0);
                int count=0;
                for(int i=0;i<pixels.Length;i+=4)
                    if(pixels[i]>53||pixels[i+1]>53||pixels[i+2]>53)count++;
                if(count>90){visuals++;span=t;}
            }
        };
        try {
            timer.Start();media.Open(new Uri(file));media.Play();Dispatcher.PushFrame(dp);
        }finally{timer.Stop();media.Close();}
        return rc;
    }
    public static int Play(string Movie) {
        int result=0;
        var window=new Window{
            Title="TurnKit · 引月",WindowStyle=WindowStyle.None,
            WindowStartupLocation=WindowStartupLocation.CenterScreen,ResizeMode=ResizeMode.NoResize,
            Background=new SolidColorBrush(Color.FromRgb(4,8,18)),
            // Codex opens in parallel. Keep only this short-lived window above it.
            ShowInTaskbar=true,Topmost=true,Opacity=0
        };
        Rect desktop=SystemParameters.WorkArea;
        window.Width=Math.Floor(Math.Min(desktop.Width*.875,desktop.Height*.875*16/9));
        window.Height=Math.Round(window.Width*9/16);
        var stage=new Grid{ClipToBounds=true};
        var film=new MediaElement{
            Stretch=Stretch.Uniform,LoadedBehavior=MediaState.Manual,
            UnloadedBehavior=MediaState.Close,IsHitTestVisible=false,Volume=.72
        };
        stage.Children.Add(film);
        var label=new TextBlock{
            Foreground=Brushes.White,FontFamily=new FontFamily("Microsoft YaHei UI"),
            FontSize=13,VerticalAlignment=VerticalAlignment.Center
        };
        var hint=new Border{
            Background=new SolidColorBrush(Color.FromArgb(201,9,17,33)),CornerRadius=new CornerRadius(8),
            Padding=new Thickness(14,7,14,7),Margin=new Thickness(0,0,0,18),
            HorizontalAlignment=HorizontalAlignment.Center,VerticalAlignment=VerticalAlignment.Bottom,
            Child=label,IsHitTestVisible=false
        };
        stage.Children.Add(hint);window.Content=stage;
        var timer=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(25)};
        var clock=Stopwatch.StartNew();
        bool done=false,muted=false,opened=false;
        double high=0,lastProgress=0;
        double until=1.4;
        Action stop=delegate{if(!done){done=true;timer.Stop();window.Close();}};
        Action info=delegate {
            label.Text="单击或 Esc 跳过"+"      "+(muted?"M 开启声音":"M 静音");
            until=clock.Elapsed.TotalSeconds+1.4;
        };
        window.PreviewKeyDown+=(o,e)=>{
            if(e.Key==Key.Escape||e.Key==Key.Space||e.Key==Key.Enter){e.Handled=true;stop();}
            else if(e.Key==Key.M&&!e.IsRepeat){muted=!muted;film.IsMuted=muted;info();e.Handled=true;}
        };
        window.MouseLeftButtonDown+=delegate {stop();};
        window.MouseMove+=delegate {info();};
        film.MediaOpened+=delegate {
            if(film.NaturalVideoWidth<=0){result=13;stop();return;}
            opened=true;lastProgress=clock.Elapsed.TotalSeconds;
        };
        film.MediaEnded+=delegate {stop();};
        film.MediaFailed+=delegate {result=13;stop();};
        timer.Tick+=delegate {
            double age=clock.Elapsed.TotalSeconds;
            hint.Opacity=Math.Max(0.0,Math.Min(1.0,(until-age)*4.0));
            var at=film.Position.TotalSeconds;
            if(at>=Handoff){stop();return;}
            if(opened && at>high+.03) {
                high=at;lastProgress=age;
                if(window.Opacity==0)window.Opacity=1;
            }
            if(age-lastProgress>4.0 || age>24.5){result=18;stop();return;}
            film.Volume=muted?0:.72*Math.Min(1.0,Math.Max(0.0,(Handoff-at)/.49));
        };
        window.Closed+=delegate {done=true;timer.Stop();film.Close();};
        window.Loaded+=delegate {
            try {
                clock.Restart();info();timer.Start();
                film.Source=new Uri(Movie);film.Play();
            }catch(Exception){result=13;stop();}
        };
        window.ShowDialog();
        return result;
    }
}

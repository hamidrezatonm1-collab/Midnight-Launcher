using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;

namespace MidnightHub
{
    // Hidden native message window listening for global F9 & Shift+F9 hotkeys (even inside fullscreen games!)
    class HotkeyWindow : Form
    {
        [DllImport("user32.dll")]
        private static extern bool RegisterHotKey(IntPtr hWnd, int id, uint fsModifiers, uint vk);
        [DllImport("user32.dll")]
        private static extern bool UnregisterHotKey(IntPtr hWnd, int id);

        private const int WM_HOTKEY = 0x0312;
        private const int HOTKEY_ID_F9 = 9001;
        private const int HOTKEY_ID_SHIFT_F9 = 9002;
        private const uint MOD_SHIFT = 0x0004;
        private const uint VK_F9 = 0x78;
        private readonly Action _onF9;
        private readonly Action _onShiftF9;

        public HotkeyWindow(Action onF9, Action onShiftF9)
        {
            _onF9 = onF9;
            _onShiftF9 = onShiftF9;
            ShowInTaskbar = false;
            WindowState = FormWindowState.Minimized;
            FormBorderStyle = FormBorderStyle.None;
            Size = new Size(1, 1);
            Opacity = 0;
        }

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);
            RegisterHotKey(Handle, HOTKEY_ID_F9, 0, VK_F9);
            RegisterHotKey(Handle, HOTKEY_ID_SHIFT_F9, MOD_SHIFT, VK_F9);
        }

        protected override void WndProc(ref Message m)
        {
            if (m.Msg == WM_HOTKEY)
            {
                int id = m.WParam.ToInt32();
                if (id == HOTKEY_ID_F9 && _onF9 != null) _onF9();
                else if (id == HOTKEY_ID_SHIFT_F9 && _onShiftF9 != null) _onShiftF9();
            }
            base.WndProc(ref m);
        }

        protected override void OnFormClosed(FormClosedEventArgs e)
        {
            UnregisterHotKey(Handle, HOTKEY_ID_F9);
            UnregisterHotKey(Handle, HOTKEY_ID_SHIFT_F9);
            base.OnFormClosed(e);
        }
    }

    static class Program
    {
        private static Process _pyProc;
        private static string _baseUrl;
        private const string AppName = "Midnight Launcher";
        private static string _rootDir;
        private static NotifyIcon _tray;

        [STAThread]
        static void Main(string[] args)
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            _rootDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
            bool minimized = false;
            bool restartAdmin = false;
            int launchId = 0;
            for (int i = 0; i < args.Length; i++)
            {
                string a = args[i];
                if (a.Equals("--minimized", StringComparison.OrdinalIgnoreCase)) minimized = true;
                if (a.Equals("--restart-admin", StringComparison.OrdinalIgnoreCase)) restartAdmin = true;
                if (a.Equals("--launch", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                    int.TryParse(args[i + 1], out launchId);
            }

            if (restartAdmin)
            {
                int selfId = Process.GetCurrentProcess().Id;
                foreach (var name in new[] { "Midnight Launcher", "MY HUB" })
                    foreach (var p in Process.GetProcessesByName(name))
                    {
                        if (p.Id == selfId) continue;
                        try { p.Kill(); p.WaitForExit(1500); } catch { }
                    }
                foreach (var n in new[] { "myhub_server", "FpsOverlay", "PresentMon" })
                    foreach (var p in Process.GetProcessesByName(n))
                        try { p.Kill(); p.WaitForExit(1000); } catch { }
                Thread.Sleep(250);
            }

            bool createdNew;
            using (var mutex = new Mutex(true, "Global\\MidnightLauncher_SingleInstance", out createdNew))
            {
                if (!createdNew)
                {
                    if (launchId > 0)
                    {
                        _baseUrl = "http://127.0.0.1:47320";
                        PostLocalSync("/api/items/" + launchId + "/launch");
                        return;
                    }
                    // Strictly single instance: bring existing window to front instead of opening a second copy!
                    if (!FocusExistingWindow())
                        OpenAppWindow("http://127.0.0.1:47320");
                    return;
                }

                if (!StartBackend())
                {
                    MessageBox.Show("اجرای سرویس داخلی Midnight Launcher ناموفق بود.", AppName, MessageBoxButtons.OK, MessageBoxIcon.Error);
                    return;
                }

                SetupTray();
                var hkWin = new HotkeyWindow(() => PostLocal("/api/system/overlay"), () => PostLocal("/api/system/overlay/cycle"));
                hkWin.Show();
                hkWin.Hide();

                if (launchId > 0)
                {
                    PostLocal("/api/items/" + launchId + "/launch");
                    _tray.ShowBalloonTip(2000, AppName, "در حال اجرای بازی با بهینه‌سازی و FPS...", ToolTipIcon.Info);
                }
                else if (!minimized) OpenAppWindow(_baseUrl);
                else _tray.ShowBalloonTip(2500, AppName, "آماده در System Tray (F9 / Shift+F9 = HUD).", ToolTipIcon.Info);

                Application.ApplicationExit += (s, e) => ShutdownBackend();
                Application.Run();
            }
        }

        private static string FindPython()
        {
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string[] candidates = new string[]
            {
                Path.Combine(localApp, @"Programs\Python\Python315\python.exe"),
                Path.Combine(localApp, @"Programs\Python\Python314\python.exe"),
                Path.Combine(localApp, @"Programs\Python\Python313\python.exe"),
                Path.Combine(localApp, @"Programs\Python\Python312\python.exe"),
                "python.exe", "py.exe"
            };
            foreach (string c in candidates) if (!c.Contains("\\") || File.Exists(c)) return c;
            return "python.exe";
        }

        private static bool StartBackend()
        {
            // Prefer standalone frozen backend (zero Python/Pillow requirements on end-user PCs!)
            string frozenServer = Path.Combine(_rootDir, "myhub_server.exe");
            ProcessStartInfo psi;
            if (File.Exists(frozenServer))
            {
                psi = new ProcessStartInfo
                {
                    FileName = frozenServer,
                    Arguments = "--mode hub",
                    WorkingDirectory = _rootDir,
                    UseShellExecute = false,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    CreateNoWindow = true,
                    StandardOutputEncoding = Encoding.UTF8
                };
            }
            else
            {
                string serverScript = Path.Combine(_rootDir, "app", "server.py");
                if (!File.Exists(serverScript)) return false;
                psi = new ProcessStartInfo
                {
                    FileName = FindPython(),
                    Arguments = "\"" + serverScript + "\" --mode hub",
                    WorkingDirectory = _rootDir,
                    UseShellExecute = false,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    CreateNoWindow = true,
                    StandardOutputEncoding = Encoding.UTF8
                };
            }
            try
            {
                _pyProc = Process.Start(psi);
                if (_pyProc == null) return false;
                var readyEvt = new ManualResetEvent(false);
                _pyProc.OutputDataReceived += (s, e) =>
                {
                    if (!string.IsNullOrEmpty(e.Data) && e.Data.StartsWith("READY "))
                    {
                        _baseUrl = e.Data.Substring(6).Trim();
                        readyEvt.Set();
                    }
                };
                _pyProc.BeginOutputReadLine();
                if (!readyEvt.WaitOne(12000) || string.IsNullOrEmpty(_baseUrl)) { ShutdownBackend(); return false; }
                return true;
            }
            catch { return false; }
        }

        private static string FindBrowser()
        {
            string[] paths = new string[]
            {
                @"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                @"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                @"C:\Program Files\Google\Chrome\Application\chrome.exe",
                @"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
            };
            foreach (string p in paths) if (File.Exists(p)) return p;
            return null;
        }

        [DllImport("user32.dll", CharSet = CharSet.Auto)]
        private static extern IntPtr SendMessage(IntPtr hWnd, int Msg, IntPtr wParam, IntPtr lParam);
        [DllImport("user32.dll", SetLastError = true, CharSet = CharSet.Auto)]
        private static extern IntPtr LoadImage(IntPtr hinst, string lpszName, uint uType, int cxDesired, int cyDesired, uint fuLoad);
        [DllImport("user32.dll")]
        private static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
        [DllImport("user32.dll", CharSet = CharSet.Auto)]
        private static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
        [DllImport("user32.dll")]
        private static extern bool IsWindowVisible(IntPtr hWnd);
        [DllImport("user32.dll")]
        private static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
        [DllImport("user32.dll")]
        private static extern bool SetForegroundWindow(IntPtr hWnd);
        [DllImport("user32.dll")]
        private static extern bool IsIconic(IntPtr hWnd);
        private delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);

        private const int SW_MAXIMIZE = 3;
        private const int SW_RESTORE = 9;

        private static bool FocusExistingWindow()
        {
            IntPtr found = IntPtr.Zero;
            EnumWindows((hWnd, lParam) =>
            {
                if (!IsWindowVisible(hWnd)) return true;
                var sb = new StringBuilder(256);
                GetWindowText(hWnd, sb, sb.Capacity);
                string title = sb.ToString();
                if (title.Equals(AppName, StringComparison.OrdinalIgnoreCase) || title.StartsWith(AppName + " ", StringComparison.OrdinalIgnoreCase))
                {
                    found = hWnd;
                    return false;
                }
                return true;
            }, IntPtr.Zero);
            if (found != IntPtr.Zero)
            {
                if (IsIconic(found)) ShowWindow(found, SW_RESTORE);
                ShowWindow(found, SW_MAXIMIZE);
                SetForegroundWindow(found);
                return true;
            }
            return false;
        }

        private static void FocusOrOpenAppWindow(string url)
        {
            if (!FocusExistingWindow())
                OpenAppWindow(url);
        }

        private const int WM_SETICON = 0x0080;
        private const uint IMAGE_ICON = 1;
        private const uint LR_LOADFROMFILE = 0x0010;
        private const int ICON_SMALL = 0;
        private const int ICON_BIG = 1;

        private static void StampTaskbarIconAsync(string icoPath)
        {
            if (!File.Exists(icoPath)) return;
            ThreadPool.QueueUserWorkItem(_ =>
            {
                IntPtr hBig = LoadImage(IntPtr.Zero, icoPath, IMAGE_ICON, 256, 256, LR_LOADFROMFILE);
                IntPtr hSmall = LoadImage(IntPtr.Zero, icoPath, IMAGE_ICON, 32, 32, LR_LOADFROMFILE);
                bool maximizedOnce = false;
                for (int attempt = 0; attempt < 20; attempt++)
                {
                    bool stamped = false;
                    EnumWindows((hWnd, lParam) =>
                    {
                        if (!IsWindowVisible(hWnd)) return true;
                        var sb = new StringBuilder(256);
                        GetWindowText(hWnd, sb, sb.Capacity);
                        string title = sb.ToString();
                        if (title.Equals(AppName, StringComparison.OrdinalIgnoreCase) || title.StartsWith(AppName + " ", StringComparison.OrdinalIgnoreCase))
                        {
                            if (hBig != IntPtr.Zero) SendMessage(hWnd, WM_SETICON, (IntPtr)ICON_BIG, hBig);
                            if (hSmall != IntPtr.Zero) SendMessage(hWnd, WM_SETICON, (IntPtr)ICON_SMALL, hSmall);
                            if (!maximizedOnce)
                            {
                                ShowWindow(hWnd, SW_MAXIMIZE);
                                maximizedOnce = true;
                            }
                            stamped = true;
                        }
                        return true;
                    }, IntPtr.Zero);
                    if (stamped && attempt >= 4) break;
                    Thread.Sleep(450);
                }
            });
        }

        private static void OpenAppWindow(string url)
        {
            if (string.IsNullOrEmpty(url)) return;
            string browser = FindBrowser();
            if (browser == null) { Process.Start(url); return; }
            string profileDir = Path.Combine(_rootDir, "data", "profiles", "hub");
            Directory.CreateDirectory(profileDir);
            string args = string.Format("--app=\"{0}\" --start-maximized --user-data-dir=\"{1}\" --no-first-run --no-default-browser-check --disable-features=Translate,msEdgeSidebarV2", url, profileDir);
            try
            {
                Process.Start(new ProcessStartInfo { FileName = browser, Arguments = args, UseShellExecute = false });
                StampTaskbarIconAsync(Path.Combine(_rootDir, "ui", "my_games.ico"));
            }
            catch { Process.Start(url); }
        }

        private static void SetupTray()
        {
            string icoPath = Path.Combine(_rootDir, "ui", "my_games.ico");
            Icon icon = File.Exists(icoPath) ? new Icon(icoPath) : SystemIcons.Application;
            var menu = new ContextMenuStrip { RightToLeft = RightToLeft.Yes };

            var openItem = new ToolStripMenuItem("باز کردن " + AppName);
            openItem.Font = new Font(menu.Font, FontStyle.Bold);
            openItem.Click += (s, e) => FocusOrOpenAppWindow(_baseUrl);
            menu.Items.Add(openItem);

            var hudItem = new ToolStripMenuItem("🖥 نمایش/مخفی HUD و FPS (F9)");
            hudItem.Click += (s, e) => PostLocal("/api/system/overlay");
            menu.Items.Add(hudItem);

            var moveHudItem = new ToolStripMenuItem("↘ جابه‌جایی گوشه HUD (Shift+F9)");
            moveHudItem.Click += (s, e) => PostLocal("/api/system/overlay/cycle");
            menu.Items.Add(moveHudItem);

            var boostItem = new ToolStripMenuItem("⚡ بهینه سازی سریع (Game Booster)");
            boostItem.Click += (s, e) => TriggerTrayBoost();
            menu.Items.Add(boostItem);

            var explorerItem = new ToolStripMenuItem("🖥 بازگردانی explorer.exe");
            explorerItem.Click += (s, e) => PostLocal("/api/optimize/restart_explorer");
            menu.Items.Add(explorerItem);

            var adminItem = new ToolStripMenuItem("🛡 اجرا با دسترسی Admin");
            adminItem.Click += (s, e) =>
            {
                try
                {
                    string self = Path.Combine(_rootDir, "Midnight Launcher.exe");
                    Process.Start(new ProcessStartInfo { FileName = self, Arguments = "--restart-admin", WorkingDirectory = _rootDir, Verb = "runas", UseShellExecute = true });
                }
                catch { }
            };
            menu.Items.Add(adminItem);

            menu.Items.Add(new ToolStripSeparator());
            var exitItem = new ToolStripMenuItem("خروج کامل");
            exitItem.Click += (s, e) => { _tray.Visible = false; ShutdownBackend(); Application.Exit(); };
            menu.Items.Add(exitItem);

            _tray = new NotifyIcon { Icon = icon, Text = AppName + " (F9 = HUD)", ContextMenuStrip = menu, Visible = true };
            _tray.DoubleClick += (s, e) => FocusOrOpenAppWindow(_baseUrl);
        }

        private static void PostLocalSync(string path)
        {
            try
            {
                var req = (HttpWebRequest)WebRequest.Create(_baseUrl + path);
                req.Method = "POST";
                req.Timeout = 8000;
                req.ContentType = "application/json";
                byte[] body = Encoding.UTF8.GetBytes("{}");
                req.ContentLength = body.Length;
                using (var st = req.GetRequestStream()) st.Write(body, 0, body.Length);
                using (var resp = req.GetResponse()) { }
            }
            catch { }
        }

        private static void PostLocal(string path)
        {
            ThreadPool.QueueUserWorkItem(_ =>
            {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create(_baseUrl + path);
                    req.Method = "POST";
                    req.ContentType = "application/json";
                    byte[] body = Encoding.UTF8.GetBytes("{}");
                    req.ContentLength = body.Length;
                    using (var st = req.GetRequestStream()) st.Write(body, 0, body.Length);
                    using (var resp = req.GetResponse()) { }
                }
                catch { }
            });
        }

        private static void TriggerTrayBoost()
        {
            ThreadPool.QueueUserWorkItem(_ =>
            {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create(_baseUrl + "/api/boost");
                    req.Method = "POST";
                    req.ContentType = "application/json";
                    byte[] body = Encoding.UTF8.GetBytes("{\"trigger_source\":\"System Tray\"}");
                    req.ContentLength = body.Length;
                    using (var st = req.GetRequestStream()) st.Write(body, 0, body.Length);
                    using (var resp = req.GetResponse())
                        _tray.ShowBalloonTip(3500, AppName + " — RAM Boost ⚡", "رم سیستم با موفقیت آزاد شد.", ToolTipIcon.Info);
                }
                catch { }
            });
        }

        private static void ShutdownBackend()
        {
            try { foreach (var p in Process.GetProcessesByName("PresentMon")) try { p.Kill(); } catch { } } catch { }
            try { foreach (var p in Process.GetProcessesByName("FpsOverlay")) try { p.Kill(); } catch { } } catch { }
            try { if (_pyProc != null && !_pyProc.HasExited) { _pyProc.Kill(); _pyProc.Dispose(); _pyProc = null; } } catch { }
            try { foreach (var p in Process.GetProcessesByName("myhub_server")) try { p.Kill(); } catch { } } catch { }
        }
    }
}

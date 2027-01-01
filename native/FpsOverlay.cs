using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.IO.MemoryMappedFiles;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

namespace MyHubOverlay
{
    static class Program
    {
        [STAThread]
        static void Main(string[] args)
        {
            Application.EnableVisualStyles();
            string corner = args.Length > 0 ? args[0] : "top-left";
            string style = args.Length > 1 ? args[1] : "full";
            int opacityPct = 86;
            if (args.Length > 2) int.TryParse(args[2], out opacityPct);
            opacityPct = Math.Max(35, Math.Min(100, opacityPct));
            string targetExe = args.Length > 3 ? args[3] : "";
            bool gpuEnabled = false;
            string fpsColorHex = "#22C55E";
            int fpsSize = 1;
            foreach (string a in args)
            {
                if (a.Equals("gpu=1", StringComparison.OrdinalIgnoreCase)) gpuEnabled = true;
                else if (a.Equals("gpu=0", StringComparison.OrdinalIgnoreCase)) gpuEnabled = false;
                else if (a.StartsWith("color=", StringComparison.OrdinalIgnoreCase))
                {
                    string c = a.Substring(6).Trim();
                    if (c.Length >= 6) fpsColorHex = c.StartsWith("#") ? c : ("#" + c);
                }
                else if (a.StartsWith("size=", StringComparison.OrdinalIgnoreCase))
                {
                    int sz;
                    if (int.TryParse(a.Substring(5).Trim(), out sz))
                        fpsSize = Math.Max(1, Math.Min(3, sz));
                }
            }
            Application.Run(new OverlayForm(corner, style, opacityPct, targetExe, gpuEnabled, fpsColorHex, fpsSize));
        }
    }

    public class FrameBucket
    {
        public string AppName = "";
        public int Pid;
        public readonly List<double> FrameTimes = new List<double>(256);
        public DateTime LastSeen = DateTime.MinValue;
    }

    public class OverlayForm : Form
    {
        [DllImport("kernel32.dll", SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        static extern bool GetSystemTimes(out long idle, out long kernel, out long user);

        [DllImport("user32.dll")]
        static extern IntPtr GetForegroundWindow();

        [DllImport("user32.dll", SetLastError = true)]
        static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint lpdwProcessId);

        [DllImport("user32.dll", SetLastError = true)]
        static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);

        static readonly IntPtr HWND_TOPMOST = new IntPtr(-1);
        const uint SWP_NOSIZE = 0x0001;
        const uint SWP_NOMOVE = 0x0002;
        const uint SWP_NOACTIVATE = 0x0010;
        const uint SWP_SHOWWINDOW = 0x0040;

        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Auto)]
        public class MEMORYSTATUSEX
        {
            public uint dwLength = (uint)Marshal.SizeOf(typeof(MEMORYSTATUSEX));
            public uint dwMemoryLoad;
            public ulong ullTotalPhys;
            public ulong ullAvailPhys;
            public ulong ullTotalPageFile;
            public ulong ullAvailPageFile;
            public ulong ullTotalVirtual;
            public ulong ullAvailVirtual;
            public ulong ullAvailExtendedVirtual;
        }

        [DllImport("kernel32.dll", CharSet = CharSet.Auto, SetLastError = true)]
        [return: MarshalAs(UnmanagedType.Bool)]
        static extern bool GlobalMemoryStatusEx([In, Out] MEMORYSTATUSEX lpBuffer);

        private readonly string _style;
        private readonly string _targetExeLower;
        private readonly bool _gpuEnabled;
        private readonly object _lock = new object();
        private readonly Dictionary<int, FrameBucket> _buckets = new Dictionary<int, FrameBucket>();
        private Process _pmProc;
        private volatile bool _pmNeedsAdmin;
        private volatile bool _closing;
        private volatile int _gpuTemp = -1;
        private volatile int _gpuUtil = -1;
        private long _fpsSum;
        private int _fpsCount;
        private int _low1Min = 9999;
        private int _sessionTicks;

        private Label _fpsLbl;
        private System.Windows.Forms.Timer _timer;
        private long _prevIdle, _prevKernel, _prevUser;
        private bool _hasPrev;
        private int _lastActivePid;
        private DateTime _lastActiveSeen = DateTime.MinValue;
        private Color _accentColor = Color.FromArgb(56, 189, 248);

        private bool _rtssActive;
        private bool _rtssOwnedSlot;
        private double _savedOpacity;
        private readonly string _fpsColorHex;
        private readonly string _fpsColorRtss;
        private readonly Color _fpsColorObj;
        private readonly int _fpsSize;

        public OverlayForm(string corner, string style, int opacityPct, string targetExe, bool gpuEnabled, string fpsColorHex, int fpsSize)
        {
            _style = style == "compact" ? "compact" : "full";
            _targetExeLower = string.IsNullOrWhiteSpace(targetExe) ? "" : Path.GetFileName(targetExe).ToLowerInvariant();
            _gpuEnabled = gpuEnabled;
            _savedOpacity = opacityPct / 100.0;
            _fpsColorHex = string.IsNullOrWhiteSpace(fpsColorHex) ? "#22C55E" : fpsColorHex.Trim();
            _fpsColorRtss = _fpsColorHex.TrimStart('#').ToUpperInvariant();
            if (_fpsColorRtss.Length != 6) _fpsColorRtss = "22C55E";
            try { _fpsColorObj = ColorTranslator.FromHtml("#" + _fpsColorRtss); }
            catch { _fpsColorObj = Color.FromArgb(34, 197, 94); }
            _fpsSize = Math.Max(1, Math.Min(3, fpsSize));

            AutoScaleMode = AutoScaleMode.None;
            FormBorderStyle = FormBorderStyle.None;
            ShowInTaskbar = false;
            TopMost = true;
            DoubleBuffered = true;
            StartPosition = FormStartPosition.Manual;
            BackColor = Color.FromArgb(1, 1, 1);
            TransparencyKey = Color.FromArgb(1, 1, 1);
            Opacity = 1.0;

            int fontPx = _fpsSize == 1 ? 14 : (_fpsSize == 2 ? 20 : 28);
            Width = _fpsSize == 1 ? 68 : (_fpsSize == 2 ? 92 : 124);
            Height = _fpsSize == 1 ? 26 : (_fpsSize == 2 ? 34 : 44);

            var wa = Screen.PrimaryScreen.WorkingArea;
            int pad = 12;
            if (corner == "top-right")
                Location = new Point(wa.Right - Width - pad, wa.Top + pad);
            else if (corner == "bottom-right")
                Location = new Point(wa.Right - Width - pad, wa.Bottom - Height - pad);
            else if (corner == "bottom-left")
                Location = new Point(wa.Left + pad, wa.Bottom - Height - pad);
            else
                Location = new Point(wa.Left + pad, wa.Top + pad);

            _fpsLbl = new Label
            {
                Dock = DockStyle.Fill,
                ForeColor = _fpsColorObj,
                BackColor = Color.Transparent,
                Font = new Font("Consolas", fontPx, FontStyle.Bold),
                TextAlign = corner.EndsWith("right") ? ContentAlignment.MiddleRight : ContentAlignment.MiddleLeft,
                Text = "--"
            };
            Controls.Add(_fpsLbl);

            // Start in pure RTSS OSD mode if available; only start PresentMon if RTSS isn't running!
            if (!IsRtssRunning())
                StartPresentMon();

            _timer = new System.Windows.Forms.Timer { Interval = 500 };
            _timer.Tick += (s, e) => UpdateStats();
            _timer.Start();
            FormClosing += (s, e) => { _closing = true; ClearRtssOsd(); WriteSessionSummary(); StopPresentMon(); };
            Application.ApplicationExit += (s, e) => { _closing = true; ClearRtssOsd(); WriteSessionSummary(); StopPresentMon(); };
            UpdateStats();
        }

        private bool IsRtssRunning()
        {
            try { return Process.GetProcessesByName("RTSS").Length > 0; }
            catch { return false; }
        }

        protected override CreateParams CreateParams
        {
            get
            {
                // Layered + Transparent (click-through) + ToolWindow + NoActivate (never steals game focus)
                var cp = base.CreateParams;
                cp.ExStyle |= 0x80000 | 0x20 | 0x80 | 0x08000000;
                return cp;
            }
        }

        private string FindPresentMonExe()
        {
            string baseDir = AppDomain.CurrentDomain.BaseDirectory;
            string[] candidates = new string[]
            {
                Path.Combine(baseDir, "PresentMon.exe"),
                Path.Combine(baseDir, "native", "bin", "PresentMon.exe"),
                @"C:\Program Files\Intel\PresentMon\PresentMon.exe"
            };
            foreach (string c in candidates)
                if (File.Exists(c)) return c;
            return null;
        }

        private void StopEtwSession()
        {
            try
            {
                var psi = new ProcessStartInfo
                {
                    FileName = "logman",
                    Arguments = "stop MyHubFPS -ets",
                    UseShellExecute = false,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    CreateNoWindow = true
                };
                using (var p = Process.Start(psi))
                {
                    if (p != null) p.WaitForExit(1500);
                }
            }
            catch { }
        }

        private void StartPresentMon()
        {
            string exe = FindPresentMonExe();
            if (string.IsNullOrEmpty(exe)) return;

            ThreadPool.QueueUserWorkItem(_ =>
            {
                try
                {
                    StopEtwSession();
                    string args =
                        "--output_stdout --no_console_stats --stop_existing_session --session_name MyHubFPS " +
                        "--v2_metrics --no_track_display --no_track_input --no_track_gpu " +
                        "--exclude dwm.exe --exclude csrss.exe --exclude explorer.exe " +
                        "--exclude FpsOverlay.exe --exclude \"Midnight Launcher.exe\" --exclude \"MY HUB.exe\" --exclude myhub_server.exe";

                    var psi = new ProcessStartInfo
                    {
                        FileName = exe,
                        Arguments = args,
                        UseShellExecute = false,
                        RedirectStandardOutput = true,
                        RedirectStandardError = true,
                        CreateNoWindow = true
                    };
                    _pmProc = Process.Start(psi);
                    if (_pmProc == null) return;

                    int idxApp = -1, idxPid = -1, idxFt = -1;
                    string line;
                    while (!_closing && (line = _pmProc.StandardOutput.ReadLine()) != null)
                    {
                        if (string.IsNullOrWhiteSpace(line)) continue;
                        string[] parts = line.Split(',');
                        if (idxPid < 0)
                        {
                            for (int i = 0; i < parts.Length; i++)
                            {
                                string h = parts[i].Trim();
                                if (h.Equals("Application", StringComparison.OrdinalIgnoreCase)) idxApp = i;
                                else if (h.Equals("ProcessID", StringComparison.OrdinalIgnoreCase)) idxPid = i;
                                else if (h.Equals("FrameTime", StringComparison.OrdinalIgnoreCase) || h.Equals("MsBetweenPresents", StringComparison.OrdinalIgnoreCase)) idxFt = i;
                            }
                            continue;
                        }
                        if (parts.Length <= Math.Max(idxPid, idxFt) || idxFt < 0) continue;

                        int pid;
                        double ft;
                        if (!int.TryParse(parts[idxPid].Trim(), out pid)) continue;
                        if (!double.TryParse(parts[idxFt].Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out ft)) continue;
                        if (ft <= 0.1 || ft > 2000.0) continue;

                        string app = (idxApp >= 0 && idxApp < parts.Length) ? parts[idxApp].Trim() : "";
                        lock (_lock)
                        {
                            FrameBucket b;
                            if (!_buckets.TryGetValue(pid, out b))
                            {
                                b = new FrameBucket { Pid = pid, AppName = app };
                                _buckets[pid] = b;
                            }
                            if (!string.IsNullOrEmpty(app)) b.AppName = app;
                            b.FrameTimes.Add(ft);
                            if (b.FrameTimes.Count > 180)
                                b.FrameTimes.RemoveRange(0, b.FrameTimes.Count - 180);
                            b.LastSeen = DateTime.UtcNow;
                        }
                    }

                    // Check stderr hint if PresentMon exited due to missing ETW/Admin privilege
                    string err = "";
                    try { err = _pmProc.StandardError.ReadToEnd() ?? ""; } catch { }
                    if (err.IndexOf("access", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        err.IndexOf("admin", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        err.IndexOf("privilege", StringComparison.OrdinalIgnoreCase) >= 0 ||
                        (_pmProc.HasExited && _pmProc.ExitCode != 0 && _buckets.Count == 0))
                    {
                        _pmNeedsAdmin = true;
                    }
                }
                catch
                {
                    _pmNeedsAdmin = true;
                }
            });
        }

        private void StartGpuLoop()
        {
            ThreadPool.QueueUserWorkItem(_ =>
            {
                string smi = File.Exists(@"C:\Windows\System32\nvidia-smi.exe") ? @"C:\Windows\System32\nvidia-smi.exe" : "nvidia-smi";
                while (!_closing)
                {
                    try
                    {
                        var psi = new ProcessStartInfo
                        {
                            FileName = smi,
                            Arguments = "--query-gpu=temperature.gpu,utilization.gpu --format=csv,noheader,nounits",
                            UseShellExecute = false,
                            RedirectStandardOutput = true,
                            CreateNoWindow = true
                        };
                        using (var p = Process.Start(psi))
                        {
                            string line = p.StandardOutput.ReadLine();
                            p.WaitForExit(1500);
                            if (!string.IsNullOrWhiteSpace(line))
                            {
                                var sp = line.Split(',');
                                if (sp.Length >= 2)
                                {
                                    int t, u;
                                    if (int.TryParse(sp[0].Trim(), out t)) _gpuTemp = t;
                                    if (int.TryParse(sp[1].Trim(), out u)) _gpuUtil = u;
                                }
                            }
                        }
                    }
                    catch { }
                    for (int i = 0; i < 25 && !_closing; i++) Thread.Sleep(100);
                }
            });
        }

        private void WriteSessionSummary()
        {
            try
            {
                if (_fpsCount <= 0) return;
                int avg = (int)Math.Round((double)_fpsSum / _fpsCount);
                int low = _low1Min < 9999 ? _low1Min : 0;
                string outFile = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "data", "fps_session.json");
                Directory.CreateDirectory(Path.GetDirectoryName(outFile));
                string json = string.Format(CultureInfo.InvariantCulture, "{{\"avg_fps\":{0},\"low1_fps\":{1}}}", avg, low);
                File.WriteAllText(outFile, json);
            }
            catch { }
        }

        private void StopPresentMon()
        {
            try
            {
                if (_pmProc != null && !_pmProc.HasExited)
                {
                    _pmProc.Kill();
                    _pmProc.WaitForExit(800);
                }
            }
            catch { }
            _pmProc = null;
            StopEtwSession();
        }

        private bool WriteRtssOsd(string osdText)
        {
            try
            {
                using (var mmf = MemoryMappedFile.OpenExisting("RTSSSharedMemoryV2", MemoryMappedFileRights.ReadWrite))
                using (var view = mmf.CreateViewAccessor(0, 0, MemoryMappedFileAccess.ReadWrite))
                {
                    uint sig = view.ReadUInt32(0);
                    uint ver = view.ReadUInt32(4);
                    if (sig != 0x52545353 || ver < 0x00020000) return false;
                    uint entrySize = view.ReadUInt32(20);
                    uint arrOffset = view.ReadUInt32(24);
                    uint arrSize = view.ReadUInt32(28);
                    byte[] ownerBytes = System.Text.Encoding.ASCII.GetBytes("MidnightLauncher\0");
                    byte[] zeros256 = new byte[256];

                    // First wipe ANY duplicate MidnightLauncher slots so text NEVER duplicates!
                    int targetSlot = -1;
                    byte[] buf = new byte[256];
                    for (uint i = 1; i < arrSize && i < 32; i++)
                    {
                        long off = arrOffset + (i * entrySize);
                        if (off + 512 > view.Capacity) break;
                        view.ReadArray(off + 256, buf, 0, 256);
                        int nul = Array.IndexOf(buf, (byte)0);
                        string owner = System.Text.Encoding.ASCII.GetString(buf, 0, nul >= 0 ? nul : 256);
                        if (owner == "MidnightLauncher")
                        {
                            if (targetSlot < 0)
                            {
                                targetSlot = (int)i;
                            }
                            else
                            {
                                view.WriteArray(off, zeros256, 0, 256);
                                view.WriteArray(off + 256, zeros256, 0, 256);
                                if (ver >= 0x00020007 && off + 512 + 4096 <= view.Capacity)
                                    view.WriteArray(off + 512, new byte[4096], 0, 4096);
                            }
                        }
                        else if (targetSlot < 0 && string.IsNullOrEmpty(owner))
                        {
                            targetSlot = (int)i;
                        }
                    }
                    if (targetSlot < 0) return false;
                    long slotOff = arrOffset + (targetSlot * entrySize);
                    byte[] clearOwner = new byte[256];
                    Array.Copy(ownerBytes, clearOwner, Math.Min(ownerBytes.Length, 256));
                    view.WriteArray(slotOff + 256, clearOwner, 0, 256);

                    // Write ONLY szOSD (and keep szOSDEx empty!) so RTSS never renders duplicate lines!
                    byte[] msg = System.Text.Encoding.ASCII.GetBytes(osdText + "\0");
                    byte[] clearMsg = new byte[256];
                    Array.Copy(msg, clearMsg, Math.Min(msg.Length, 255));
                    view.WriteArray(slotOff, clearMsg, 0, 256);

                    if (ver >= 0x00020007 && slotOff + 512 + 4096 <= view.Capacity)
                        view.WriteArray(slotOff + 512, new byte[4096], 0, 4096);

                    uint frame = view.ReadUInt32(32);
                    view.Write(32, unchecked(frame + 1));
                    _rtssOwnedSlot = true;
                    return true;
                }
            }
            catch { return false; }
        }

        private void ClearRtssOsd()
        {
            if (!_rtssOwnedSlot) return;
            try
            {
                using (var mmf = MemoryMappedFile.OpenExisting("RTSSSharedMemoryV2", MemoryMappedFileRights.ReadWrite))
                using (var view = mmf.CreateViewAccessor(0, 0, MemoryMappedFileAccess.ReadWrite))
                {
                    uint sig = view.ReadUInt32(0);
                    uint ver = view.ReadUInt32(4);
                    if (sig != 0x52545353 || ver < 0x00020000) return;
                    uint entrySize = view.ReadUInt32(20);
                    uint arrOffset = view.ReadUInt32(24);
                    uint arrSize = view.ReadUInt32(28);
                    byte[] buf = new byte[256];
                    byte[] zeros256 = new byte[256];
                    for (uint i = 1; i < arrSize && i < 32; i++)
                    {
                        long off = arrOffset + (i * entrySize);
                        if (off + 512 > view.Capacity) break;
                        view.ReadArray(off + 256, buf, 0, 256);
                        int nul = Array.IndexOf(buf, (byte)0);
                        string owner = System.Text.Encoding.ASCII.GetString(buf, 0, nul >= 0 ? nul : 256);
                        if (owner == "MidnightLauncher")
                        {
                            view.WriteArray(off, zeros256, 0, 256);
                            view.WriteArray(off + 256, zeros256, 0, 256);
                            if (ver >= 0x00020007 && off + 512 + 4096 <= view.Capacity)
                                view.WriteArray(off + 512, new byte[4096], 0, 4096);
                            uint frame = view.ReadUInt32(32);
                            view.Write(32, unchecked(frame + 1));
                        }
                    }
                }
            }
            catch { }
            _rtssOwnedSlot = false;
        }

        private bool TryReadRtssFps(out int fps, out string srcName)
        {
            fps = 0;
            srcName = "RTSS";
            try
            {
                using (var mmf = MemoryMappedFile.OpenExisting("RTSSSharedMemoryV2", MemoryMappedFileRights.Read))
                using (var view = mmf.CreateViewAccessor(0, 0, MemoryMappedFileAccess.Read))
                {
                    uint sig = view.ReadUInt32(0);
                    if (sig != 0x52545353) return false; // 'RTSS'
                    uint entrySize = view.ReadUInt32(8);
                    uint arrOffset = view.ReadUInt32(12);
                    uint arrSize = view.ReadUInt32(16);
                    long nowTick = Environment.TickCount;
                    uint bestTime = 0;
                    uint bestFrames = 0;
                    for (uint i = 0; i < arrSize && i < 64; i++)
                    {
                        long off = arrOffset + (i * entrySize);
                        if (off + 284 > view.Capacity) break;
                        uint pid = view.ReadUInt32(off);
                        if (pid == 0) continue;
                        uint t0 = view.ReadUInt32(off + 264);
                        uint t1 = view.ReadUInt32(off + 268);
                        uint frames = view.ReadUInt32(off + 272);
                        if (frames == 0 || t1 <= t0) continue;
                        if (unchecked((uint)nowTick - t1) > 3500) continue;
                        if (t1 >= bestTime)
                        {
                            bestTime = t1;
                            bestFrames = frames;
                            fps = (int)Math.Round((frames * 1000.0) / Math.Max(1.0, (double)(t1 - t0)));
                        }
                    }
                    return fps > 0 && bestFrames > 0;
                }
            }
            catch { return false; }
        }

        private bool TryGetPresentMonStats(out int fps, out int low1, out double avgMs, out string appName)
        {
            fps = 0; low1 = 0; avgMs = 0; appName = "";
            DateTime now = DateTime.UtcNow;
            uint fgPid = 0;
            IntPtr hFg = GetForegroundWindow();
            if (hFg != IntPtr.Zero) GetWindowThreadProcessId(hFg, out fgPid);

            lock (_lock)
            {
                FrameBucket chosen = null;
                // 1. Prefer target launched game exe if provided
                if (!string.IsNullOrEmpty(_targetExeLower))
                {
                    foreach (var kv in _buckets)
                    {
                        var b = kv.Value;
                        if ((now - b.LastSeen).TotalSeconds > 3.0 || b.FrameTimes.Count < 2) continue;
                        if (b.AppName.ToLowerInvariant().Equals(_targetExeLower))
                        {
                            chosen = b;
                            break;
                        }
                    }
                }
                // 2. Active foreground window
                if (chosen == null && fgPid > 0 && _buckets.ContainsKey((int)fgPid))
                {
                    var b = _buckets[(int)fgPid];
                    if ((now - b.LastSeen).TotalSeconds <= 3.0 && b.FrameTimes.Count >= 2)
                        chosen = b;
                }
                // 3. Most recently active non-browser game bucket (sticky for Alt-Tab brief glances)
                if (chosen == null && _lastActivePid > 0 && (now - _lastActiveSeen).TotalSeconds <= 4.0 && _buckets.ContainsKey(_lastActivePid))
                {
                    var b = _buckets[_lastActivePid];
                    if ((now - b.LastSeen).TotalSeconds <= 3.0 && b.FrameTimes.Count >= 2)
                        chosen = b;
                }
                // 4. Freshest active swapchain (prefer non-browser)
                if (chosen == null)
                {
                    foreach (var kv in _buckets)
                    {
                        var b = kv.Value;
                        if ((now - b.LastSeen).TotalSeconds > 2.2 || b.FrameTimes.Count < 4) continue;
                        string low = b.AppName.ToLowerInvariant();
                        if (low == "msedge.exe" || low == "chrome.exe" || low == "antigravity.exe") continue;
                        if (chosen == null || b.LastSeen > chosen.LastSeen) chosen = b;
                    }
                }
                if (chosen == null) return false;

                _lastActivePid = chosen.Pid;
                _lastActiveSeen = now;
                appName = Path.GetFileNameWithoutExtension(chosen.AppName);
                int take = Math.Min(chosen.FrameTimes.Count, 90);
                double sum = 0;
                var copy = new List<double>(take);
                for (int i = chosen.FrameTimes.Count - take; i < chosen.FrameTimes.Count; i++)
                {
                    double v = chosen.FrameTimes[i];
                    sum += v;
                    copy.Add(v);
                }
                avgMs = sum / take;
                fps = (int)Math.Round(Math.Min(999, 1000.0 / Math.Max(0.5, avgMs)));
                copy.Sort();
                int p99Idx = Math.Min(copy.Count - 1, (int)Math.Floor(copy.Count * 0.99));
                low1 = (int)Math.Round(Math.Min(fps, 1000.0 / Math.Max(0.5, copy[p99Idx])));
                return true;
            }
        }

        private int ReadCpu()
        {
            long idle, kernel, user;
            if (!GetSystemTimes(out idle, out kernel, out user)) return 0;
            if (!_hasPrev)
            {
                _prevIdle = idle; _prevKernel = kernel; _prevUser = user; _hasPrev = true;
                return 0;
            }
            long di = idle - _prevIdle;
            long dk = kernel - _prevKernel;
            long du = user - _prevUser;
            _prevIdle = idle; _prevKernel = kernel; _prevUser = user;
            long tot = dk + du;
            if (tot <= 0) return 0;
            long busy = Math.Max(0, tot - di);
            return (int)Math.Min(100, Math.Round((busy * 100.0) / tot));
        }

        private void UpdateStats()
        {
            _sessionTicks++;

            // Primary Mode: Pure, single-number real FPS via RTSS Shared Memory OSD (ONLY the FPS number!)
            string rtssText = string.Format("<C={0}><FR>", _fpsColorRtss);
            bool rtssOk = WriteRtssOsd(rtssText);
            if (rtssOk)
            {
                if (!_rtssActive) { _rtssActive = true; Opacity = 0.0; Hide(); }
                int rFps = 0; string rTag = "RTSS";
                if (TryReadRtssFps(out rFps, out rTag) && rFps > 0)
                {
                    _fpsSum += rFps;
                    _fpsCount++;
                    if (_fpsCount == 1 || _sessionTicks % 10 == 0) WriteSessionSummary();
                }
                return;
            }
            else if (_rtssActive)
            {
                _rtssActive = false;
                Opacity = 1.0;
                Show();
            }

            if (_sessionTicks % 3 == 0 && Handle != IntPtr.Zero)
                SetWindowPos(Handle, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW);

            int fps = 0, low1 = 0;
            double avgMs = 0;
            string srcTag = "PM";
            string appName = "";
            bool hasFps = TryGetPresentMonStats(out fps, out low1, out avgMs, out appName);
            if (!hasFps && TryReadRtssFps(out fps, out srcTag))
                hasFps = true;

            if (hasFps && fps > 0)
            {
                _fpsSum += fps;
                _fpsCount++;
                if (low1 >= 5 && low1 < _low1Min) _low1Min = low1;
                if (_fpsCount == 1 || _sessionTicks % 10 == 0) WriteSessionSummary();
            }

            _fpsLbl.ForeColor = _fpsColorObj;
            _fpsLbl.Text = hasFps ? fps.ToString() : (_pmNeedsAdmin ? "!" : "--");
        }
    }
}

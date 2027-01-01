using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

namespace MidnightHubSetup
{
    static class Program
    {
        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new SetupForm());
        }
    }

    public class SetupForm : Form
    {
        private const string AppName = "Midnight Launcher";
        private const string AppSubFa = "لانچر یکپارچه بازی‌ها، لانچرها و نرم‌افزارها با FPS واقعی و بهینه‌سازی";
        private const string AppSubEn = "Unified Games, Launchers & Software Hub with real FPS & Game Booster";
        private const string ExeName = "Midnight Launcher.exe";
        private const string UninstName = "Uninstall Midnight Launcher.exe";
        private const string RegKeyName = "MidnightLauncher_MyHub";
        private const string AppVersion = "1.0.0";

#if FULL_OFFLINE
        private static readonly bool IsFullOffline = true;
#else
        private static readonly bool IsFullOffline = false;
#endif

        private const string RtssExePath = @"C:\Program Files (x86)\RivaTuner Statistics Server\RTSS.exe";
        private const string RtssGlobalProfile = @"C:\Program Files (x86)\RivaTuner Statistics Server\Profiles\Global";
        private const string RtssUrl = "https://ftp.nluug.nl/pub/games/PC/guru3d/afterburner/[Guru3D]-RTSSSetup737Build28314.zip";
        private const string RtssZipSha256 = "9b084a8cb3e53ec1a673894d0b66e22b16c9fd8785636b020b2d422f3f2a820e";

        private const string VcUrl = "https://aka.ms/vs/17/release/vc_redist.x64.exe";
        private const string VigemDir = @"C:\Program Files\Nefarius Software Solutions\ViGEm Bus Driver";
        private const string VigemUrl = "https://github.com/nefarius/ViGEmBus/releases/download/v1.22.0/ViGEmBus_1.22.0_x64_x86_arm64.exe";
        private const string VigemSha256 = "89220a7865076b342892f98865f3499fb7c4cfd673159e89d352c360fd014c6a";
        private const string Ds4Url = "https://github.com/schmaldeo/DS4Windows/releases/download/v3.9.9/DS4Windows_3.9.9_x64.zip";
        private const string Ds4Sha256 = "70c4fe79ef63c039e603e298f73dc41a971a9884348288c8a7eb9dc739c4cb9f";
        private const string DotNet8Url = "https://aka.ms/dotnet/8.0/windowsdesktop-runtime-win-x64.exe";

        private bool _en;
        private TextBox _pathBox;
        private Button _browseBtn, _installBtn, _cancelBtn, _langBtn;
        private Label _hdrTitle, _hdrSub, _pathLbl, _prereqLbl, _browserLbl, _footNote, _statusLbl;
        private CheckBox _chkDesktop, _chkStartMenu, _chkAutoStart, _chkLaunchNow;
        private CheckBox _chkRtss, _chkVc, _chkVigem, _chkDs4, _chkPm;
        private ProgressBar _progress;
        private bool _finished;
        private string _installedDir = "";

        private bool _hasRtss, _hasVc, _hasVigem, _hasDs4, _hasDotNet8, _hasBrowser;

        public SetupForm()
        {
            _hasRtss = File.Exists(RtssExePath);
            _hasVc = IsVcRedistInstalled();
            _hasVigem = Directory.Exists(VigemDir);
            _hasDs4 = IsDs4WindowsInstalled();
            _hasDotNet8 = IsDotNet8DesktopInstalled();
            _hasBrowser = FindBrowserPath() != null;

            Size = new Size(636, 608);
            StartPosition = FormStartPosition.CenterScreen;
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            BackColor = Color.FromArgb(14, 10, 26);
            ForeColor = Color.White;
            Font = new Font("Tahoma", 9f);
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

            var header = new Panel { Dock = DockStyle.Top, Height = 104 };
            header.Paint += (s, e) =>
            {
                using (var br = new LinearGradientBrush(header.ClientRectangle,
                    IsFullOffline ? Color.FromArgb(16, 82, 92) : Color.FromArgb(56, 20, 118),
                    Color.FromArgb(14, 8, 28), LinearGradientMode.Horizontal))
                    e.Graphics.FillRectangle(br, header.ClientRectangle);
                using (var pen = new Pen(Color.FromArgb(180, 56, 189, 248), 1.5f))
                    e.Graphics.DrawLine(pen, 0, header.Height - 1, header.Width, header.Height - 1);
            };
            var pic = new PictureBox { Size = new Size(62, 62), Location = new Point(24, 21), SizeMode = PictureBoxSizeMode.Zoom, BackColor = Color.Transparent };
            try { using (var st = Assembly.GetExecutingAssembly().GetManifestResourceStream("app_icon.png")) if (st != null) pic.Image = Image.FromStream(st); } catch { }
            header.Controls.Add(pic);
            _hdrTitle = new Label { Font = new Font("Tahoma", 16f, FontStyle.Bold), ForeColor = Color.White, BackColor = Color.Transparent, AutoSize = true, Location = new Point(100, 20) };
            _hdrSub = new Label { Font = new Font("Tahoma", 8.3f), ForeColor = Color.FromArgb(186, 230, 253), BackColor = Color.Transparent, AutoSize = true, Location = new Point(102, 58) };
            _langBtn = new Button
            {
                Text = "EN", Location = new Point(544, 16), Size = new Size(54, 28),
                FlatStyle = FlatStyle.Flat, BackColor = Color.FromArgb(40, 24, 72), ForeColor = Color.FromArgb(186, 230, 253),
                Font = new Font("Tahoma", 8.5f, FontStyle.Bold), Cursor = Cursors.Hand
            };
            _langBtn.FlatAppearance.BorderColor = Color.FromArgb(120, 186, 230, 253);
            _langBtn.Click += (s, e) => { _en = !_en; ApplyLanguage(); };
            header.Controls.AddRange(new Control[] { _hdrTitle, _hdrSub, _langBtn });
            Controls.Add(header);

            var panel = new Panel { Location = new Point(22, 116), Size = new Size(576, 386), BackColor = Color.FromArgb(22, 14, 40) };
            _pathLbl = new Label { ForeColor = Color.White, Font = new Font("Tahoma", 9.4f, FontStyle.Bold), AutoSize = true, Location = new Point(18, 12) };
            panel.Controls.Add(_pathLbl);
            _pathBox = new TextBox
            {
                Text = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs", "MidnightLauncher"),
                Location = new Point(18, 36), Width = 442, Height = 28,
                BackColor = Color.FromArgb(12, 8, 22), ForeColor = Color.White, BorderStyle = BorderStyle.FixedSingle, RightToLeft = RightToLeft.No
            };
            panel.Controls.Add(_pathBox);

            _browseBtn = new Button { Location = new Point(470, 34), Size = new Size(88, 28), FlatStyle = FlatStyle.Flat, BackColor = Color.FromArgb(52, 30, 96), ForeColor = Color.White, Cursor = Cursors.Hand };
            _browseBtn.Click += (s, e) => { using (var d = new FolderBrowserDialog { SelectedPath = _pathBox.Text }) if (d.ShowDialog(this) == DialogResult.OK) _pathBox.Text = d.SelectedPath; };
            panel.Controls.Add(_browseBtn);

            _chkDesktop = MakeCheck(72, true, true);
            _chkStartMenu = MakeCheck(98, true, true);
            _chkAutoStart = MakeCheck(124, false, true);
            _chkLaunchNow = MakeCheck(150, true, true);

            _prereqLbl = new Label { ForeColor = Color.FromArgb(125, 211, 252), Font = new Font("Tahoma", 8.5f, FontStyle.Bold), AutoSize = true, Location = new Point(18, 184) };
            panel.Controls.Add(_prereqLbl);

            _chkRtss = MakeCheck(208, true, false);
            _chkVc = MakeCheck(234, !_hasVc || IsFullOffline, !_hasVc);
            _chkVigem = MakeCheck(260, !_hasVigem && IsFullOffline, !_hasVigem);
            _chkDs4 = MakeCheck(286, (!_hasDs4 || !_hasDotNet8) && IsFullOffline, !(_hasDs4 && _hasDotNet8));
            _chkPm = MakeCheck(312, true, false);

            _browserLbl = new Label
            {
                ForeColor = _hasBrowser ? Color.FromArgb(134, 239, 172) : Color.FromArgb(253, 224, 71),
                Font = new Font("Tahoma", 7.8f, FontStyle.Bold),
                AutoSize = true, Location = new Point(18, 344)
            };
            _footNote = new Label { ForeColor = Color.FromArgb(170, 150, 210), Font = new Font("Tahoma", 7.7f), AutoSize = true, Location = new Point(18, 364) };
            panel.Controls.AddRange(new Control[] { _chkDesktop, _chkStartMenu, _chkAutoStart, _chkLaunchNow, _chkRtss, _chkVc, _chkVigem, _chkDs4, _chkPm, _browserLbl, _footNote });
            Controls.Add(panel);

            _statusLbl = new Label { ForeColor = Color.FromArgb(200, 185, 230), Location = new Point(24, 512), Size = new Size(376, 22) };
            Controls.Add(_statusLbl);
            _progress = new ProgressBar { Location = new Point(24, 538), Size = new Size(368, 16), Style = ProgressBarStyle.Continuous, Visible = false };
            Controls.Add(_progress);

            _installBtn = new Button
            {
                Location = new Point(408, 518), Size = new Size(110, 38),
                FlatStyle = FlatStyle.Flat, BackColor = IsFullOffline ? Color.FromArgb(14, 116, 144) : Color.FromArgb(124, 58, 237),
                ForeColor = Color.White, Font = new Font("Tahoma", 9.5f, FontStyle.Bold), Cursor = Cursors.Hand
            };
            _installBtn.FlatAppearance.BorderColor = Color.FromArgb(192, 132, 252);
            _installBtn.Click += OnInstall;
            Controls.Add(_installBtn);

            _cancelBtn = new Button { Location = new Point(524, 518), Size = new Size(74, 38), FlatStyle = FlatStyle.Flat, BackColor = Color.FromArgb(30, 20, 52), ForeColor = Color.FromArgb(210, 195, 240), Cursor = Cursors.Hand };
            _cancelBtn.Click += (s, e) => Close();
            Controls.Add(_cancelBtn);

            ApplyLanguage();
        }

        private string Tr(string fa, string en) { return _en ? en : fa; }

        private void ApplyLanguage()
        {
            RightToLeft = _en ? RightToLeft.No : RightToLeft.Yes;
            RightToLeftLayout = !_en;
            _langBtn.Text = _en ? "FA" : "EN";

            Text = IsFullOffline
                ? Tr("نصب " + AppName + " — نسخه کامل آفلاین v" + AppVersion, "Install " + AppName + " — Full Offline v" + AppVersion)
                : Tr("نصب " + AppName + " — نسخه استاندارد v" + AppVersion, "Install " + AppName + " — Standard v" + AppVersion);
            _hdrTitle.Text = IsFullOffline
                ? Tr("نصب " + AppName + " (کامل آفلاین)", "Install " + AppName + " (Full Offline)")
                : Tr("نصب " + AppName, "Install " + AppName);
            _hdrSub.Text = IsFullOffline
                ? Tr("شامل تمام پیش‌نیازها داخل فایل نصبی (بدون نیاز به اینترنت) — v" + AppVersion, "All prerequisites bundled inside (no internet needed) — v" + AppVersion)
                : Tr(AppSubFa + " — v" + AppVersion, AppSubEn + " — v" + AppVersion);

            _pathLbl.Text = Tr("مسیر نصب برنامه:", "Installation Folder:");
            _browseBtn.Text = Tr("انتخاب...", "Browse...");
            _chkDesktop.Text = Tr("ساخت میانبر روی دسکتاپ (Midnight Launcher)", "Create Desktop shortcut (Midnight Launcher)");
            _chkStartMenu.Text = Tr("افزودن به منوی استارت ویندوز", "Add to Windows Start Menu");
            _chkAutoStart.Text = Tr("اجرای خودکار همراه با روشن شدن ویندوز", "Start automatically with Windows");
            _chkLaunchNow.Text = Tr("اجرای Midnight Launcher بلافاصله پس از پایان نصب", "Launch Midnight Launcher when setup finishes");

            _prereqLbl.Text = IsFullOffline
                ? Tr("پیش‌نیازهای کامل آفلاین (همگی داخل همین فایل نصبی هستند):", "Full Offline Prerequisites (all bundled inside):")
                : Tr("پیش‌نیازها و ابزارهای تکمیلی (تشخیص خودکار + دانلود رسمی یا پوشه‌ی prereqs):", "Prerequisites & Extras (auto-detect + official download or prereqs\\):");

            _chkRtss.Text = _hasRtss
                ? Tr("✅ RTSS 7.3.7 قبلاً نصب است (پیکربندی فقط عدد FPS)", "✅ RTSS 7.3.7 is installed (auto-configures FPS number)")
                : (IsFullOffline
                    ? Tr("RTSS 7.3.7 — الزامی برای FPS واقعی (آفلاین داخل نصاب)", "RTSS 7.3.7 — Required for real FPS (bundled offline)")
                    : Tr("RTSS 7.3.7 — الزامی برای FPS واقعی (دانلود رسمی با SHA256)", "RTSS 7.3.7 — Required for real FPS (verified download)"));

            _chkVc.Text = _hasVc
                ? Tr("✅ Microsoft VC++ 2015–2022 x64 قبلاً نصب است", "✅ Microsoft VC++ 2015–2022 x64 is installed")
                : (IsFullOffline
                    ? Tr("Microsoft VC++ 2015–2022 x64 (آفلاین داخل نصاب)", "Microsoft VC++ 2015–2022 x64 (bundled offline)")
                    : Tr("Microsoft VC++ 2015–2022 x64 (پیشنهادی — دانلود رسمی)", "Microsoft VC++ 2015–2022 x64 (recommended)"));

            _chkVigem.Text = _hasVigem
                ? Tr("✅ درایور ViGEmBus قبلاً نصب است (شبیه‌ساز کنترلر)", "✅ ViGEmBus Driver is installed (controller emulation)")
                : (IsFullOffline
                    ? Tr("درایور ViGEmBus v1.22.0 برای دسته PS4/Xbox (آفلاین داخل نصاب)", "ViGEmBus v1.22.0 Driver for PS4/Xbox (bundled offline)")
                    : Tr("درایور ViGEmBus v1.22.0 برای دسته PS4/Xbox (اختیاری)", "ViGEmBus v1.22.0 Driver for PS4/Xbox (optional)"));

            _chkDs4.Text = (_hasDs4 && _hasDotNet8)
                ? Tr("✅ DS4Windows و .NET 8 قبلاً نصب هستند", "✅ DS4Windows & .NET 8 are installed")
                : (_hasDs4
                    ? Tr("تکمیل پیش‌نیاز .NET 8 Desktop Runtime برای DS4Windows", "Install .NET 8 Desktop Runtime for DS4Windows")
                    : (IsFullOffline
                        ? Tr("DS4Windows v3.9.9 + .NET 8 Desktop Runtime (آفلاین داخل نصاب)", "DS4Windows v3.9.9 + .NET 8 Desktop Runtime (bundled offline)")
                        : Tr("DS4Windows v3.9.9 + .NET 8 Desktop Runtime (اختیاری)", "DS4Windows v3.9.9 + .NET 8 Desktop Runtime (optional)")));

            _chkPm.Text = Tr("✅ Intel PresentMon 2.6.1 (داخلی — بدون نیاز به نصب جداگانه)", "✅ Intel PresentMon 2.6.1 (built-in — no separate install)");
            _browserLbl.Text = _hasBrowser
                ? Tr("✅ مرورگر Microsoft Edge / Chrome یافت شد (آماده برای رابط کاربری اختصاصی).", "✅ Microsoft Edge / Chrome detected (ready for app window).")
                : Tr("⚠️ مرورگر Edge یا Chrome پیدا نشد! برای بهترین ظاهر، Microsoft Edge یا Chrome را نصب کنید.", "⚠️ Edge / Chrome not found! Install Microsoft Edge or Chrome for best UI.");
            _footNote.Text = Tr("نیاز به نصب Python نیست (۱۰۰٪ مستقل). تمام بازی‌ها و تنظیمات قبلی حفظ می‌شوند.", "No Python required (100% standalone). Existing games & settings are preserved.");

            if (!_finished)
            {
                _installBtn.Text = Tr("نصب برنامه", "Install");
                _statusLbl.Text = Tr("آماده برای نصب Midnight Launcher نسخه " + AppVersion, "Ready to install Midnight Launcher v" + AppVersion);
            }
            else
            {
                _installBtn.Text = _chkLaunchNow.Checked ? Tr("پایان و اجرا", "Finish & Launch") : Tr("پایان", "Finish");
            }
            _cancelBtn.Text = Tr("انصراف", "Cancel");
        }

        private CheckBox MakeCheck(int y, bool chk, bool enabled)
        {
            return new CheckBox { Checked = chk, Enabled = enabled, Location = new Point(18, y), Size = new Size(540, 24), ForeColor = Color.White, Cursor = enabled ? Cursors.Hand : Cursors.Default };
        }

        private static string FindBrowserPath()
        {
            string[] candidates =
            {
                @"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                @"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                @"C:\Program Files\Google\Chrome\Application\chrome.exe",
                @"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
            };
            foreach (string c in candidates) if (File.Exists(c)) return c;
            return null;
        }

        private static bool IsVcRedistInstalled()
        {
            string[] keys =
            {
                @"SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64",
                @"SOFTWARE\WOW6432Node\Microsoft\VisualStudio\14.0\VC\Runtimes\x64"
            };
            foreach (string k in keys)
            {
                try
                {
                    using (var rk = Registry.LocalMachine.OpenSubKey(k))
                    {
                        if (rk != null)
                        {
                            object val = rk.GetValue("Installed");
                            if (val != null && Convert.ToInt32(val) == 1) return true;
                        }
                    }
                }
                catch { }
            }
            return false;
        }

        private static bool IsDs4WindowsInstalled()
        {
            string la = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "DS4Windows", "DS4Windows.exe");
            return File.Exists(la)
                || File.Exists(@"C:\Program Files\DS4Windows\DS4Windows.exe")
                || File.Exists(@"C:\Program Files (x86)\DS4Windows\DS4Windows.exe");
        }

        private static bool IsDotNet8DesktopInstalled()
        {
            string dir = @"C:\Program Files\dotnet\shared\Microsoft.WindowsDesktop.App";
            if (!Directory.Exists(dir)) return false;
            try
            {
                foreach (string sub in Directory.GetDirectories(dir))
                    if (Path.GetFileName(sub).StartsWith("8.")) return true;
            }
            catch { }
            return false;
        }

        private void OnInstall(object s, EventArgs e)
        {
            if (_finished)
            {
                if (_chkLaunchNow.Checked)
                {
                    string exe = Path.Combine(_installedDir, ExeName);
                    if (File.Exists(exe)) try { Process.Start(new ProcessStartInfo(exe) { WorkingDirectory = _installedDir, UseShellExecute = true, Verb = "runas" }); } catch { }
                }
                Close();
                return;
            }
            _installedDir = (_pathBox.Text ?? "").Trim();
            if (string.IsNullOrEmpty(_installedDir)) return;
            _installBtn.Enabled = _browseBtn.Enabled = _pathBox.Enabled = _langBtn.Enabled = false;
            _chkDesktop.Enabled = _chkStartMenu.Enabled = _chkAutoStart.Enabled = _chkVc.Enabled = _chkVigem.Enabled = _chkDs4.Enabled = false;
            _progress.Visible = true;
            bool d = _chkDesktop.Checked, sm = _chkStartMenu.Checked, au = _chkAutoStart.Checked;
            bool doVc = _chkVc.Checked, doVigem = _chkVigem.Checked, doDs4 = _chkDs4.Checked;
            ThreadPool.QueueUserWorkItem(_ => DoInstall(_installedDir, d, sm, au, doVc, doVigem, doDs4));
        }

        private void SetP(int pct, string fa, string en)
        {
            if (IsDisposed) return;
            BeginInvoke((Action)(() => { _progress.Value = Math.Max(0, Math.Min(100, pct)); _statusLbl.Text = Tr(fa, en); }));
        }

        private static string ComputeSha256(string filePath)
        {
            using (var sha = SHA256.Create())
            using (var fs = File.OpenRead(filePath))
            {
                byte[] hash = sha.ComputeHash(fs);
                return BitConverter.ToString(hash).Replace("-", "").ToLowerInvariant();
            }
        }

        private static bool ExtractEmbeddedResource(string resourceName, string destPath)
        {
            try
            {
                using (var rs = Assembly.GetExecutingAssembly().GetManifestResourceStream(resourceName))
                {
                    if (rs == null) return false;
                    using (var fs = File.Create(destPath)) rs.CopyTo(fs);
                    return File.Exists(destPath) && new FileInfo(destPath).Length > 0;
                }
            }
            catch { return false; }
        }

        private static string FindLocalFile(string setupDir, string[] patterns)
        {
            foreach (string d in new[] { setupDir, Path.Combine(setupDir, "prereqs") })
            {
                if (!Directory.Exists(d)) continue;
                foreach (string pat in patterns)
                {
                    try { string[] hits = Directory.GetFiles(d, pat); if (hits.Length > 0) return hits[0]; } catch { }
                }
            }
            return null;
        }

        private static bool DownloadFileCurl(string url, string destPath, int maxSec = 180)
        {
            try
            {
                var psi = new ProcessStartInfo
                {
                    FileName = "curl.exe",
                    Arguments = "-L -sS -f --connect-timeout 12 --max-time " + maxSec + " -g -o \"" + destPath + "\" \"" + url + "\"",
                    UseShellExecute = false,
                    CreateNoWindow = true
                };
                using (var p = Process.Start(psi)) if (p != null) p.WaitForExit((maxSec + 10) * 1000);
                return File.Exists(destPath) && new FileInfo(destPath).Length > 100000;
            }
            catch { return false; }
        }

        private static void RunInstallerWait(string exePath, string args, bool silentWindow = true)
        {
            var psi = new ProcessStartInfo(exePath, args)
            {
                WorkingDirectory = Path.GetDirectoryName(exePath),
                UseShellExecute = !silentWindow,
                CreateNoWindow = silentWindow,
                WindowStyle = silentWindow ? ProcessWindowStyle.Hidden : ProcessWindowStyle.Normal
            };
            using (var p = Process.Start(psi)) if (p != null) p.WaitForExit(300000);
        }

        private void ConfigureRtssProfile()
        {
            try
            {
                if (!File.Exists(RtssGlobalProfile)) return;
                string[] lines = File.ReadAllLines(RtssGlobalProfile);
                var updates = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
                {
                    { "EnableOSD", "1" }, { "EnableStat", "0" }, { "PositionX", "1" }, { "PositionY", "1" },
                    { "ZoomRatio", "1" }, { "BaseColor", "005EC522" }, { "EnableBgnd", "1" }, { "EnableFill", "0" }
                };
                for (int i = 0; i < lines.Length; i++)
                {
                    string ln = lines[i];
                    int eq = ln.IndexOf('=');
                    if (eq > 0 && !ln.TrimStart().StartsWith("["))
                    {
                        string k = ln.Substring(0, eq).Trim();
                        string v;
                        if (updates.TryGetValue(k, out v)) lines[i] = k + "=" + v;
                    }
                }
                File.WriteAllLines(RtssGlobalProfile, lines);
            }
            catch { }
        }

        private void InstallVcRedistIfNeeded(string setupDir, string tmpDir)
        {
            if (IsVcRedistInstalled()) return;
            string exe = Path.Combine(tmpDir, "vc_redist.x64.exe");
            bool ready = ExtractEmbeddedResource("prereq_vcredist.exe", exe);
            if (!ready)
            {
                string local = FindLocalFile(setupDir, new[] { "vc_redist.x64*.exe", "VC_redist.x64*.exe" });
                if (local != null) { exe = local; ready = true; }
            }
            if (!ready)
            {
                SetP(62, "در حال دریافت Microsoft VC++ 2015–2022 x64...", "Downloading Microsoft VC++ 2015–2022 x64...");
                if (DownloadFileCurl(VcUrl, exe, 180)) ready = true;
            }
            if (ready && File.Exists(exe))
            {
                SetP(66, "در حال نصب Microsoft VC++ 2015–2022 x64...", "Installing Microsoft VC++ 2015–2022 x64...");
                try { RunInstallerWait(exe, "/install /quiet /norestart", true); } catch { }
            }
        }

        private void InstallVigemIfNeeded(string setupDir, string tmpDir)
        {
            if (Directory.Exists(VigemDir)) return;
            string exe = Path.Combine(tmpDir, "ViGEmBus_Setup.exe");
            bool ready = ExtractEmbeddedResource("prereq_vigembus.exe", exe);
            if (!ready)
            {
                string local = FindLocalFile(setupDir, new[] { "ViGEmBus*.exe" });
                if (local != null) { exe = local; ready = true; }
            }
            if (!ready)
            {
                SetP(70, "در حال دریافت درایور ViGEmBus v1.22.0...", "Downloading ViGEmBus v1.22.0...");
                if (DownloadFileCurl(VigemUrl, exe, 120) && ComputeSha256(exe) == VigemSha256) ready = true;
            }
            if (ready && File.Exists(exe))
            {
                SetP(73, "در حال نصب درایور ViGEmBus v1.22.0...", "Installing ViGEmBus v1.22.0...");
                try { RunInstallerWait(exe, "/qn /norestart", true); } catch { }
            }
        }

        private void InstallDs4AndDotNetIfNeeded(string setupDir, string tmpDir)
        {
            if (!IsDotNet8DesktopInstalled())
            {
                string dnExe = Path.Combine(tmpDir, "windowsdesktop-runtime-8-win-x64.exe");
                bool dnReady = ExtractEmbeddedResource("prereq_dotnet8.exe", dnExe);
                if (!dnReady)
                {
                    string localDn = FindLocalFile(setupDir, new[] { "windowsdesktop-runtime-8*.exe" });
                    if (localDn != null) { dnExe = localDn; dnReady = true; }
                }
                if (!dnReady)
                {
                    SetP(76, "در حال دریافت .NET 8 Desktop Runtime...", "Downloading .NET 8 Desktop Runtime...");
                    if (DownloadFileCurl(DotNet8Url, dnExe, 180)) dnReady = true;
                }
                if (dnReady && File.Exists(dnExe))
                {
                    SetP(79, "در حال نصب .NET 8 Desktop Runtime...", "Installing .NET 8 Desktop Runtime...");
                    try { RunInstallerWait(dnExe, "/install /quiet /norestart", true); } catch { }
                }
            }

            if (!IsDs4WindowsInstalled())
            {
                string ds4Zip = Path.Combine(tmpDir, "DS4Windows.zip");
                bool ds4Ready = ExtractEmbeddedResource("prereq_ds4windows.zip", ds4Zip);
                if (!ds4Ready)
                {
                    string localZip = FindLocalFile(setupDir, new[] { "DS4Windows*.zip" });
                    if (localZip != null) { ds4Zip = localZip; ds4Ready = true; }
                }
                if (!ds4Ready)
                {
                    SetP(81, "در حال دریافت DS4Windows v3.9.9...", "Downloading DS4Windows v3.9.9...");
                    if (DownloadFileCurl(Ds4Url, ds4Zip, 120) && ComputeSha256(ds4Zip) == Ds4Sha256) ds4Ready = true;
                }
                if (ds4Ready && File.Exists(ds4Zip))
                {
                    SetP(83, "در حال نصب DS4Windows v3.9.9...", "Installing DS4Windows v3.9.9...");
                    try
                    {
                        string la = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                        using (var za = ZipFile.OpenRead(ds4Zip))
                        {
                            foreach (var en in za.Entries)
                            {
                                if (string.IsNullOrEmpty(en.Name)) continue;
                                string dest = Path.Combine(la, en.FullName.Replace('/', '\\'));
                                Directory.CreateDirectory(Path.GetDirectoryName(dest));
                                en.ExtractToFile(dest, true);
                            }
                        }
                    }
                    catch { }
                }
            }
        }

        private void InstallRtssIfNeeded(string setupDir, string tmpDir)
        {
            if (File.Exists(RtssExePath))
            {
                SetP(89, "پیکربندی پروفایل RTSS برای نمایش فقط عدد FPS...", "Configuring RTSS profile for FPS number only...");
                ConfigureRtssProfile();
                return;
            }
            string exe = Path.Combine(tmpDir, "RTSSSetup737.exe");
            string zip = Path.Combine(tmpDir, "RTSSSetup737.zip");
            try
            {
                bool ready = ExtractEmbeddedResource("prereq_rtss.exe", exe);
                if (!ready)
                {
                    string localExe = FindLocalFile(setupDir, new[] { "RTSSSetup*.exe" });
                    if (localExe != null) { exe = localExe; ready = true; }
                }
                if (!ready)
                {
                    string localZip = FindLocalFile(setupDir, new[] { "*RTSSSetup*.zip" });
                    if (localZip != null && ComputeSha256(localZip) == RtssZipSha256) File.Copy(localZip, zip, true);
                }
                if (!ready && !File.Exists(zip))
                {
                    SetP(85, "در حال دریافت رسمی RTSS 7.3.7 (تایید امنیتی SHA256)...", "Downloading official RTSS 7.3.7 (SHA256 verified)...");
                    DownloadFileCurl(RtssUrl, zip, 120);
                }
                if (!ready && File.Exists(zip) && ComputeSha256(zip) == RtssZipSha256)
                {
                    string exDir = Path.Combine(tmpDir, "rtss_unpacked");
                    Directory.CreateDirectory(exDir);
                    ZipFile.ExtractToDirectory(zip, exDir);
                    string[] exes = Directory.GetFiles(exDir, "*.exe");
                    if (exes.Length > 0) { exe = exes[0]; ready = true; }
                }
                if (ready && File.Exists(exe))
                {
                    SetP(88, "در حال نصب و پیکربندی RTSS 7.3.7...", "Installing & configuring RTSS 7.3.7...");
                    RunInstallerWait(exe, "/S", false);
                    if (File.Exists(RtssExePath)) ConfigureRtssProfile();
                }
            }
            catch { }
        }

        private void DoInstall(string dir, bool desk, bool sm, bool auto, bool doVc, bool doVigem, bool doDs4)
        {
            string setupDir = Path.GetDirectoryName(Application.ExecutablePath) ?? "";
            string tmpDir = Path.Combine(Path.GetTempPath(), "midnight_setup_" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(tmpDir);
            try
            {
                Directory.CreateDirectory(dir);
                Directory.CreateDirectory(Path.Combine(dir, "data"));
                foreach (var n in new[] { "Midnight Launcher", "MY HUB", "myhub_server", "FpsOverlay", "FilePicker", "PresentMon", "MY GAMES", "MY SOFTWARE" })
                    foreach (var p in Process.GetProcessesByName(n)) try { p.Kill(); p.WaitForExit(1500); } catch { }

                SetP(15, "در حال استخراج فایل‌های Midnight Launcher...", "Extracting Midnight Launcher files...");
                string tmp = Path.Combine(tmpDir, "payload.zip");
                using (var rs = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
                using (var fs = File.Create(tmp)) rs.CopyTo(fs);

                using (var za = ZipFile.OpenRead(tmp))
                {
                    int idx = 0, tot = Math.Max(1, za.Entries.Count);
                    foreach (var en in za.Entries)
                    {
                        idx++;
                        if (string.IsNullOrEmpty(en.Name)) continue;
                        string dest = Path.Combine(dir, en.FullName.Replace('/', '\\'));
                        Directory.CreateDirectory(Path.GetDirectoryName(dest));
                        en.ExtractToFile(dest, true);
                        SetP(15 + (int)(idx * 42.0 / tot), "نصب: " + en.Name, "Installing: " + en.Name);
                    }
                }
                if (File.Exists(Path.Combine(dir, "myhub_server.exe")))
                    try { Directory.Delete(Path.Combine(dir, "app"), true); } catch { }
                foreach (var oldf in new[] { "MY HUB.exe", "Uninstall MY HUB.exe" })
                    try { if (File.Exists(Path.Combine(dir, oldf))) File.Delete(Path.Combine(dir, oldf)); } catch { }
                try { if (Directory.Exists(Path.Combine(dir, "backups"))) Directory.Delete(Path.Combine(dir, "backups"), true); } catch { }

                string uninst = Path.Combine(dir, UninstName);
                using (var ur = Assembly.GetExecutingAssembly().GetManifestResourceStream("uninstaller.exe"))
                using (var uf = File.Create(uninst)) ur.CopyTo(uf);

                if (doVc) InstallVcRedistIfNeeded(setupDir, tmpDir);
                if (doVigem) InstallVigemIfNeeded(setupDir, tmpDir);
                if (doDs4) InstallDs4AndDotNetIfNeeded(setupDir, tmpDir);
                InstallRtssIfNeeded(setupDir, tmpDir);

                SetP(94, "ساخت میانبرها و ثبت برنامه در ویندوز...", "Creating shortcuts & registering application...");
                string exe = Path.Combine(dir, ExeName);
                string ico = Path.Combine(dir, "ui", "my_games.ico");
                if (desk)
                {
                    try { string oldDesk = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "MY HUB.lnk"); if (File.Exists(oldDesk)) File.Delete(oldDesk); } catch { }
                    MakeLnk(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), AppName + ".lnk"), exe, dir, ico);
                }
                if (sm)
                {
                    string sf = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Midnight Launcher");
                    Directory.CreateDirectory(sf);
                    try { string oldSm = Path.Combine(sf, "MY HUB.lnk"); if (File.Exists(oldSm)) File.Delete(oldSm); } catch { }
                    MakeLnk(Path.Combine(sf, AppName + ".lnk"), exe, dir, ico);
                }
                if (auto) using (var rk = Registry.CurrentUser.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", true)) if (rk != null) { try { rk.DeleteValue("MY HUB", false); } catch { } rk.SetValue(AppName, "\"" + exe + "\" --minimized"); }

                using (var k = Registry.CurrentUser.CreateSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\" + RegKeyName))
                {
                    k.SetValue("DisplayName", AppName);
                    k.SetValue("DisplayVersion", AppVersion);
                    k.SetValue("Publisher", "Midnight Launcher");
                    k.SetValue("InstallLocation", dir);
                    k.SetValue("DisplayIcon", File.Exists(ico) ? ico : exe);
                    k.SetValue("UninstallString", "\"" + uninst + "\"");
                    k.SetValue("NoModify", 1, RegistryValueKind.DWord);
                    k.SetValue("NoRepair", 1, RegistryValueKind.DWord);
                }

                SetP(100, "✅ نصب Midnight Launcher v" + AppVersion + " با موفقیت کامل شد!", "✅ Midnight Launcher v" + AppVersion + " installed successfully!");
                BeginInvoke((Action)(() =>
                {
                    _finished = true;
                    _installBtn.Text = _chkLaunchNow.Checked ? Tr("پایان و اجرا", "Finish & Launch") : Tr("پایان", "Finish");
                    _installBtn.Enabled = true;
                    _cancelBtn.Visible = false;
                }));
            }
            catch (Exception ex)
            {
                BeginInvoke((Action)(() => { MessageBox.Show(ex.Message, AppName, MessageBoxButtons.OK, MessageBoxIcon.Error); _installBtn.Enabled = true; }));
            }
            finally
            {
                try { Directory.Delete(tmpDir, true); } catch { }
            }
        }

        private static void MakeLnk(string lnk, string tgt, string wd, string ico)
        {
            dynamic sh = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
            dynamic sc = sh.CreateShortcut(lnk);
            sc.TargetPath = tgt; sc.WorkingDirectory = wd; sc.Description = AppSubEn;
            if (File.Exists(ico)) sc.IconLocation = ico + ",0";
            sc.Save();
        }
    }
}

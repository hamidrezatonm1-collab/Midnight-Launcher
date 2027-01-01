using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
using Microsoft.Win32;

namespace MidnightHubUninstaller
{
    static class Program
    {
        [STAThread]
        static void Main()
        {
            if (MessageBox.Show("آیا مطمئن هستید که می‌خواهید Midnight Launcher را حذف کنید؟", "حذف Midnight Launcher", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2, MessageBoxOptions.RightAlign | MessageBoxOptions.RtlReading) != DialogResult.Yes)
                return;

            string dir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
            foreach (var n in new[] { "Midnight Launcher", "MY HUB", "myhub_server", "FpsOverlay", "FilePicker", "PresentMon" })
                foreach (var p in Process.GetProcessesByName(n)) try { p.Kill(); p.WaitForExit(1500); } catch { }

            try { File.Delete(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "Midnight Launcher.lnk")); } catch { }
            try { File.Delete(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "MY HUB.lnk")); } catch { }
            try { File.Delete(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Midnight Launcher", "Midnight Launcher.lnk")); } catch { }
            try { using (var rk = Registry.CurrentUser.OpenSubKey(@"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", true)) if (rk != null) { rk.DeleteValue("Midnight Launcher", false); rk.DeleteValue("MY HUB", false); } } catch { }
            try { Registry.CurrentUser.DeleteSubKeyTree(@"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\MidnightLauncher_MyHub", false); } catch { }

            bool delData = MessageBox.Show("آیا دیتابیس بازی‌ها، لانچرها، نرم‌افزارها و تصاویر هم پاک شوند؟", "پاک کردن داده‌ها", MessageBoxButtons.YesNo, MessageBoxIcon.Question, MessageBoxDefaultButton.Button2, MessageBoxOptions.RightAlign | MessageBoxOptions.RtlReading) == DialogResult.Yes;

            foreach (var f in new[] { "Midnight Launcher.exe", "MY HUB.exe", "myhub_server.exe", "FpsOverlay.exe", "FilePicker.exe", "PresentMon.exe" })
                try { File.Delete(Path.Combine(dir, f)); } catch { }
            foreach (var d in new[] { "app", "ui", "backups" })
                try { Directory.Delete(Path.Combine(dir, d), true); } catch { }
            if (delData) try { Directory.Delete(Path.Combine(dir, "data"), true); } catch { }

            Process.Start(new ProcessStartInfo("cmd.exe", "/C ping 127.0.0.1 -n 2 > nul & del /F /Q \"" + Application.ExecutablePath + "\" & rmdir \"" + dir + "\" 2>nul") { CreateNoWindow = true, UseShellExecute = false });
            MessageBox.Show("Midnight Launcher با موفقیت حذف شد.", "پایان", MessageBoxButtons.OK, MessageBoxIcon.Information, MessageBoxDefaultButton.Button1, MessageBoxOptions.RightAlign | MessageBoxOptions.RtlReading);
        }
    }
}

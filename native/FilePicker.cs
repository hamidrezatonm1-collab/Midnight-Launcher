using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;

namespace MidnightFilePicker
{
    static class Program
    {
        [DllImport("user32.dll")]
        static extern bool SetForegroundWindow(IntPtr hWnd);
        [DllImport("user32.dll")]
        static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
        [DllImport("user32.dll")]
        static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
        [DllImport("user32.dll", CharSet = CharSet.Auto)]
        static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
        [DllImport("user32.dll")]
        static extern bool IsWindowVisible(IntPtr hWnd);
        delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);

        const int SW_RESTORE = 9;

        [STAThread]
        static void Main(string[] args)
        {
            string mode = args.Length > 0 ? args[0].Trim().ToLowerInvariant() : "file";
            string title = args.Length > 1 ? args[1] : (mode == "folder" ? "انتخاب پوشه" : "انتخاب فایل");
            string filter = args.Length > 2 ? args[2] : "فایل اجرایی (*.exe;*.lnk)|*.exe;*.lnk|همه فایل‌ها (*.*)|*.*";
            string outFile = args.Length > 3 ? args[3] : "";

            bool createdNew;
            using (var mutex = new Mutex(true, "Global\\MidnightLauncher_FilePicker", out createdNew))
            {
                if (!createdNew)
                {
                    // Bring existing open picker dialog straight to the front — never open a 2nd copy!
                    FocusExistingPicker(title);
                    return;
                }

                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);

                string chosen = "";
                using (var owner = new Form
                {
                    Text = title,
                    TopMost = true,
                    StartPosition = FormStartPosition.CenterScreen,
                    FormBorderStyle = FormBorderStyle.None,
                    ShowInTaskbar = true,
                    Width = 1,
                    Height = 1,
                    Opacity = 0.01
                })
                {
                    owner.Load += (s, e) =>
                    {
                        owner.BringToFront();
                        owner.Activate();
                        SetForegroundWindow(owner.Handle);
                        owner.BeginInvoke((Action)(() =>
                        {
                            try
                            {
                                if (mode == "folder")
                                {
                                    using (var d = new FolderBrowserDialog
                                    {
                                        Description = title,
                                        ShowNewFolderButton = true
                                    })
                                    {
                                        if (d.ShowDialog(owner) == DialogResult.OK)
                                            chosen = d.SelectedPath ?? "";
                                    }
                                }
                                else
                                {
                                    using (var d = new OpenFileDialog
                                    {
                                        Title = title,
                                        Filter = filter,
                                        Multiselect = false,
                                        RestoreDirectory = true
                                    })
                                    {
                                        if (d.ShowDialog(owner) == DialogResult.OK)
                                            chosen = d.FileName ?? "";
                                    }
                                }
                            }
                            finally
                            {
                                owner.Close();
                            }
                        }));
                    };
                    Application.Run(owner);
                }

                if (!string.IsNullOrEmpty(outFile))
                {
                    try { File.WriteAllText(outFile, chosen, Encoding.UTF8); } catch { }
                }
            }
        }

        static void FocusExistingPicker(string title)
        {
            EnumWindows((hWnd, lParam) =>
            {
                if (!IsWindowVisible(hWnd)) return true;
                var sb = new StringBuilder(256);
                GetWindowText(hWnd, sb, sb.Capacity);
                string t = sb.ToString();
                if (!string.IsNullOrEmpty(t) &&
                    (t.IndexOf("Browse For Folder", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     t.IndexOf("انتخاب پوشه", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     t.IndexOf("انتخاب فایل", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     (!string.IsNullOrEmpty(title) && t.IndexOf(title, StringComparison.OrdinalIgnoreCase) >= 0)))
                {
                    ShowWindow(hWnd, SW_RESTORE);
                    SetForegroundWindow(hWnd);
                    return false;
                }
                return true;
            }, IntPtr.Zero);
        }
    }
}

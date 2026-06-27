// Phase 20.7 — Orae Aevara Windows product launcher (metadata + icon via csc).
using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;

[assembly: AssemblyTitle("Aevaran Observatory and Calendar")]
[assembly: AssemblyDescription("Aevaran Observatory and Calendar")]
[assembly: AssemblyCompany("Orae Aevara Project")]
[assembly: AssemblyProduct("Orae Aevara")]
[assembly: AssemblyCopyright("Copyright (C) 2026 Orae Aevara Project")]
[assembly: AssemblyVersion("1.0.1.0")]
[assembly: AssemblyFileVersion("1.0.1.0")]
[assembly: ComVisible(false)]

namespace OraeAevara.Launcher
{
    internal static class Program
    {
        [DllImport("user32.dll", CharSet = CharSet.Unicode)]
        private static extern int MessageBox(IntPtr hWnd, string text, string caption, uint type);

        [STAThread]
        private static int Main()
        {
            try
            {
                var dir = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
                if (string.IsNullOrEmpty(dir))
                {
                    return 1;
                }

                var python = Path.Combine(dir, "runtime", "python", "python.exe");
                var launcher = Path.Combine(dir, "launcher", "orae_aevara_launcher.py");
                if (!File.Exists(python) || !File.Exists(launcher))
                {
                    MessageBox(IntPtr.Zero,
                        "Orae Aevara runtime files are missing. Please reinstall the application.",
                        "Orae Aevara", 0x10);
                    return 1;
                }

                var psi = new ProcessStartInfo
                {
                    FileName = python,
                    Arguments = "\"" + launcher + "\" start",
                    WorkingDirectory = dir,
                    UseShellExecute = false,
                };
                using (var proc = Process.Start(psi))
                {
                    if (proc == null)
                    {
                        return 1;
                    }
                    proc.WaitForExit();
                    return proc.ExitCode;
                }
            }
            catch (Exception ex)
            {
                MessageBox(IntPtr.Zero,
                    "Could not start Orae Aevara:\n" + ex.Message,
                    "Orae Aevara", 0x10);
                return 1;
            }
        }
    }
}

// Phase 26D.1 — Orae Aevara Windows product launcher (metadata + icon via csc).
// Launches embedded Tauri binary — no Python/npm at install or runtime.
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

                var tauri = Path.Combine(dir, "tauri", "OraeAevara.exe");
                if (!File.Exists(tauri))
                {
                    MessageBox(IntPtr.Zero,
                        "Orae Aevara desktop runtime is missing (tauri\\OraeAevara.exe). "
                            + "Please reinstall the application.",
                        "Orae Aevara", 0x10);
                    return 1;
                }

                var psi = new ProcessStartInfo
                {
                    FileName = tauri,
                    WorkingDirectory = dir,
                    UseShellExecute = false,
                };
                psi.EnvironmentVariables["ORAE_PRODUCT_RUNTIME"] = "release";
                psi.EnvironmentVariables["ORAE_UI_MODE"] = "tauri";
                psi.EnvironmentVariables["ORAE_PACKAGE_ROOT"] = dir;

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


/* SPDX-License-Identifier: GPL-3.0-only */
using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;
using System.Reflection;

[assembly: AssemblyTitle("Luciole")]
[assembly: AssemblyDescription("Portable Luciole launcher")]
[assembly: AssemblyCompany("Ozzlo")]
[assembly: AssemblyProduct("Luciole")]

internal static class Launcher
{
    // All command names are fixed and resolved within App. No path supplied by
    // the user is interpolated into a command, and no elevation is requested.
    private static int Run(string app, string command, bool visible, bool wait)
    {
        var info = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"cmd.exe"),
            "/d /c " + command);
        info.WorkingDirectory = app;
        info.UseShellExecute = false;
        info.CreateNoWindow = !visible;
        using (var proc = Process.Start(info))
        {
            if (!wait) return 0;
            proc.WaitForExit();
            return proc.ExitCode;
        }
    }

    [STAThread]
    public static int Main(string[] args)
    {
        string app = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "App");
        bool checkOnly = args.Length == 1 && args[0] == "--check";
        try
        {
            if (!File.Exists(Path.Combine(app, "Luciole.cmd")) ||
                !File.Exists(Path.Combine(app, "Setup.cmd")))
                throw new IOException("Extract all files / Extrayez tous les fichiers.");
            int ready = Run(app, "Luciole.cmd --check", false, true);
            if (checkOnly) return ready;
            if (ready != 0)
            {
                var response = MessageBox.Show(
                    "First-time setup is required. Install Python 3.13 and .NET 8 first if needed. Open setup now?\n\n"
                    + "Configuration initiale requise. Installez Python 3.13 et .NET 8 si nécessaire. Ouvrir la configuration ?",
                    "Luciole", MessageBoxButtons.YesNo, MessageBoxIcon.Information);
                if (response != DialogResult.Yes) return 1;
                if (Run(app, "Setup.cmd", true, true) != 0 ||
                    Run(app, "Luciole.cmd --check", false, true) != 0)
                {
                    MessageBox.Show("Setup incomplete. See App/ReadMe.txt.\nConfiguration incomplète. Consultez App/ReadMe.txt.",
                        "Luciole", MessageBoxButtons.OK, MessageBoxIcon.Information);
                    return 1;
                }
            }
            return Run(app, "Luciole.cmd", true, false);
        }
        catch (Exception ex)
        {
            if (!checkOnly) MessageBox.Show(ex.Message, "Luciole", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}

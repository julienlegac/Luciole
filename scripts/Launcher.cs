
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

    private static void OfferDownload(string component, string instructions, string url)
    {
        if (MessageBox.Show(component+" is required. "+instructions+"\n\n"
            +"Prerequis manquant : "+component+". Ouvrir le site officiel de telechargement ? "
            +"Installez-le puis relancez Luciole.",
            "Luciole", MessageBoxButtons.YesNo, MessageBoxIcon.Information)==DialogResult.Yes)
        {
            Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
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
            if (checkOnly) return Run(app, "Luciole.cmd --check", false, true);
            bool python = Run(app, "Luciole.cmd --python-check", false, true)==0;
            bool runtime = Run(app, "Luciole.cmd --runtime-check", false, true)==0;
            if (!python || !runtime)
            {
                if (!python) OfferDownload("Python 3.13 x64 + Tkinter",
                    "Download the Windows 64-bit installer for Python 3.13, include Tcl/Tk, then reopen Luciole.",
                    "https://www.python.org/downloads/windows/");
                if (!runtime) OfferDownload(".NET 8 Runtime x64",
                    "Download .NET Runtime 8 for Windows x64 (not the SDK), then reopen Luciole.",
                    "https://dotnet.microsoft.com/en-us/download/dotnet/8.0");
                return 1;
            }
            // Only the packaged launcher checks public releases. --check is
            // offline and the newly accepted launcher skips the check once.
            if (!(args.Length==1 && args[0]=="--skip-update"))
            {
                int update = Run(app,"Luciole.cmd --update",false,true);
                if (update==10) return 0;
            }
            int ready = Run(app, "Luciole.cmd --check", false, true);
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

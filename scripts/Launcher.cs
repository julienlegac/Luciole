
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

    private static string WingetArguments(bool python)
    {
        // Fixed publisher package IDs. The package manager verifies hashes.
        // Leave agreements and standard elevation prompts to the user.
        return python
            ? "install --id Python.Python.3.15 --exact --source winget --architecture x64 --scope user --installer-type burn --no-upgrade"
            : "install --id Microsoft.DotNet.Runtime.10 --exact --source winget --architecture x64 --installer-type burn --no-upgrade";
    }

    private static void OfferInstall(bool python)
    {
        string component = python ? "Python 3.15 x64 + Tkinter" : ".NET 10 LTS Runtime x64";
        string url = python ? "https://www.python.org/downloads/windows/" :
            "https://dotnet.microsoft.com/en-us/download/dotnet/10.0";
        string winget = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "Microsoft", "WindowsApps", "winget.exe");
        if (File.Exists(winget))
        {
            DialogResult choice = MessageBox.Show(
                component+" is needed. Install it now using Windows Package Manager?\n"
                +"Yes = install with WinGet; No = official download page; Cancel = skip.\n\n"
                +component+" est necessaire. Installer maintenant avec WinGet ?\n"
                +"Oui = installer ; Non = site officiel ; Annuler = ignorer.",
                "Luciole", MessageBoxButtons.YesNoCancel, MessageBoxIcon.Information);
            if (choice==DialogResult.Cancel) return;
            if (choice==DialogResult.Yes)
            {
                try
                {
                    using (var proc = Process.Start(new ProcessStartInfo(winget,WingetArguments(python)) {
                        UseShellExecute=true, WindowStyle=ProcessWindowStyle.Normal,
                        WorkingDirectory=Environment.SystemDirectory
                    }))
                    {
                        if (proc!=null) {
                            proc.WaitForExit();
                            if (proc.ExitCode==0) return;
                        }
                    }
                }
                catch (Exception) { /* Fall back to the official website. */ }
                if (MessageBox.Show("WinGet did not complete the installation. Open the official download page?\n"
                    +"WinGet n'a pas termine l'installation. Ouvrir le site officiel ?",
                    "Luciole",MessageBoxButtons.YesNo,MessageBoxIcon.Information)!=DialogResult.Yes) return;
            }
            Process.Start(new ProcessStartInfo(url) { UseShellExecute=true });
            return;
        }
        if (MessageBox.Show(component+" is needed. WinGet is unavailable. Open the official download page?\n"
            +component+" est necessaire. WinGet indisponible. Ouvrir le site officiel ?",
            "Luciole",MessageBoxButtons.YesNo,MessageBoxIcon.Information)==DialogResult.Yes)
            Process.Start(new ProcessStartInfo(url) { UseShellExecute=true });
    }

    [STAThread]
    public static int Main(string[] args)
    {
        string app = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "App");
        bool checkOnly = args.Length == 1 && args[0] == "--check";
        try
        {
            if (!File.Exists(Path.Combine(app, "Luciole.cmd")) ||
                !File.Exists(Path.Combine(app, "Setup.cmd")) ||
                !File.Exists(Path.Combine(app, "collector", "bin", "Deucalion.exe")))
                throw new IOException("Extract all files / Extrayez tous les fichiers.");
            if (checkOnly) return Run(app, "Luciole.cmd --check", false, true);
            bool python = Run(app, "Luciole.cmd --python-check", false, true)==0;
            bool runtime = Run(app, "Luciole.cmd --runtime-check", false, true)==0;
            if (!python || !runtime)
            {
                if (!python) OfferInstall(true);
                if (!runtime) OfferInstall(false);
                // Recheck, rather than trusting an installer return code or
                // launching with missing components. The user may decline.
                python = Run(app,"Luciole.cmd --python-check",false,true)==0;
                runtime = Run(app,"Luciole.cmd --runtime-check",false,true)==0;
                if (!python || !runtime)
                {
                    MessageBox.Show("Prerequisites not ready. Finish the installation (include Tcl/Tk for Python), then reopen Luciole.\n"
                        +"Prerequis incomplets. Terminez l'installation (Tcl/Tk pour Python), puis relancez Luciole.",
                        "Luciole",MessageBoxButtons.OK,MessageBoxIcon.Information);
                    return 1;
                }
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
                    "First-time setup is required. Open setup now?\n\n"
                    + "Configuration initiale requise. Ouvrir la configuration ?",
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

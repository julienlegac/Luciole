/* SPDX-License-Identifier: GPL-3.0-only */
using System;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Net;
using System.Security.Cryptography;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Reflection;

[assembly: AssemblyTitle("Luciole")]
[assembly: AssemblyDescription("Luciole launcher and downloads")]
[assembly: AssemblyCompany("Ozzlo")]
[assembly: AssemblyProduct("Luciole")]

internal static class Launcher
{
    internal static ProcessStartInfo Command(string app, string command)
    {
        return new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, "cmd.exe"), "/d /c " + command) {
            WorkingDirectory=app, UseShellExecute=false, CreateNoWindow=true
        };
    }

    internal static int Run(string app, string command, bool wait)
    {
        using (var proc = Process.Start(Command(app, command)))
        {
            if (!wait) return 0;
            proc.WaitForExit();
            return proc.ExitCode;
        }
    }

    [STAThread]
    public static int Main(string[] args)
    {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string git = Path.Combine(root,".git");
        bool sourceCheckout = (Directory.Exists(git) || File.Exists(git)) &&
            File.Exists(Path.Combine(root,"Luciole.cmd"));
        string app = sourceCheckout ? root : Path.Combine(root, "App");
        bool checkOnly = args.Length == 1 && args[0] == "--check";
        bool preview = args.Length == 1 && args[0] == "--preview";
        try
        {
            if (!preview && (!File.Exists(Path.Combine(app, "Luciole.cmd")) ||
                !File.Exists(Path.Combine(app, "Setup.cmd")) ||
                !File.Exists(Path.Combine(app, "collector", "bin", "Deucalion.exe"))))
                throw new IOException("Extract all files / Extrayez tous les fichiers.");
            if (checkOnly) return Run(app, "Luciole.cmd --check", true);
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            using (var form = new LauncherWindow(app, args.Length==1 && args[0]=="--skip-update", preview, sourceCheckout))
                Application.Run(form);
            return 0;
        }
        catch (Exception ex)
        {
            if (!checkOnly) MessageBox.Show(ex.Message, "Luciole", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}

internal sealed class Dependency
{
    // Fixed official x64 installer URLs and SHA-256 from the Microsoft WinGet
    // manifests for Python.Python.3.15 (3.15.3) and Microsoft.DotNet.Runtime.10
    // (10.0.16). Update these together in a future release. No arbitrary URLs.
    internal static readonly Dependency Python = new Dependency(
        "Python 3.15.3 x64 + Tcl/Tk",
        "https://www.python.org/ftp/python/3.15.3/python-3.15.3-amd64.exe",
        "FE13FF24929B14629D05DF373260205465162C847E940ECD00AFE7A30B182403",
        "https://www.python.org/downloads/windows/",
        "InstallAllUsers=0 PrependPath=1 Include_tcltk=1", "--python-check");
    internal static readonly Dependency DotNet = new Dependency(
        ".NET 10.0.16 LTS x64",
        "https://download.microsoft.com/download/44e1bccb-1601-465f-9c41-cc3aedfa682f/209d5b43-ff7b-42ad-8186-27ddb217966c/dotnet-runtime-10.0.16-win-x64.exe",
        "259DA996C3C0A53E785602978964F4DED48EDA3E108CEF27B3B0C0D8D74BEFA1",
        "https://dotnet.microsoft.com/en-us/download/dotnet/10.0",
        "/norestart", "--runtime-check");

    internal readonly string Name, Url, Hash, Site, Args, Check;
    private Dependency(string name, string url, string hash, string site, string args, string check)
    { Name=name; Url=url; Hash=hash; Site=site; Args=args; Check=check; }

    internal void Download(string path, Action<long,long> progress)
    {
        const long limit = 200L*1024*1024;
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        var request = (HttpWebRequest)WebRequest.Create(Url);
        request.AllowAutoRedirect=false;
        request.UserAgent="Luciole-launcher";
        request.Timeout=30000;
        request.ReadWriteTimeout=30000;
        using (var response=(HttpWebResponse)request.GetResponse())
        {
            if (response.StatusCode!=HttpStatusCode.OK || response.ContentLength>limit)
                throw new IOException("Unexpected installer response");
            using (var source=response.GetResponseStream())
            using (var target=new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                var buffer=new byte[65536]; long done=0; int size;
                progress(0,response.ContentLength);
                var timer=Stopwatch.StartNew();
                while ((size=source.Read(buffer,0,buffer.Length))>0)
                {
                    done+=size;
                    if (done>limit) throw new IOException("Installer too large");
                    target.Write(buffer,0,size);
                    if (timer.ElapsedMilliseconds>=100) { progress(done,response.ContentLength); timer.Restart(); }
                }
                if (done==0 || (response.ContentLength>=0 && done!=response.ContentLength))
                    throw new IOException("Incomplete installer download");
                progress(done,response.ContentLength);
            }
        }
        using (var hash=SHA256.Create())
        using (var file=File.OpenRead(path))
            if (!String.Equals(BitConverter.ToString(hash.ComputeHash(file)).Replace("-",""),Hash,StringComparison.OrdinalIgnoreCase))
                throw new IOException("Installer SHA-256 mismatch");
    }
}

internal sealed class DownloadRow : Panel
{
    private readonly Label status;
    private readonly Panel fill, track;
    private const int BarWidth=454;
    internal DownloadRow(string title)
    {
        Size=new Size(504,76);
        BackColor=Color.FromArgb(31,35,46);
        var name=new Label {Text=title,ForeColor=Color.FromArgb(236,232,224),Font=new Font("Segoe UI Semibold",11),Location=new Point(16,10),Size=new Size(250,24)};
        status=new Label {Text="",ForeColor=Color.FromArgb(160,168,184),Font=new Font("Segoe UI",9),Location=new Point(16,37),Size=new Size(472,20),AutoEllipsis=true};
        track=new Panel {Location=new Point(16,61),Size=new Size(BarWidth,4),BackColor=Color.FromArgb(53,61,75)};
        fill=new Panel {BackColor=Color.FromArgb(229,190,115),Size=new Size(0,4)};
        track.Controls.Add(fill); Controls.AddRange(new Control[]{name,status,track});
    }
    internal void Set(string message, int percent, bool complete=false, bool error=false)
    {
        status.Text=message;
        status.ForeColor= error ? Color.FromArgb(239,145,145) : complete ? Color.FromArgb(125,215,169) : Color.FromArgb(186,193,206);
        fill.BackColor=status.ForeColor==Color.FromArgb(186,193,206) ? Color.FromArgb(229,190,115) : status.ForeColor;
        fill.Width=complete ? BarWidth : percent<0 ? 0 : (int)(BarWidth*Math.Min(100,percent)/100.0);
    }
}

internal sealed class LauncherWindow : Form
{
    private readonly string app, version;
    private readonly bool skipUpdate, preview, fr, sourceCheckout;
    private readonly DownloadRow python, runtime, update, setup;
    private readonly Label summary, hint;
    private readonly Button action, close;
    private bool busy, ready, handoff;
    private bool updateWarning, deferredUpdate;
    private string T(string en,string french) {return fr?french:en;}

    internal LauncherWindow(string app, bool skipUpdate, bool preview, bool sourceCheckout=false)
    {
        this.app=app; this.skipUpdate=skipUpdate; this.preview=preview; this.sourceCheckout=sourceCheckout;
        fr=CultureInfo.CurrentUICulture.TwoLetterISOLanguageName=="fr";
        version=File.Exists(Path.Combine(app,"VERSION")) ? File.ReadAllText(Path.Combine(app,"VERSION")).Trim() : "Preview";
        Text="Luciole  |  Launcher";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Font=new Font("Segoe UI",10);
        AutoScaleMode=AutoScaleMode.Font;
        StartPosition=FormStartPosition.CenterScreen;
        FormBorderStyle=FormBorderStyle.FixedDialog; MaximizeBox=false;
        ClientSize=new Size(550,530);
        BackColor=Color.FromArgb(18,21,29); ForeColor=Color.FromArgb(229,232,240);
        var logo=new PictureBox {Image=Icon.ToBitmap(),SizeMode=PictureBoxSizeMode.Zoom,Location=new Point(24,22),Size=new Size(42,42)};
        var title=new Label {Text="LUCIOLE",Font=new Font("Segoe UI Semibold",20),Location=new Point(76,15),Size=new Size(240,41),ForeColor=Color.FromArgb(229,190,115)};
        var badge=new Label {Text="v"+version,TextAlign=ContentAlignment.MiddleRight,Location=new Point(360,25),Size=new Size(162,26),ForeColor=Color.FromArgb(160,168,184)};
        summary=new Label {Text=T("Preparing your application","Préparation de votre application"),Location=new Point(24,73),Size=new Size(504,24),Font=new Font("Segoe UI",10)};
        python=new DownloadRow("Python"); runtime=new DownloadRow(".NET Runtime");
        update=new DownloadRow(T("Luciole updates","Mises à jour de Luciole"));
        setup=new DownloadRow(T("Game data & setup","Données du jeu et configuration"));
        var rows=new[]{python,runtime,update,setup};
        for(int i=0;i<rows.Length;i++) {rows[i].Location=new Point(24,106+i*84); rows[i].Set(T("Waiting","En attente"),0); Controls.Add(rows[i]);}
        hint=new Label {Text=T("Downloads are verified before installation.","Les téléchargements sont vérifiés avant installation."),Location=new Point(24,445),Size=new Size(504,26),ForeColor=Color.FromArgb(160,168,184),Font=new Font("Segoe UI",9),AutoEllipsis=true};
        action=new Button {Text=T("Checking…","Vérification…"),Location=new Point(333,480),Size=new Size(195,34),FlatStyle=FlatStyle.Flat,Enabled=false,BackColor=Color.FromArgb(229,190,115),ForeColor=Color.FromArgb(23,24,30)};
        action.FlatAppearance.BorderSize=0;
        close=new Button {Text=T("Close","Quitter"),Location=new Point(24,480),Size=new Size(100,34),FlatStyle=FlatStyle.Flat,BackColor=Color.FromArgb(31,35,46),ForeColor=ForeColor};
        close.FlatAppearance.BorderColor=Color.FromArgb(53,61,75);
        Controls.AddRange(new Control[]{logo,title,badge,summary,hint,action,close});
        action.Click+=(s,e)=> {if (preview) return; if (ready) StartLuciole(); else BeginChecks();};
        close.Click+=(s,e)=>Close();
        FormClosing+=(s,e)=>{if(busy && !handoff) e.Cancel=true;};
        Shown+=(s,e)=> {
            if (preview) {
                python.Set(T("Compatible • installed","Compatible • installé"),100,true);
                runtime.Set(T("Compatible • installed","Compatible • installé"),100,true);
                update.Set(T("Downloading vNext • 4.2 / 8.0 MB (53%)","Téléchargement vNext • 4,2 / 8,0 Mo (53 %)"),53);
                setup.Set(T("Waiting","En attente"),0);
                summary.Text=T("Preview — no downloads or installation","Aperçu — aucun téléchargement ni installation");
            } else BeginChecks();
        };
    }
    private void UI(Action task) {if (InvokeRequired) Invoke(task); else task();}
    private void Set(DownloadRow row,string en,string french,int pct=-1,bool complete=false,bool error=false)
    {UI(()=>row.Set(T(en,french),pct,complete,error));}
    private void Progress(DownloadRow row,long done,long total)
    {
        int pct=total>0 ? (int)Math.Min(100,100.0*done/total) : -1;
        string unit=T("MB","Mo");
        string size=(done/1048576.0).ToString("0.0") + (total>0?" / "+(total/1048576.0).ToString("0.0"):"")+" "+unit;
        string detail= size+(pct>=0?"  ("+pct+"%)":"");
        Set(row,"Downloading • "+detail,"Téléchargement • "+detail,pct);
    }
    private DialogResult Ask(string en,string french,MessageBoxButtons buttons=MessageBoxButtons.YesNo)
    {
        DialogResult result=DialogResult.No;
        UI(()=>result=MessageBox.Show(this,T(en,french),"Luciole",buttons,MessageBoxIcon.Information));
        return result;
    }

    private bool CheckDependency(Dependency dep, DownloadRow row)
    {
        Set(row,"Detecting installed version…","Détection de la version installée…");
        if (Launcher.Run(app,"Luciole.cmd "+dep.Check,true)==0)
        {Set(row,"Compatible version installed","Version compatible installée",100,true);return true;}
        Set(row,"Installation required","Installation nécessaire",0);
        DialogResult choice=Ask(
            dep.Name+" is required. Download the official installer and open it?\nYes: download and install; No: official website; Cancel: skip.",
            dep.Name+" est nécessaire. Télécharger et ouvrir l'installateur officiel ?\nOui : télécharger et installer ; Non : site officiel ; Annuler : ignorer.",
            MessageBoxButtons.YesNoCancel);
        if(choice==DialogResult.Yes)
        {
            string path=Path.Combine(Path.GetTempPath(),"Luciole-"+Guid.NewGuid().ToString("N")+".exe");
            try
            {
                dep.Download(path,(done,total)=>Progress(row,done,total));
                Set(row,"Verified • waiting for installer","Vérifié • installation en cours",100);
                // Keep the publisher's ordinary UI and normal elevation/consent.
                using(var proc=Process.Start(new ProcessStartInfo(path,dep.Args){UseShellExecute=true,WindowStyle=ProcessWindowStyle.Normal}))
                {if(proc!=null)proc.WaitForExit();}
            }
            catch(Exception)
            {
                Set(row,"Download or installation failed","Échec du téléchargement ou de l'installation",0,false,true);
                if(Ask("Open the official download page?","Ouvrir la page officielle de téléchargement ?")==DialogResult.Yes)
                    Process.Start(new ProcessStartInfo(dep.Site){UseShellExecute=true});
            }
            finally {try {if(File.Exists(path))File.Delete(path);} catch(IOException){} catch(UnauthorizedAccessException){}}
        }
        else if(choice==DialogResult.No) Process.Start(new ProcessStartInfo(dep.Site){UseShellExecute=true});
        // Always recheck the actual Python/collector, not the installer exit code.
        if(Launcher.Run(app,"Luciole.cmd "+dep.Check,true)==0)
        {Set(row,"Compatible version installed","Version compatible installée",100,true);return true;}
        Set(row,"Not ready • finish installation, then retry","Non prêt • terminer l'installation puis réessayer",0,false,true);
        return false;
    }

    private int RunProgress(string command,Action<string,StreamWriter> onLine,string initialInput=null)
    {
        var info=Launcher.Command(app,command);
        info.RedirectStandardOutput=true; info.RedirectStandardError=true; info.RedirectStandardInput=true;
        using (var proc=Process.Start(info))
        {
            // Drain stderr concurrently to avoid blocking a child with lots of output.
            Task<string> errors=proc.StandardError.ReadToEndAsync();
            if(initialInput!=null) {proc.StandardInput.WriteLine(initialInput); proc.StandardInput.Flush(); proc.StandardInput.Close();}
            string line;
            while((line=proc.StandardOutput.ReadLine())!=null) onLine(line,proc.StandardInput);
            proc.WaitForExit(); errors.GetAwaiter().GetResult();
            return proc.ExitCode;
        }
    }

    private bool CheckUpdates()
    {
        if(sourceCheckout)
        {Set(update,"Development checkout • local version","Version de développement • locale",100,true);return false;}
        if(skipUpdate)
        {Set(update,"New version selected","Nouvelle version sélectionnée",100,true);return false;}
        updateWarning=false; deferredUpdate=false;
        Set(update,"Checking GitHub…","Recherche sur GitHub…");
        int rc=RunProgress("Luciole.cmd --update-launcher",(line,input)=>{
            string[] p=line.Split('|');
            if(p.Length==3 && p[0]=="PROGRESS")
            {
                long n,total;
                if(long.TryParse(p[1],out n)&&long.TryParse(p[2],out total)&&n>=0)Progress(update,n,total);
            }
            else if(p.Length>=2 && p[0]=="STATUS")
            {
                switch(p[1])
                {
                    case "checking": Set(update,"Checking GitHub…","Recherche sur GitHub…");break;
                    case "download": Set(update,"Downloading release…","Téléchargement de la version…");break;
                    case "verify": Set(update,"Verifying SHA-256 and archive…","Vérification SHA-256 et archive…",100);break;
                    case "stage": Set(update,"Extracting verified version…","Extraction de la version vérifiée…",100);break;
                    case "current": Set(update,"Up to date","À jour",100,true);break;
                    case "selected": Set(update,"Starting previously accepted update…","Lancement de la mise à jour acceptée…",100,true);break;
                    case "offline": updateWarning=true; Set(update,"Update unavailable • local version retained","Mise à jour indisponible • version locale conservée",0,false,true);break;
                    case "later": deferredUpdate=true; Set(update,"Downloaded • installation deferred","Téléchargée • installation reportée",100);break;
                }
            }
            else if(p.Length==2 && p[0]=="PROMPT")
            {
                Set(update,"Verified • Luciole "+p[1]+" available","Vérifiée • Luciole "+p[1]+" disponible",100,true);
                var accepted=Ask("Luciole "+p[1]+" is verified. Start the new version? Your existing files and history stay intact.",
                    "Luciole "+p[1]+" est vérifiée. Lancer la nouvelle version ? Vos fichiers et votre historique sont conservés.");
                input.WriteLine(accepted==DialogResult.Yes?"yes":"no");input.Flush();
            }
        });
        if(rc==10) return true;
        if(rc!=0){updateWarning=true;Set(update,"Update failed • local version retained","Échec de la mise à jour • version locale conservée",0,false,true);}
        else if(!updateWarning&&!deferredUpdate)Set(update,"Up to date","À jour",100,true);
        return false;
    }

    private bool CheckSetup()
    {
        Set(setup,"Checking local files…","Vérification des fichiers locaux…");
        if(Launcher.Run(app,"Luciole.cmd --check",true)==0)
        {Set(setup,"Ready","Prêt",100,true);return true;}
        Set(setup,"Initial setup required","Configuration initiale nécessaire",0);
        if(Ask("Download the public game catalogues and official Deucalion 1.5.1 DLL? Square Enix prohibits third-party tools; account penalties are possible. Personal use only.",
                "Télécharger les catalogues publics du jeu et la DLL officielle Deucalion 1.5.1 ? Square Enix interdit les outils tiers ; des sanctions sont possibles. Usage personnel uniquement.")!=DialogResult.Yes)
            return false;
        int rc=RunProgress("Setup.cmd --launcher",(line,input)=>{
            if(line.StartsWith("Reading ")) Set(setup,"Downloading "+line.Substring(8),"Téléchargement "+line.Substring(8));
            else if(line.StartsWith("Downloading Deucalion"))Set(setup,"Downloading and verifying Deucalion…","Téléchargement et vérification de Deucalion…");
            else if(line.StartsWith("Preparing game catalogs"))Set(setup,"Preparing catalogues…","Préparation des catalogues…");
        },"yes");
        bool valid=rc==0 && Launcher.Run(app,"Luciole.cmd --check",true)==0;
        Set(setup,valid?"Ready":"Setup incomplete • retry",valid?"Prêt":"Configuration incomplète • réessayer",valid?100:0,valid,!valid);
        return valid;
    }

    private async void BeginChecks()
    {
        if(busy)return;
        busy=true;ready=false;action.Enabled=false;close.Enabled=false;
        update.Set(T("Waiting","En attente"),0);
        setup.Set(T("Waiting","En attente"),0);
        action.Text=T("Checking…","Vérification…");summary.Text=T("Preparing your application","Préparation de votre application");
        try
        {
            await Task.Run(()=>{
                bool py=CheckDependency(Dependency.Python,python);
                bool net=CheckDependency(Dependency.DotNet,runtime);
                if(!py||!net)return;
                RunProgress("Luciole.cmd --diagnose",(line,input)=>{
                    if(line.StartsWith("Python ")) Set(python,line+" • installed",line+" • installé",100,true);
                    else if(line.StartsWith(".NET ")) Set(runtime,line+" • installed",line+" • installé",100,true);
                });
                handoff=CheckUpdates();
                if(!handoff)ready=CheckSetup();
            });
            if(handoff){Close();return;}
            summary.Text=ready?T("Luciole is ready","Luciole est prête"):T("Some components need attention","Des composants nécessitent votre attention");
            hint.Text=ready?T("Your settings and history are preserved.","Vos réglages et votre historique sont conservés."):T("Finish installation or retry the checks.","Terminez l'installation ou relancez les vérifications.");
        }
        catch(Exception ex)
        {
            summary.Text=T("Preparation failed","Échec de la préparation");
            hint.Text=ex.Message;
        }
        finally
        {
            busy=false;if(!handoff) action.Text=ready?T("Launch Luciole","Lancer Luciole"):T("Retry checks","Réessayer");
            if(!handoff){action.Enabled=true;close.Enabled=true;}
        }
    }
    private void StartLuciole()
    {
        try {Launcher.Run(app,"Luciole.cmd",false);Close();}
        catch(Exception ex){hint.Text=ex.Message;}
    }
}

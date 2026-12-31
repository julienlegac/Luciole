/* SPDX-License-Identifier: GPL-3.0-only */
using System;
using System.Diagnostics;
using System.Diagnostics.Eventing.Reader;
using Microsoft.Win32;
using System.Xml;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Net;
using System.Security.Cryptography;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Reflection;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;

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

// Diagnostic only. No elevation, security configuration changes or game file access.
internal enum CfaMode { Unknown, Disabled, FolderBlocking, NonBlocking }
internal enum CfaEvidence { Unknown, None, Confirmed }
internal sealed class DefenderFinding
{
    internal readonly CfaMode Mode;
    internal readonly CfaEvidence Evidence;
    internal readonly DateTime? LastBlock;
    internal DefenderFinding(CfaMode mode,CfaEvidence evidence,DateTime? lastBlock=null)
    { Mode=mode; Evidence=evidence; LastBlock=lastBlock; }
    internal bool ShouldWarn { get {
        return Mode==CfaMode.FolderBlocking ||
            (Mode==CfaMode.Unknown && Evidence==CfaEvidence.Confirmed);
    }}
    internal string Status(bool fr)
    {
        if(Mode==CfaMode.Disabled)
            return fr?"L'accès contrôlé aux dossiers est désactivé.":"Controlled folder access is disabled.";
        if(Mode==CfaMode.NonBlocking)
            return fr?"Le mode détecté ne bloque pas les écritures dans les dossiers protégés.":"The detected mode does not block writes to protected folders.";
        string mode=Mode==CfaMode.FolderBlocking
            ?(fr?"L'accès contrôlé aux dossiers est actif.":"Controlled folder access is enabled.")
            :(fr?"Impossible de vérifier le réglage de l'accès contrôlé aux dossiers.":"Could not verify the current controlled folder access setting.");
        if(Evidence==CfaEvidence.Confirmed) {
            string when=LastBlock.HasValue?" ("+LastBlock.Value.ToString("g",CultureInfo.GetCultureInfo(fr?"fr-FR":"en-US"))+")":"";
            return mode+"\n\n"+(fr?"Windows Defender a bloqué une écriture du client FFXIV (pas une écriture de Luciole) dans les dossiers de sauvegarde":"Windows Defender blocked a write by the FFXIV client (not a write by Luciole) to its save folders")+when+".";
        }
        if(Evidence==CfaEvidence.None)
            return mode+"\n\n"+(fr?"Aucun blocage de sauvegarde FFXIV correspondant n'a été trouvé dans les dernières 48 heures. Cela ne garantit pas la compatibilité.":"No matching FFXIV save block was found in the last 48 hours. This does not guarantee compatibility.");
        return mode+"\n\n"+(fr?"Impossible de vérifier l'historique récent des blocages.":"Could not verify the recent block history.");
    }
}
internal static class DefenderCompatibility
{
    internal const string Documentation="https://learn.microsoft.com/en-us/defender-endpoint/controlled-folder-access-overview";
    internal const string WindowsSecurity="windowsdefender://ransomwareprotection/";
    internal const string WindowsSecurityThreatFallback="windowsdefender://threat/";
    internal const string WindowsSecurityFallback="ms-settings:windowsdefender";
    private const string LocalSettings=@"SOFTWARE\Microsoft\Windows Defender\Windows Defender Exploit Guard\Controlled Folder Access";
    private const string PolicySettings=@"SOFTWARE\Policies\Microsoft\Windows Defender\Windows Defender Exploit Guard\Controlled Folder Access";
    private const string ModeName="EnableControlledFolderAccess";
    private const string LogName="Microsoft-Windows-Windows Defender/Operational";
    // Policy precedence; missing values use Defender's default off state.
    internal static CfaMode ResolveMode(object policy,object local)
    {
        object value=policy??local??0;
        if(!(value is int))return CfaMode.Unknown;
        switch((int)value) {
            case 0:return CfaMode.Disabled;
            case 1:return CfaMode.FolderBlocking;
            case 2:case 3:case 4:return CfaMode.NonBlocking;
            default:return CfaMode.Unknown;
        }
    }
    private static object ReadValue(string path)
    {
        using(var key=Registry.LocalMachine.OpenSubKey(path,false)) {
            return key==null?null:key.GetValue(ModeName,null,RegistryValueOptions.DoNotExpandEnvironmentNames);
        }
    }
    private static CfaMode ReadMode()
    {
        try {
            object policy=ReadValue(PolicySettings);
            return ResolveMode(policy,policy==null?ReadValue(LocalSettings):null);
        } catch {return CfaMode.Unknown;}
    }
    internal static bool IsFfxivSaveBlock(string eventXml)
    {
        try {
            var doc=new XmlDocument {XmlResolver=null};
            using(var str=new StringReader(eventXml))
            using(var xml=XmlReader.Create(str,new XmlReaderSettings {DtdProcessing=DtdProcessing.Prohibit,XmlResolver=null}))
                doc.Load(xml);
            var ns=new XmlNamespaceManager(doc.NameTable);
            ns.AddNamespace("e","http://schemas.microsoft.com/win/2004/08/events/event");
            var id=doc.SelectSingleNode("/e:Event/e:System/e:EventID",ns);
            var source=doc.SelectSingleNode("/e:Event/e:EventData/e:Data[@Name='Process Name']",ns);
            var target=doc.SelectSingleNode("/e:Event/e:EventData/e:Data[@Name='Path']",ns);
            if(id==null||id.InnerText!="1123"||source==null||target==null)return false;
            string exe=source.InnerText.Replace('/','\\');
            string path=target.InnerText.Replace('/','\\').TrimEnd('\\');
            const string gameFolder=@"\My Games\FINAL FANTASY XIV - A Realm Reborn";
            bool game=exe.EndsWith(@"\ffxiv_dx11.exe",StringComparison.OrdinalIgnoreCase)||
                exe.EndsWith(@"\ffxiv.exe",StringComparison.OrdinalIgnoreCase);
            bool save=path.EndsWith(gameFolder,StringComparison.OrdinalIgnoreCase)||
                path.IndexOf(gameFolder+"\\",StringComparison.OrdinalIgnoreCase)>=0;
            return game&&save;
        } catch(XmlException) {return false;}
          catch(ArgumentException) {return false;}
    }
    internal static DefenderFinding Read()
    {
        CfaMode mode=ReadMode();
        // Ignore historical blocks once known disabled/non-blocking.
        if(mode==CfaMode.Disabled||mode==CfaMode.NonBlocking)
            return new DefenderFinding(mode,CfaEvidence.None);
        try {
            var query=new EventLogQuery(LogName,PathType.LogName,
                "*[System[(EventID=1123) and TimeCreated[timediff(@SystemTime) <= 172800000]]]")
                {ReverseDirection=true};
            using(var reader=new EventLogReader(query)) {
                // Bound read-only local scanning; do not retain event content.
                var timer=Stopwatch.StartNew();
                for(int i=0;i<256&&timer.ElapsedMilliseconds<1200;i++) {
                    using(var record=reader.ReadEvent(TimeSpan.FromMilliseconds(250))) {
                        if(record==null)return new DefenderFinding(mode,CfaEvidence.None);
                        if(IsFfxivSaveBlock(record.ToXml()))
                            return new DefenderFinding(mode,CfaEvidence.Confirmed,record.TimeCreated);
                    }
                }
            }
        } catch { /* Missing access or provider: never claim it was checked. */ }
        return new DefenderFinding(mode,CfaEvidence.Unknown);
    }
    internal static bool MayLaunch(DefenderFinding finding,Func<DefenderFinding,bool> prompt)
    {return !finding.ShouldWarn||prompt(finding);}
    internal static string Advice(bool fr)
    {
        return fr
            ?"Il s'agit d'un diagnostic de compatibilité des sauvegardes, pas d'une détection de logiciel malveillant dans Luciole. Le contrôle d'accès aux dossiers de Windows peut empêcher FFXIV d'enregistrer ses paramètres lorsque Deucalion est chargé dans le jeu. Luciole ne modifie aucun réglage de sécurité.\n\nSi vous choisissez d'autoriser le client officiel signé Square Enix, cette autorisation concerne le processus du jeu, y compris les DLL chargées, et peut permettre de retrouver les sauvegardes après redémarrage de FFXIV, sans garantie. Defender et la protection des dossiers restent actifs. Vous pouvez aussi fermer Luciole et redémarrer FFXIV pour jouer sans injection."
            :"This is a save compatibility diagnosis, not a malware detection in Luciole. Windows controlled folder access can prevent FFXIV from saving its settings when Deucalion is loaded into the game. Luciole does not change security settings.\n\nIf you choose to allow the official Square Enix-signed client, the permission covers the game process, including loaded DLLs, and may restore saving after restarting FFXIV, with no guarantee. Defender and folder protection remain enabled. You can also close Luciole and restart FFXIV to play without injection.";
    }
}

internal sealed class DefenderDialog : Form
{
    internal readonly LinkLabel documentation,windowsSecurity;
    internal readonly Button cancel,proceed;
    internal DefenderDialog(DefenderFinding finding,bool fr,bool launch)
    {
        Func<string,string,string> t=(en,french)=>fr?french:en;
        Text=t("FFXIV / Defender compatibility","Compatibilité FFXIV / Defender");
        Font=new Font("Segoe UI",10);
        AutoScaleMode=AutoScaleMode.Font;
        StartPosition=FormStartPosition.CenterParent;
        FormBorderStyle=FormBorderStyle.FixedDialog;MaximizeBox=false;MinimizeBox=false;ShowInTaskbar=false;
        BackColor=Color.FromArgb(18,21,29);ForeColor=Color.FromArgb(229,232,240);
        AutoSize=true;AutoSizeMode=AutoSizeMode.GrowAndShrink;
        var body=new FlowLayoutPanel {AutoSize=true,AutoSizeMode=AutoSizeMode.GrowAndShrink,
            FlowDirection=FlowDirection.TopDown,WrapContents=false,Padding=new Padding(20),Dock=DockStyle.Fill};
        var heading=new Label {Text=t("Compatibility diagnosis — read only","Diagnostic de compatibilité — lecture seule"),
            AutoSize=true,Font=new Font("Segoe UI Semibold",13),ForeColor=Color.FromArgb(229,190,115)};
        var status=new Label {Text=finding.Status(fr),AutoSize=true,MaximumSize=new Size(500,0),Margin=new Padding(3,10,3,8)};
        var advice=new Label {Text=DefenderCompatibility.Advice(fr),AutoSize=true,MaximumSize=new Size(500,0),
            ForeColor=Color.FromArgb(186,193,206),Margin=new Padding(3,0,3,8)};
        documentation=new LinkLabel {Text=t("Microsoft documentation: controlled folder access","Documentation Microsoft : accès contrôlé aux dossiers"),
            AutoSize=true,LinkColor=Color.FromArgb(131,188,242),ActiveLinkColor=Color.FromArgb(229,190,115),Margin=new Padding(3,4,3,14)};
        documentation.LinkClicked+=(a,b)=>{try {using(var process=Process.Start(new ProcessStartInfo(DefenderCompatibility.Documentation){UseShellExecute=true})){}}
            catch {MessageBox.Show(this,t("Documentation could not be opened.","Impossible d'ouvrir la documentation."),Text);}};
        // Open the Windows-owned settings screen only on the user's click.
        // No setting is changed, no elevation or permission prompt is automated.
        windowsSecurity=new LinkLabel {Text=t("Open ransomware protection","Ouvrir la protection contre les rançongiciels"),
            AutoSize=true,Font=new Font("Segoe UI Semibold",10),LinkColor=Color.FromArgb(229,190,115),
            ActiveLinkColor=Color.FromArgb(131,188,242),Margin=new Padding(3,2,3,4)};
        windowsSecurity.LinkClicked+=(a,b)=>{
            foreach(string address in new[]{DefenderCompatibility.WindowsSecurity,DefenderCompatibility.WindowsSecurityThreatFallback,DefenderCompatibility.WindowsSecurityFallback}) {
                try {using(var process=Process.Start(new ProcessStartInfo(address){UseShellExecute=true})){} return;}
                catch(System.ComponentModel.Win32Exception) {}
                catch(InvalidOperationException) {}
            }
            MessageBox.Show(this,t("Open Windows Security from the Start menu.","Ouvrez Sécurité Windows depuis le menu Démarrer."),Text);
        };
        var route=new Label {Text=t(
                "If you choose to allow the game: Allow an app through Controlled folder access > Add an allowed app > Recently blocked apps. Select ONLY ffxiv_dx11.exe from your official Square Enix game installation (or Browse all apps if it is not listed). Do not add Luciole or Deucalion. Restart FFXIV. If Windows opens the general page, first go to Virus & threat protection > Manage ransomware protection.",
                "Si vous choisissez d’autoriser le jeu : Autoriser une application via l’accès contrôlé aux dossiers > Ajouter une application autorisée > Applications récemment bloquées. Sélectionnez UNIQUEMENT ffxiv_dx11.exe, issu de votre installation officielle Square Enix (ou Parcourir toutes les applications s’il n’est pas listé). N’ajoutez pas Luciole ni Deucalion. Redémarrez FFXIV. Si Windows ouvre l’accueil, allez dans Protection contre les virus et menaces > Gérer la protection contre les rançongiciels."),
            AutoSize=true,MaximumSize=new Size(500,0),ForeColor=Color.FromArgb(186,193,206),Margin=new Padding(3,0,3,10)};
        var buttons=new FlowLayoutPanel {AutoSize=true,AutoSizeMode=AutoSizeMode.GrowAndShrink,FlowDirection=FlowDirection.LeftToRight,WrapContents=false};
        cancel=new Button {Text=launch?t("Return without launching","Revenir sans lancer Luciole"):t("Close diagnosis","Fermer le diagnostic"),
            AutoSize=true,MinimumSize=new Size(220,36),DialogResult=DialogResult.No,FlatStyle=FlatStyle.Flat,
            BackColor=Color.FromArgb(31,35,46),ForeColor=ForeColor};
        cancel.FlatAppearance.BorderColor=Color.FromArgb(53,61,75);
        proceed=new Button {Text=t("Continue with Luciole","Continuer avec Luciole"),AutoSize=true,MinimumSize=new Size(195,36),
            DialogResult=DialogResult.Yes,FlatStyle=FlatStyle.Flat,BackColor=Color.FromArgb(229,190,115),ForeColor=Color.FromArgb(23,24,30)};
        proceed.FlatAppearance.BorderSize=0;
        buttons.Controls.Add(cancel);
        if(launch)buttons.Controls.Add(proceed);
        body.Controls.AddRange(new Control[]{heading,status,advice,windowsSecurity,route,documentation,buttons});
        Controls.Add(body);
        CancelButton=cancel;AcceptButton=cancel;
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

internal sealed class Choice
{
    internal readonly string Value, Label;
    internal Choice(string value,string label) {Value=value;Label=label;}
    public override string ToString(){return Label;}
}
internal sealed class LauncherPreferences
{
    internal readonly List<Choice> Languages = new List<Choice>();
    internal readonly List<Choice> Worlds = new List<Choice>();
    internal string Language="en", World="";
    internal bool HasSaved;
    private readonly string path;
    private static Dictionary<string,object> Read(string file)
    {
        try {
            if(!File.Exists(file) || new FileInfo(file).Length>1048576)return null;
            return new JavaScriptSerializer().DeserializeObject(File.ReadAllText(file,Encoding.UTF8)) as Dictionary<string,object>;
        } catch {return null;}
    }
    private static string Get(Dictionary<string,object> data,string key)
    {object value;return data!=null&&data.TryGetValue(key,out value)?value as string:null;}
    internal static bool ValidWorld(string world)
    {return world!=null && (world=="" || Regex.IsMatch(world,@"\A[\p{L}\p{N}][\p{L}\p{N}\p{M} '\-]{0,40}\z"));}
    internal LauncherPreferences(string app,bool preview)
    {
        var languages=Read(Path.Combine(app,"engine","locales","languages.json"));
        if(languages!=null) foreach(var item in languages)
        {
            var values=item.Value as IList;
            if(values!=null && values.Count==2 && values[1] is string &&
                Regex.IsMatch(item.Key,@"\A[a-z]{2,3}([_-][a-zA-Z0-9]{2,8})?\z"))
                Languages.Add(new Choice(item.Key,(string)values[1]+" ("+item.Key.ToUpperInvariant()+")"));
        }
        foreach(var entry in new[]{new Choice("en","English (EN)"),new Choice("fr","Français (FR)"),new Choice("de","Deutsch (DE)"),new Choice("ja","日本語 (JA)")})
            if(!Languages.Any(x=>x.Value==entry.Value)) Languages.Add(entry);
        Languages.Sort((l,r)=>l.Value=="en"?(r.Value=="en"?0:-1):r.Value=="en"?1:String.Compare(l.Label,r.Label,StringComparison.CurrentCulture));
        var worlds=Read(Path.Combine(app,"engine","launcher_worlds.json"));
        if(worlds!=null) foreach(var item in worlds)
        {
            string center=item.Value as string;
            if(ValidWorld(item.Key) && item.Key!="" && center!=null)
                Worlds.Add(new Choice(item.Key,item.Key+"  —  "+center));
        }
        Worlds.Sort((l,r)=>String.Compare(l.Value,r.Value,StringComparison.OrdinalIgnoreCase));
        string dir=Environment.GetEnvironmentVariable("LOCALAPPDATA") ?? Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        path=Path.Combine(dir,"Luciole.launcher.settings.json");
        if(!preview) {
            var legacy=Read(Path.Combine(dir,"DottyRaidMeterDirect.settings.json")) ?? Read(Path.Combine(dir,"DottyRaidMeter.settings.json"));
            var current=Read(path); HasSaved=legacy!=null||current!=null;
            Load(legacy); Load(current);
        }
        if(World!=""&&!Worlds.Any(x=>x.Value==World))Worlds.Add(new Choice(World,World));
    }
    private void Load(Dictionary<string,object> data)
    {
        string lang=Get(data,"language"),world=Get(data,"farm_world");
        if(Languages.Any(x=>x.Value==lang))Language=lang;
        if(ValidWorld(world))World=world;
    }
    internal bool Save()
    {
        string temp=null;
        try {
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            temp=path+"."+Guid.NewGuid().ToString("N")+".tmp";
            var values=new Dictionary<string,string>{{"language",Language},{"farm_world",World}};
            File.WriteAllText(temp,new JavaScriptSerializer().Serialize(values),new UTF8Encoding(false));
            if(File.Exists(path))File.Replace(temp,path,null);else File.Move(temp,path);
            return true;
        } catch {return false;}
        finally {try {if(temp!=null&&File.Exists(temp))File.Delete(temp);}catch{}}
    }
}
internal sealed class DownloadRow : Panel
{
    private readonly Label status, name;
    private readonly string titleEn,titleFr;
    private string statusEn="",statusFr="";
    private int percent;
    private bool complete,error;
    private readonly Panel fill, track;
    private const int BarWidth=454;
    internal DownloadRow(string title,string french=null)
    {
        titleEn=title;titleFr=french ?? title;
        Size=new Size(504,76);
        BackColor=Color.FromArgb(31,35,46);
        name=new Label {Text=title,ForeColor=Color.FromArgb(236,232,224),Font=new Font("Segoe UI Semibold",11),Location=new Point(16,10),Size=new Size(250,24)};
        status=new Label {Text="",ForeColor=Color.FromArgb(160,168,184),Font=new Font("Segoe UI",9),Location=new Point(16,37),Size=new Size(472,20),AutoEllipsis=true};
        track=new Panel {Location=new Point(16,61),Size=new Size(BarWidth,4),BackColor=Color.FromArgb(53,61,75)};
        fill=new Panel {BackColor=Color.FromArgb(229,190,115),Size=new Size(0,4)};
        track.Controls.Add(fill); Controls.AddRange(new Control[]{name,status,track});
    }
    internal void SetLocalized(string en,string french,int pct,bool done,bool failed,bool fr)
    {statusEn=en;statusFr=french;percent=pct;complete=done;error=failed;RefreshLanguage(fr);}
    internal void RefreshLanguage(bool fr)
    {
        name.Text=fr?titleFr:titleEn;
        status.Text=fr?statusFr:statusEn;
        status.ForeColor= error ? Color.FromArgb(239,145,145) : complete ? Color.FromArgb(125,215,169) : Color.FromArgb(186,193,206);
        fill.BackColor=status.ForeColor==Color.FromArgb(186,193,206) ? Color.FromArgb(229,190,115) : status.ForeColor;
        fill.Width=complete ? BarWidth : percent<0 ? 0 : (int)(BarWidth*Math.Min(100,percent)/100.0);
    }

}

internal sealed class LauncherWindow : Form
{
    private readonly string app, version;
    private readonly bool skipUpdate, preview, sourceCheckout;
    private bool fr;
    private readonly LauncherPreferences preferences;
    private readonly ComboBox languageBox, worldBox;
    private readonly Label languageLabel,worldLabel;
    private string summaryEn="",summaryFr="",hintEn="",hintFr="";
    private readonly DownloadRow python, runtime, update, setup;
    private readonly Label summary, hint;
    private readonly Button action, close, defender;
    private bool busy, ready, handoff, started;
    private bool updateWarning, deferredUpdate;
    private string T(string en,string french) {return fr?french:en;}

    internal LauncherWindow(string app, bool skipUpdate, bool preview, bool sourceCheckout=false)
    {
        this.app=app; this.skipUpdate=skipUpdate; this.preview=preview; this.sourceCheckout=sourceCheckout;
        preferences=new LauncherPreferences(app,preview);
        fr=preferences.Language=="fr";
        version=File.Exists(Path.Combine(app,"VERSION")) ? File.ReadAllText(Path.Combine(app,"VERSION")).Trim() : "Preview";
        Text="Luciole  |  Launcher";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Font=new Font("Segoe UI",10);
        AutoScaleMode=AutoScaleMode.Font;
        StartPosition=FormStartPosition.CenterScreen;
        FormBorderStyle=FormBorderStyle.FixedDialog; MaximizeBox=false;
        ClientSize=new Size(550,606);
        BackColor=Color.FromArgb(18,21,29); ForeColor=Color.FromArgb(229,232,240);
        var logo=new PictureBox {Image=Icon.ToBitmap(),SizeMode=PictureBoxSizeMode.Zoom,Location=new Point(24,22),Size=new Size(42,42)};
        var title=new Label {Text="LUCIOLE",Font=new Font("Segoe UI Semibold",20),Location=new Point(76,15),Size=new Size(240,41),ForeColor=Color.FromArgb(229,190,115)};
        var badge=new Label {Text="v"+version,TextAlign=ContentAlignment.MiddleRight,Location=new Point(360,25),Size=new Size(162,26),ForeColor=Color.FromArgb(160,168,184)};
        languageLabel=new Label {Location=new Point(24,72),Size=new Size(238,20),Font=new Font("Segoe UI",9),ForeColor=Color.FromArgb(160,168,184)};
        worldLabel=new Label {Location=new Point(278,72),Size=new Size(250,20),Font=new Font("Segoe UI",9),ForeColor=Color.FromArgb(160,168,184)};
        languageBox=SelectBox(24,96,238);
        worldBox=SelectBox(278,96,250);
        foreach(var lang in preferences.Languages)languageBox.Items.Add(lang);
        languageBox.SelectedItem=preferences.Languages.FirstOrDefault(x=>x.Value==preferences.Language);
        worldBox.Items.Add(new Choice("","—"));
        foreach(var world in preferences.Worlds)worldBox.Items.Add(world);
        worldBox.SelectedItem=worldBox.Items.Cast<Choice>().FirstOrDefault(x=>x.Value==preferences.World);
        languageBox.SelectedIndexChanged+=(a,b)=>{var selected=languageBox.SelectedItem as Choice;if(selected==null)return;preferences.Language=selected.Value;fr=selected.Value=="fr";RefreshLanguage();SavePreferences();};
        worldBox.SelectedIndexChanged+=(a,b)=>{var selected=worldBox.SelectedItem as Choice;if(selected==null)return;preferences.World=selected.Value;SavePreferences();};
        summary=new Label {Location=new Point(24,143),Size=new Size(504,24),Font=new Font("Segoe UI",10)};
        python=new DownloadRow("Python"); runtime=new DownloadRow(".NET Runtime");
        update=new DownloadRow("Luciole updates","Mises à jour de Luciole");
        setup=new DownloadRow("Game data & setup","Données du jeu et configuration");
        var rows=new[]{python,runtime,update,setup};
        for(int i=0;i<rows.Length;i++) {rows[i].Location=new Point(24,178+i*84); rows[i].SetLocalized("Waiting","En attente",0,false,false,fr); Controls.Add(rows[i]);}
        hint=new Label {Location=new Point(24,517),Size=new Size(504,26),ForeColor=Color.FromArgb(160,168,184),Font=new Font("Segoe UI",9),AutoEllipsis=true};
        action=new Button {Text=T("Checking…","Vérification…"),Location=new Point(333,552),Size=new Size(195,34),FlatStyle=FlatStyle.Flat,Enabled=false,BackColor=Color.FromArgb(229,190,115),ForeColor=Color.FromArgb(23,24,30)};
        action.FlatAppearance.BorderSize=0;
        close=new Button {Text=T("Close","Quitter"),Location=new Point(24,552),Size=new Size(100,34),FlatStyle=FlatStyle.Flat,BackColor=Color.FromArgb(31,35,46),ForeColor=ForeColor};
        close.FlatAppearance.BorderColor=Color.FromArgb(53,61,75);
        defender=new Button {Text=T("Defender check","Diag. Defender"),Location=new Point(134,552),Size=new Size(189,34),FlatStyle=FlatStyle.Flat,BackColor=Color.FromArgb(31,35,46),ForeColor=ForeColor};
        defender.FlatAppearance.BorderColor=Color.FromArgb(53,61,75);
        defender.Click+=(s,e)=>ShowDefenderDiagnosis();
        Controls.AddRange(new Control[]{logo,title,badge,languageLabel,worldLabel,languageBox,worldBox,summary,hint,action,close,defender});
        Summary("Preparing your application","Préparation de votre application");
        Hint("Downloads are verified before installation.","Les téléchargements sont vérifiés avant installation.");
        RefreshLanguage();
        action.Click+=(s,e)=> {if (preview) return; if (ready) StartLuciole(); else BeginChecks();};
        close.Click+=(s,e)=>Close();
        FormClosing+=(s,e)=>{if(busy && !handoff) e.Cancel=true;};
        Shown+=(s,e)=> {
            if (preview) {
                Set(python,"Compatible • installed","Compatible • installé",100,true);
                Set(runtime,"Compatible • installed","Compatible • installé",100,true);
                Set(update,"Downloading vNext • 4.2 / 8.0 MB (53%)","Téléchargement vNext • 4,2 / 8,0 Mo (53 %)",53);
                Set(setup,"Waiting","En attente",0);
                Summary("Preview — no downloads or installation","Aperçu — aucun téléchargement ni installation");
            } else if(preferences.HasSaved || skipUpdate) BeginChecks();
            else {
                Summary("Choose your language and world, then continue.","Choisissez votre langue et votre monde, puis continuez.");
                action.Enabled=true;RefreshLanguage();
            }
        };
    }
    private ComboBox SelectBox(int x,int y,int width)
    {
        var combo=new ComboBox {Location=new Point(x,y),Size=new Size(width,31),DropDownStyle=ComboBoxStyle.DropDownList,DrawMode=DrawMode.OwnerDrawFixed,ItemHeight=23,
            FlatStyle=FlatStyle.Flat,BackColor=Color.FromArgb(31,35,46),ForeColor=Color.FromArgb(236,232,224),
            Font=new Font("Segoe UI",10),IntegralHeight=false,DropDownHeight=260,DropDownWidth=Math.Max(width,350)};
        combo.DrawItem+=(sender,e)=>{
            if(e.Index<0)return;
            bool selected=(e.State&DrawItemState.Selected)!=0;
            var bg=selected?Color.FromArgb(78,66,42):Color.FromArgb(31,35,46);
            using(var brush=new SolidBrush(bg))e.Graphics.FillRectangle(brush,e.Bounds);
            var rect=new Rectangle(e.Bounds.X+5,e.Bounds.Y,e.Bounds.Width-10,e.Bounds.Height);
            TextRenderer.DrawText(e.Graphics,combo.Items[e.Index].ToString(),combo.Font,rect,Color.FromArgb(236,232,224),
                TextFormatFlags.VerticalCenter|TextFormatFlags.EndEllipsis|TextFormatFlags.NoPrefix);
        };
        return combo;
    }
    private void Summary(string en,string french){summaryEn=en;summaryFr=french;summary.Text=T(en,french);}
    private void Hint(string en,string french){hintEn=en;hintFr=french;hint.Text=T(en,french);}
    private void SavePreferences()
    {
        if(!preview&&!preferences.Save())Hint("Could not save your preferences.","Impossible d'enregistrer vos préférences.");
    }
    private void RefreshLanguage()
    {
        languageLabel.Text=preferences.Language!="en"&&preferences.Language!="fr"?"Language (app; launcher EN)":T("Language","Langue");
        worldLabel.Text=T("World / market server","Monde / serveur du marché");
        close.Text=T("Close","Quitter");
        defender.Text=T("Defender check","Diag. Defender");
        action.Text=busy?T("Checking…","Vérification…"):ready?T("Launch Luciole","Lancer Luciole"):started?T("Retry checks","Réessayer"):T("Continue","Continuer");
        summary.Text=T(summaryEn,summaryFr);hint.Text=T(hintEn,hintFr);
        foreach(var row in new[]{python,runtime,update,setup})row.RefreshLanguage(fr);
    }
    private void UI(Action task) {if (InvokeRequired) Invoke(task); else task();}
    private void Set(DownloadRow row,string en,string french,int pct=-1,bool complete=false,bool error=false)
    {UI(()=>row.SetLocalized(en,french,pct,complete,error,fr));}
    private void Progress(DownloadRow row,long done,long total)
    {
        int pct=total>0 ? (int)Math.Min(100,100.0*done/total) : -1;
        string unit="MB";
        string size=(done/1048576.0).ToString("0.0") + (total>0?" / "+(total/1048576.0).ToString("0.0"):"")+" "+unit;
        string detail= size+(pct>=0?"  ("+pct+"%)":"");
        Set(row,"Downloading • "+detail,"Téléchargement • "+detail.Replace("MB","Mo"),pct);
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
                if(accepted==DialogResult.Yes)UI(()=>SavePreferences());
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
        started=true;SavePreferences();busy=true;ready=false;action.Enabled=false;close.Enabled=false;defender.Enabled=false;
        Set(update,"Waiting","En attente",0);
        Set(setup,"Waiting","En attente",0);
        action.Text=T("Checking…","Vérification…");Summary("Preparing your application","Préparation de votre application");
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
            if(ready)Summary("Luciole is ready","Luciole est prête");else Summary("Some components need attention","Des composants nécessitent votre attention");
            if(ready)Hint("Your settings and history are preserved.","Vos réglages et votre historique sont conservés.");else Hint("Finish installation or retry the checks.","Terminez l’installation ou relancez les vérifications.");
        }
        catch(Exception ex)
        {
            Summary("Preparation failed","Échec de la préparation");
            hint.Text=ex.Message;
        }
        finally
        {
            busy=false;if(!handoff) action.Text=ready?T("Launch Luciole","Lancer Luciole"):T("Retry checks","Réessayer");
            if(!handoff){action.Enabled=true;close.Enabled=true;defender.Enabled=true;}
        }
    }
    private DefenderFinding InspectDefender()
    {
        // Preview uses synthetic data; manual diagnosis works even before setup.
        return preview?new DefenderFinding(CfaMode.FolderBlocking,CfaEvidence.Confirmed):DefenderCompatibility.Read();
    }
    private void ShowDefenderDiagnosis()
    {
        if(busy)return;
        using(var dialog=new DefenderDialog(InspectDefender(),fr,false))dialog.ShowDialog(this);
    }
    private void StartLuciole()
    {
        try {
            if(!DefenderCompatibility.MayLaunch(InspectDefender(),finding=>{
                using(var dialog=new DefenderDialog(finding,fr,true))return dialog.ShowDialog(this)==DialogResult.Yes;
            }))return;
            SavePreferences();Launcher.Run(app,"Luciole.cmd",false);Close();
        }
        catch(Exception ex){hint.Text=ex.Message;}
    }
}

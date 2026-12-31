// SPDX-License-Identifier: GPL-3.0-only
// Synthetic inputs and dialog construction only, no game or security changes.
using System;
using System.Windows.Forms;
internal static class LauncherDefenderTests
{
    private static void Assert(bool condition,string name)
    {if(!condition)throw new Exception(name);}
    private static string Event(string source,string target,int id=1123)
    {
        return "<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System><EventID>"+id+
            "</EventID></System><EventData><Data Name='Process Name'>"+source+
            "</Data><Data Name='Path'>"+target+"</Data></EventData></Event>";
    }
    [STAThread]
    public static int Main(string[] args)
    {
        // Explicit diagnostics of the local state are optional, not part of CI.
        if(args.Length==1&&args[0]=="--probe") {
            var finding=DefenderCompatibility.Read();
            Console.WriteLine("CFA mode="+finding.Mode+", FFXIV block="+finding.Evidence+", warning="+finding.ShouldWarn);
            return 0;
        }
        Assert(DefenderCompatibility.ResolveMode(null,null)==CfaMode.Disabled,"default mode");
        Assert(DefenderCompatibility.ResolveMode(null,0)==CfaMode.Disabled,"inactive");
        Assert(DefenderCompatibility.ResolveMode(null,1)==CfaMode.FolderBlocking,"active");
        Assert(DefenderCompatibility.ResolveMode(null,2)==CfaMode.NonBlocking,"audit");
        Assert(DefenderCompatibility.ResolveMode(null,3)==CfaMode.NonBlocking,"disk-only");
        Assert(DefenderCompatibility.ResolveMode(null,4)==CfaMode.NonBlocking,"disk audit");
        Assert(DefenderCompatibility.ResolveMode(0,1)==CfaMode.Disabled,"policy override");
        Assert(DefenderCompatibility.ResolveMode(1,0)==CfaMode.FolderBlocking,"policy active");
        Assert(DefenderCompatibility.ResolveMode(null,"invalid")==CfaMode.Unknown,"invalid state");
        Assert(DefenderCompatibility.ResolveMode(null,99)==CfaMode.Unknown,"unknown state");
        const string game=@"C:\fixture\game\ffxiv_dx11.exe";
        const string save=@"%USERPROFILE%\Documents\My Games\FINAL FANTASY XIV - A Realm Reborn\cfgcopy\";
        Assert(DefenderCompatibility.IsFfxivSaveBlock(Event(game,save)),"confirmed FFXIV block");
        Assert(DefenderCompatibility.IsFfxivSaveBlock(Event(game.ToUpperInvariant(),save.ToUpperInvariant())),"case-insensitive");
        Assert(!DefenderCompatibility.IsFfxivSaveBlock(Event(game,save,1124)),"ignore audit");
        Assert(!DefenderCompatibility.IsFfxivSaveBlock(Event(game,@"C:\fixture\unrelated")), "ignore unrelated target");
        Assert(!DefenderCompatibility.IsFfxivSaveBlock(Event(@"C:\fixture\Luciole.exe",save)),"ignore unrelated process");
        Assert(!DefenderCompatibility.IsFfxivSaveBlock("<invalid"),"malformed safety");
        int prompts=0;Func<DefenderFinding,bool> cancel=f=>{prompts++;return false;};
        Assert(DefenderCompatibility.MayLaunch(new DefenderFinding(CfaMode.Disabled,CfaEvidence.Confirmed),cancel),"never prompt inactive");
        Assert(DefenderCompatibility.MayLaunch(new DefenderFinding(CfaMode.NonBlocking,CfaEvidence.Confirmed),cancel),"never prompt audit");
        Assert(DefenderCompatibility.MayLaunch(new DefenderFinding(CfaMode.Unknown,CfaEvidence.Unknown),cancel),"unknown no unsupported claim");
        Assert(prompts==0,"no prompts for these");
        Assert(!DefenderCompatibility.MayLaunch(new DefenderFinding(CfaMode.FolderBlocking,CfaEvidence.None),cancel),"active can cancel");
        Assert(!DefenderCompatibility.MayLaunch(new DefenderFinding(CfaMode.Unknown,CfaEvidence.Confirmed),cancel),"reported block with unknown present mode");
        Assert(DefenderCompatibility.MayLaunch(new DefenderFinding(CfaMode.FolderBlocking,CfaEvidence.Confirmed),f=>true),"explicit continue nonblocking");
        Assert(prompts==2,"two advisory prompts");
        var unknown=new DefenderFinding(CfaMode.Unknown,CfaEvidence.Unknown);
        Assert(unknown.Status(false).Contains("Could not verify")&&unknown.Status(true).Contains("Impossible de vérifier"),"unknown copy");
        Assert(DefenderCompatibility.Advice(true).Contains("DLL")&&DefenderCompatibility.Advice(false).Contains("restart"),"DLL/restart caution");
        Assert(DefenderCompatibility.Advice(true).Contains("Deucalion")&&DefenderCompatibility.Advice(false).Contains("no guarantee"),"uncertainty and no guarantee");
        Assert(DefenderCompatibility.Documentation=="https://learn.microsoft.com/en-us/defender-endpoint/controlled-folder-access-overview","fixed official link");
        // Construct, measure, dispose without displaying a window or opening a URL.
        var confirmed=new DefenderFinding(CfaMode.FolderBlocking,CfaEvidence.Confirmed,new DateTime(2026,1,1));
        foreach(bool fr in new[]{false,true})
        using(var dialog=new DefenderDialog(confirmed,fr,true)) {
            dialog.PerformLayout();
            Assert(dialog.cancel.DialogResult==DialogResult.No&&dialog.proceed.DialogResult==DialogResult.Yes,"advisory choices");
            Assert(dialog.AcceptButton==dialog.cancel&&dialog.CancelButton==dialog.cancel,"safe default");
            Assert(dialog.documentation.Parent!=null&&dialog.windowsSecurity.Parent!=null&&dialog.proceed.Parent!=null,"links and continue available");
            Assert(DefenderCompatibility.WindowsSecurity=="windowsdefender://ransomwareprotection/"&&DefenderCompatibility.WindowsSecurityThreatFallback=="windowsdefender://threat/"&&DefenderCompatibility.WindowsSecurityFallback=="ms-settings:windowsdefender","fixed Windows settings destinations");
            Assert(dialog.PreferredSize.Width>400&&dialog.PreferredSize.Height>150,"dialog has space");
        }
        using(var dialog=new DefenderDialog(unknown,true,false)) {
            Assert(dialog.proceed.Parent==null&&dialog.cancel.Parent!=null,"manual diagnosis cannot launch");
        }
        Console.WriteLine("Defender compatibility synthetic tests passed.");
        return 0;
    }
}

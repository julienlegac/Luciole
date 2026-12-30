// SPDX-License-Identifier: GPL-3.0-only
using System;

using System.IO;

using System.Diagnostics;

using Machina.FFXIV.Deucalion;

namespace Machina.FFXIV { public enum GameRegion { Global } }

internal static class Program {

    private static int Main(string[] args) {

        try {

            // Prerequisite probe: no game process, no library, no elevation.
            if(args.Length==1 && args[0]=="--runtime-check") {
                if(!Environment.Is64BitProcess || Environment.Version.Major<8)return 2;
                Console.WriteLine(System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription+" (x64)");
                return 0;
            }

            string root=AppContext.BaseDirectory;

            DeucalionInjector.DeucalionPath=root;

            if(!DeucalionInjector.ValidateLibraryChecksum()) { Console.Error.WriteLine("Checksum mismatch."); return 2; }

            if(args.Length==1 && args[0]=="--verify") { Console.WriteLine("Verified Deucalion 1.5.1; no game access."); return 0; }

            if(args.Length!=1 || args[0]!="--start-ffxiv")return 2;

            var processes=Process.GetProcessesByName("ffxiv_dx11");

            if(processes.Length!=1) { Console.Error.WriteLine("Exactly one FFXIV DX11 client needed."); return 3; }

            using(var game=processes[0]) {

                var executable=game.MainModule.FileName;

                var ver=Path.Combine(Path.GetDirectoryName(executable),"ffxivgame.ver");

                if(!File.Exists(ver)||File.ReadAllText(ver).Trim()!="2026.11.25.0000.0000") {Console.Error.WriteLine("Unsupported version.");return 4;}

                if(!DeucalionInjector.InjectLibrary(game.Id)) { Console.Error.WriteLine(DeucalionInjector.LastInjectionError);return 5; }

                Console.WriteLine("Collector initialization requested.");return 0;

            }

        } catch(Exception e) { Console.Error.WriteLine(e.GetType().Name+": "+e.Message);return 6; }

    }

}

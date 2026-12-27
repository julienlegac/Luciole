# Third-party notices and data provenance

Luciole's original code is provided under GPL-3.0, with the original copyright notices of upstream components retained. This does not relicense third-party game data, trademarks, or flags.

| Component | Purpose | License / source |
|---|---|---|
| Machina, Ravahn | Modified collector loader | GPL-3.0-or-later; [upstream](https://github.com/ravahn/machina), [license](collector/Machina-LICENSE.md) |
| Deucalion 1.5.1, ff14wed | External packet collector used by Luciole | GPL-3.0; [release and source](https://github.com/ff14wed/deucalion/releases/tag/1.5.1), [license](collector/Deucalion-LICENSE.md). The binary is obtained separately from upstream after explicit setup consent, not tracked or redistributed. |
| cactbot / OverlayPlugin | Log field reference | [Log Guide](https://github.com/OverlayPlugin/cactbot/blob/main/docs/LogGuide.md); reference only |
| FFXIV Teamcraft pcap-ffxiv | Packet schema reference | [Documentation](https://ffxiv-teamcraft.github.io/pcap-ffxiv/); reference only |
| Universalis | Public market data API | [Documentation](https://docs.universalis.app/) |
| XIVAPI v2 | Public localized item names API | [Documentation](https://v2.xivapi.com/docs/welcome/) |
| XIVAPI FFXIV Datamining | Source CSVs for locally generated game catalogs | [Repository](https://github.com/xivapi/ffxiv-datamining); no general redistribution license is stated in the repository. Generated tables are excluded from Git and explicitly generated on the local machine. |
| Flagpedia / Flagcdn | Country flags | Public-domain flag images according to [Flagpedia](https://flagpedia.net/about); [source](https://flagcdn.com/) |
| Google Translate | Assisted generic UI translations at development time | [Google Translate](https://translate.google.com/); local language files only, no runtime use |

Python, Tcl/Tk, SQLite, Windows and .NET retain their own licenses. For their project links see [ReadMe.txt](ReadMe.txt).

FINAL FANTASY XIV is a trademark of Square Enix. Its game content belongs to the respective rights holders. Luciole is independent and unaffiliated.

The repository does not include player data, game captures, personal settings, third-party compiled binaries, or the generated game catalogs. The Windows ZIP includes only the compiled Luciole collector and its corresponding source; Deucalion is obtained from upstream during optional setup.

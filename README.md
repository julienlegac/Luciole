# Luciole · FFXIV Meter

**English** · [Français](#français) · [Full bilingual manual](ReadMe.txt)

Luciole is Ozzlo's independent Windows overlay for Final Fantasy XIV, with a combat meter and a gathering/crafting value tracker.

> **Important:** Square Enix does not authorize third-party tools. Using Luciole can result in account penalties. Read-only behavior does not imply authorization. [Official Square Enix notice](https://fr.finalfantasyxiv.com/lodestone/topics/detail/db4c60cfe917201c4cf8c03e82102503ae5d3b34). Offline tests use fictional data only.

## Features
- Live combat statistics by role, companion metrics, raw HPS, player details and local fight history.
- Top four MVP candidates in each role.
- Farm session totals, NQ/HQ separation, item job sources, indicative Universalis pricing and same-data-center comparisons.
- Adjustable overlay, minimized badge, keyboard shortcuts, animated sprites and a cache panel.
- English on first launch, 100 interface languages and flag selection. Some translations are machine-assisted and not native-speaker reviewed.

## Setup from source (Windows x64)

Requirements: [Python 3.13 for Windows](https://www.python.org/downloads/windows/) with Tkinter, and the [.NET 8 SDK](https://dotnet.microsoft.com/en-us/download/dotnet/8.0) for building the collector. Install from their official sites. The .NET 8 runtime is required to run an already-built collector.

1. Clone or download this source repository into a folder.
2. Open a terminal in the folder and run:

   ```powershell
   py -3.13 scripts/build_catalogs.py
   dotnet build collector/src/Collector.csproj --configuration Release --output collector/bin
   ```

3. Obtain Deucalion 1.5.1 separately from its [official release](https://github.com/ff14wed/deucalion/releases/tag/1.5.1). Luciole neither distributes nor automatically downloads the DLL. Verify the SHA-256 of the upstream file before placing it in `collector/bin/deucalion-1.5.1.dll`:

   ```
   4ac5d10790baa319027108cb1aecfa74c4f8d0423464a31642b186fe507ca9b8
   ```

   The game version is pinned to the validated profile; unsupported versions are rejected.
4. To check local prerequisites without starting Luciole, run `Luciole.cmd --check`. To start Luciole, double-click `Luciole.cmd`.

Catalogs are built locally from pinned public reference CSVs; they are not distributed in this source repository or licensed under its GPL. No game process is contacted during setup or testing.

## Offline tests

```powershell
py -3.13 -m unittest discover -s tests -v
```

This does not require game access, Deucalion or a running game. Never upload real player logs, account data or captures.

## Limitations
Game versions need validation; current player identity may require a zone change. Overheal is unavailable when reliable HP data is missing. Market estimates are not guaranteed sales.

## Sources and license
See [third-party notices](THIRD_PARTY_NOTICES.md), [changelog](CHANGELOG.md), [full instructions and credits](ReadMe.txt) and [GPL-3.0](LICENSE). Game content and third-party components keep their own rights and licenses.

Developed by **Ozzlo** · [GitHub](https://github.com/julienlegac) · [X](https://x.com/Ozzlo_) · [Instagram](https://www.instagram.com/ozzlo/)

---

## Français

Luciole est un overlay Windows indépendant pour Final Fantasy XIV qui réunit un compteur de statistiques de combat et un suivi de valeur des récoltes et fabrications.

> **Avertissement :** Square Enix n'autorise pas les outils tiers. L'utilisation de Luciole peut exposer le compte à des sanctions. La lecture seule ne garantit pas une autorisation. [Avis officiel](https://fr.finalfantasyxiv.com/lodestone/topics/detail/db4c60cfe917201c4cf8c03e82102503ae5d3b34).

### Fonctionnalités
- Statistiques de combat par rôle, compagnons, HPS bruts, fiches et historique local.
- Top 4 MVP dans chaque rôle.
- Quantités cumulées, NQ/HQ séparés, métiers possibles, estimations Universalis et comparaison interserveurs dans un centre de données.
- Fenêtre ajustable, miniature, raccourcis, sprites et gestion du cache.
- Anglais au premier lancement, 100 langues et drapeaux. Certaines traductions automatiques n'ont pas été relues par un locuteur natif.

### Installation depuis les sources (Windows x64)

Installer [Python 3.13](https://www.python.org/downloads/windows/) avec Tkinter et le [SDK .NET 8](https://dotnet.microsoft.com/fr-fr/download/dotnet/8.0) depuis les sites officiels. Le runtime .NET 8 permet d'exécuter un collecteur déjà compilé.

1. Cloner ou télécharger ce dépôt dans un dossier.
2. Depuis ce dossier, exécuter :

   ```powershell
   py -3.13 scripts/build_catalogs.py
   dotnet build collector/src/Collector.csproj --configuration Release --output collector/bin
   ```

3. Récupérer Deucalion 1.5.1 séparément depuis sa [publication officielle](https://github.com/ff14wed/deucalion/releases/tag/1.5.1). Vérifier le SHA-256 indiqué dans la section anglaise avant de déposer la DLL dans `collector/bin/deucalion-1.5.1.dll`. Luciole ne redistribue ni ne télécharge automatiquement cette DLL. La version du jeu est vérifiée.
4. Vérifier les prérequis sans lancer Luciole avec `Luciole.cmd --check`, puis double-cliquer sur `Luciole.cmd` pour ouvrir l'application.

Les catalogues sont générés localement à partir des CSV de référence ; ils ne sont pas inclus dans le dépôt et ne relèvent pas de sa licence GPL.

### Tests hors jeu

```powershell
py -3.13 -m unittest discover -s tests -v
```

Les tests utilisent des événements fictifs et ne nécessitent ni jeu en cours, ni Deucalion. Ne pas publier de journaux réels, captures de paquets ni données de joueurs.

### Documentation et crédits

[Manuel bilingue](ReadMe.txt) · [Technologies, API et licences tierces](THIRD_PARTY_NOTICES.md) · [Licence GPL-3.0](LICENSE) · [Historique des versions](CHANGELOG.md).

Développé par **Ozzlo** · [GitHub](https://github.com/julienlegac) · [X](https://x.com/Ozzlo_) · [Instagram](https://www.instagram.com/ozzlo/)

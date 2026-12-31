# Luciole · FFXIV Meter

**English** · [Français](#français) · [Full bilingual manual](ReadMe.txt)

Luciole is Ozzlo's independent Windows overlay for Final Fantasy XIV, with a combat meter and a gathering/crafting value tracker.

> **Important:** Square Enix does not authorize third-party tools. Using Luciole can result in account penalties. Read-only behavior does not imply authorization. [Official Square Enix notice](https://fr.finalfantasyxiv.com/lodestone/topics/detail/db4c60cfe917201c4cf8c03e82102503ae5d3b34). Offline tests use fictional data only.
>
> Luciole is intended for informational and personal use only, to help you understand your performance and improve at your own pace. Never use its statistics or rankings to shame, harass, belittle or exclude other players. The figures are indicative and do not reflect every aspect of a player's contribution. Keep your analyses private and respect other players.

## Features
- Live combat statistics by role, companion metrics, raw HPS, player details and local fight history. Job summon damage and healing are credited to the owner when its pet type and player link are observed; chocobos remain separate, and uncertain ownership is not guessed.
- All players in each metric ranking, plus a global top-four MVP based on role contribution.
- Your confirmed character is highlighted in gold in the rankings and combat history. Drag the ranking tabs to reorder them; your preference is saved locally.
- Farm session totals, NQ/HQ separation, item job sources, indicative Universalis pricing and same-data-center comparisons.
- Coach in the combat history: personal review by job, observed actions/min, gaps and KOs; older records only use available stats.
- Farm > Recipes: 13,892 recipes, eight crafting jobs, inline search, level groups, ingredient quantities and average prices; NQ/HQ output and estimated gross margin before fees. NQ ingredients are assumed, missing quotes remain unknown.
- Farm > Catalog > Resources: 4,347 gatherable entries for Miner, Botanist and Fisher, grouped by level with live search and World-specific market prices. Star recipes/resources to save local favorites. Demand highlights observed sales of at least 50 units and 5 transactions per day on at least 10 of the past 14 rolling days; the Demand filter fills progressively as histories are verified. Observed crowdsourced data is not a sales guarantee; stale or incomplete history may limit results.
- Adjustable overlay, minimized badge, keyboard shortcuts, animated sprites and a cache panel. The window-arrow button detaches Luciole from FFXIV: drag onto a second monitor and maximize it there, or click again to reattach. Desktop and overlay positions are remembered separately.
- English on first launch, 100 interface languages and flag selection. Some translations are machine-assisted and not native-speaker reviewed.

## Download and quick start (Windows x64)

1. Download **Luciole-1.6.0-Windows-x64.zip** from [Releases](https://github.com/julienlegac/Luciole/releases), not the automatically generated source archive.
2. Extract the entire ZIP into its own folder. Install [Python 3.13-3.15 x64 with Tkinter](https://www.python.org/downloads/windows/) and [.NET Runtime x64, 10 LTS recommended](https://dotnet.microsoft.com/en-us/download/dotnet/10.0) if they are missing.
3. Double-click **Luciole.exe** (blue logo) next to the App folder. The graphical launcher shows prerequisite status, official installer download progress and GitHub update progress. If Python or .NET is missing, it offers to download SHA-256-pinned official installers with explicit confirmation and normal Windows prompts. Official download pages remain available as a fallback. On the first run, it offers to prepare game data; the manual setup is in `App/Setup.cmd`. Read the warning, then explicitly confirm if you want to retrieve the public game catalog data and the official Deucalion 1.5.1 DLL. The DLL is verified against the pinned SHA-256. No game is launched during setup.
4. On subsequent runs open **Luciole.exe** directly. It checks GitHub for a newer stable Windows release, downloads the exact ZIP and verifies both GitHub asset digests and the supplied SHA-256. Accept the prompt to launch the new version; the original installation and local data remain intact. If GitHub is unavailable, the current or previously accepted version remains usable. Choose your application language and market World in the launcher (English by default; launcher English/French, other app locales use English in the launcher). Click Launch Luciole when ready. Keep the App folder next to it. `App/Luciole.cmd` remains the fallback launcher. You do not need ACT or the .NET SDK for the Windows release.

If a compatible game client is running and no Deucalion stream exists, the Luciole helper `Deucalion.exe` requests standard Windows UAC consent. Only the helper runs elevated. If declined, restart Luciole to try again. No ACT is required when the helper initializes successfully. Do not disable security protections.

Use App/Luciole.cmd --diagnose to show the selected Python and actual .NET runtime without launching the game.

The main tab follows confirmed changes between crafting/gathering and combat. Manual tab changes remain valid until the next category change.

## Setup from source (Windows x64)

Requirements: [Python 3.13-3.15 for Windows](https://www.python.org/downloads/windows/) with Tkinter, and the [.NET 10 SDK](https://dotnet.microsoft.com/en-us/download/dotnet/10.0) for building the collector. Install from their official sites. The collector targets net8.0 for backward compatibility and rolls forward to the latest installed stable major version (8 or later). New installations should use supported .NET 10 LTS; .NET 8/9 are no longer supported by Microsoft.

1. Clone or download this source repository into a folder.
2. Open a terminal in the folder and run:

   ```powershell
   py scripts/build_catalogs.py
   dotnet build collector/src/Collector.csproj --configuration Release --output collector/bin
   ```

3. Obtain Deucalion 1.5.1 separately from its [official release](https://github.com/ff14wed/deucalion/releases/tag/1.5.1). The DLL is not redistributed; the optional Windows Setup.cmd downloads it only after explicit consent. Verify the SHA-256 of the upstream file before placing it in `collector/bin/deucalion-1.5.1.dll`:

   ```
   4ac5d10790baa319027108cb1aecfa74c4f8d0423464a31642b186fe507ca9b8
   ```

   The game version is pinned to the validated profile; unsupported versions are rejected.
4. To check local prerequisites without starting Luciole, run `Luciole.cmd --check`. To use the graphical launcher from source, build it with `py -c "from pathlib import Path; from scripts.package_release import build_launcher; build_launcher(Path('Luciole.exe').resolve())"`, then open `Luciole.exe` directly. The updater does not replace a source checkout.

Catalogs are built locally from pinned public reference CSVs; they are not distributed in this source repository or licensed under its GPL. No game process is contacted during setup or testing.

## Offline tests

```powershell
py -m unittest discover -s tests -v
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
>
> Luciole est destiné à un usage strictement informatif et personnel, pour comprendre ses performances et progresser à son rythme. Les statistiques et classements ne doivent en aucun cas servir à dénigrer, humilier, harceler ou exclure d'autres joueurs. Les chiffres sont indicatifs et ne reflètent pas tous les aspects de la contribution d'un joueur. Gardez vos analyses privées et respectez les autres joueurs.

### Fonctionnalités
- Statistiques de combat par rôle, compagnons, HPS bruts, fiches et historique local.
- Tous les joueurs dans chaque classement et un top 4 MVP global selon la contribution au rôle.
- Ton personnage identifié est surligné en doré dans les classements et l'historique des combats. Glisse les onglets pour les réorganiser ; leur ordre est enregistré localement.
- Les dégâts et soins des invocations de job sont attribués à leur propriétaire si le type d'acteur et le lien joueur sont observés. Les chocobos restent distincts et les liens ambigus ne sont pas devinés.
- Quantités cumulées, NQ/HQ séparés, métiers possibles, estimations Universalis et comparaison interserveurs dans un centre de données.
- Coach dans l’historique : bilan personnel par job, cadence d’actions observées, intervalles et K.O. ; données anciennes disponibles uniquement.
- Farm > Recettes : 13 892 recettes, huit métiers, recherche en direct, tranches de niveaux, quantités et prix moyens des ingrédients, produit NQ/HQ et marge brute estimée avant frais. Ingrédients supposés NQ ; cotations manquantes non estimées.
- Farm > Catalogue > Ressources : 4 347 entrées de récolte (mineur, botaniste, pêcheur), par niveau, avec recherche et prix du monde choisi. Étoiles pour les favoris locaux des recettes et ressources. Le badge Demande indique au moins 50 unités et 5 transactions par jour sur au moins 10 des 14 derniers jours glissants ; le filtre se remplit progressivement après vérification. Données communautaires indicatives, éventuellement incomplètes.
- Fenêtre ajustable, miniature, raccourcis, sprites et gestion du cache.
- Anglais au premier lancement, 100 langues et drapeaux. Certaines traductions automatiques n'ont pas été relues par un locuteur natif.

### Téléchargement et installation rapide (Windows x64)

1. Télécharger **Luciole-1.6.0-Windows-x64.zip** depuis les [Releases](https://github.com/julienlegac/Luciole/releases), et non l'archive des sources générée automatiquement.
2. Extraire entièrement le ZIP dans un dossier. Installer [Python 3.13-3.15 x64 avec Tkinter](https://www.python.org/downloads/windows/) et le [runtime .NET x64, 10 LTS recommandé](https://dotnet.microsoft.com/fr-fr/download/dotnet/10.0) s'ils manquent.
3. Double-cliquer sur **Luciole.exe** (logo bleu) à côté du dossier App. Le lanceur graphique affiche l'état des prérequis, la progression des téléchargements des installateurs officiels et des mises à jour GitHub. Si Python ou .NET manque, les installateurs officiels sont téléchargés après votre accord, vérifiés par SHA-256 puis ouverts, sans masquer les demandes Windows. Les sites officiels restent disponibles en secours. Au premier lancement, il propose de préparer les données du jeu ; la configuration manuelle est dans `App/Setup.cmd`. Lire l'avertissement et confirmer explicitement le téléchargement des catalogues publics et de la DLL officielle Deucalion 1.5.1, vérifiée par SHA-256. Aucun jeu n'est lancé durant cette configuration.
4. Aux lancements suivants, ouvrir directement **Luciole.exe**. Il vérifie les versions stables sur GitHub, télécharge et vérifie le ZIP Windows et son SHA-256 ; le lancement de la nouvelle version demande votre accord. L'original, les favoris, l'historique et les réglages sont conservés. Une indisponibilité de GitHub n'empêche pas de lancer la version installée. Choisir la langue de l'application et le monde du marché dans le lanceur (anglais par défaut ; lanceur anglais/français, autres langues de l'application avec lanceur en anglais). Cliquer sur Lancer Luciole lorsque tout est prêt, et garder le dossier App à côté. `App/Luciole.cmd` reste le lanceur de secours. ACT et le SDK .NET ne sont pas nécessaires pour le ZIP Windows.

Si un client compatible est ouvert et qu’aucun flux Deucalion n’est déjà actif, le collecteur Luciole `Deucalion.exe` demande l’autorisation UAC de Windows. Seul le collecteur est élevé. En cas de refus, relancer Luciole pour réessayer. ACT n’est pas requis si l’initialisation réussit. Ne pas désactiver les protections de sécurité.

Utiliser App/Luciole.cmd --diagnose pour afficher la version Python sélectionnée et le runtime .NET effectivement utilisé sans lancer le jeu.

Les onglets Combat/Farm suivent automatiquement les changements confirmés de catégorie de job dans les deux sens. La sélection manuelle reste valable jusqu'au prochain changement de catégorie.

### Installation depuis les sources (Windows x64)

Installer [Python 3.13-3.15](https://www.python.org/downloads/windows/) avec Tkinter et le [SDK .NET 10](https://dotnet.microsoft.com/fr-fr/download/dotnet/10.0) depuis les sites officiels. Le collecteur cible net8.0 pour la compatibilité ascendante et utilise le runtime stable installé le plus récent (8 ou ultérieur). Pour une nouvelle installation, choisir .NET 10 LTS ; .NET 8 et 9 ne bénéficient plus du support Microsoft.

1. Cloner ou télécharger ce dépôt dans un dossier.
2. Depuis ce dossier, exécuter :

   ```powershell
   py scripts/build_catalogs.py
   dotnet build collector/src/Collector.csproj --configuration Release --output collector/bin
   ```

3. Récupérer Deucalion 1.5.1 séparément depuis sa [publication officielle](https://github.com/ff14wed/deucalion/releases/tag/1.5.1). Vérifier le SHA-256 indiqué dans la section anglaise avant de déposer la DLL dans `collector/bin/deucalion-1.5.1.dll`. La DLL n'est pas redistribuée ; le Setup.cmd du ZIP Windows la télécharge uniquement après confirmation explicite. La version du jeu est vérifiée.
4. Vérifier les prérequis sans lancer Luciole avec `Luciole.cmd --check`, puis compiler le lanceur graphique avec `py -c "from pathlib import Path; from scripts.package_release import build_launcher; build_launcher(Path('Luciole.exe').resolve())"` et ouvrir directement `Luciole.exe`. Aucun raccourci à générer.

Les catalogues sont générés localement à partir des CSV de référence ; ils ne sont pas inclus dans le dépôt et ne relèvent pas de sa licence GPL.

### Tests hors jeu

```powershell
py -m unittest discover -s tests -v
```

Les tests utilisent des événements fictifs et ne nécessitent ni jeu en cours, ni Deucalion. Ne pas publier de journaux réels, captures de paquets ni données de joueurs.

### Documentation et crédits

[Manuel bilingue](ReadMe.txt) · [Technologies, API et licences tierces](THIRD_PARTY_NOTICES.md) · [Licence GPL-3.0](LICENSE) · [Historique des versions](CHANGELOG.md).

Développé par **Ozzlo** · [GitHub](https://github.com/julienlegac) · [X](https://x.com/Ozzlo_) · [Instagram](https://www.instagram.com/ozzlo/)

### Icon sources / Sources des icônes

The item icons are requested from [XIVAPI v2](https://v2.xivapi.com/docs/guides/assets/) and job pictograms from [XIVAPI ClassJob Icons](https://github.com/xivapi/classjob-icons). They are cached locally, not bundled; game artwork remains the property of its respective rights holders. / Les icônes sont récupérées à la demande et conservées dans le cache local, sans être redistribuées dans le dépôt.

### Animated avatars
Luciole includes original job-inspired artwork for all 42 classes and jobs, including crafting and gathering, with two appearance variants. Choose the male or female symbol under Settings > General; the choice is remembered locally. Avatars breathe, react to combat events, and animate on new gathering or crafting receipts. No additional image library or game asset download is required. Automatic appearance selection is not enabled until the current game protocol is verified.

### Avatars animés
La nouvelle interface comprend 84 avatars originaux, deux variantes pour chacune des 42 classes et métiers, ainsi qu'une mascotte d'attente. Le choix masculin/féminin se fait dans Paramètres > Général et est mémorisé localement. Les sprites sont chargés individuellement pour maintenir la fluidité. La sélection automatique n'est pas encore activée.

### Combat scoring / Calcul du score de combat

DPS, Tank and Heal rank every observed player by DPS, enemy single-target hits received, and HPS respectively. Effective HPS (eHPS) is used only when all relevant direct heals have sufficient matching HP confirmations. When data is incomplete, the ranking explicitly uses raw HPS; overheal is shown for the confirmed subset only (with coverage) when possible; without any confirmation it remains unavailable, never guessed. The MVP compares each player with their own role's average: each metric is 100 × square root(player value / same-role average), capped at 150. DPS uses damage alone; tanks use 65% targeted enemy hits and 35% DPS; healers use 80% healing and 20% DPS. When a tank or healer is alone in that role, its primary metric is normalized against a 75% share of the team's observed primary metric (square-root curve capped at 125 points); the usual role weights still apply. This is a relative heuristic, not a job performance benchmark. The final score is divided by (1 + 0.1 × KOs). A ~ on a healer score means healing was measured raw, not as confirmed effective healing. It is a relative contribution indicator, not an absolute skill or mitigation rating. The top four are global. Duty sessions accumulate across pulls and internal zoning; leaving the duty closes the session. Only identities observed in the current live duty are retained.

DPS, Tank et Heal classent tous les joueurs observés par DPS, coups ennemis monocibles reçus et HPS. Les HPS utiles (eHPS) ne sont utilisés que si les soins concernés disposent de confirmations de PV suffisantes. Sinon le classement indique les HPS bruts et l'overheal est affiché pour les soins confirmés uniquement (avec leur couverture) si possible ; sans confirmation, il reste indisponible. Le MVP compare chaque joueur à la moyenne de son rôle : chaque métrique vaut 100 × racine carrée(valeur du joueur / moyenne du rôle), plafonnée à 150. Le DPS utilise les dégâts seuls ; le tank 65 % de coups ciblés et 35 % de DPS ; le heal 80 % de soins et 20 % de DPS. Un tank ou heal seul dans son rôle est évalué sur sa part de la métrique principale observée dans le groupe : référence de 75 %, courbe en racine carrée plafonnée à 125 points, avec la pondération habituelle du rôle. Cet indicateur relatif ne constitue pas un benchmark de job. Le score final est divisé par (1 + 0,1 × K.O.). Un ~ sur un score heal indique des soins bruts plutôt que des soins utiles confirmés. Il mesure une contribution relative et non un niveau absolu ni la mitigation. Le top 4 est global. Le donjon cumule les combats et les transitions internes ; sa sortie clôture la session. Seules les identités observées pendant le donjon en cours sont conservées.

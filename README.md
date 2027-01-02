# Luciole · FFXIV Meter

**Version 2.0.4 — Obsidian & Champagne** · [Windows x64 release](https://github.com/julienlegac/Luciole/releases/tag/v2.0.4)

**English** · [Français](#français) · [Offline bilingual manual](ReadMe.txt) · [Wiki / Installation](https://github.com/julienlegac/Luciole/wiki/Installation) · [Troubleshooting](https://github.com/julienlegac/Luciole/wiki/Troubleshooting)

Luciole is Ozzlo's independent Windows overlay for Final Fantasy XIV, with a combat meter and a gathering/crafting value tracker.

> **Important:** Square Enix does not authorize third-party tools. Using Luciole can result in account penalties. Read-only behavior does not imply authorization. [Official Square Enix notice](https://fr.finalfantasyxiv.com/lodestone/topics/detail/db4c60cfe917201c4cf8c03e82102503ae5d3b34). Offline tests use fictional data only.
>
> Luciole is intended for informational and personal use only, to help you understand your performance and improve at your own pace. Never use its statistics or rankings to shame, harass, belittle or exclude other players. The figures are indicative and do not reflect every aspect of a player's contribution. Keep your analyses private and respect other players.

## Features
- Live combat statistics by role, companion metrics, raw HPS, player details and local fight history. Job summon damage and healing are credited to the owner when its pet type and player link are observed; chocobos remain separate, and uncertain ownership is not guessed.
- All players in each metric ranking, plus a global top-four MVP based on role contribution. The 2.0 role score uses damage for DPS; tank weights are 35% shared aggro proxy, 15% individual participation, 30% verified mitigation and 20% damage; healer weights are 80% effective healing and verified shield absorption, 20% damage. The common KO penalty applies to all roles. Missing components and provisional scores are marked; the personal rank remains available outside the top four.
- Obsidian & Champagne responsive interface across Combat, Professions, Leveling, History, Coach and Settings: shared desktop navigation, compact scrolling, authentic job and item icons, and clickable breadcrumbs. History shows chronological fight cards and a sortable/paginated table of recorded actor metrics; clicking a row opens the recorded actor detail.
- History > fight details > Timeline: elapsed time from the first observed effect, your confirmed executed actions (excluding auto-attacks), and observed K.O.s of players already present in the battle. Filters show actions, intervals ≥ 5 seconds between observed personal actions, or K.O.s. Intervals are not proof of inactivity, and never cross encounter/zone/job boundaries or your K.O. Up to 4,000 events for each of the latest 200 battles are retained locally; older or expired timelines are unavailable, and a capped timeline is labeled partial. No raw packets or parser sequence IDs are stored.
- History > fight details > **Combat report**: preview recorded participant metrics, estimated role-relative MVP and factual contributions. Anonymized by default; real names are an explicit opt-in and context may still identify a session. Export a standalone local HTML report, with no automatic sharing or network links; print it from the browser to save a PDF. No raw traffic, identifiers or hidden player names are exported. Missing legacy metrics stay unknown; a complete party is not assumed.
- History > fight details > player > **Review**: measured strengths, areas to review and data limitations for each recorded player. At least 50% verified direct overheal is a descriptive review flag, not a skill target. K.O. causes, mitigation totals, mechanics, gear and inactivity are not inferred. Missing historical data remains unknown.
- Overheal uses verified direct action healing only (excess / raw amount). Unmatched, zero-sequence or delayed conflicting HP results do not confirm a heal. Partial coverage is labelled; Review shows the possible direct-overheal range, not an extrapolation. Periodic healing and shield absorption are not attributed. History uses recorded session effects while live combat filters hostile windows. Older records are not recalculated.
- History > fight details > Performance trend: compare up to 20 prior recordings including the selected fight, for the same mapped duty, confirmed character, combat job, observed level (if recorded) and observed outcome category. DPS, HPS, K.O.s and role-specific DTPS/eHPS are shown with changes against the previous recorded fight and a selectable trend chart. Whole-duty statistics are not single-boss statistics; unknown levels and older unknown outcomes are separate, gear and actual sync level are not verified. Auto recognizes explicit level-sync confirmations when received before combat in the current duty; otherwise it remains undetermined. No automatic unsynced inference; select Synced or Unsynced manually to partition comparisons, or return to Auto to remove the override. Labels are local annotations, never inferred from DPS or level. Open-world, live, short and mixed-context records are excluded. Data remain local.
- Your confirmed character is highlighted in gold in the rankings and combat history. Drag the ranking tabs to reorder them; your preference is saved locally.
- Professions session totals, NQ/HQ separation, item job sources, indicative Universalis pricing and same-data-center comparisons. Direct receipts are tracked while FFXIV runs; native log fallback is deferred until the game and launcher have exited to avoid file-save conflicts.
- Recent unit-price sales charts for items and ingredients, separated by HQ/NQ and market World; hover to inspect the price, date and quantity.
- Coach in combat history: private job-specific rotation advice from observed executed action IDs, utility skills, GCD chains, level-compatible reference combos, conditional cooldown review, defensive and healing observations. The normal duty sync ceiling and reported job level limit advice; observed higher-level actions override that ceiling without assuming an exact sync. No resource gauge inference or absolute grade. Old records without action sequences remain informational. Coach reviews remain aggregate; the separate local timeline records only bounded observed events. [Official FFXIV job guides](https://na.finalfantasyxiv.com/jobguide/battle/).
- Professions > Recipes: 13,892 recipes, eight crafting jobs, inline search, level groups, ingredient quantities and average prices; NQ/HQ output and estimated gross margin before fees. NQ ingredients are assumed, missing quotes remain unknown.
- Professions > Catalog > Resources: 4,347 gatherable entries for Miner, Botanist and Fisher, grouped by level with live search and World-specific market prices. Star recipes/resources to save local favorites. Demand highlights observed sales of at least 50 units and 5 transactions per day on at least 10 of the past 14 rolling days; the Demand filter fills progressively as histories are verified. Observed crowdsourced data is not a sales guarantee; stale or incomplete history may limit results.
- Leveling tab: adapts to the confirmed job and observed level, with manual override. Shows appropriate leveling dungeons, daily roulettes, normal raids/trials, hunting log targets and approximate FATE zones. For crafting/gathering: supply deliveries, leves, collectables and level-compatible recipes or resources with detail links. Verify access, gear and actual availability.
- Clickable breadcrumbs in nested views: jump straight back to a parent instead of retracing each screen.
- Responsive Obsidian & Champagne Professions dashboard, with session value, quantities and last receipt, searchable/filterable inventory and the original resource pictograms.
- Four direct Professions shortcuts: Catalog (recipes/resources), Opportunities, Plan craft and Craft coach. Both craft tools share the **Plan & Craft coach** job/recipe picker. Tracker returns to the ledger.
- Professions > Opportunities: screen recipes or gatherable items by job, level, quality and minimum observed transactions in each of two rolling seven-day periods. Ranks a bounded sample (up to 24 exact history checks) by estimated gross margin and demand; not an exhaustive market ranking or a sales guarantee.
- Professions > Plan craft (or recipe detail): enter desired output, NQ stock and estimated buy/sell tax rates. Calculate required materials, missing quantities, cash outlay and estimated net margin including stock replacement value. Actual stack sizes and fees vary; missing quotes remain unknown. Copy the shopping list.
- Professions > Craft coach (or recipe detail): supported, confirmed live crafting stats can prefill editable inputs; enter job level, Craftsmanship, Control, CP, initial quality and whether Manipulation is unlocked. Suggest a manually executed rotation with simulated progress, quality, durability and CP at each step. Durability may reach zero on the finishing action only; otherwise the craft fails. Quality prioritized among feasible complete plans; Trained Perfection is modeled when unlocked. Maximum quality and HQ are not guaranteed. Normal conditions only; expert/adjustable recipes are unsupported. Verify in trial synthesis; no game automation. After a successful simulation, **Macro** generates individually copyable native FFXIV macros (up to 20 lines each, game-client language FR/EN/DE/JA). If several blocks are required, the numbered tabs and individual copy buttons show the total and which block was copied; paste into separate game macros and execute every block manually in order. Verify in trial synthesis first.
- Unmet crafting prerequisites display current and minimum required numbers. When Craftsmanship or Control is below the recipe requirements, **Equipment suggestions** shows compatible craftable/tradeable candidates per equipment slot, their NQ/HQ item stats (before materia), crafting job/level and recipe-book requirements, and Lodestone links. Current equipment is not read, so this is not a predicted gain, an optimized loadout or a guarantee of meeting the requirements. Unverified scrip, quest or vendor acquisition routes are excluded. Run Setup to generate the local pinned equipment catalog.
- Until the current character/job is confirmed, Luciole shows the original waiting sprite. Animated job sprites react to observed attacks, given/received healing, hits, KOs and revival. Recognized buff and shield changes trigger independent visual pulses; these are cosmetic, not measured damage mitigation.
- Adjustable overlay, native Windows taskbar minimize/restore, keyboard shortcuts, animated sprites and a cache panel. Luciole is always independently movable across monitors, stays on top only when the verified FFXIV game window is foreground, and does not force itself above other applications. The close icon is centered. Its desktop position is remembered.
- English on first launch, 100 interface languages and flag selection. Some translations are machine-assisted and not native-speaker reviewed.

## Download and quick start (Windows x64)

1. Download **Luciole-2.0.4-Windows-x64.zip** from the [2.0.4 release](https://github.com/julienlegac/Luciole/releases/tag/v2.0.4), not the automatically generated source archive.
2. Extract the entire ZIP into its own folder. Install [Python 3.13-3.15 x64 with Tkinter](https://www.python.org/downloads/windows/) and [.NET Runtime x64, 10 LTS recommended](https://dotnet.microsoft.com/en-us/download/dotnet/10.0) if they are missing.
3. Double-click **Luciole.exe** (blue logo) next to the App folder. The graphical launcher shows prerequisite status, official installer download progress and GitHub update progress. If Python or .NET is missing, it offers to download SHA-256-pinned official installers with explicit confirmation and normal Windows prompts. Official download pages remain available as a fallback. On the first run or when a required catalog is new, it offers to prepare game data; the manual setup is in `App/Setup.cmd`. Read the warning, then explicitly confirm if you want to retrieve the public game catalog data and the official Deucalion 1.5.1 DLL. The DLL is verified against the pinned SHA-256. No game is launched during setup.
4. On subsequent runs open **Luciole.exe** directly. It checks GitHub for a newer stable Windows release, downloads the exact ZIP and verifies both GitHub asset digests and the supplied SHA-256. Accept the prompt to launch the new version; the original installation and local data remain intact. If GitHub is unavailable, the current or previously accepted version remains usable. Choose your application language and market World in the launcher (English by default; launcher English/French, other app locales use English in the launcher). Click Launch Luciole when ready. Keep the App folder next to it. `App/Luciole.cmd` remains the fallback launcher. You do not need ACT or the .NET SDK for the Windows release.

If a compatible game client is running and no Deucalion stream exists, the Luciole helper `Deucalion.exe` requests standard Windows UAC consent. Only the helper runs elevated. If declined, restart Luciole to try again. No ACT is required when the helper initializes successfully. Do not disable security protections.

**Unexpected closure or frozen overlay:** Insert minimizes Luciole; restore it from the taskbar. End no longer exits the overlay. To report a problem, include the time of the incident and the optional `%LOCALAPPDATA%\Luciole.overlay.log` (plus `.log.1` if present). The bounded local log records lifecycle events, exception types and code locations, not character names, game events or exception messages. It is not automatically sent.
**Return to game:** with Luciole focused, ZQSD / WASD switches focus back to FFXIV without forwarding the key. Left-stick return for XInput-compatible controllers is also enabled by default. Both can be disabled separately in Settings > Hotkeys; text fields and shortcut capture are excluded. If Windows denies focus or no unambiguous game window exists, nothing happens.

**Windows Defender / client data could not be saved:** Controlled Folder Access (ransomware protection) can block FFXIV from writing its own configuration after a third-party module is loaded. The launcher checks compatibility without administrator privileges and warns when folder protection is detected. Luciole never modifies Defender settings or grants itself access. If the game displays the save error, check Windows Security > Protection history, then close Luciole and fully restart FFXIV to verify saving without the collector. Keep Defender enabled. Any decision to trust the specific, verified game executable affects all code loaded inside it and must be made knowingly by the user; a restart of FFXIV is required after a change. See [Microsoft's guidance](https://learn.microsoft.com/en-us/defender-endpoint/controlled-folder-access-configure).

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

**Version 2.0.4 — Obsidian & Champagne** · [Téléchargement Windows x64](https://github.com/julienlegac/Luciole/releases/tag/v2.0.4)

[Wiki / Installation](https://github.com/julienlegac/Luciole/wiki/Installation) · [Dépannage](https://github.com/julienlegac/Luciole/wiki/Troubleshooting) · [Manuel hors ligne](ReadMe.txt)

Luciole est un overlay Windows indépendant pour Final Fantasy XIV qui réunit un compteur de statistiques de combat et un suivi de valeur des récoltes et fabrications.

> **Avertissement :** Square Enix n'autorise pas les outils tiers. L'utilisation de Luciole peut exposer le compte à des sanctions. La lecture seule ne garantit pas une autorisation. [Avis officiel](https://fr.finalfantasyxiv.com/lodestone/topics/detail/db4c60cfe917201c4cf8c03e82102503ae5d3b34).
>
> Luciole est destiné à un usage strictement informatif et personnel, pour comprendre ses performances et progresser à son rythme. Les statistiques et classements ne doivent en aucun cas servir à dénigrer, humilier, harceler ou exclure d'autres joueurs. Les chiffres sont indicatifs et ne reflètent pas tous les aspects de la contribution d'un joueur. Gardez vos analyses privées et respectez les autres joueurs.

### Fonctionnalités
- Statistiques de combat par rôle, compagnons, HPS bruts, fiches et historique local.
- Tous les joueurs dans chaque classement et un top 4 MVP global selon la contribution au rôle.
- Historique > détail du combat > Chronologie : temps écoulé depuis le premier effet observé, vos actions exécutées confirmées (hors attaques automatiques) et K.O. observés des joueurs déjà présents dans le combat. Filtres : actions, intervalles ≥ 5 secondes entre vos actions observées, K.O. Un intervalle ne prouve pas une inactivité et ne traverse jamais une fenêtre de combat, un changement de zone/métier ou votre K.O. Conservation locale : 4 000 événements par combat pour les 200 derniers combats ; chronologie ancienne ou expirée indisponible, limite atteinte signalée. Aucun paquet brut ni identifiant de séquence enregistré.
- Historique > détail du combat > **Rapport de combat** : aperçu des métriques des participants enregistrés, MVP historique relatif au rôle et contributions factuelles. Anonymisé par défaut ; noms réels sur choix explicite, le contexte pouvant rester identifiable. Export local HTML autonome, sans partage automatique ni liens réseau ; imprimable en PDF depuis le navigateur. Aucun paquet brut, identifiant ni nom caché exporté. Les valeurs anciennes manquantes restent N/D ; le groupe complet n’est pas supposé connu.
- Historique > détail du combat > personnage > **Bilan** : points forts mesurés, axes à revoir et limites des données pour chaque joueur enregistré. Le seuil descriptif de 50 % de soins directs excédentaires vérifiés ne définit pas un objectif de performance. Causes de K.O., mitigation totale, mécaniques, équipement et inactivité ne sont pas déduits. Les anciennes données manquantes restent inconnues.
- Overheal : soins directs d’action vérifiés uniquement (excédent / montant brut). Les résultats PV non appariés, de séquence nulle ou tardifs contradictoires ne valident pas un soin. La couverture partielle est indiquée ; le Bilan montre la fourchette possible des soins directs excédentaires, sans extrapolation. Soins périodiques et absorption des boucliers non attribués. L’historique retient les effets de la session ; le direct filtre les fenêtres hostiles. Les anciens enregistrements ne sont pas recalculés.
- Historique > détail du combat > Évolution : comparaison de 20 enregistrements au maximum, combat choisi inclus, pour la même instance identifiée, le même personnage confirmé, job, niveau observé (si enregistré) et catégorie de résultat observé. DPS, HPS, K.O. et DTPS/eHPS selon le rôle, écarts avec le combat précédent et courbe sélectionnable. Les statistiques concernent toute l’instance, pas un boss isolé ; niveaux inconnus et anciens résultats inconnus sont séparés, équipement et niveau réel de synchro non vérifiés. Auto reconnaît une confirmation explicite de synchronisation reçue avant le combat dans l’instance actuelle ; sinon le mode reste indéterminé. Aucun mode désynchronisé déduit automatiquement ; choisissez Synchronisé ou Désynchronisé manuellement pour séparer les comparaisons, ou revenez en Auto pour supprimer l’annotation. Ces choix locaux ne sont jamais déduits du DPS ou du niveau. Combats hors instance, en cours, trop courts et contextes mixtes exclus. Données locales.
- Ton personnage identifié est surligné en doré dans les classements et l'historique des combats. Glisse les onglets pour les réorganiser ; leur ordre est enregistré localement.
- Les dégâts et soins des invocations de job sont attribués à leur propriétaire si le type d'acteur et le lien joueur sont observés. Les chocobos restent distincts et les liens ambigus ne sont pas devinés.
- Quantités cumulées, NQ/HQ séparés, métiers possibles, estimations Universalis et comparaison interserveurs dans un centre de données. Le suivi direct reste actif en jeu ; les journaux natifs ne sont réconciliés qu'après fermeture du jeu et de son lanceur pour éviter les conflits de sauvegarde.
- Coach dans l'historique : analyse personnelle par job, actions réellement observées, combos, interruptions de GCD, temps de recharge conditionnels, compétences de soutien et observations défensives/soins. Conseils limités au niveau et au contenu observés ; les séquences manquantes et jauges ne sont pas inventées. Les anciens combats sans séquence restent informatifs.
- Métiers > Recettes : 13 892 recettes, huit métiers, recherche en direct, tranches de niveaux, quantités et prix moyens des ingrédients, produit NQ/HQ et marge brute estimée avant frais. Ingrédients supposés NQ ; cotations manquantes non estimées.
- Professions > Catalogue > Ressources : 4 347 entrées de récolte (mineur, botaniste, pêcheur), par niveau, avec recherche et prix du monde choisi. Étoiles pour les favoris locaux des recettes et ressources. Le badge Demande indique au moins 50 unités et 5 transactions par jour sur au moins 10 des 14 derniers jours glissants ; le filtre se remplit progressivement après vérification. Données communautaires indicatives, éventuellement incomplètes.
- Onglet Progression : job et niveau détectés, modifiables manuellement. Donjons de leveling, missions aléatoires, raids/défis normaux, cibles du bestiaire et zones d'ALÉA indicatives ; livraisons, mandats, collectionnables, recettes et ressources accessibles par niveau. Vérifier les accès, l'équipement et la disponibilité.
- Fil d'Ariane cliquable dans les vues imbriquées : retour direct au niveau choisi.
- Accueil Métiers Obsidian & Champagne : barre latérale en grand, résumé en compact, valeur, quantités et dernier gain ; inventaire avec recherche, filtre de métier et icônes originales.
- Quatre raccourcis directs dans Métiers : Catalogue (recettes/ressources), Opportunités, Planifier et Coach artisanat. Les deux outils partagent le sélecteur commun **Planifier & Coach artisanat** ; Suivi ramène au tableau.
- Métiers > Opportunités : filtrer recettes ou ressources par métier, niveau, qualité et nombre minimal de transactions observées sur chacune de deux semaines glissantes. Classement sur un échantillon limité (24 historiques vérifiés au plus), selon la marge brute estimée et la demande ; aucune garantie de vente.
- Métiers > Planifier (ou fiche recette) : saisir la quantité souhaitée, le stock NQ et les frais d'achat/vente estimés. Calcul des composants nécessaires, quantités manquantes, dépense et marge nette estimée en incluant la valeur du stock. Lots et frais réels variables ; prix absents non estimés. Liste de courses copiable.
- Métiers > Coach artisanat (ou fiche recette) : les statistiques d'artisanat confirmées peuvent préremplir les champs modifiables ; saisir niveau, habileté, contrôle, PS, qualité initiale et déblocage de Manipulation. Rotation manuelle proposée avec progression, qualité, solidité et PS simulés à chaque action. La solidité peut atteindre 0 uniquement sur l'action qui termine la synthèse ; avant cela, c'est un échec. Qualité prioritaire parmi les rotations qui terminent la synthèse ; Main suprême est prise en compte si débloquée. Qualité maximale et HQ non garantis. États normaux uniquement ; recettes expertes/ajustables non prises en charge. Vérifier en synthèse d'essai ; aucune automatisation du jeu. Après une simulation réussie, **Macro** génère des macros natives FFXIV copiables bloc par bloc (20 lignes au maximum, langue du client FR/EN/DE/JA). Si plusieurs blocs sont nécessaires, les onglets numérotés et copies séparées précisent le nombre et le bloc copié. Coller dans des macros distinctes en jeu, exécuter tous les blocs manuellement dans l'ordre et vérifier d'abord en synthèse d'essai.
- Les prérequis non remplis affichent les valeurs actuelles et minimales. Si l’habileté ou le contrôle est inférieur aux prérequis, **Équipements conseillés** présente des objets fabricables/échangeables compatibles par emplacement, leurs statistiques NQ/HQ (hors matérias), le métier/niveau de fabrication et les livres de recettes requis, avec liens vers le Lodestone. Luciole ne lit pas l’équipement porté : aucun gain prédit, ensemble optimal ou prérequis garanti. Les voies d’obtention par assignats, quête ou marchand non vérifiées sont exclues. Relancer Setup pour générer le catalogue local épinglé.
- Tant que le personnage et son job ne sont pas confirmés, Luciole affiche le personnage d'attente original. Les sprites animés réagissent aux attaques, soins donnés ou reçus, impacts, K.O. et résurrection. Boucliers et buffs reconnus déclenchent des effets indépendants, purement visuels, sans estimer les dégâts évités.
- Refonte Obsidian & Champagne de l'ensemble des vues : navigation latérale, mode compact défilable, icônes de métiers et objets, historique chronologique avec tableau de statistiques triable et colonnes paginées, détail d'acteur cliquable, Coach personnel et cinq onglets de paramètres.
- MVP : DPS 100 % dégâts ; tank 35 % indice d'aggro collective, 15 % participation individuelle, 30 % mitigation vérifiée, 20 % dégâts ; heal 80 % soins utiles et absorption vérifiée des boucliers, 20 % dégâts. Pénalité K.O. commune, données manquantes signalées et rang personnel visible hors du top 4.
- Fenêtre ajustable, premier plan réservé au client FFXIV vérifié, croix centrée, réduction/restauration dans la barre des tâches Windows, raccourcis, sprites et gestion du cache.
- Anglais au premier lancement, 100 langues et drapeaux. Certaines traductions automatiques n'ont pas été relues par un locuteur natif.

### Téléchargement et installation rapide (Windows x64)

1. Télécharger **Luciole-2.0.4-Windows-x64.zip** depuis la [release 2.0.4](https://github.com/julienlegac/Luciole/releases/tag/v2.0.4), et non l'archive des sources générée automatiquement.
2. Extraire entièrement le ZIP dans un dossier. Installer [Python 3.13-3.15 x64 avec Tkinter](https://www.python.org/downloads/windows/) et le [runtime .NET x64, 10 LTS recommandé](https://dotnet.microsoft.com/fr-fr/download/dotnet/10.0) s'ils manquent.
3. Double-cliquer sur **Luciole.exe** (logo bleu) à côté du dossier App. Le lanceur graphique affiche l'état des prérequis, la progression des téléchargements des installateurs officiels et des mises à jour GitHub. Si Python ou .NET manque, les installateurs officiels sont téléchargés après votre accord, vérifiés par SHA-256 puis ouverts, sans masquer les demandes Windows. Les sites officiels restent disponibles en secours. Au premier lancement ou si un nouveau catalogue est requis, il propose de préparer les données du jeu ; la configuration manuelle est dans `App/Setup.cmd`. Lire l'avertissement et confirmer explicitement le téléchargement des catalogues publics et de la DLL officielle Deucalion 1.5.1, vérifiée par SHA-256. Aucun jeu n'est lancé durant cette configuration.
4. Aux lancements suivants, ouvrir directement **Luciole.exe**. Il vérifie les versions stables sur GitHub, télécharge et vérifie le ZIP Windows et son SHA-256 ; le lancement de la nouvelle version demande votre accord. L'original, les favoris, l'historique et les réglages sont conservés. Une indisponibilité de GitHub n'empêche pas de lancer la version installée. Choisir la langue de l'application et le monde du marché dans le lanceur (anglais par défaut ; lanceur anglais/français, autres langues de l'application avec lanceur en anglais). Cliquer sur Lancer Luciole lorsque tout est prêt, et garder le dossier App à côté. `App/Luciole.cmd` reste le lanceur de secours. ACT et le SDK .NET ne sont pas nécessaires pour le ZIP Windows.

Si un client compatible est ouvert et qu’aucun flux Deucalion n’est déjà actif, le collecteur Luciole `Deucalion.exe` demande l’autorisation UAC de Windows. Seul le collecteur est élevé. En cas de refus, relancer Luciole pour réessayer. ACT n’est pas requis si l’initialisation réussit. Ne pas désactiver les protections de sécurité.

**Fermeture ou blocage inattendu :** Inser réduit Luciole ; restaurez-le depuis la barre des tâches. Fin ne ferme plus l’overlay. Pour signaler un problème, indiquez l’heure de l’incident et joignez si possible `%LOCALAPPDATA%\Luciole.overlay.log` (et `.log.1` si présent). Ce journal local de taille limitée contient les événements de fonctionnement, types d’exceptions et emplacements du code, sans noms de personnages, événements du jeu ni messages d’exception. Il n’est jamais transmis automatiquement.
**Retour au jeu :** lorsque Luciole a le focus, ZQSD / WASD redonne le focus à FFXIV sans transmettre la touche. Le retour par le stick gauche des manettes compatibles XInput est également activé par défaut. Les deux options sont désactivables séparément dans Paramètres > Raccourcis ; la saisie de texte et l'enregistrement de raccourcis sont exclus. Si Windows refuse le focus ou si aucune fenêtre du jeu n'est identifiée sans ambiguïté, rien ne se passe.

**Windows Defender / sauvegarde des données du client impossible :** le contrôle d'accès aux dossiers (protection contre les rançongiciels) peut bloquer l'écriture des configurations de FFXIV après le chargement d'un module tiers. Le lanceur vérifie la compatibilité sans droits administrateur et avertit lorsqu'il détecte cette protection. Luciole ne modifie jamais Defender et ne s'accorde aucune autorisation. En cas d'erreur, consulter Sécurité Windows > Historique de protection, fermer Luciole puis redémarrer entièrement FFXIV pour vérifier la sauvegarde sans collecteur. Garder Defender actif. Toute décision d'autoriser l'exécutable précis et vérifié du jeu concerne également les modules chargés dans son processus ; elle appartient à l'utilisateur et nécessite de redémarrer FFXIV. Voir la [documentation Microsoft](https://learn.microsoft.com/fr-fr/defender-endpoint/controlled-folder-access-configure).

Utiliser App/Luciole.cmd --diagnose pour afficher la version Python sélectionnée et le runtime .NET effectivement utilisé sans lancer le jeu.

Les onglets Combat/Métiers suivent automatiquement les changements confirmés de catégorie de job dans les deux sens. La sélection manuelle reste valable jusqu'au prochain changement de catégorie.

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

DPS, Tank and Heal rank every observed player by DPS, enemy single-target hits received, and HPS respectively. For MVP, damage uses a role-relative square-root curve capped at 100; tank: 35% shared aggro proxy, 15% individual participation, 30% verified mitigation, 20% damage. Aggro counts observed enemy basic single-target attacks and individually verified, territory-scoped tankbusters (initially Singularity Reactor normal/extreme); unclassified and multi-target attacks are excluded. The shared criterion uses a 75% team coverage reference, individual participation is normalized against same-role peers. Healer: 80% effective healing and verified shield absorption, 20% DPS. When healing results are incomplete, observed useful HPS lies between the confirmed useful amount and raw healing minus confirmed overheal; the provisional ranking uses the upper bound consistently for every healer, never extrapolating the overheal sample. The UI shows the range, personal rank outside the top four and a component breakdown. Mitigation and attributed absorption remain N/A when unmeasurable; fresh full-status snapshots can report personal protection at checked tank-directed hits and observed shield status grants, but these are not estimates of avoided damage and do not award extra points. Missing criteria are excluded and available weights renormalized; ~ indicates partial evidence. All scores are divided by (1 + 0.1 × KOs). No player's death is automatically attributed to another. Top four global and personal rank are informational, not an absolute skill rating. Duty sessions accumulate across pulls and internal zoning; leaving the duty closes the session.

DPS, Tank et Heal classent tous les joueurs observés par DPS, coups ennemis monocibles et HPS. Pour le MVP, les dégâts utilisent une courbe relative au rôle en racine carrée plafonnée à 100 ; tank : 35 % indice d'aggro collective, 15 % participation individuelle, 30 % mitigation vérifiée, 20 % dégâts. L'aggro compte les attaques ordinaires ennemies monocibles et les tankbusters vérifiés par zone (initialement Réacteur de singularité normal/extrême) ; attaques non classées et multicibles exclues. La couverture collective est normalisée sur une référence de 75 %, la participation individuelle selon les pairs du rôle. Heal : 80 % soins utiles et absorption vérifiée des boucliers, 20 % DPS. Si les résultats de soins sont incomplets, les HPS utiles sont bornés par les soins utiles confirmés et les soins bruts moins l'overheal confirmé ; le classement provisoire utilise uniformément la borne haute, sans extrapoler le taux d'overheal de l'échantillon. L'interface affiche la fourchette, le rang personnel même hors top 4 et le détail des points. Mitigation et absorption attribuable restent N/D si elles ne sont pas mesurables ; les instantanés de statuts récents permettent d'observer les protections personnelles sur les coups vérifiés et les boucliers observés, mais ne chiffrent pas les dégâts évités et n'ajoutent pas de points. Critères inconnus exclus et poids disponibles renormalisés ; ~ signale un score partiel. Tous les scores sont divisés par (1 + 0,1 × K.O.). La mort d'un allié n'est jamais attribuée automatiquement à autrui. Top 4 global et rang personnel indicatifs, pas un jugement de compétence. Le donjon cumule combats et transitions internes ; sa sortie clôture la session.

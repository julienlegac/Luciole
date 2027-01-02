LUCIOLE (FFXIV METER) — 2.0.5 / Obsidian & Champagne
Windows x64 / version stable : https://github.com/julienlegac/Luciole/releases/tag/v2.0.5
Developed by Ozzlo
GitHub: https://github.com/julienlegac
X: https://x.com/Ozzlo_
Instagram: https://www.instagram.com/ozzlo/

==================== ENGLISH ====================

IMPORTANT WARNING
Luciole is an external third-party tool. Square Enix does not authorize the use of third-party tools in FFXIV. Using Luciole may result in account penalties. Read-only operation does not guarantee authorization or safety. For offline testing, use fictional data only.
Official notice: https://fr.finalfantasyxiv.com/lodestone/topics/detail/db4c60cfe917201c4cf8c03e82102503ae5d3b34

Luciole is intended for informational and personal use only, to help you understand your performance and improve at your own pace. Never use its statistics or rankings to shame, harass, belittle or exclude other players. The figures are indicative and do not reflect every aspect of a player's contribution. Keep your analyses private and respect other players.

GETTING STARTED
- Windows release ZIP: extract all files, install Python and .NET Runtime if needed, double-click Luciole.exe with the blue icon, next to the App folder. It offers Setup on first run; keep App next to the launcher. Setup obtains public catalogs and verifies the official Deucalion DLL after your explicit confirmation. On launch, if no compatible Deucalion stream exists, the Luciole helper Deucalion.exe requests standard Windows UAC consent; accept only if you intend to use the third-party tool. The overlay stays unprivileged.
- Requires Windows, Python 3.13-3.15 x64 with Tkinter, and .NET Runtime x64 8 or later (10 LTS recommended for new installs).
  Python 3.13-3.15 (Windows 64-bit installer): https://www.python.org/downloads/windows/
  .NET 10 LTS Runtime (Windows x64, .NET Runtime section): https://dotnet.microsoft.com/en-us/download/dotnet/10.0
- The graphical Windows launcher lets you choose the app language and market World (English default, English/French launcher UI) and shows Python/.NET, game-data and GitHub update status, downloads SHA-256-pinned official installers after consent and displays actual download progress. Official download pages remain available. The ZIP is downloaded and verified automatically; starting the new version requires consent. The previous installation, settings, history and favorites remain intact. The main tab follows combat/farm job category changes in both directions.
- Follow the source setup instructions in README.md, build the native launcher and open Luciole.exe directly. ACT is not required.
- The portable launcher locates Python 3.13-3.15 automatically; use Luciole.cmd --diagnose to show the actual Python and .NET runtime, without game access.
- The engine folder contains the decoder, game profile and compressed catalogs.
- The collector folder contains the loader source, icons and third-party licenses. Deucalion 1.5.1 is obtained separately from upstream; binaries are not included in the repository.
- Windows Defender: the launcher warns if Controlled Folder Access may interfere with FFXIV saving its own settings after a third-party module is loaded. Luciole never changes protection settings. If saving fails, review Windows Security > Protection history and restart FFXIV without Luciole. Do not disable Defender. Any decision to authorize the verified game executable also affects loaded modules and requires a game restart.
  https://learn.microsoft.com/en-us/defender-endpoint/controlled-folder-access-configure
- Do not replace Deucalion without checking compatibility with the current game version.
- Settings, local fight history and Professions session data are stored in AppData\Local.

INTERFACE AND CONTROLS
- Your confirmed character is highlighted in gold in combat rankings and saved combat history. Drag and drop ranking tabs to reorder them; Luciole remembers the order.
- Until the current character/job is confirmed, the original waiting character is displayed.
- Insert: minimize/restore in the Windows taskbar; click the taskbar icon to restore.
- ZQSD / WASD: return focus to FFXIV while Luciole is focused (no forwarded input). XInput left-stick return is enabled by default too. Both can be disabled separately in Settings > Hotkeys. Not active in text fields or shortcut capture.
- Luciole is always independently movable; drag it to any monitor and maximize it there. It remains above FFXIV when the game is foreground, but not above unrelated applications.
- Alt+F4 or the window close button: exit. Page Up / Page Down: switch combat categories.
- Combat and Professions tabs remain accessible while waiting for data.
- The square window button maximizes within the monitor work area, preserving taskbar access; press again to restore the previous size.
- Minimizing does not stop collection. Long lists can be scrolled with the mouse wheel or vertical scrollbar.
- The first launch defaults to English. Choose from 100 interface languages using the flags in Settings. Translations are machine-assisted; game names use official translations where available, otherwise English.

COMBAT
- DPS: damage per second, total damage, critical/direct hits and KOs.
- Tank: targeted hits, damage taken, damage taken per second, DPS and KOs.
- Healer: raw HPS, total healing, DPS and KOs. Overheal is exact only with all healing confirmed; a partial sample shows its actual percentage and coverage. N/A means no confirmed heal. Effective HPS stays unavailable on incomplete data.
- Global MVP: DPS 100% damage; tank 35% shared aggro proxy, 15% individual participation, 30% verified mitigation, 20% damage; healer 80% effective healing and verified shield absorption, 20% damage. Same KO penalty for all roles. Unavailable data displays N/A and partial scores carry ~. See README.md.
- Duty sessions retain the entire run across pulls and internal zoning; only live session identities are retained.
- History: chronological fight cards, sortable fight-detail metrics with column pages, and clickable actor details. The Coach is separate from the fight table; all screens preserve recorded data. On narrow windows, use column arrows or Shift + mouse wheel for more metrics.
- History > fight details > Timeline: elapsed time from the first observed effect, your confirmed executed actions (excluding auto-attacks), and observed K.O.s of players already present in the battle. Filters show actions, intervals ≥ 5 seconds between observed personal actions, or K.O.s. Intervals are not proof of inactivity, and never cross encounter/zone/job boundaries or your K.O. Up to 4,000 events for each of the latest 200 battles are retained locally; older or expired timelines are unavailable, and a capped timeline is labeled partial. No raw packets or parser sequence IDs are stored.
- History > fight details > **Combat report**: preview recorded participant metrics, estimated role-relative MVP and factual contributions. Anonymized by default; real names are an explicit opt-in and context may still identify a session. Export a standalone local HTML report, with no automatic sharing or network links; print it from the browser to save a PDF. No raw traffic, identifiers or hidden player names are exported. Missing legacy metrics stay unknown; a complete party is not assumed.
- History > fight details > player > **Review**: measured strengths, areas to review and data limitations for each recorded player. At least 50% verified direct overheal is a descriptive review flag, not a skill target. K.O. causes, mitigation totals, mechanics, gear and inactivity are not inferred. Missing historical data remains unknown.
- History > fight details > **MVP** retains the actual live rankings (MVP, tank, DPS, healing categories), including score coverage, calculation version and session outcome. Duty snapshots cover the whole instance, not individual phases. Provisional snapshots may update until the session closes; later fights cannot replace them. Legacy summaries are explicitly recomputed from sufficient recorded inputs, or unavailable; they are not rewritten.
- Combat and History display the instance elapsed time separately from the combat duration used for DPS/HPS. Entry and victory/exit must be observed to give a complete duration; after mid-duty startup or interruption it is partial, and old records without this value show N/A. Includes downtime and internal zones, not individual boss duration.
- Overheal uses verified direct action healing only (excess / raw amount). Unmatched, zero-sequence or delayed conflicting HP results do not confirm a heal. Partial coverage is labelled; Review shows the possible direct-overheal range, not an extrapolation. Periodic healing and shield absorption are not attributed. History uses recorded session effects while live combat filters hostile windows. Older records are not recalculated.
- History > fight details > Performance trend: compare up to 20 prior recordings including the selected fight, for the same mapped duty, confirmed character, combat job, observed level (if recorded) and observed outcome category. DPS, HPS, K.O.s and role-specific DTPS/eHPS are shown with changes against the previous recorded fight and a selectable trend chart. Whole-duty statistics are not single-boss statistics; unknown levels and older unknown outcomes are separate, gear and actual sync level are not verified. Auto recognizes explicit level-sync confirmations when received before combat in the current duty; otherwise it remains undetermined. No automatic unsynced inference; select Synced or Unsynced manually to partition comparisons, or return to Auto to remove the override. Labels are local annotations, never inferred from DPS or level. Open-world, live, short and mixed-context records are excluded. Data remain local.
- Confirmed job summons contribute outgoing damage and healing to their player owner, never their own KOs or action cadence. Chocobos remain separate; unresolved ownership is not inferred.
- History > Coach: choose your character and job, review observed actions, combos, GCD interruptions, cooldown opportunities and utility/defensive/healing actions. Advice respects observable job level and duty sync; missing gauges/actions are never guessed. Old records without sequences remain informational; no absolute grade.
- Counting starts without changing zones. Player identity, job and territory are confirmed only from current-session events, never from old identity caches. If information is incomplete, change zones to fully initialize it.

PROFESSIONS
- The Combat / Professions tabs automatically switch when a relevant class change is confirmed, unless manually selected.
- Gathering and successful crafting quantities are accumulated across job changes in the same session. Failed and trial syntheses are not counted.
- One row per item and quality; NQ/HQ are kept separate. The possible jobs come from the gathering and recipe catalogs. A question mark means no job was found in the catalog.
- Recipes: choose a crafting job, search in the same window and expand level bands. Open a recipe to see NQ ingredient quantities and average prices, NQ/HQ result, estimated gross margin before fees; missing prices are unknown.
- Resources: browse gathering jobs by level and search for items. Click row stars to save/remove favorites. Demand uses observed 14-day histories on the selected World: at least 50 units and 5 transactions per day on at least 10 days. Filter by favorites and/or confirmed demand; verification is progressive, not a guarantee of sales.
- Clickable breadcrumbs in nested views: jump straight back to a parent instead of retracing each screen.
- Responsive Obsidian & Champagne Professions dashboard, with session value, quantities and last receipt, searchable/filterable inventory and the original resource pictograms.
- Four direct Professions shortcuts: Catalog (recipes/resources), Opportunities, Plan craft and Craft coach. Both craft tools share the Plan & Craft coach job/recipe picker. Tracker returns to the ledger.
- Professions > Opportunities: screen recipes or gatherable items by job, level, quality and minimum observed transactions in each of two rolling seven-day periods. Ranks a bounded sample (up to 24 exact history checks) by estimated gross margin and demand; not an exhaustive market ranking or a sales guarantee.
- Professions > Plan craft (or recipe detail): enter desired output, NQ stock and estimated buy/sell tax rates. Calculate required materials, missing quantities, cash outlay and estimated net margin including stock replacement value. Actual stack sizes and fees vary; missing quotes remain unknown. Copy the shopping list.
- Professions > Craft coach (or recipe detail): confirmed live crafting stats can prefill the editable inputs; enter job level, Craftsmanship, Control, CP, initial quality and whether Manipulation is unlocked. Suggest a manually executed rotation with simulated progress, quality, durability and CP at each step. Durability may reach zero on the finishing action only; otherwise the craft fails. Quality prioritized among feasible complete plans; Trained Perfection is modeled when unlocked. Maximum quality and HQ are not guaranteed. Normal conditions only; expert/adjustable recipes are unsupported. Verify in trial synthesis; no game automation. After a successful simulation, **Macro** generates individually copyable native FFXIV macros (up to 15 lines each, game-client language FR/EN/DE/JA). If several blocks are required, the numbered tabs and individual copy buttons show the total and which block was copied; paste into separate game macros and execute every block manually in order. Verify in trial synthesis first.
- Unmet crafting prerequisites display current and minimum required numbers. When Craftsmanship or Control is below the recipe requirements, **Equipment suggestions** shows compatible craftable/tradeable candidates per equipment slot, their NQ/HQ item stats (before materia), crafting job/level and recipe-book requirements, and Lodestone links. Current equipment is not read, so this is not a predicted gain, an optimized loadout or a guarantee of meeting the requirements. Unverified scrip, quest or vendor acquisition routes are excluded. Run Setup to generate the local pinned equipment catalog.
- Direct receipts are tracked while FFXIV runs; native logs are reconciled only after game and launcher exit. Some fallback receipts are deferred.
- Select your World to estimate market value. Universalis provides market data. The weighted unit-price average uses the latest 50 available sales of the selected quality (within the last 7 days), regardless of stack size.
- Click an item to compare Worlds within the same data center (listing price, average sale price and gross price difference to your selected World). Taxes, availability and actual sale volume are not guaranteed.
- Item and game catalogs: https://github.com/xivapi/ffxiv-datamining
- Market API: https://docs.universalis.app/

CACHE
Settings > Cache displays disk cache size and estimated market cache RAM usage. Clearing caches preserves combat history, the Professions session and settings.

TECHNOLOGIES, APIs AND CREDITS

Runtime and local storage:
- Python 3.13-3.15 (application and data processing): https://www.python.org/
- Tkinter / Tcl-Tk (desktop interface): https://docs.python.org/3.13/library/tkinter.html
- Python ctypes and Windows Win32 API (window positioning and hotkeys): https://docs.python.org/3.13/library/ctypes.html
  https://learn.microsoft.com/en-us/windows/win32/
- C# / .NET 8 (collector): https://learn.microsoft.com/en-us/dotnet/csharp/
  https://dotnet.microsoft.com/
- SQLite (local combat history): https://sqlite.org/
  https://docs.python.org/3.13/library/sqlite3.html
- JSON and gzip (local settings, session and compressed catalogs): https://docs.python.org/3.13/library/json.html
  https://docs.python.org/3.13/library/gzip.html

Game data collection and technical references:
- Deucalion 1.5.1 by ff14wed (third-party packet collector, GPL-3.0): https://github.com/ff14wed/deucalion
  Releases and corresponding upstream source: https://github.com/ff14wed/deucalion/releases
- Machina by Ravahn (GPL-3.0; adapted loader and protocol reference): https://github.com/ravahn/machina
- cactbot / OverlayPlugin (log field documentation, reference only): https://github.com/OverlayPlugin/cactbot/blob/main/docs/LogGuide.md
- FFXIV Teamcraft pcap-ffxiv (packet schema reference, not a runtime dependency): https://ffxiv-teamcraft.github.io/pcap-ffxiv/
- Modified collector source is in collector/src/; the third-party licenses are in collector/.

Online APIs used by Luciole:
- Universalis API v2 (market listings, sales history, world and data-center lists): https://universalis.app/
  API documentation: https://docs.universalis.app/
- XIVAPI v2 (localized item names): https://v2.xivapi.com/
  API documentation: https://v2.xivapi.com/docs/welcome/
- GitHub REST API (check for new Deucalion releases): https://docs.github.com/en/rest/releases/releases#get-the-latest-release
  Endpoint: https://api.github.com/repos/ff14wed/deucalion/releases/latest

Build-time sources and assets:
- XIVAPI FFXIV Datamining (public CSV catalogs used to build local item/job, action, monster and zone tables): https://github.com/xivapi/ffxiv-datamining
- Flagpedia / Flagcdn (downloaded flag icons for language selection): https://flagcdn.com/
- Google Translate (machine-assisted translation of generic interface labels during development, supplemented with manual corrections): https://translate.google.com/
  Translation files and flags are bundled locally. No translation or flag API is needed to run Luciole.

Luciole is an independent, unofficial project, not affiliated with Square Enix. FINAL FANTASY XIV and its game content belong to their respective rights holders. Third-party components retain their original licenses.

==================== FRANÇAIS ====================

AVERTISSEMENT IMPORTANT
Luciole est un outil externe tiers. Square Enix n'autorise pas les outils tiers dans FFXIV. L'utilisation de Luciole peut exposer le compte à des sanctions. Aucun fonctionnement en lecture seule ne garantit une autorisation ou une absence de risque. Pour tester hors du jeu, utiliser exclusivement des données fictives.
Avis officiel : https://fr.finalfantasyxiv.com/lodestone/topics/detail/db4c60cfe917201c4cf8c03e82102503ae5d3b34

Luciole est destiné à un usage strictement informatif et personnel, pour comprendre ses performances et progresser à son rythme. Les statistiques et classements ne doivent en aucun cas servir à dénigrer, humilier, harceler ou exclure d'autres joueurs. Les chiffres sont indicatifs et ne reflètent pas tous les aspects de la contribution d'un joueur. Gardez vos analyses privées et respectez les autres joueurs.

PRISE EN MAIN
- ZIP Windows : extraire tous les fichiers, installer Python et le runtime .NET si nécessaire, double-cliquer sur Luciole.exe avec son icône bleue à côté du dossier App. Il propose Setup au premier lancement ; garder App à côté du lanceur. Setup récupère les catalogues publics et vérifie la DLL officielle Deucalion après confirmation explicite. Au lancement, si aucun flux Deucalion compatible n’existe, le collecteur Luciole Deucalion.exe demande l’autorisation UAC de Windows ; accepter uniquement si vous souhaitez utiliser cet outil tiers. L’overlay reste sans élévation.
- Nécessite Windows, Python 3.13-3.15 x64 avec Tkinter et un runtime .NET x64 8 ou ultérieur (10 LTS recommandé pour une nouvelle installation).
  Python 3.13-3.15 (installateur Windows 64 bits) : https://www.python.org/downloads/windows/
  .NET 10 LTS Runtime (Windows x64, section .NET Runtime) : https://dotnet.microsoft.com/fr-fr/download/dotnet/10.0
- Le lanceur graphique Windows permet de choisir la langue de l'application et le monde du marché (anglais par défaut, interface du lanceur anglais/français) et affiche l'état de Python/.NET, des données du jeu et des mises à jour GitHub. Il télécharge les installateurs officiels vérifiés par SHA-256 après accord et affiche la progression réelle. Les sites officiels restent disponibles en secours. Le ZIP est téléchargé et vérifié automatiquement ; le lancement de la nouvelle version demande votre accord. L'ancienne installation, les réglages, l'historique et les favoris sont conservés. Les onglets suivent automatiquement les changements de catégorie de job Combat/Métiers dans les deux sens.
- Suivre l'installation depuis les sources dans README.md, compiler le lanceur natif puis ouvrir directement Luciole.exe. ACT n'est pas nécessaire.
- Le lanceur portable recherche Python 3.13-3.15 automatiquement ; Luciole.cmd --diagnose affiche les versions Python et .NET utilisées, sans accès au jeu.
- Le dossier engine contient le moteur de décodage, le profil du jeu et les catalogues compressés.
- Le dossier collector contient les sources du chargeur, les icônes et les licences tierces. Deucalion 1.5.1 est récupéré séparément depuis le projet d'origine ; les binaires ne sont pas inclus dans le dépôt.
- Windows Defender : le lanceur avertit si le contrôle d'accès aux dossiers risque d'empêcher FFXIV d'enregistrer ses paramètres après le chargement d'un module tiers. Luciole ne change jamais les protections. En cas d'erreur, consulter Sécurité Windows > Historique de protection et redémarrer FFXIV sans Luciole. Ne pas désactiver Defender. Toute autorisation de l'exécutable vérifié du jeu concerne aussi ses modules et nécessite un redémarrage du jeu.
  https://learn.microsoft.com/fr-fr/defender-endpoint/controlled-folder-access-configure
- Ne pas remplacer Deucalion sans vérifier sa compatibilité avec la version actuelle du jeu.
- Les réglages, l'historique local des combats et la session Métiers sont conservés dans AppData\Local.

INTERFACE ET COMMANDES
- Votre personnage identifié est surligné en doré dans les classements et l'historique des combats. Glissez les onglets pour les réorganiser ; Luciole mémorise leur ordre.
- Tant que le personnage et son job ne sont pas confirmés, le personnage d'attente original reste affiché.
- Inser : réduire/restaurer dans la barre des tâches Windows ; cliquer sur l'icône pour restaurer.
- ZQSD / WASD : redonner le focus à FFXIV lorsque Luciole a le focus, sans transmettre la touche. Retour par stick gauche XInput également activé par défaut. Les deux options sont désactivables séparément dans Paramètres > Raccourcis. Inactif pendant la saisie de texte ou l'enregistrement d'un raccourci.
- Alt+F4 ou croix de la fenêtre : quitter. Page haut / Page bas : changer de catégorie de combat.
- Les onglets Combat et Métiers restent accessibles pendant l'attente de données.
- Le bouton carré agrandit la fenêtre à la zone de travail du moniteur choisi, sans masquer la barre des tâches ; appuyer de nouveau restaure la taille précédente.
- Luciole est toujours déplaçable sur l’écran voulu. Elle reste au premier plan lorsque FFXIV est actif, sans recouvrir les autres applications.
- La collecte continue pendant la réduction. Les listes longues sont défilables avec la molette ou la barre verticale.
- L'anglais est utilisé au premier lancement. Choisir parmi 100 langues d'interface via les drapeaux dans les paramètres. Les traductions sont assistées automatiquement ; les noms du jeu utilisent les traductions officielles disponibles, sinon l'anglais.

COMBAT
- DPS : dégâts par seconde, dégâts totaux, coups critiques/directs et KO.
- Tank : coups ciblés, dégâts reçus, dégâts reçus par seconde, DPS et KO.
- Healer : HPS bruts, soins totaux, DPS et KO. L'overheal est exact lorsque tous les soins sont confirmés ; un échantillon partiel indique son pourcentage et sa couverture. N/D signifie aucun soin confirmé. Les HPS utiles restent indisponibles si les données sont incomplètes.
- MVP global : DPS 100 % dégâts ; tank 35 % indice d'aggro collective, 15 % participation individuelle, 30 % mitigation vérifiée, 20 % dégâts ; heal 80 % soins utiles et absorption vérifiée des boucliers, 20 % dégâts. Même pénalité K.O. pour tous ; données indisponibles N/D et scores partiels ~. Voir README.md.
- Les invocations de job identifiées contribuent aux dégâts et soins de leur propriétaire, sans lui compter leurs K.O. ni leurs actions dans Coach. Les chocobos restent séparés ; aucun lien ambigu n'est déduit.
- Les sessions en donjon cumulent les combats et transitions internes ; seules les identités de la session en cours sont conservées.
- L'historique des combats et les fiches des joueurs présentent les statistiques et compétences enregistrées.
- Historique : cartes de combats chronologiques, détail du combat triable, colonnes paginées et fiches des acteurs. En fenêtre étroite, utiliser les flèches ou Maj + molette pour changer de colonnes.
- Historique > détail du combat > Chronologie : temps écoulé depuis le premier effet observé, vos actions exécutées confirmées (hors attaques automatiques) et K.O. observés des joueurs déjà présents dans le combat. Filtres : actions, intervalles ≥ 5 secondes entre vos actions observées, K.O. Un intervalle ne prouve pas une inactivité et ne traverse jamais une fenêtre de combat, un changement de zone/métier ou votre K.O. Conservation locale : 4 000 événements par combat pour les 200 derniers combats ; chronologie ancienne ou expirée indisponible, limite atteinte signalée. Aucun paquet brut ni identifiant de séquence enregistré.
- Historique > détail du combat > **Rapport de combat** : aperçu des métriques des participants enregistrés, MVP historique relatif au rôle et contributions factuelles. Anonymisé par défaut ; noms réels sur choix explicite, le contexte pouvant rester identifiable. Export local HTML autonome, sans partage automatique ni liens réseau ; imprimable en PDF depuis le navigateur. Aucun paquet brut, identifiant ni nom caché exporté. Les valeurs anciennes manquantes restent N/D ; le groupe complet n’est pas supposé connu.
- Historique > détail du combat > personnage > **Bilan** : points forts mesurés, axes à revoir et limites des données pour chaque joueur enregistré. Le seuil descriptif de 50 % de soins directs excédentaires vérifiés ne définit pas un objectif de performance. Causes de K.O., mitigation totale, mécaniques, équipement et inactivité ne sont pas déduits. Les anciennes données manquantes restent inconnues.
- Historique > détail du combat > **MVP** conserve les classements live (MVP, tank, DPS, soigneur par catégorie), la couverture du score, la version du calcul et l’issue enregistrée. En instance, le classement couvre l’ensemble de la session et non chaque phase. Les instantanés provisoires peuvent évoluer jusqu’à la clôture ; un combat suivant ne les remplace pas. Les anciens résumés sont explicitement recalculés si les données suffisent, sinon indisponibles, sans réécriture.
- Combat et Historique affichent la durée totale d’instance séparément du temps de combat servant au DPS/HPS. Entrée et victoire/sortie doivent être observées pour une durée complète ; démarrage en cours d’instance ou interruption : durée partielle. Anciens combats non enregistrés : N/D. Déplacements, attentes et zones internes inclus, pas la durée d’un boss isolé.
- Overheal : soins directs d’action vérifiés uniquement (excédent / montant brut). Les résultats PV non appariés, de séquence nulle ou tardifs contradictoires ne valident pas un soin. La couverture partielle est indiquée ; le Bilan montre la fourchette possible des soins directs excédentaires, sans extrapolation. Soins périodiques et absorption des boucliers non attribués. L’historique retient les effets de la session ; le direct filtre les fenêtres hostiles. Les anciens enregistrements ne sont pas recalculés.
- Historique > détail du combat > Évolution : comparaison de 20 enregistrements au maximum, combat choisi inclus, pour la même instance identifiée, le même personnage confirmé, job, niveau observé (si enregistré) et catégorie de résultat observé. DPS, HPS, K.O. et DTPS/eHPS selon le rôle, écarts avec le combat précédent et courbe sélectionnable. Les statistiques concernent toute l’instance, pas un boss isolé ; niveaux inconnus et anciens résultats inconnus sont séparés, équipement et niveau réel de synchro non vérifiés. Auto reconnaît une confirmation explicite de synchronisation reçue avant le combat dans l’instance actuelle ; sinon le mode reste indéterminé. Aucun mode désynchronisé déduit automatiquement ; choisissez Synchronisé ou Désynchronisé manuellement pour séparer les comparaisons, ou revenez en Auto pour supprimer l’annotation. Ces choix locaux ne sont jamais déduits du DPS ou du niveau. Combats hors instance, en cours, trop courts et contextes mixtes exclus. Données locales.
- Historique > Coach : choisir son personnage et le job ; examiner les actions observées, combos, interruptions de GCD, temps de recharge conditionnels et actions de soutien/défense/soins. Conseils compatibles avec le niveau et le contenu lorsque connus ; anciennes données sans séquence informatives, pas de note absolue.
- Le comptage commence sans changement de zone. L'identité, le métier et la zone sont confirmés uniquement à partir des événements de la session actuelle, jamais d'anciens caches d'identité. Si les données restent partielles, changer de zone pour terminer l'initialisation.

MÉTIERS
- Les onglets Combat / Métiers basculent automatiquement lors d'un changement de métier confirmé, sauf sélection manuelle.
- Les quantités récoltées et les fabrications réussies sont cumulées même après un changement de métier. Les échecs et essais ne sont pas comptabilisés.
- Une ligne par objet et qualité ; les NQ/HQ restent distincts. Les métiers possibles proviennent des catalogues de récolte et de recettes. Un point d'interrogation signifie que le métier n'a pas été trouvé dans le catalogue.
- Recettes : choisir un métier, rechercher dans la fenêtre et déplier les tranches de niveaux. Ouvrir une recette pour voir les quantités, prix moyens des composants NQ, produit NQ/HQ et marge brute avant frais ; prix manquants indisponibles.
- Ressources : parcourir les métiers de récolte par niveau et rechercher un objet. Les étoiles des lignes ajoutent ou retirent des favoris. Demande : au moins 50 unités et 5 transactions par jour sur au moins 10 des 14 derniers jours glissants, sur le monde choisi. Filtres cumulables, vérification progressive, sans garantie de vente.
- Fil d'Ariane cliquable dans les vues imbriquées : retour direct au niveau choisi.
- Accueil Métiers Obsidian & Champagne : barre latérale en grand, résumé en compact, valeur, quantités et dernier gain ; inventaire avec recherche, filtre de métier et icônes originales.
- Quatre raccourcis directs dans Métiers : Catalogue (recettes/ressources), Opportunités, Planifier et Coach artisanat. Les deux outils partagent le sélecteur Planifier & Coach artisanat. Suivi ramène au tableau.
- Métiers > Opportunités : filtrer recettes ou ressources par métier, niveau, qualité et nombre minimal de transactions observées sur chacune de deux semaines glissantes. Classement sur un échantillon limité (24 historiques vérifiés au plus), selon la marge brute estimée et la demande ; aucune garantie de vente.
- Métiers > Planifier (ou fiche recette) : saisir la quantité souhaitée, le stock NQ et les frais d'achat/vente estimés. Calcul des composants nécessaires, quantités manquantes, dépense et marge nette estimée en incluant la valeur du stock. Lots et frais réels variables ; prix absents non estimés. Liste de courses copiable.
- Métiers > Coach artisanat (ou fiche recette) : les statistiques confirmées peuvent préremplir les champs modifiables ; saisir niveau, habileté, contrôle, PS, qualité initiale et déblocage de Manipulation. Rotation manuelle proposée avec progression, qualité, solidité et PS simulés à chaque action. La solidité peut atteindre 0 uniquement sur l'action qui termine la synthèse ; avant cela, c'est un échec. Qualité prioritaire parmi les rotations qui terminent la synthèse ; Main suprême est prise en compte si débloquée. Qualité maximale et HQ non garantis. États normaux uniquement ; recettes expertes/ajustables non prises en charge. Vérifier en synthèse d'essai ; aucune automatisation du jeu. Après une simulation réussie, **Macro** génère des macros natives FFXIV copiables bloc par bloc (15 lignes au maximum, langue du client FR/EN/DE/JA). Si plusieurs blocs sont nécessaires, les onglets numérotés et copies séparées précisent le nombre et le bloc copié. Coller dans des macros distinctes en jeu, exécuter tous les blocs manuellement dans l'ordre et vérifier d'abord en synthèse d'essai.
- Les prérequis non remplis affichent les valeurs actuelles et minimales. Si l’habileté ou le contrôle est inférieur aux prérequis, **Équipements conseillés** présente des objets fabricables/échangeables compatibles par emplacement, leurs statistiques NQ/HQ (hors matérias), le métier/niveau de fabrication et les livres de recettes requis, avec liens vers le Lodestone. Luciole ne lit pas l’équipement porté : aucun gain prédit, ensemble optimal ou prérequis garanti. Les voies d’obtention par assignats, quête ou marchand non vérifiées sont exclues. Relancer Setup pour générer le catalogue local épinglé.
- Le suivi direct reste actif en jeu ; les journaux natifs sont réconciliés uniquement après fermeture du jeu et de son lanceur. Certaines remontées complémentaires sont différées.
- Choisir son monde avant d'estimer la valeur marchande. Les prix proviennent d'Universalis. Le prix moyen unitaire est pondéré par quantité sur les 50 dernières ventes disponibles de la qualité choisie (7 derniers jours), sans filtre de taille des lots.
- Cliquer sur un objet pour comparer les mondes du même centre de données (prix des annonces, moyenne de vente et écart brut vers le monde choisi). Taxes, disponibilité et volume réel des ventes ne sont pas garantis.
- Catalogues d'objets et du jeu : https://github.com/xivapi/ffxiv-datamining
- API de marché : https://docs.universalis.app/

CACHE
Paramètres > Cache affiche l'espace disque occupé et une estimation de la mémoire utilisée par les caches de marché. Vider les caches préserve l'historique, la session Métiers et les réglages.

TECHNOLOGIES, API ET CRÉDITS

Exécution et stockage local :
- Python 3.13-3.15 (application et traitement des données) : https://www.python.org/
- Tkinter / Tcl-Tk (interface de bureau) : https://docs.python.org/3.13/library/tkinter.html
- Python ctypes et API Windows Win32 (positionnement de la fenêtre et raccourcis) : https://docs.python.org/3.13/library/ctypes.html
  https://learn.microsoft.com/en-us/windows/win32/
- C# / .NET 8 (collecteur) : https://learn.microsoft.com/fr-fr/dotnet/csharp/
  https://dotnet.microsoft.com/
- SQLite (historique local des combats) : https://sqlite.org/
  https://docs.python.org/3.13/library/sqlite3.html
- JSON et gzip (réglages locaux, session et catalogues compressés) : https://docs.python.org/3.13/library/json.html
  https://docs.python.org/3.13/library/gzip.html

Collecte des données de jeu et références techniques :
- Deucalion 1.5.1 par ff14wed (collecteur de paquets tiers, GPL-3.0) : https://github.com/ff14wed/deucalion
  Versions et sources correspondantes du projet d'origine : https://github.com/ff14wed/deucalion/releases
- Machina par Ravahn (GPL-3.0 ; chargeur adapté et référence du protocole) : https://github.com/ravahn/machina
- cactbot / OverlayPlugin (documentation des champs de journal, référence uniquement) : https://github.com/OverlayPlugin/cactbot/blob/main/docs/LogGuide.md
- FFXIV Teamcraft pcap-ffxiv (référence des schémas de paquets, pas une dépendance d'exécution) : https://ffxiv-teamcraft.github.io/pcap-ffxiv/
- Les sources du collecteur modifié se trouvent dans collector/src/ ; les licences tierces dans collector/.

API en ligne utilisées par Luciole :
- Universalis API v2 (annonces, historique des ventes, listes des mondes et centres de données) : https://universalis.app/
  Documentation : https://docs.universalis.app/
- XIVAPI v2 (noms localisés des objets) : https://v2.xivapi.com/
  Documentation : https://v2.xivapi.com/docs/welcome/
- API REST GitHub (vérification des nouvelles versions de Deucalion) : https://docs.github.com/en/rest/releases/releases#get-the-latest-release
  Point d'accès : https://api.github.com/repos/ff14wed/deucalion/releases/latest

Sources et ressources utilisées lors du développement :
- XIVAPI FFXIV Datamining (CSV publics pour générer les catalogues locaux des objets, métiers, actions, monstres et zones) : https://github.com/xivapi/ffxiv-datamining
- Flagpedia / Flagcdn (icônes de drapeaux téléchargées pour la sélection de langue) : https://flagcdn.com/
- Google Traduction (traduction automatique des libellés génériques d'interface pendant le développement, complétée par des corrections manuelles) : https://translate.google.com/
  Les traductions et drapeaux sont inclus localement. Aucune API de traduction ni de drapeaux n'est nécessaire à l'exécution.

Luciole est un projet indépendant et non officiel, sans affiliation avec Square Enix. FINAL FANTASY XIV et son contenu appartiennent à leurs ayants droit respectifs. Les composants tiers conservent leurs licences d'origine.

Item icons / Icônes des objets : https://v2.xivapi.com/docs/guides/assets/
Job pictograms / Pictogrammes des métiers : https://github.com/xivapi/classjob-icons
Downloaded only as needed and cached locally / chargés à la demande, cache local.

AVATARS / AVATARS ANIMES
EN: Choose the male/female symbol in Settings > General. Original artwork covers all 42 classes/jobs, with combat and gathering/crafting receipt animations. The choice is saved locally.
FR : Choisissez le symbole masculin/feminin dans Parametres > General. Les 42 classes et metiers disposent de deux variantes, animees en combat et lors des gains de recolte ou de craft. Le choix est enregistre localement.

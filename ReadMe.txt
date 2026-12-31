LUCIOLE (FFXIV METER)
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
- Do not replace Deucalion without checking compatibility with the current game version.
- Settings, local fight history and Farm session data are stored in AppData\Local.

INTERFACE AND CONTROLS
- Your confirmed character is highlighted in gold in combat rankings and saved combat history. Drag and drop ranking tabs to reorder them; Luciole remembers the order.
- Insert: minimize/restore to the small Luciole badge at the bottom left.
- The window-arrow button detaches or reattaches Luciole. In detached mode, drag Luciole to any monitor, then maximize it on that monitor; it remains visible independently of FFXIV.
- End: exit. Page Up / Page Down: switch combat categories.
- Combat and Farm tabs remain accessible while waiting for data.
- The square window button maximizes within the game area; press again to restore the previous size.
- Minimizing does not stop collection. Long lists can be scrolled with the mouse wheel or vertical scrollbar.
- The first launch defaults to English. Choose from 100 interface languages using the flags in Settings. Translations are machine-assisted; game names use official translations where available, otherwise English.

COMBAT
- DPS: damage per second, total damage, critical/direct hits and KOs.
- Tank: targeted hits, damage taken, damage taken per second, DPS and KOs.
- Healer: raw HPS, total healing, DPS and KOs. Overheal is exact only with all healing confirmed; a partial sample shows its actual percentage and coverage. N/A means no confirmed heal. Effective HPS stays unavailable on incomplete data.
- DPS, Tank, and Heal rankings include all players. The global MVP shows up to four participants, using normalized role-specific weighting: DPS 100% damage, tank 65% targeted hits and 35% DPS, heal 80% effective healing when confirmed and 20% DPS. All scores penalize KOs; ~ indicates raw-healing fallback. See README.md for the formula.
- Duty sessions retain the entire run across pulls and internal zoning; only live session identities are retained.
- Combat history and player details show recorded statistics and abilities.
- Confirmed job summons contribute outgoing damage and healing to their player owner, never their own KOs or action cadence. Chocobos remain separate; unresolved ownership is not inferred.
- History > Coach: select your character when needed, filter by job, view observed actions/min, gaps and KOs. Old records without timing show only recorded values; this is not a rotation score.
- Counting starts without changing zones. Player identity, job and territory are confirmed only from current-session events, never from old identity caches. If information is incomplete, change zones to fully initialize it.

FARM
- The Combat / Farm tabs automatically switch when a relevant class change is confirmed, unless manually selected.
- Gathering and successful crafting quantities are accumulated across job changes in the same session. Failed and trial syntheses are not counted.
- One row per item and quality; NQ/HQ are kept separate. The possible jobs come from the gathering and recipe catalogs. A question mark means no job was found in the catalog.
- Recipes: choose a crafting job, search in the same window and expand level bands. Open a recipe to see NQ ingredient quantities and average prices, NQ/HQ result, estimated gross margin before fees; missing prices are unknown.
- Resources: browse gathering jobs by level and search for items. Click row stars to save/remove favorites. Demand uses observed 14-day histories on the selected World: at least 50 units and 5 transactions per day on at least 10 days. Filter by favorites and/or confirmed demand; verification is progressive, not a guarantee of sales.
- The native game log is read in batches as a fallback; some receipts may be delayed.
- Select your World to estimate market value. Universalis provides market data. The weighted unit-price average uses the latest 50 available sales of the selected quality (within the last 7 days), regardless of stack size.
- Click an item to compare Worlds within the same data center (listing price, average sale price and gross price difference to your selected World). Taxes, availability and actual sale volume are not guaranteed.
- Item and game catalogs: https://github.com/xivapi/ffxiv-datamining
- Market API: https://docs.universalis.app/

CACHE
Settings > Cache displays disk cache size and estimated market cache RAM usage. Clearing caches preserves combat history, the Farm session and settings.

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
- Le lanceur graphique Windows permet de choisir la langue de l'application et le monde du marché (anglais par défaut, interface du lanceur anglais/français) et affiche l'état de Python/.NET, des données du jeu et des mises à jour GitHub. Il télécharge les installateurs officiels vérifiés par SHA-256 après accord et affiche la progression réelle. Les sites officiels restent disponibles en secours. Le ZIP est téléchargé et vérifié automatiquement ; le lancement de la nouvelle version demande votre accord. L'ancienne installation, les réglages, l'historique et les favoris sont conservés. Les onglets suivent automatiquement les changements de catégorie de job Combat/Farm dans les deux sens.
- Suivre l'installation depuis les sources dans README.md, compiler le lanceur natif puis ouvrir directement Luciole.exe. ACT n'est pas nécessaire.
- Le lanceur portable recherche Python 3.13-3.15 automatiquement ; Luciole.cmd --diagnose affiche les versions Python et .NET utilisées, sans accès au jeu.
- Le dossier engine contient le moteur de décodage, le profil du jeu et les catalogues compressés.
- Le dossier collector contient les sources du chargeur, les icônes et les licences tierces. Deucalion 1.5.1 est récupéré séparément depuis le projet d'origine ; les binaires ne sont pas inclus dans le dépôt.
- Ne pas remplacer Deucalion sans vérifier sa compatibilité avec la version actuelle du jeu.
- Les réglages, l'historique local des combats et la session Farm sont conservés dans AppData\Local.

INTERFACE ET COMMANDES
- Votre personnage identifié est surligné en doré dans les classements et l'historique des combats. Glissez les onglets pour les réorganiser ; Luciole mémorise leur ordre.
- Inser : réduire/restaurer via la miniature Luciole en bas à gauche.
- Fin : quitter. Page haut / Page bas : changer de catégorie de combat.
- Les onglets Combat et Farm restent accessibles pendant l'attente de données.
- Le bouton carré agrandit la fenêtre dans la zone du jeu ou sur le moniteur choisi si Luciole est détachée ; appuyer de nouveau restaure la taille précédente.
- Le bouton fenêtre/flèche détache ou rattache Luciole à FFXIV. En mode détaché, déplacez la fenêtre sur l’écran voulu, puis agrandissez-la sur cet écran.
- La collecte continue pendant la réduction. Les listes longues sont défilables avec la molette ou la barre verticale.
- L'anglais est utilisé au premier lancement. Choisir parmi 100 langues d'interface via les drapeaux dans les paramètres. Les traductions sont assistées automatiquement ; les noms du jeu utilisent les traductions officielles disponibles, sinon l'anglais.

COMBAT
- DPS : dégâts par seconde, dégâts totaux, coups critiques/directs et KO.
- Tank : coups ciblés, dégâts reçus, dégâts reçus par seconde, DPS et KO.
- Healer : HPS bruts, soins totaux, DPS et KO. L'overheal est exact lorsque tous les soins sont confirmés ; un échantillon partiel indique son pourcentage et sa couverture. N/D signifie aucun soin confirmé. Les HPS utiles restent indisponibles si les données sont incomplètes.
- Les classements DPS, Tank et Heal incluent tous les joueurs. Le MVP global affiche jusqu'à quatre participants avec pondération normalisée par rôle : DPS 100 % dégâts, tank 65 % coups ciblés et 35 % DPS, heal 80 % soins utiles si confirmés et 20 % DPS. Les K.O. pénalisent tous les scores ; ~ indique le recours aux soins bruts. Voir README.md pour la formule.
- Les invocations de job identifiées contribuent aux dégâts et soins de leur propriétaire, sans lui compter leurs K.O. ni leurs actions dans Coach. Les chocobos restent séparés ; aucun lien ambigu n'est déduit.
- Les sessions en donjon cumulent les combats et transitions internes ; seules les identités de la session en cours sont conservées.
- L'historique des combats et les fiches des joueurs présentent les statistiques et compétences enregistrées.
- Historique > Coach : sélectionner son personnage si nécessaire et le job. Cadence d’actions observées, intervalles et K.O. ; anciennes données disponibles uniquement, sans note de rotation.
- Le comptage commence sans changement de zone. L'identité, le métier et la zone sont confirmés uniquement à partir des événements de la session actuelle, jamais d'anciens caches d'identité. Si les données restent partielles, changer de zone pour terminer l'initialisation.

FARM
- Les onglets Combat / Farm basculent automatiquement lors d'un changement de métier confirmé, sauf sélection manuelle.
- Les quantités récoltées et les fabrications réussies sont cumulées même après un changement de métier. Les échecs et essais ne sont pas comptabilisés.
- Une ligne par objet et qualité ; les NQ/HQ restent distincts. Les métiers possibles proviennent des catalogues de récolte et de recettes. Un point d'interrogation signifie que le métier n'a pas été trouvé dans le catalogue.
- Recettes : choisir un métier, rechercher dans la fenêtre et déplier les tranches de niveaux. Ouvrir une recette pour voir les quantités, prix moyens des composants NQ, produit NQ/HQ et marge brute avant frais ; prix manquants indisponibles.
- Ressources : parcourir les métiers de récolte par niveau et rechercher un objet. Les étoiles des lignes ajoutent ou retirent des favoris. Demande : au moins 50 unités et 5 transactions par jour sur au moins 10 des 14 derniers jours glissants, sur le monde choisi. Filtres cumulables, vérification progressive, sans garantie de vente.
- Le journal natif du jeu est lu par lots en complément : certaines remontées peuvent être différées.
- Choisir son monde avant d'estimer la valeur marchande. Les prix proviennent d'Universalis. Le prix moyen unitaire est pondéré par quantité sur les 50 dernières ventes disponibles de la qualité choisie (7 derniers jours), sans filtre de taille des lots.
- Cliquer sur un objet pour comparer les mondes du même centre de données (prix des annonces, moyenne de vente et écart brut vers le monde choisi). Taxes, disponibilité et volume réel des ventes ne sont pas garantis.
- Catalogues d'objets et du jeu : https://github.com/xivapi/ffxiv-datamining
- API de marché : https://docs.universalis.app/

CACHE
Paramètres > Cache affiche l'espace disque occupé et une estimation de la mémoire utilisée par les caches de marché. Vider les caches préserve l'historique, la session Farm et les réglages.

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

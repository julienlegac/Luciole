# Changelog

## Unreleased

- Correct native crafting macros to a maximum of 15 actual lines per block; preserve every action and execution order. / Correction des macros artisanat natives : 15 lignes réelles au maximum par bloc, toutes les actions conservées dans l’ordre.
- Track observed total instance time separately from combat duration, and avoid overlapping History controls. / Durée totale d’instance observée séparée du temps de combat et correction du chevauchement des contrôles de l’historique.

## 2.0.5

- History > Performance trend: compare up to 20 recorded fights through the selected fight in a confirmed matching duty, character, job, observed level and outcome context. Explicit sync confirmation is recognized in Auto; manual synced/unsynced annotations are available. Gear and actual sync level are not inferred. / Historique > Évolution : jusqu’à 20 combats comparables de même instance, personnage, job, niveau observé et issue. Auto reconnaît une confirmation explicite de synchro ; annotations manuelles synchronisé/désynchronisé. Aucun équipement ou niveau réel de synchro déduit.
- Shareable combat report: preview and export standalone local HTML, anonymized by default; opt in to real names, print to PDF from the browser. No automatic sharing. / Rapport de combat partageable : aperçu et export HTML autonome local, anonymisé par défaut ; noms réels sur choix explicite, impression en PDF depuis le navigateur. Aucun partage automatique.
- Individual player review: measured strengths, areas to review and data limitations, with role-specific observations; no arbitrary skill grade or inferred responsibility. / Bilan individuel : points forts mesurés, axes à revoir et limites, selon le rôle ; aucune note arbitraire ni responsabilité déduite.
- Improve direct-heal confirmation: reject unknown or conflicting action-result sequences, label partial coverage and show possible direct-overheal bounds. Periodic healing and shield absorption are not attributed; old summaries remain unchanged. / Confirmation des soins directs renforcée : séquences inconnues ou contradictoires rejetées, couverture partielle et fourchette d’overheal direct. Soins périodiques et absorption non attribués ; anciens résumés inchangés.
- Persist live MVP, Tank, DPS and Heal rankings in fight history with calculation version and coverage. Whole-duty snapshots cover the instance, not individual phases. Legacy summaries are explicitly recalculated where sufficient data exists, otherwise unavailable. / Classements live MVP, Tank, DPS et Heal conservés dans l’historique, avec version et couverture. Instantanés d’instance entière, pas de phases isolées. Anciens résumés recalculés uniquement si les données suffisent, sinon indisponibles.

## 2.0.4

- Generate native FFXIV crafting macros in FR/EN/DE/JA, with up to 20 lines per block; numbered tabs, explicit order, separate copying and copied-block feedback. Copy and run every required block manually. / Macros natives FFXIV en FR/EN/DE/JA, jusqu'à 20 lignes par bloc ; onglets numérotés, ordre explicite et copie distincte avec confirmation. Copier et exécuter manuellement tous les blocs nécessaires.
- Prioritize quality among feasible complete crafting plans and model Trained Perfection; no guaranteed maximum quality or HQ. Always verify in trial synthesis. / Recherche de rotations complètes privilégiant la qualité et prise en compte de Main suprême ; qualité maximale et HQ non garantis. Vérifier en synthèse d'essai.
- Display unmet crafting prerequisites with actual and required values; suggest compatible crafted/tradeable equipment by job, level and slot, with verified NQ/HQ item stats, crafting route, recipe books and Lodestone links. Current gear is unknown; no guaranteed stat gain. Setup generates the new pinned local catalog. / Prérequis artisanat chiffrés ; équipements fabricables/échangeables compatibles selon le métier, le niveau et l'emplacement, statistiques NQ/HQ, fabrication, livres requis et liens Lodestone. Équipement porté inconnu, gains non garantis. Setup génère le nouveau catalogue local épinglé.
- Limit foreground behavior to the verified FFXIV game window, and center the close icon. / Premier plan limité à la vraie fenêtre FFXIV et croix de fermeture centrée.
- Add History > fight details > Timeline for newly captured encounters: confirmed personal actions, observed K.O.s and intervals of at least five seconds between observed personal actions. No inferred inactivity, no reconstruction of old encounters; bounded local retention. / Ajout de la chronologie (Historique > détail du combat) pour les nouveaux combats enregistrés : actions personnelles confirmées, K.O. observés et intervalles d'au moins cinq secondes entre actions observées. Aucune inactivité déduite ni reconstruction des anciens combats ; conservation locale limitée.
- Add regression coverage verifying market purchases are excluded from profession receipts. / Ajout d'un test de non-régression vérifiant l'exclusion des achats du marché du suivi des métiers.

## 2.0.3

- Improve overlay stability: keep periodic refresh running after recoverable errors and add a bounded, local diagnostic log. The reported unexpected closures are not yet attributed to a confirmed cause. / Amélioration de la stabilité : reprise de l'actualisation après une erreur récupérable et journal de diagnostic local, de taille limitée. La cause des fermetures signalées n'est pas encore confirmée.
- Remove the End shortcut for closing Luciole; use Alt+F4 or the close button. / Suppression du raccourci Fin pour quitter Luciole ; utiliser Alt+F4 ou la croix.
- Return focus to the game with ZQSD / WASD or the left stick of an XInput controller while Luciole is focused, enabled by default and independently configurable. No forwarded input. / Retour au jeu par ZQSD / WASD ou stick gauche XInput lorsque Luciole a le focus, activé par défaut et configurable séparément. Aucune transmission de saisie.
- Show the original waiting character until the current character/job is confirmed. / Afficher le personnage d'attente jusqu'à la confirmation du personnage et de son job.

- Improved reliability of the hidden Easter egg. / Fiabilité de l'easter egg améliorée.

## 2.0.2

- Added an Easter egg. / Ajout d'un easter egg.

## 2.0.1 - Professions idle state hotfix

- Center the original animated waiting character and its gathering/crafting message together inside the empty inventory across window sizes. Clear stale animation origins when changing view; respect the avatar setting and existing resource rows.

## 2.0.0 — Obsidian & Champagne (stable)

- Native Windows taskbar minimize/restore replaces the old floating badge; collection continues while minimized. Maximizing uses the monitor work area, preserving access to the taskbar.
- Always independent desktop positioning, with foreground-aware topmost behavior over FFXIV and no attach/detach toggle.
- Consistent neutral Back controls, grouped job icons and larger filters, responsive desktop typography, larger actions, dashboard cards and chart spacing while preserving compact mode.
- A calmer dark-and-gold interface with shared surfaces, clearer navigation, team KPI cards, compact rankings, responsive extra combat columns, and refreshed Professions, recipes, history, Coach and settings.
- Combat finishes the Obsidian & Champagne redesign: centered idle card with original animated waiting sprite, responsive live player and team metric cards, consistent rank/detail surfaces, and compact scrolling; calculations and tab reordering remain intact.
- Actual character name above the labeled location in the live combat header; more room between role rows and inside the footer.
- Rename Farm to Professions. Show chronological unit-price charts for recent sales, separated by quality, with exact transaction details on hover, World selection, and drill-down into recipe ingredients.
- Rebalance MVP to 35% shared aggro, 15% individual participation, 30% verified mitigation and 20% DPS for tanks; 80/20 healer, DPS damage-only and common KO penalty. Include verified single-target tankbusters for reviewed encounters and enemy-specific basic attacks. Subtract confirmed overheal, show useful-healing bounds and use the upper bound uniformly for provisional ranking. Show personal rank outside top four and contribution breakdown. Record observed defensive status coverage and shield grants without guessing damage prevented or awarding mitigation points for unverified quantities.
- Job-specific animated avatar motions for melee, ranged and magical attacks; outgoing healing, incoming healing, impacts, KO and revival. Independent shield, mitigation-buff and boost effects are triggered by recognized fresh statuses or observed shield changes, not damage estimates.
- Prevent native game log polling while FFXIV or its launcher is running to avoid Windows save-file sharing conflicts. Keep direct receipt tracking; defer log reconciliation until exit.
- Coach rotation review: observe executed local-player action IDs (including utility actions), use public job-level, GCD, combo, cooldown and normal sync metadata. Report verifiable combo links, conditional cooldown hints, GCD interruptions, defensive/healing observations and job-specific references. Old fights without action sequences stay informational; only aggregate personal reviews are persisted.
- Clickable breadcrumbs on nested views (Professions, combat player details and combat history/Coach); ancestors jump directly to the chosen level and wrap in compact mode.
- Share the Obsidian & Champagne sidebar, navigation rail, compact tabs and palette across Combat, Professions, Progression, History and Settings while retaining their existing user flows.
- Integrate the Obsidian & Champagne Professions dashboard from the approved Figma design: desktop sidebar, reduced rail, compact summary, responsive inventory, search and profession filter; real Luciole logo and item icons retained.
- Responsive Catalog cards for recipes and gathering resources, searchable by profession, using native job icons and shared navigation. Profession lists retain expandable level bands, real item icons, aligned levels/prices, demand flags and favorites. Resource and recipe details adopt the same responsive cards, real sale charts, cost and revenue estimates and clickable ingredients.
- Four direct Professions shortcuts: Catalog (recipes/resources), Opportunities, Plan craft and Craft coach. Select a recipe directly in either tool; Tracker returns to the ledger.
- Rework all five Settings tabs in the shared visual direction: responsive controls, searchable language picker, shortcut capture, display toggles, separate update cards and cache confirmation.
- Responsive Opportunities dashboard from Figma, using real profession icons, parameter cards, live analysis progress and aligned result cards; compact results remain scrollable.
- Professions > Opportunities: screen recipes or gatherable items by job, level, quality and minimum observed transactions in each of two rolling seven-day periods. Ranks a bounded sample (up to 24 exact history checks) by estimated gross margin and demand; not an exhaustive market ranking or a sales guarantee.
- The Plan craft and Craft coach entries share the Plan & Craft coach artisan picker and responsive dashboard styles with live inputs; clickable breadcrumb parents remain available. History list and fight detail use responsive cards, sortable paginated metrics, authentic job icons, clickable breadcrumb and actor details without dropping recorded data. Personal Coach has a dedicated responsive view.
- Professions > Plan craft (or recipe detail): enter desired output, NQ stock and estimated buy/sell tax rates. Calculate required materials, missing quantities, cash outlay and estimated net margin including stock replacement value. Actual stack sizes and fees vary; missing quotes remain unknown. Copy the shopping list.
- Professions > Craft coach (or recipe detail): enter job level, Craftsmanship, Control, CP, initial quality and whether Manipulation is unlocked. Suggest a manually executed rotation with simulated progress, quality, durability and CP at each step. Automatically prefill confirmed current crafter stats from supported PlayerStats packets when received. Normal conditions only; expert/adjustable recipes are unsupported. Verify in trial synthesis; no game automation.
- Craft coach shows durability before and after each action and explicitly distinguishes zero durability on completion from premature failure.
- Responsive Obsidian & Champagne market detail: live sale average, cheapest listed purchase, interactive sales history and World comparison; compact shortcut to the table.
- Responsive Progression content matches Figma while retaining the shared sidebar; role-grouped job picker, editable level, categorized activities and compact expandable picker.
- Leveling tab: confirmed current job and observed level, optional manual override, suitable leveling dungeons, daily roulettes, normal raids/trials, hunting log targets and approximate FATE zones; crafting and gathering suggestions link directly to their details and planner. Unlocks, gear, availability and XP/hour are not inferred.
- Dedicated native Windows launcher as the single primary entry point (no generated shortcuts) with installed Python and .NET versions, actual download progress, setup status and a Launch Luciole button.
- Shared application language and market World selectors; English default, English/French launcher interface, other application languages retain their existing translations. World data is a bundled Universalis snapshot for offline selection.
- Optional official prerequisite installers are downloaded over HTTPS, verified against pinned SHA-256 hashes and opened with normal installation prompts; official sites remain available as fallback.
- GitHub updater reports downloaded bytes, verification and extraction in the launcher; explicit update consent, previous version and local data retention remain unchanged.

## 1.5.2 - customizable combat rankings

- Highlight the confirmed local player in combat rankings and saved combat history, independent of sorting and score.
- Reorder combat ranking tabs by drag and drop; persist the order locally and follow it with previous/next shortcuts. A hidden MVP tab retains its place.

## 1.5.1 - prerequisite compatibility

- Use compatible installed Python 3.13, 3.14 or 3.15 x64 with required standard-library modules and Tkinter. Probe without automatic installation; share the same selection between the launcher and setup.
- Allow the net8.0 collector to roll forward to the latest installed stable .NET major runtime (8 or later). Test the actual apphost without game access; recommend supported .NET 10 LTS for new installs instead of unsupported .NET 8/9.
- Offer optional WinGet installation of only missing prerequisites using exact official package IDs; normal approvals remain active, with official website fallback.
- Add an offline prerequisite diagnostic and test against Python 3.13-3.15 and .NET 8-11. Existing data and access rules are unchanged.

## 1.5.0 - update management and usability

- Detect missing Python 3.13 x64 with Tkinter and .NET 8 x64 Runtime independently. Offer official download pages; no silent prerequisite installation.
- The portable launcher checks the latest stable Luciole GitHub release. Download the matching Windows ZIP and verify both asset SHA-256 digests, the checksum file and archive layout. Ask before starting a new version. Retain the previous installation and local settings, history and favorites; offline launch remains available.
- Settings > Updates shows Luciole and Deucalion versions separately, with an on-demand check. Existing releases prior to 1.5.0 require a one-time manual download to enable the updater.
- Confirm isolated direct heals with matching HP results, including intermediate consistent snapshots. Show an explicitly partial overheal percentage and confirmed healing coverage if only some heals can be verified; effective HPS is not extrapolated. No data remains N/A.
- Switch automatically between Farm and Combat in both directions, including log events that identify a combat job without its exact class. Delayed receipts cannot undo a confirmed transition.

## 1.4.1 - combat attribution and market pricing

- Credit observed job summon damage and healing to its confirmed player owner, keeping companion details separate. Chocobos remain separate; ambiguous ownership is not inferred. Pet KOs and actions do not penalize the owner's Coach metrics.
- Improve the global MVP baseline for a sole tank or healer using observed role contribution; the existing role weights and KO penalty remain.
- Display the NQ average unit price directly on visible recipe catalog rows, matching the resource catalog.
- Estimate unit prices from up to 50 latest available sales of the selected quality within seven days, weighted by quantity, without a stack-size bias.
- Add a bilingual personal-use and anti-harassment warning to both README files. The existing game-version validation and third-party tool warning remain unchanged.

## 1.4.0 - gathering catalog and market demand

- Hotfix (revised Windows ZIP): locate the running DX11 client's installation directory through Windows process metadata. Validate its adjacent version file, including Steam or a custom installation path; unsupported versions still fail closed.
- Add 4,347 gatherable resources across Miner, Botanist and Fisher with actual levels and localized names, inline search and expandable level groups.
- Give Recipes and Resources distinct navigation tabs; add persistent local favorites with one-click stars on list rows and detail cards.
- Show historical sales volume and a regular-demand badge for the selected World: at least 50 units and 5 transactions per day on at least 10 of the past 14 rolling days. Stale data does not qualify; incomplete history may limit results.
- Combine favorites and Demand filters. Demand results appear progressively as bounded background requests verify sale histories; recent aggregate velocity only prioritizes verification.
- Extend explicit setup to generate the gatherable catalog; existing installations can prepare the missing catalog without rebuilding valid catalogs. Existing history and settings are retained.

## 1.3.0 - personal Coach and recipe catalog

- Add Coach to local combat history: own character selection, strict job separation, observed action cadence, intra-fight gaps and KOs, with individual fight details.
- Recover earlier history only from matching confirmed/selected character identities; unavailable historic timing remains unknown. Observed effects are not a rotation score.
- Add Farm > Recipes: 13,892 named recipes from the pinned public game catalogs, eight crafting jobs, level accordions and inline accent-insensitive live search.
- Show ingredient quantities, average NQ material prices, recipe output quantity, NQ/HQ output prices and estimated gross margin before fees. Missing prices remain unavailable.
- Load market quotes on demand for the selected recipe; generate the recipe catalog locally during explicit setup. Existing translations are retained, with new labels in French, English, German and Japanese and English fallback elsewhere.
- Correct the detached-window taskbar icon. Existing profiles, local history and farm sessions remain in place.

## 1.2.1 - detached multi-monitor window

- Add a window-arrow button to detach Luciole from FFXIV or reattach it in one click.
- Move the independent window to any monitor and maximize it on that monitor; restore the previous size afterwards.
- Remember desktop position separately from the in-game overlay position, including monitors with negative coordinates.
- Detached mode remains visible without FFXIV in the foreground. Existing overlay mode and settings are retained.

## 1.2.0 - combat rankings and portable launcher

- Accumulate combat stats and current-session player identities throughout a registered duty, including internal zone transitions; ordinary outdoor encounters remain separate.
- DPS, Tank and Heal views rank every observed player by the selected metric.
- Global top-four MVP with role-relative normalization, 65/35 tank and 80/20 healer contribution weights, a capped curve and KO penalty.
- Show effective healing and overheal only when HP confirmations support the calculation; raw-HPS fallback is explicitly provisional.
- Keep the completed session's zone in its MVP recap.
- Windows ZIP now exposes one branded portable launcher and an App folder. First-run setup remains explicit. Source setup can generate the local logo shortcut.
- No changes to the collector access method, game-version checks, existing settings or saved history.

## 1.1.0 - visual redesign

- Refreshed anthracite and gold interface, improved spacing and adaptive compact layout.
- Direct role tabs, sortable global combat table and clearer DPS/HPS/KO statistics.
- Actual item and job icons loaded on demand through public API sources, with local caching.
- 84 original animated avatars covering all 42 classes and jobs; remembered male/female appearance choice.
- New four-frame waiting mascot, combat and gathering/crafting receipt animations.
- Individually loaded, cached sprite frames avoid blocking the overlay; no additional runtime image dependency.
- Existing combat formulas, windows, settings, languages and farm totals retained.

## 1.0.1 — collector startup

- Request explicit standard Windows UAC authorization for the local collector only when needed.
- Rename the Luciole helper to Deucalion.exe; no repeated prompt on cancellation.
- Wait for a compatible running client and allow the stream to start after consent.

## 1.0.0 — initial release

- Combat: live statistics by role, companion metrics, local history, player ability breakdown and top-four MVP per role.
- Farm: session-wide gathering and confirmed crafting totals, NQ/HQ separation, possible jobs, market estimates and same-data-center comparisons.
- Adaptive overlay with movable/resizable window, minimized badge, keyboard controls, settings, cache management and animated job sprites.
- English default, 100 interface languages, flag selector and official game-name localization where available.
- Windows x64 release ZIP with a prebuilt collector and explicit one-time local setup.
- Bilingual documentation and an explicit third-party tool warning.

Known limitations: game-version compatibility is pinned; exact player identity may require a zone change; accurate overheal cannot be derived from incomplete data; some native game log updates are delayed; market data is indicative; automatic translations are not all native-speaker reviewed.

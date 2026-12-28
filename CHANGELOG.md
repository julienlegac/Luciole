# Changelog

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

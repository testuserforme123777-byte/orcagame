# Python migration status

**Target:** Pygame Community Edition (pygame-ce) + Pygbag  
**Campaign structure:** 8 worlds containing multiple levels. The current Python slice implements playable levels 1–21 across seven named regular worlds. Level 10's Tangled Forest and Level 11's Spore Gardens puzzle runtimes are integrated; Level 11 includes its ordered spore bells, glowfish school, companion, crosswind current and anchor. Level 12 adds the Kelp Cathedral light route, ordered root pillars, seed-stone cradle, kelp sprite and two conditional currents. Level 13 adds the Frozen Labyrinth's three optical mirror paths, cyan/amber refraction, hidden frost receiver and five under-ice air pockets. Level 14 adds the Drifting Ice Fields sequence with three moored floes, linked crossing valves, current corridors and an optional refraction puzzle. Level 15 adds the Aurora Vault beacon sequence, hidden archive receiver, cyan/amber prism route and Ice Leviathan encounter. Level 16 adds the north-station pressure sequence, one-shot pressure emitter and buoyant basin; Level 17 adds Black Smoker Fields with its one-shot pressure-reactive emitter/core and timed thermal/current network; Level 18 adds the Pressure Throne approach, pressure-depth exposure/safe-dome runtime and Hadal Sovereign guardian. Level 19 begins Nordic Realms with its ordered rune route, Norn shade memory plate/cache, player gravity well, reflected fjord-gate beam and sonar material study. Level 20 adds Roots of Yggdrasil with twin root weights/cradles, ordered hidden runes, conditional currents, player polarity fields and the World Tree mirror/prism route. Level 21 adds Ragnarok Sanctum with ordered fjord runes, a sonar-revealed sky rune, player/root gravity wells, a moving World Root and cradle, the sanctum wheel/prism beam, hidden aurora seal and Frost Jötunn rune-heart vulnerability station. End-to-end acceptance remains pending.  
**Reference implementation:** `src/` JavaScript browser game  
**Migration branch:** `feature/pygame-level-21`

## Implemented

- [x] Separate Python package and project metadata; original JavaScript browser game remains unchanged.
- [x] Pygame CE desktop entry point and Pygbag-compatible asynchronous browser loop.
- [x] Keyboard action mapping and F1–F21 level shortcuts (each function key selects the correspondingly numbered level).
- [x] Player, platform, projectile, enemy and guardian models.
- [x] Source buoyant swimming acceleration, drag, directional current bonus, facing and fixed 1/60-second simulation steps.
- [x] Solid and one-way platform collision, lead camera and world-edge clamping.
- [x] Authored static geometry and collectible/checkpoint/badge metadata for Coral Coast Dives 1–3, Sunken Ruins Dives 1–3, Deep Sea Trench Dives 1–3, and Kelp Forest Dives 1–3.
- [x] Original Orca, Raccoon, Octopus and Fox classic SVG sprite sheets; correct animation-row mapping, lazy loading, frame scaling/caching and facing flips.
- [x] Number-key character selection (1–4); player renderer does not substitute a procedural blob when source art fails; it displays an asset error.
- [x] All 15 original regular-enemy SVG sheets copied unchanged; shared four-column frame loader with per-enemy idle/move/telegraph/attack/hurt state selection.
- [x] Source-parity implementation for all 15 regular enemy IDs: authored definitions and section-scaled spawn counts; patrol/hover, bites, charges, dashes, lunge and blink state machines; exact ranged projectile families/cadence and source muzzle/facing; easy/hard count, speed and contact-damage scaling; nearest-diver AI, contact/stomp/projectile collision for either co-op diver; sonar-call fish nudges and Level 16/17 directional pressure-stun impulses. Regression tests cover the source-specific RNG/spawn cases, all attack families, co-op targeting/hits, and transient stun/damping.
- [x] Original SVG sheets for all seven main-campaign guardians, all seven empowered Echo guardians and the Primordial Convergence; shared six-row boss loader and animation state selection.
- [x] Main campaign guardian definitions, easy/hard health tuning, phase-two cadence, projectiles and five attack families: fire-lob, ice-spread, dash-charge, radial-summon and teleport-barrage.
- [x] Cross-system parity regressions also cover the shooter muzzle/fixed facing and RNG sequence; bubble-mine fixed facing; source spawn heights; and Kelp Guardian radial jitter/minion-side selection. Seven campaign guardian parity remains pending as tracked below.
- [x] Level 1 — The Living Reef: four authored reef walkers, six-device coral sequence, gate seal, current fields, optional seedshot shelf, seedshots, pickups, power-ups, one-hit protection, hazards, lives, checkpoint recovery and puzzle-gated exit.
- [x] Level 2 — Anemone Gardens: four authored reef flyers, ordered anemone puzzle, pearl-shell two-stop route, linked pressure plate, lantern unlock and current field.
- [x] Level 3 — Heart of the Reef: four-heart sequence, sonar reveal of the hidden echo shell, current field and puzzle-gated Coral Warden arena.
- [x] Level 3 Coral Warden encounter: source dimensions/health, patrol, fire-lob, health/phase display, damage, defeat animation and exit lock until the defeat animation finishes.
- [x] Coral Warden weak-point rule: after all four hearts are restored, sonar exposes the core for 2,200 ms; shots are consumed but do not damage the boss while its core is shielded.
- [x] Level 4 — Forgotten Entrance: three statue-mirror beam paths, receivers, magnetic relic/cradle, optional sentinel shield/deflector and harmful statue-eye beam damage.
- [x] Level 5 — Flooded Archives: reservoir and west-current sluices, three-state magnetic polarity, gated iron relic/cradle, east waterwheel sluice, two-step archive weight/pressure cradle and four authored current regions.
- [x] Level 6 — Colossus Sanctuary: sanctuary weight/pressure plate, attractor and repeller coils, magnetic core moved through west/east cradles, observatory mirror/prism path, two pressure valves and two authored current regions.
- [x] Level 6 Ruin Colossus encounter is connected to its source boss ID and original SVG guardian sheet; its core remains shielded until sonar exposes it for the source 1,800 ms window.
- [x] Level 7 — Echo Caverns: authored Deep Sea Trench layout, three sonar-revealed beacons, resonant crystal relay, collectibles, checkpoint and exit gating.
- [x] Level 7 optional Acoustic Memory Chamber: bounded four-pulse co-op recording with per-diver attribution, source-style stone/hollow returns, ordered replay at one pulse per update, dashed replay echoes, synthesized sonar/material-return audio, replay/cancel, two-origin solution and temporary optional-cache reveal/open flow. Recording remains locked through the final replay wave; live/replay traces are bounded to 256, one-shot audio cues do not repeat after restore, and a deeply validated resume payload preserves recordings, queued/in-flight playback timing/waves, traces and the cache-reveal countdown.
- [x] Audio system: synthesized music tracks for all seven campaign realms, seven Echo stages, seven campaign guardians, seven Echo guardians and the Convergence finale; original synthesized SFX for combat, pickups, damage, checkpoints, calls, sonar, seedshots and guardian encounters; adaptive notes on puzzle-device state changes; Level 7 acoustic-return playback; independent persistent music/effects settings and pause/resume handling. Audio uses generated waveforms and requires no copied sound assets.
- [x] Level 8 Vent Labyrinth: four authored device states, three conditional current corridors, sonar range/material returns, revealed echo-surface rendering, and F8 runtime selection.
- [x] Level 8 authored static layout data: four Deep Sea Trench floor segments, three hazards, nine decorations, four enemy spawn points, pickups, checkpoint, Double Shot and campaign badge.
- [x] Level 9 — Rift Below: three rift anchors, sonar-revealed hidden current anchor, resonant crystal relay, stone/hollow/absorbing echo returns, Abyss Emperor arena and 1,500 ms sonar weakness window.
- [x] Level 10 — Tangled Forest: seedling bud, gated four-position kelp fan, ordered side-root switch, kelp sprite follow/wait/assist commands and heart-root gate, growing/entangling kelp fields, two hold-and-launch root anchors, conditional currents and dynamic fan-gate collision.
- [x] Level 11 — Spore Gardens: ordered amber/teal/violet spore bells, four-position crosswind fan, moving glowfish school and optional garden lure response, spore sprite follow/wait/assist behavior, Mooncap Frond and central bloom, grouped current response and hold/release spore anchor.
- [x] Level 12 — Kelp Cathedral: tide valve and deflector light path, ordered three-spore-pillar sequence, pushable seed stone and root cradle, kelp sprite assist task, two conditional currents, dual hold-and-launch anchors, Kelp Guardian arena and sonar weakness window.
- [x] Level 14 — Drifting Ice Fields: ordered western/middle/eastern floe moorings, dependent crossing-current valves, three current corridors, optional refraction mirror and dynamic floe collision platforms. Pygame now simulates bounded floe buoyancy, water drag, angular drift, diver push impulses and current forces; mooring progress is earned by reaching and settling at each authored target. Position, velocity and orientation persist in mid-level resume snapshots. Rotated art uses conservative axis-aligned platform collision bounds.
- [x] Regression tests cover simulation, authored geometry, sprite assets/state mapping and actual visible-pixel drawing from all four player SVG sheets, enemy spawning/attacks, Levels 1–7 integrated puzzle sequences, Level 7 acoustic-memory resume round trips and validation, Level 8–14 puzzle-runtime integration tests, Level 10 companion/kelp/anchor/current and Level 11 spore-school/companion/anchor/current coverage, Level 21 cooperative-group/fallback/resume coverage and static layout metadata, boss patterns, Level 3/6 boss weak-point rules, JavaScript SaveManager v1–v3 progress migration, browser-storage adapters, portable JSON transfer files, and campaign enemy/guardian AI resume round trips and validation.

- [x] Level 16 — Hadal Depths Dive 1: north pressure station valve/core/cradle, orientation-2 deflector, sonar-revealed sponge gallery receiver, lower transit lock and orientation-1 relief wheel. A 350 ms warning precedes the directional pressure impulse. The core now integrates linear and angular velocity, uses polygon-clipped submerged area and centroid for buoyancy/torque, resolves rotated-core/player contacts with SAT and angular impulses, and collides against rotated basin extents with restitution and spin damping. This remains a bounded single-body fluid approximation; it does not simulate multi-body fluid displacement or general fluid pressure coupling.
- [x] Level 19 — Nordic Realms Dive 1: authored Rune Fjords layout and pickups; ordered shore/tide/sky runes; orientation-1 fjord gate and derived prism receiver; tide current and optional polarity-controlled player gravity field; four sonar-revealed material returns; bounded 8-second / 160-sample / 24-interaction Norn shade trace; allowlisted sigil replay, shade-only plate occupancy, gated optional cache switch and hidden cache. R records/stops and T replays the solo shade. Trace save/load and co-op ownership are not implemented; the reflected beam is a deterministic authored route, not a general ray tracer.
- [x] Level 18 — Hadal Depths Dive 3: authored Pressure Throne layout, pressure-depth exposure with 5-second grace and 2.5-second damage cadence, entry/intake/coil/engine safe-dome definitions, and Hadal Sovereign boss arena with source dash-charge tuning. The source level has no `PUZZLE_LEVELS[18]` entry; the three conditional domes reference absent device states and therefore remain unpowered, matching the current source data.
- [x] Level 17 — Hadal Depths Dive 2: authored midnight-rift, sponge-garden, vent-chasm and abyss-gate layout, three hazards, enemy spawns, pickups, checkpoint and badge. The puzzle includes the sonar-revealed smoker receiver, two ordered basalt baffles, pressure burst valve/core/cradle, 4.2-second SURGE/QUIET phase, thermal relay/exposure fields and three conditional currents.

## Known simplifications

- Level 2 pearl shell, Level 4–6 magnetic/pushable objects, and the Level 9 resonant crystal advance between authored stops when the player interacts; continuous rigid-body/magnetic-field object physics is not yet implemented.
- Level 5 and Level 6 current zones apply the authored player flow after their corresponding sluice/valve is opened.
- Level 6's authored static layout has no one-way platforms. Its badge has been placed on the broad solid colossus-court floor to preserve a reachable campaign badge.

- [x] Level 21 — Ragnarok Sanctum: authored Nordic Realms Dive 3 layout, ordered fjord runes and sonar-revealed sky rune, attract gravity anchor, World Root movement into its linked cradle, sanctum wheel/prism beam, hidden aurora seal, player-indexed dawn/dusk role plates with a live co-op output, solo-only fallback activation, persistent fallback switch and transient occupancy reset on resume, Frost Jötunn guardian and timed rune-heart weakness station.

## Not yet ported / acceptance pending

- [ ] Complete end-to-end playthroughs of Levels 1–21 and source-parity reviews across the campaign.
- [x] Source-parity implementation and regression coverage for all 15 regular enemy movement/attack implementations and their shared combat interactions.
- [ ] Source-parity and end-to-end verification for all seven campaign guardian encounters.
- [x] Level 2 optional whistle-resonance crystal, whistle-led glowfish-school cooperation, creature-only pressure plate/cache and whistle/pulse harmony duet/cache with solo fallback. Regression coverage verifies resonance prerequisites/range, school call-follow and plate latch/cache reveal, different-player duet calls, solo fallback and optional-route independence.
- [ ] Full continuous physics for magnetic/pushable objects and drifting floes, and collision-aware pressure-core physics.
- [x] Level 15 frost pocket: source 9-second exposure limit, 5-second recovery, periodic exposure damage, vault frost-relay activation with -30/-20 thermal-control hysteresis, and Ice Leviathan station gating on 500 ms of safe recovery plus its 3.2-second cooldown/1.9-second vulnerability window. Level 18 powered domes remain unavailable because the source level has no corresponding puzzle-device states.
- [ ] Level 19 Norn's Shade save/load and co-op ownership.
- [ ] Generalized bioluminescence/light, pressure/breath survival and environmental systems beyond the implemented level-specific slices; Tide Trials are not integrated.
- [ ] Full co-op parity, including Player 2 boss targeting, special-mechanic ownership and touch input. Regular-enemy target selection, contact and projectile hits now support either diver.
- [ ] Full character palette variants, deeper profile customization and character-specific victory effects.
- [ ] Screen-reader narration, complete input remapping and device-specific touch-layout calibration.
- [x] Save portability: imports JavaScript SaveManager v1–v3 profile/progression (not its JavaScript live `gameplayState`), migrates the original Pygame v1/v2/unversioned progress formats, upgrades the browser v2 progress key to v3, persists Pygame progress and resume snapshots in browser `localStorage`, and supports manual portable JSON import/export (Ctrl+I / Ctrl+E). Campaign regular-enemy and guardian AI/projectiles/RNG are included in resume snapshots. Echo bonus guardian AI and transient Norn’s Shade traces remain outside encounter snapshots.
- [ ] Full source-vs-Python movement, combat and puzzle parity review.

## Verification record

- Tests are committed under `ports/pygame/tests/` for the Python simulation, original player/enemy/guardian artwork, Levels 1–21 layout/puzzle integration and guardian weakness timing.
- **The current committed pytest suite has not been run directly from this branch.**
- The earlier 20-check temporary harness result covered the first migration slice only. It is not evidence that the later enemy, sprite, puzzle or boss code has passed.
- Desktop Pygame launch, actual SVG rasterization, visual playtesting, Pygbag packaging and browser execution remain unverified. The available execution environment did not have pygame-ce installed and could not clone the branch directly from GitHub.
- GitHub Actions has not been used for this migration.
- Keep gameplay/browser acceptance pending until the committed tests and both desktop/browser builds have actually been run.

## Run locally

From `ports/pygame/`:

~~~powershell
py -m pip install -e ".[test,web]"
py -m pytest
py main.py
~~~

Keyboard shortcuts: `1–4` select character, `F1–F20` (where supported by the keyboard/SDL) start levels, `Q` pulses sonar, `E` interacts, `F` or `X` fires seedshots, and `Esc` quits.

Browser package:

~~~powershell
py -m pygbag .
~~~


## Bonus-content port boundary

The seven Echo level builders, seven Echo guardian rule engines and Primordial Convergence arena/attack cycle are now an internal `orca_game.bonus` subpackage. `orca_game.bonus_runtime` adapts its plain-data definitions to the typed Pygame world, puzzle, projectile and encounter models; the normal title/realm/stage flow launches Echo 1–7 after all 21 campaign stages are completed, and unlocks Convergence after all seven Echo guardians are cleared. Echo guardian clears and Convergence completion persist in progression saves. Mid-encounter Echo guardian AI is still restarted on resume, and full visual/gameplay acceptance and source-parity verification remain outstanding.

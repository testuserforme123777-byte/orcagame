# Orca Adventure — Python/Pygame migration

This is a separate Python implementation of Orca Adventure. The original JavaScript browser game remains intact and is still the reference implementation.

## Status

An incremental port, not a feature-complete replacement: the JavaScript game remains the reference. The campaign has **21 levels across seven regular worlds** (function keys select levels, not worlds); the seven Echo bonus stages and the Convergence finale are separate from it.

### Ported

Audited against the Python source in `orca_game/` (last review 2026-12-09). Anything only partly ported is listed in the second table instead.

| Area | What works |
|---|---|
| Runtime | Pygame CE, Pygbag-compatible async loop, fixed 60 Hz steps |
| Core gameplay | Swimming, drag, currents, solid/one-way platforms, camera, hazards, pickups, power-ups, checkpoints, lives |
| Art | 4 characters (keys 1–4), 15 enemy sheets, 7 guardian + 7 Echo + Convergence sheets; no procedural fallback |
| Levels 1–3 (Coral Coast) | Layouts, puzzles, Coral Warden, Level 2 whistle/glowfish/creature/duet route |
| Level 4 (Sunken Ruins) | Mirror beams, receivers, statue-eye beam damage |
| Levels 7–9 (Deep Sea Trench) | Echo Caverns beacons and optional acoustic-memory chamber, Vent Labyrinth, Rift Below anchor/crystal route and Abyss Emperor |
| Levels 10–12 (Kelp Forest) | Kelp sprite companion, growing kelp, root anchors, tide/light route, Kelp Guardian |
| Levels 13 and 15 (Arctic) | Breathing holes, aurora prisms, frost pocket thermal control, Ice Leviathan station timing |
| Level 17 (Hadal Depths) | Smoker receiver, basalt baffles, SURGE/QUIET cycle, thermal exposure |
| Level 18 (Hadal Depths) | Pressure Throne layout, pressure-depth exposure, Hadal Sovereign |
| Level 20 (Nordic Realms) | World Tree roots, hidden runes, polarity anchors, mirror/prism route |
| Level 21 (Nordic Realms) | Ragnarok Sanctum rune route, moving World Root, gravity anchor, wheel/prism beam, aurora seal and Frost Jötunn station; optional player-indexed Dawn/Dusk cache with solo fallback |
| Convergence finale | Seven fragments, two light prisms, gravity shard, multi-phase guardian; unlocks after all seven Echoes are cleared (saved) |
| Menus and options | Title/realm/stage menus, profile, difficulty, accessibility options, touch controls |
| Audio | Runtime-synthesized realm/Echo/boss music, original gameplay sound effects, sonar/acoustic cues and adaptive puzzle-state motifs; separate music and effects toggles |
| Saves | Versioned desktop/browser progress and resume, JavaScript progress migration, portable JSON import/export |

### Regular-enemy encounters

The Pygame encounter runtime now implements source-parity behaviour for all 15 regular enemy types: Walker, Flyer, Shooter, Razorfin, Electric Ray, Undertow Eel, Bubble Mine, Frost Wisp, Angelfish, Clownfish, Piranha, Swordfish, Lionfish, Lanternfish and Barracuda.

The implementation covers the authored enemy-selection bands and extended-course spawn density, grounded patrol and aerial movement states, species-specific bites, charges, dashes, lunges, chases, blinks and ranged attacks, plus projectile patterns and attack cadence. Spawn heights, fixed facing, random-number consumption and the shooter muzzle position follow the JavaScript reference. Easy/Hard settings tune enemy counts, movement/projectile speeds, firing cadence and contact damage.

Regular enemies select the nearest active co-op diver. Stomp, contact and projectile events identify the diver they affect. Call pulses nudge reactive fish, and the Level 16/17 pressure bursts apply directional knockback and temporary stuns. This work is separate from campaign guardian parity: the seven main-campaign guardian encounters still need their own source-parity review and end-to-end acceptance.

### Not ported or partial

| # | Area | Gap |
|---|---|---|
| 1 | Movable-object physics | Partial: the shared `movable_objects` module (swimmer push, attract/repel fields, solid blocking, stop snapping) drives the Level 5 iron relic only. Level 4 relic, Level 5 weight, Level 6 core, Level 2 pearl shell, Level 9 crystal and Echo objects still advance between authored stops |
| 2 | Level 14 floes | Partial: continuous buoyancy, drag, angular drift, current and diver impulses; collision remains axis-aligned and rotation is visual only |
| 3 | Level 16 pressure core | Partial: polygon buoyancy, angular response, rotated SAT contact and basin-wall collision; fluid remains a bounded single-body approximation |
| 4 | Level 18 powered domes | Blocked: the source level has no `PUZZLE_LEVELS[18]` puzzle devices |
| 5 | Level 19 | Partial: authored beam route (no general ray tracer); Norn's Shade (R record/stop, T replay) is solo, transient, not saved or co-op |
| 6 | Level 21 | Implemented: player-indexed dawn/dusk plates auto-activate the cache in co-op; solo fallback is used only with fewer than two active player slots; fallback state persists and live occupancy resets on resume |
| 7 | Level 7 acoustic memory | Implemented: four-pulse co-op buffer, ordered one-per-update replay, live/replayed traces, optional cache reveal/open flow, and validated mid-level snapshots for recordings, playback timing/waves, traces and reveal countdown |
| 8 | Echo 1–7 | Partial: playable slices on the integrated `orca_game.bonus` rule engines with stop-based objects and simplified light/current routing |
| 9 | 15 regular enemies | Source parity implemented: all 15 authored definitions, section-scaled spawn counts, patrol/hover and species attacks, projectile patterns, difficulty damage, co-op target selection, and call/pressure knockback; regression-covered |
| 10 | 7 campaign guardians | Partial: five shared attack families; per-boss parity not accepted |
| 11 | Local co-op | Partial: shared lives/puzzles and regular-enemy targeting/hits for either diver; Player 2 touch input, full boss targeting and special-mechanic parity missing; no online multiplayer |
| 12 | Save portability | Implemented: JavaScript SaveManager v1–v3 profile/progression import, Pygame v1/v2/unversioned progress migration, browser localStorage v2-key upgrade, Ctrl+I/Ctrl+E JSON transfer, and campaign enemy/guardian AI, projectiles and RNG resume. JavaScript live gameplay snapshots and Echo guardian AI are not converted. |
| 13 | Environmental systems | Missing as general systems: bioluminescence, light propagation, pressure/breath survival (only level-specific slices) |
| 14 | Audio | Implemented: synthesized seven-realm and seven-Echo themes, seven campaign-boss and seven Echo-guardian themes plus Convergence, gameplay SFX, sonar/Level 7 acoustic cues, adaptive puzzle-state motifs and independent persisted music/effects toggles. No external audio files; spatial stereo mixing is not implemented. |
| 15 | Presentation | Missing: palette variants, deeper profile customization, victory effects, Tide Trials |
| 16 | Accessibility and input | Missing: screen-reader narration, full input remapping, touch-layout calibration |
| 17 | Acceptance | Pending: end-to-end playthroughs of Levels 1–21, parity review, full pytest run, desktop and Pygbag runs |

The Python port remains a separate implementation; the JavaScript browser game is still the reference and has not been replaced. A pytest suite is present under `tests/`, but the current full suite, desktop playthroughs and Pygbag/browser runtime have not been recorded as passing. Treat those acceptance gates as pending until results are documented.

### Campaign levels and shortcuts

The Echo selector unlocks after all 21 campaign stages are completed. Echo 1–7 can also be started with the **B**, **N**, **M**, **G**, **H**, **J**, **K** development shortcuts while playing; the Convergence finale unlocks in the selector once all seven Echoes are cleared.

| Shortcut | World — Level | Main objective |
|---|---|---|
| F1 | Coral Coast — Dive 1 | Awaken the reef devices and open the reef gate |
| F2 | Coral Coast — Dive 2 | Activate the anemones, move the pearl shell and light the garden lantern |
| F3 | Coral Coast — Dive 3 | Restore the four reef hearts and defeat Coral Warden |
| F4 | Sunken Ruins — Dive 1 | Seat the iron relic and align three mirror/receiver paths |
| F5 | Sunken Ruins — Dive 2 | Open the sluices, route currents and power the archive lift |
| F6 | Sunken Ruins — Dive 3 | Move the magnetic core between cradles, focus the prism and defeat Ruin Colossus |
| F7 | Deep Sea Trench — Echo Caverns | Reveal and activate three echo beacons; the acoustic memory chamber is an optional secret |
| F8 | Deep Sea Trench — Dive 2 (Vent Labyrinth) | Rotate the basalt baffles and final deflector, activate the crystal regulator, and use sonar to inspect echo materials |
| F9 | Deep Sea Trench — Dive 3 (Rift Below) | Reveal the hidden anchor, move the resonant crystal to activate its relay, stabilize all anchors and defeat the Abyss Emperor |
| F10 | Kelp Forest — Dive 1 (Tangled Forest) | Wake the seedling bud, align the kelp fan, activate the side-root switch, then command the kelp sprite to open the heart root gate |
| F11 | Kelp Forest — Dive 2 (Spore Gardens) | Ring the three spore bells in order, align the crosswind fan, fold the mooncap frond and wake the central bloom with the spore sprite |
| F12 | Kelp Forest — Dive 3 (Kelp Cathedral) | Align the tide beam, restore three root pillars in order, seat the seed stone and defeat Kelp Guardian |
| F13 | Arctic Ice Shelf — Dive 1 (Frozen Labyrinth) | Route cyan and amber light to the frost receiver and surface at breathing holes |
| F14 | Arctic Ice Shelf — Dive 2 (Drifting Ice Fields) | Moor three floes and open their crossing currents |
| F15 | Arctic Ice Shelf — Dive 3 (Aurora Vault) | Restore the aurora beacons, prism route and Ice Leviathan encounter |
| F16 | Hadal Depths — Dive 1 | Equalize the north station, wake the sponge receiver and open transit |
| F17 | Hadal Depths — Dive 2 | Cross the midnight rift, sponge garden and vent chasm to the abyss gate |
| F18 | Hadal Depths — Dive 3 | Navigate crush-depth exposure and defeat the Hadal Sovereign at the Pressure Throne |
| F19 | Nordic Realms — Dive 1 | Restore the shore, tide and sky runes; align the fjord gate and route its light to the prism |
| F20 | Nordic Realms — Dive 2 | Reconnect both World Tree roots, restore hidden runes and focus the mirror into the prism |
| F21 | Nordic Realms — Dive 3 (Ragnarok Sanctum) | Restore the fjord runes, draw the World Root into its cradle, align the sanctum wheel, awaken the aurora seal and defeat Frost Jötunn |

## Porting guide

See [PORTING_GUIDE.md](PORTING_GUIDE.md) for the detailed source-to-Python workflow, campaign terminology, architecture map, implementation rules, asset guidance, test requirements and pull-request checklist.

### Menus, profiles and accessibility

The Pygame app now opens on a title screen rather than dropping directly into a debug-selected level. Use **Enter** to browse the seven campaign realms, then choose one of the three stages in that realm. Press **Tab** on the realm/stage screens to switch between the numbered campaign and the Echo bonus campaign. The Echo selector remains locked until all 21 campaign stages are completed. Its Convergence finale slot unlocks after all seven Echo guardians are defeated and that progress is saved. The existing F1–F21 and B/N/M/G/H/J/K shortcuts remain available as development shortcuts during play.

The character/profile screen lets you select Orca, Raccoon, Octopus or Fox and enter a profile display name. The options screen includes high-contrast UI, larger text, reduced background motion, on-screen touch controls, extra sonar guidance, optional local co-op, independent background music and sound-effect toggles, plus Easy/Hard difficulty selection for the next stage. Press **P** or **Esc** during play to pause; **O** opens options and returns to the previous game/pause state. Recovery and victory screens provide continue/restart/menu and next-stage flows.

Touch controls can be enabled in Options. They provide left/right/up/down movement, sonar, shoot and interact buttons; touch and mouse pointer input share the same virtual-button mapping. The keyboard remains available at all times. High contrast and large text affect the in-game HUD as well as menus, while reduced motion suppresses the animated bubble layer.

Profile name, selected character, difficulty, audio toggles and supported accessibility/co-op options are persisted in the desktop/browser progression save. Pygame save schema version 3 migrates the earlier v1/v2 progression records and browser storage key. Migration from the JavaScript save format is supported for profile/progression only. A screen-reader narration layer, full input remapping and device-specific touch-layout customization are not included yet.

### Local co-op

Enable **Local co-op (two players)** in Options before starting a stage. Both divers share one screen, the objective/puzzle state, projectiles, score, collectibles and life pool. Both players must reach the exit to complete the stage together. The camera follows the midpoint between them; this is same-device keyboard co-op, not online multiplayer.

| Player | Movement | Shoot | Interact | Sonar |
|---|---|---|---|---|
| Player 1 | W/A/S/D | F or X | E | Q |
| Player 2 | Arrow keys | Right Ctrl | Right Shift | Right Alt |

Player 2 uses a separate character sprite and independent movement, shooting cooldown and interaction/sonar inputs. In Level 2, Player 2 can also whistle with **1** and emit a harmony pulse with **2** for the optional duet cache. Hazards affect either diver and draw from the shared lives. Collectibles can be gathered by either player. Regular enemies now target the nearest active diver, and their contact and projectile hits can affect either player. Remaining co-op gaps include Player 2 touch input, full boss targeting, special-mechanic ownership and Norn's Shade.

## Requirements

- Python 3.10 or newer
- pygame-ce 2.5.8 or newer
- pytest for tests
- pygbag for browser packaging

Install from this directory:

~~~powershell
py -m pip install -e ".[test,web]"
~~~

Node.js and npm are not required for the Python test suite.

## Run on desktop

~~~powershell
py main.py
~~~

Controls:

| Action | Keys |
|---|---|
| Swim left / right (Player 1) | A / D |
| Swim up / down (Player 1) | W / S or Space |
| Player 2 movement (when co-op enabled) | Arrow keys |
| Player 2 shoot / interact / sonar | Right Ctrl / Right Shift / Right Alt |
| Player 2 whistle / harmony pulse (Level 2) | 1 / 2 |
| Interact with puzzle devices | E |
| Pulse sonar / expose guardian weak point | Q |
| Fire seedshots | F or X |
| Record / stop Norn's Shade (Level 19) | R |
| Replay Norn's Shade (Level 19) | T |
| Select Orca / Raccoon / Octopus / Fox | 1 / 2 / 3 / 4 |
| Pause / resume | P or Esc |
| Open options during play | O |
| Import portable JSON / JavaScript SaveManager save | Ctrl + I |
| Export portable JSON save | Ctrl + E |
| Select Echo 1–7 | B / N / M / G / H / J / K |
| Coral Coast — Level 1 | F1 |
| Coral Coast — Level 2 | F2 |
| Coral Coast — Level 3 | F3 |
| Sunken Ruins — Level 4 | F4 |
| Sunken Ruins — Level 5 | F5 |
| Sunken Ruins — Level 6 | F6 |
| Deep Sea Trench — Level 7: Echo Caverns | F7 |
| Deep Sea Trench — Level 8: Vent Labyrinth | F8 |
| Deep Sea Trench — Level 9: Rift Below | F9 |
| Kelp Forest — Level 10: Tangled Forest | F10 |
| Kelp Forest — Level 11: Spore Gardens | F11 |
| Kelp Forest — Level 12: Kelp Cathedral | F12 |
| Arctic Ice Shelf — Level 13: Frozen Labyrinth | F13 |
| Arctic Ice Shelf — Level 14: Drifting Ice Fields | F14 |
| Arctic Ice Shelf — Level 15: Aurora Vault | F15 |
| Hadal Depths — Level 16: Pressure Stations | F16 |
| Hadal Depths — Level 17: Black Smoker Fields | F17 |
| Hadal Depths — Level 18: Pressure Throne | F18 |
| Nordic Realms — Level 19: Rune Fjords | F19 |
| Nordic Realms — Level 20: Roots of Yggdrasil | F20 |
| Nordic Realms — Level 21: Ragnarok Sanctum | F21 |
| Quit (window close) | Close the window |

### Level 4 — Forgotten Entrance

Switch on the forecourt magnetic coil, then guide the iron relic to its cradle. Rotate the forecourt, gallery and court mirrors to route each lantern beam into its matching prism. The statue-eye beam is harmful while the sentinel shield blocks it; E moves the shield away. The optional sentinel deflector can also be aligned to its sensor.

### Level 5 — Flooded Archives

Open the reservoir sluice, then the west current valve. Set the archive magnetic polarity to repel (two E presses). Guide the iron relic to its magnetic cradle. This unlocks the east waterwheel sluice. Finally, press E twice near the stone weight to move it through the two stops into the archive pressure cradle.

### Level 6 — Colossus Sanctuary

Set the western coil to attract, then move the magnetic core into the western cradle. Set the eastern coil to repel (two E presses) and move the core into the eastern cradle. Rotate the observatory mirror twice to focus the lantern onto the Colossus prism. Open both pressure valves. When all eleven required states are complete, enter the guardian arena. Pulse **Q** to expose Ruin Colossus's rune core for 1.8 seconds, then fire seedshots while it is exposed.

### Level 7 — Echo Caverns and optional Acoustic Memory

Activate the three sonar-revealed Echo Caverns beacons and seat the resonant crystal in its relay notch to complete the required route. The Acoustic Memory Chamber is an optional secret in the eastern cavern; it is not part of the three-beacon objective.

Inside the marked chamber (around x=2050–2710), press **Q** from up to four positions to record sonar pulses. The shared co-op recording buffer retains each pulse's world position and the diver who emitted it. Capture both the **STONE / SHARP** and **HOLLOW / RING** returns from positions separated by at least 220 world units. Then swim to the memory console near **(2380, 370)** and press **E** to replay the stored pulses in order. The expanding rings show each original pulse position; dashed echo lines distinguish replayed returns from live sonar traces. Press **E** again at the console to cancel playback without deleting the recordings.

A successful replay reveals the hidden memory cache for nine seconds. Swim to the cache near **(2600, 360)** and press **E** to open it; replay never opens it automatically. The cache remains optional, including after the main Level 7 objective is complete.

Mid-level resume snapshots preserve the bounded recording buffer, the pending replay sequence and timing, active wavefronts, live and replay echo traces, and the cache-reveal countdown. Resume validation checks the nested pulse/trace data before restoring it. One-shot sound cues are not replayed after loading.

### Level 10 — Tangled Forest

Wake the seedling bud, rotate the kelp fan to orientation 1, activate the side-root switch, then swim near the kelp sprite and press **E** twice to command it from follow to wait to assist. Keep pace with it as it travels to the heart root gate. Growing kelp can slow and entangle you. Hold **E** at either root anchor and release to launch along its current.

### Level 14 — Drifting Ice Fields

Push each floe into its mooring, then open its crossing-current valve. The sequence is west → middle → east; each crossing unlocks the next floe. The optional refraction mirror is not required for the exit. The Python port simulates each floe continuously: buoyancy returns it toward its waterline, water drag damps linear and angular motion, diver contact and interaction impulses push it, and enabled crossing currents add drift. Floes become moored only after reaching and settling at their authored target; their position, velocity and orientation are included in mid-level resume snapshots. Rotation is visualized with conservative axis-aligned platform collision bounds.

### Level 15 — Aurora Vault

Restore the low, vault and crown aurora beacons in order. Align the prism wheel to orientation 2, use sonar near the final chamber to reveal the hidden archive receiver, then activate it after both cyan and amber prisms light. Once the vault is restored, use sonar near the Ice Leviathan core station to expose its heart before firing. Stay out of the frost pocket once its exposure meter fills; activate the vault frost relay for thermal control, and recover in safe water for 500 ms before the core station will expose the Ice Leviathan's heart.

### Level 16 — Hadal Depths

The north pressure core uses a rotated rectangular rigid-body approximation. Pressure bursts apply linear and angular impulse; submerged polygon area drives buoyancy and drag; diver contact uses separating-axis collision and angular impulse; rotated bounds collide against the basin walls. The fluid is still an authored single-body volume rather than a general multi-body fluid solver.

Open the north station valve and clear its warning cone. The directional burst propels the pressure-reactive core; swim into it from the left to help guide it into the north cradle. Turn the north deflector to orientation 2, use **Q** near the sponge gallery to reveal its hidden receiver, then activate it. Open the lower transit lock and set the relief wheel to orientation 1. The three resulting current corridors are shown as they become active. The Python port schedules the authored warning, applies directional pressure impulses to the player/core, and simulates the rising basin with polygon buoyancy, angular response and collision-aware rigid-body contacts. General multi-body fluid simulation remains out of scope.

### Level 17 — Black Smoker Fields

Use sonar near the start to reveal the hidden smoker receiver. Align the western basalt baffle to orientation 2, open the smoker burst valve, and let its warning resolve into a directional pressure pulse that propels the basalt core into its cradle. Align the eastern baffle to orientation 3 and stabilize the smoker regulator. The smoker plume cycles through SURGE/QUIET; its hot plume and the valve's cooling lane track thermal exposure and recovery. The three current corridors follow the baffles and pulse phase.

### Level 19 — Rune Fjords

Restore the shore rune first, then the tide rune. Use sonar to reveal the sky rune after the tide rune is active. Align the fjord gate to orientation 1 so its reflected lantern beam reaches the fjord prism. The tide rune opens the central current; the optional gravity anchor can attract (one E press) or repel (two E presses) the swimmer while the tide route is active. Sonar also reveals four optional material returns: sharp stone, faceted crystal, muffled soft material and damped basalt.

The optional Norn's Shade cache is separate from the required rune route. It is a solo mechanic: when local co-op is enabled, recording and replay are disabled. After restoring the shore rune, use **Q** near the hidden Norn memory sigil to reveal it. Press **R** to start recording, swim to the sigil and interact with it during the trace, then swim to the memory plate and press **R** again to stop. Press **T** to replay. The shade replays the recorded sigil interaction and remains on the plate; while it holds the plate, the live player can cross the cache gate, activate the switch and open the hidden cache. Shade recordings are transient in this Pygame port and are not included in progress or resume saves.

### Level 20 — Roots of Yggdrasil

Reconnect the western root weight with its cradle, then open the World Tree current. Use **Q** to reveal the two hidden root runes and activate them in order. Tune the western gravity anchor to attract (one **E** press) and the eastern repel anchor to repel (two **E** presses). Restore the eastern root weight to its cradle, then rotate the World Tree mirror twice to orientation 2 so the lantern beam reaches the root prism. The current corridors and western player gravity field are conditional on the current valve. The western attractor and eastern repeller move their linked root weights continuously into the authored cradles; the swimmer is also affected by the western polarity field.


### Level 21 — Ragnarok Sanctum

Activate the first and second fjord runes in order, then use **Q** near the third rune to reveal it before interacting. Restore all three runes, set the sanctum gravity anchor to **attract (+)** and open the World Root current. The root is pulled continuously into its cradle. Once it is seated, rotate the Ragnarok wheel twice to orientation 2; its beam lights the sanctum prism. Use **Q** near the hidden aurora receiver to reveal it, then interact to awaken the aurora seal. Enter the final arena and use **Q** near the Frost Jötunn rune station to expose its heart for a short attack window. The station has a recharge period between exposures.

To open the optional sanctum duet cache in co-op, Player 1 must remain on the dawn rune at **(3750, 330)** while Player 2 simultaneously holds the dusk rune at **(4000, 330)**. The two roles are player-indexed, not interchangeable; leaving either plate releases the cache output. When fewer than two player slots are active, the nearby solo release switch is the fallback. Its activation is saved, but live dawn/dusk occupancy is recalculated after resume or a player-slot change. The cache is optional and never gates campaign completion.

### Echo bonus stages

The seven Echo stages are separate bonus encounters. They unlock in the stage selector after all 21 campaign stages are completed. During play, the **B**, **N**, **M**, **G**, **H**, **J** and **K** development shortcuts can start Echo 1–7 directly.

- **Echo 1 — Tidal Chorus:** restore the three pearls in order, aim the tidal vane and crown mirror, charge the coral prism, then set the gravity anchor and seat its pearl.
- **Echo 2 — Echo Foundry:** seat both foundry weights, open the resonance bridge, strike the drum, align the seal mirror and charge the prism.
- **Echo 3 — Void Crown:** use sonar to reveal and activate the three void signatures, then restore the heart anchor. The Void Emperor's veil opens only during its timed tide window.
- **Echo 4 — Thornheart Circuit:** awaken the three thorn blooms in order, aim the fan, carry the seed to its cradle, set the gravity anchor and wake the seal. During the guardian fight, destroy its regrowing seedpods before they bloom and heal it.
- **Echo 5 — Whiteout Prisms:** align each ice mirror and charge the three prisms in sequence, reveal the hidden shard with sonar, seat the ice relic and align the aurora crown. The Whiteout Leviathan rotates a mirror ward; attack from its flank.
- **Echo 6 — Pressure Cycle:** open both pressure valves, ride the timed surge to seat the core, tune the gravity anchor, set the relief wheel and release the seal. The Pressure Sovereign's armour opens after its dash-and-mine sequence.
- **Echo 7 — Ragnarok Seal:** restore the three runes in order (sonar reveals the final rune), open the root current, seat the root anchor, align the mirror, charge the prism and reveal the aurora seal. The empowered Jötunn shows a rune sequence; strike the runes in order to expose its heart.

The Pygame implementation uses authored stop positions for movable objects and simplified current/light routing; it does not yet reproduce every continuous magnetic, optical or environmental simulation from the JavaScript reference.

### Progress saves

Campaign completion, best score/completion counts, profile name, selected character, difficulty, accessibility/co-op options, completed Echo guardians and the Convergence completion flag are automatically saved to a versioned JSON document. On desktop, the progress file is stored at `%APPDATA%\\orca-adventure\\progress.json` on Windows, `~/Library/Application Support/orca-adventure/progress.json` on macOS, or `$XDG_DATA_HOME/orca-adventure/progress.json` (default `~/.local/share/orca-adventure/progress.json`) on Linux. Set `ORCA_ADVENTURE_SAVE` to override the path. In Pygbag, progress and the active-run resume snapshot are stored separately in browser `localStorage`.

The loader validates the full Pygame progress document, migrates the original unversioned/v1 Pygame formats and imports the JavaScript `SaveManager` v1–v3 profile/progression fields. It maps completed campaign levels, compatible score records, character, profile name, difficulty, Echo clears and the Convergence flag. The JavaScript `gameplayState` is intentionally not translated: it uses the JavaScript runtime's world, puzzle and encounter structures, which cannot safely be restored as Pygame objects.

A separate `resume.json` (or browser localStorage entry) is updated about once per second. Press **R** on the title screen after relaunch to resume the last Pygame campaign or Echo stage. Campaign snapshots preserve player/co-op partner state, collectibles, puzzle state, regular-enemy AI and projectiles, the active campaign guardian and its projectiles, plus both encounter RNG states. Level 7 has a dedicated validated payload for acoustic recordings and replay; Level 14 floe motion and Level 21 role/fallback state are also preserved. Live Norn's Shade traces and puzzle fields containing runtime objects are restarted. Echo bonus guardian AI is not yet included in the encounter snapshot.

Use **Ctrl+E** to export a portable JSON file and **Ctrl+I** to import one. A Pygame export carries progress plus the current mid-level resume snapshot, if a run is active. Importing that kind of file restores its active run; importing a JavaScript SaveManager file restores its compatible profile/progression only. Desktop builds use native file dialogs; Pygbag uses the browser upload and download flow. Pygbag documents the `localStorage`, upload-event and virtual-filesystem download interfaces used here ([Pygbag code FAQ](https://pygame-web.github.io/wiki/pygbag-code/)).
## Run tests

From this directory:

~~~powershell
py -m pytest
~~~

The tests cover simulation, authored geometry, puzzle logic, encounter rules and sprite-sheet structure. The committed suite includes headless SDL tests that rasterize selected original SVG sprite sheets. Actual desktop display, complete level playtesting and browser acceptance are separate verification steps.

## Build and run in a browser

Pygbag packages pygame-ce games for modern browsers using WebAssembly. Its instructions require an asynchronous `main()` game loop and an `await asyncio.sleep(0)` yield inside each frame; both are implemented in `orca_game/app.py`.

From this directory:

~~~powershell
py -m pygbag .
~~~

Open the local address reported by Pygbag (normally `http://localhost:8000`). All source sprite sheets used by this Python port are stored under `ports/pygame/assets/`; no remote runtime asset requests are used. The first browser run may need to download the WebAssembly runtime.

References:
- [Pygbag quick start and asset requirements](https://pygame-web.github.io/wiki/pygbag/)
- [pygame-ce image loading and SVG rasterization](https://pyga.me/docs/ref/image.html)
- [pygame-ce project](https://github.com/pygame-community/pygame-ce)

## Migration principles

1. Preserve original game behaviour, data and stable identifiers where practical.
2. Keep the JavaScript game playable until the Python version has passed feature-parity checks.
3. Port game systems in small, testable slices.
4. Reuse original artwork and authored level data; convert asset formats only when required by the Python/browser runtime.
5. Keep desktop and browser builds on the same Python simulation code.

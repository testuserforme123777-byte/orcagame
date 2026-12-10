# Orca Adventure — Python/Pygame port

The Python implementation in this directory is a separate port. The JavaScript game at the repository root remains the reference implementation; this port is not yet a feature-complete replacement.

See the [main README](../../README.md) for the player guide, campaign and level descriptions, enemies, controls, co-op instructions and gameplay walkthroughs. This file is limited to Pygame-specific implementation status and developer workflows.

## Port status

Audited against `orca_game/` on 2026-12-09.

| Area | Pygame implementation |
|---|---|
| Runtime | pygame-ce, fixed 60 Hz simulation and Pygbag-compatible asynchronous loop. |
| Campaign | 21 campaign levels across seven worlds, plus seven Echo bonus encounters and The Convergence finale. |
| World map | Interactive seven-realm expedition atlas with connected level routes, clear/ready/locked states, guardian seals, mouse selection and keyboard navigation. |
| Expedition Journal | 22 creature and guardian records grouped by realm; sonar discoveries, field notes, source references, saved discovery IDs and seven realm-completion pod markings. Open with `J` from the title/map. |
| Core systems | Swimming, currents, collisions, hazards, pickups, power-ups, checkpoints, lives, puzzle devices and camera. |
| Enemies and guardians | All 15 regular enemy types and all seven campaign guardians, with source-authored behaviours and co-op targeting. Regression coverage is present; full encounter playthrough/visual acceptance remains pending. |
| Level content | Authored campaign layouts and puzzle runtimes; see the source modules and [migration status](MIGRATION_STATUS.md) for the detailed implementation inventory. |
| Bonus content | Seven Echo routes and guardian rule engines, plus Convergence. Echo objects use continuous swimmer/gravity movement and bounded light tracing; visual/gameplay and source-parity acceptance remain pending. |
| Local co-op | Same-device two-player play with independent controls and player ownership, shared progression/objectives, per-diver effects and recovery. Online multiplayer is out of scope. |
| Presentation and accessibility | Customization, palettes, reduced-motion-aware effects, touch controls, remappable inputs and supported speech/Braille output. Native reader support depends on the platform. Desktop/browser visual acceptance remains pending. |
| Audio | Runtime-synthesized music and sound effects, with separate music/effects settings. |
| Save portability | Pygame progression migration, compatible JavaScript profile/progression import, portable JSON transfer and campaign resume snapshots. JavaScript live gameplay snapshots are not converted; Echo guardian AI is not included in resume snapshots. |
| Environmental systems | Reusable bounded light, breath and pressure systems. Their authored level coverage remains scoped; broader cross-world authoring and visual tuning need acceptance. |
| Daily Tide Trials | Deterministic daily challenges, source-compatible layouts/seeds, bounded solver/replay validation and saved best times. Desktop/browser visual acceptance remains pending. |
| Movable-object physics | Bounded continuous swimmer-push and magnetic-field movement for the Level 2 pearl shell, Level 4 relic/shield, Level 5 relic/weight, Level 6 core and Level 9 crystal. Purpose-built models provide continuous movement and contact-driven puzzle activation; this is not a general-purpose rigid-body solver. |

## Known gaps and acceptance

| Area | Remaining work |
|---|---|
| F-03 Sound radar | Partial: stereo panning and sonar/material-return audio exist. The full source feature still needs independent radar/caption settings, direction/distance captions and off-screen edge indicators. |
| F-05 The Surface | Partial: per-diver under-ice breath and selected buoyancy systems exist. Surface crossing, momentum-based breach, spyhop/camera look-ahead and authored air-hole/surface integration are not ported. |
| F-06 Ecosystem puzzles | Partial: whistle-led glowfish attraction, creature-only plates, school routing and companion commands exist. General attractor/repeller (including flee-light) and predator/prey behaviors are not ported. |
| JavaScript live-save import | Profile/progression import is supported; JavaScript active `gameplayState` snapshots are not converted. |
| Echo encounter resume | Echo guardian AI and transient encounter state restart on resume rather than continuing mid-fight. |
| Level 18 puzzle | **Corrected 2026-12-10:** the JavaScript reference *does* define `PUZZLE_LEVELS[18]` (see gap 1 below). The port only has the pressure-dome survival layer, so the conditional domes stay unpowered because the devices that power them do not exist yet. |
| Campaign and bonus acceptance | Complete end-to-end playthroughs and visual acceptance for Levels 1–21, Echo 1–7 and Convergence; finish source-parity review. |
| Verification | Run the full pytest suite, launch the desktop build, package/run Pygbag in a browser, and record visual/gameplay acceptance. |

### Source comparison: not yet ported (JavaScript reference, reviewed 2026-12-10)

Found by comparing the JavaScript game (`src/worlds/puzzle-data.js`, `docs/level-design/MECHANIC_BACKLOG.md`, `src/worlds/level-introductions.js`, enemy rendering) with the Python source. Puzzle-device IDs for Levels 1–17 and 19–21 all exist in the port; the gaps below are missing systems or content. “Unverified” means no counterpart was found by searching the port, not that behaviour was tested.

| # | Gap | Details |
|---|---|---|
| 1 | Level 18 puzzle (Pressure Throne engine) | Missing devices `intake-valve`, `intake-deflector`, `hidden-echo-receiver`, `pressure-coil`, `light-coil`, `intake-prism`, `engine-prism`, `engine-heart`, plus the engine light network, a pressure emitter and relay, the valve-gated `engine-intake-water` volume, the `engine-lift-pressure` / `engine-crossflow-pressure` fields, three conditional currents, the boss station and weakness window. `level_eighteen.py` only models domes; its docstring claiming the source has no puzzle is wrong. |
| 2 | Valve-gated water volumes | JS Level 14 has three basins (`west/middle/east-ice-basin`, surface 332 → 305 eased at 90 units/s when each current valve opens); the port uses one fixed shallow layer. Level 16 `north-station-basin` (395 → 350, valve-gated) and Level 18 intake water (440 → 315) have no valve-gated equivalent; Level 16's free-surface model needs a parity check. |
| 3 | Sustained pressure fields | `sponge-gallery-pressure` (Level 16) and the Level 18 lift/crossflow fields (steady directional force on swimmers, gated by devices) have no counterpart; the port has pressure bursts only. |
| 4 | Pressure relays | One-hop relay chaining of pressure bursts (Level 18) is unverified/missing. |
| 5 | Entity-group currents | Level 11 `spore-garden-living-school` (glowfish school, companion and pushables carried by currents with per-member mass/drag, speed caps and exclusion zones) is unverified. |
| 6 | Level introductions | The 21 narrative briefings shown before each campaign level (`level-introductions.js`: title, world, story text) have no equivalent. |
| 7 | World tint and hard-mode enemy look | Enemies tinted per world (hue-rotate by world index) and the saturated hard-mode look are not applied to the Python enemy sprites. |
| 8 | Compact icon HUD | The JavaScript HUD was reduced to icon chips (world glyphs, short counters); the Pygame HUD still uses long text lines. |
| 9 | Level 7 regressions | `create_campaign_level(7)` silently returned Level 1 until 2026-12-10 (fixed with a regression test). The sonar-buffer test had a stale expected value: its `player_at()` fixture already positions the player by centre, so the first retained centre is 2300, not 2333; the assertion now matches the fixture and the implementation's `Player.center_x`. |
| 10 | Test status | Many tests in the port fail or cannot be collected without pygame installed; run `python -m pytest` and read `test-reports/REPORT.md` before relying on any “ported” claim above. |

The [migration status checklist](MIGRATION_STATUS.md) tracks implemented slices and outstanding work in more detail. Tests exist under `tests/`, but the committed full suite, desktop playthroughs and Pygbag/browser runtime have not yet been recorded as passing. Do not treat regression coverage as a substitute for execution or gameplay acceptance.

## Requirements and setup

- Python 3.10 or newer
- pygame-ce 2.5.8 or newer
- pytest for tests
- pygbag for browser packaging

Install the port and its test/browser dependencies from this directory:

```powershell
py -m pip install -e ".[test,web]"
```

Node.js and npm are not required for the Python test suite.

## Run and verify

Run the desktop game:

```powershell
py main.py
```

Run the tests:

```powershell
py -m pytest
```

Package for the browser:

```powershell
py -m pygbag .
```

Pygbag serves the local build at the address it reports (normally `http://localhost:8000`). The app uses an asynchronous `main()` loop and yields with `await asyncio.sleep(0)` each frame. Source sprite sheets are stored under `assets/`; the runtime does not request remote game assets.

## Developer shortcuts

These are development shortcuts for selecting content directly; the normal title and stage selectors remain available.

| Shortcut | Starts |
|---|---|
| F1–F21 | Campaign Levels 1–21, respectively |
| Ctrl+B, Ctrl+N, Ctrl+M, Ctrl+G, Ctrl+H, Ctrl+J, Ctrl+K | Echo 1–7, respectively |

For gameplay controls and in-game menu instructions, use the [main README](../../README.md).

## Technical references

- [Porting guide](PORTING_GUIDE.md) — source-to-Python workflow, architecture, implementation rules and contribution checklist.
- [Migration status](MIGRATION_STATUS.md) — implementation checklist and verification record.
- [Pygbag quick start and asset requirements](https://pygame-web.github.io/wiki/pygbag/)
- [pygame-ce image loading and SVG rasterization](https://pyga.me/docs/ref/image.html)
- [pygame-ce project](https://github.com/pygame-community/pygame-ce)

## Migration principles

1. Preserve original game behaviour, data and stable identifiers where practical.
2. Keep the JavaScript game playable until the Python version has passed feature-parity checks.
3. Port systems in small, testable slices.
4. Reuse original artwork and authored level data; convert assets only when required by the Python/browser runtime.
5. Keep desktop and browser builds on the same Python simulation code.

# Orca Adventure — Python/Pygame port

The Python implementation in this directory is a separate port. The JavaScript game at the repository root remains the reference implementation; this port is not yet a feature-complete replacement.

See the [main README](../../README.md) for the player guide, campaign and level descriptions, enemies, controls, co-op instructions and gameplay walkthroughs. This file is limited to Pygame-specific implementation status and developer workflows.

## Port status

Audited against `orca_game/` on 2026-12-10. This single status table combines implementation scope, automated evidence and outstanding work. “Missing?” is **Yes** whenever implementation, test execution or acceptance is still incomplete; it does not necessarily mean the feature itself is absent.

The latest recorded full-suite report is from 2026-12-11, against main commit
`286318eee6a054fe55c5f253ba9ff78d1dd21417` (merge of [PR #138](https://github.com/testuserforme123777-byte/orcagame/pull/138)):
**767 tests executed, 767 passed, 0 failed, 0 errors and 0 skipped**. The JUnit
report includes both Journal integration tests added in PR #138. “No related
failure reported” means only that the relevant tests did not report a failure
in the cited run; it does not establish complete gameplay or platform acceptance.

| Area / feature | Pygame implementation / port status | Automated verification recorded | Missing? | Missing work / acceptance |
|---|---|---|---|---|
| Runtime | pygame-ce, fixed 60 Hz simulation and Pygbag-compatible asynchronous loop. | No full runtime acceptance result recorded. | Yes | Verify desktop launch and Pygbag/browser execution. |
| Campaign and level introductions | 21 campaign levels across seven worlds, with source-authored titles, world names and narrative briefings; seven Echo bonus encounters and The Convergence finale. | Briefing rendering and navigation tests are present; the briefing-render test passed in the reported suite. | Yes | Complete campaign-flow acceptance across all 21 levels; review desktop/browser presentation and source parity. |
| World map | Interactive seven-realm expedition atlas with connected level routes, clear/ready/locked states, geometric guardian seals, mouse selection and keyboard navigation. | Regression tests now cover progression unlocks, map hit targets at desktop/browser sizes, pointer selection before Enter-to-dive, locked-node rejection, screen-reader realm/level/guardian-state narration, and high-contrast/reduced-motion rendering. The new tests have not yet been run on this branch. | Yes | Run focused and full pytest suites; verify desktop/Pygbag visual layout, pointer/keyboard behaviour and spoken announcements with supported assistive technology. |
| Expedition Journal and sonar discovery | 22 creature and guardian records grouped by realm; sonar discoveries, field notes, source references, saved discovery IDs and seven realm-completion pod markings. Open with `J` from the title/map. | Catalogue, nearest-target scan, save validation/migration, profile-store persistence, keyboard navigation and screen-reader field-note/source narration are covered by regression tests. Both PR #138 integration tests passed in the 767-test full-suite report on main commit `286318eee6a054fe55c5f253ba9ff78d1dd21417`. | Yes | Verify spoken output with a supported desktop reader and Pygbag browser speech, plus visual layout and navigation on desktop/browser. |
| Core systems | Swimming, currents, collisions, hazards, pickups, power-ups, checkpoints, lives, puzzle devices and camera. | Broad test coverage exists; the recorded full suite had one Surface failure, fixed later by PR #131. | Yes | Record a new focused and full pytest run; complete end-to-end gameplay verification. |
| Gameplay HUD | Compact, wrapping icon chips for world/level, difficulty, lives, score, deaths, power-ups, objectives and contextual air/pressure/guardian status; concise key hints remain at the screen edge. | HUD regression coverage executed in the reported suite; no HUD test failure was reported. | Yes | Compare in-game layout with the JavaScript HUD and verify narrow/browser layouts. |
| Enemies and guardians | All 15 regular enemy types and all seven campaign guardians, with source-authored behaviours, co-op targeting, per-world enemy hue filters and the saturated/contrasted hard-mode look. | Existing regression tests cover enemy type bands, AI attacks, nearest-diver targeting, damage, all seven guardian attack families/phase-two patterns, source-definition values and sprite filters. This change adds visible-pixel render checks for all 15 enemies and all seven campaign guardian sheets at 960×540 and 1280×720, plus a full attack/phase/defeat lifecycle check for every campaign guardian. New tests are not yet executed. | Yes | Execute focused/full suites; complete the manual guardian-level playthrough and desktop/Pygbag comparison in [the encounter visual acceptance checklist](ENCOUNTER_VISUAL_ACCEPTANCE.md). |
| Level content and Level 18 Pressure Throne | Authored campaign layouts and puzzle runtimes. Level 18's authored engine, pressure and boss-station sequence is ported. | Level 18 authored-layout and puzzle-runtime integration tests ran without a reported failure in the recorded suite. | Yes | Complete desktop/browser playthrough, pressure and boss timing checks, co-op acceptance and source-parity review. |
| Level 7 regression fixes | Builder-selection and sonar-buffer fixes are represented in regression tests; bounded-buffer origin expectation is `2300`. | Tests are present, but focused and full pytest suites have not been rerun since the correction; no passing result is established for that correction. | Yes | Run the Pygame PR workflow and confirm the Level 7 tests pass in that exact full-suite run; complete desktop/Pygbag browser acceptance. |
| Bonus content | Seven Echo routes and guardian rule engines, plus Convergence. Echo objects use continuous swimmer/gravity movement and bounded light tracing. | Implementation is present; all-stage gameplay and guardian parity are not fully verified. | Yes | Complete all-stage gameplay, visual and guardian source-parity acceptance. |
| Local co-op | Same-device two-player play with independent controls and player ownership, shared progression/objectives, per-diver effects and recovery. Online multiplayer is out of scope. | Co-op-specific regression coverage exists across selected systems; complete two-player acceptance is not recorded. | Yes | Verify full two-player campaign, guardian, puzzle and recovery gameplay. |
| Presentation and accessibility | Customization, palettes, reduced-motion-aware effects, touch controls, remappable inputs and supported speech/Braille output. Native reader support depends on the platform. | Automated coverage is partial; platform-specific acceptance is not recorded. | Yes | Complete desktop/browser visual acceptance and platform-specific assistive-technology checks. |
| Audio | Runtime-synthesized music and sound effects, independent music/effects settings, positional sonar-return ticks, independent Sound Radar and Sonar Captions options, direction/distance captions and off-screen edge indicators. | Implementation is present; complete audio-device/settings acceptance is not recorded. | Yes | Verify audio devices, settings persistence and gameplay audio behaviour. |
| Save portability and JavaScript live-save import | Pygame progression migration, JavaScript profile/progression import, strict partial active-run importer, portable JSON transfer and campaign resume snapshots. Only explicitly solo, pristine puzzle/encounter snapshots are eligible; unsupported or ambiguous states fall back to profile/progression import while preserving the existing Pygame resume. | Profile/progression migration, browser-storage adapters, portable JSON transfer and Pygame campaign/guardian resume have test coverage in the reported suite. | Yes | Partial feature: arbitrary active JavaScript `gameplayState` is not fully imported. Puzzle, campaign-encounter, Echo/Convergence guardian and co-op partner state still need validated adapters and end-to-end migration tests. |
| Environmental systems and valve-gated water | Reusable bounded light, breath and pressure systems. Levels 16 and 18 include sustained, device-gated directional pressure fields. Level 14 has three valve-gated basins. | Level 14 tests now cover each basin's independent valve, recovery, buoyancy/drag and resume waterline; Level 16 coverage includes buoyancy, waves, co-op forces and waterline resume; Level 18 includes intake transitions, co-op water forces and an intake-waterline resume test. The newly added Level 14 and Level 18 resume coverage has not yet been confirmed by a test run. | Yes | Run the new focused tests and full suite; complete desktop/browser waterline visibility, route-safety and force-tuning acceptance. Broader cross-world environmental authoring and visual tuning remain incomplete. |
| F-05 The Surface | Pygame-side solid-ice traversal and return behaviour; the JavaScript reference defines breath zones, not surface traversal. | The 2026-12-11 baseline failed `test_ballistic_return_cannot_pass_through_solid_ice`; the fix was merged in PR #131, but no post-merge full-suite result is recorded here. | Yes | Re-run focused Surface tests and the full pytest suite after PR #131; then verify desktop and Pygbag/browser gameplay. |
| Entity-group currents | Level 11 spore-school, companion, anchor and current interactions. | Regression coverage is present; no related failure was reported in the recorded suite. | Yes | Complete desktop/browser gameplay acceptance and review member interactions in the authored level. |
| Daily Tide Trials | Deterministic daily challenges, source-compatible layouts/seeds, bounded solver/replay validation and saved best times. | Regression coverage executed in the reported suite; no related failure was reported. | Yes | Complete desktop/browser visual and gameplay acceptance. |
| Movable-object physics | Bounded continuous swimmer-push and magnetic-field movement for the Level 2 pearl shell, Level 4 relic/shield, Level 5 relic/weight, Level 6 core and Level 9 crystal. Purpose-built models provide continuous movement and contact-driven puzzle activation; this is not a general-purpose rigid-body solver. | Purpose-built level-specific models are implemented; comprehensive feel/collision acceptance is not recorded. | Yes | Verify physics feel, collision behaviour and puzzle activation in each authored level. |

“Missing?” flags outstanding work, not necessarily absent implementation. Automated
coverage is not complete acceptance: passing unit or integration tests do not
establish full level playthroughs, visual parity, desktop input/audio behaviour
or Pygbag/browser compatibility.

## F-06 ecosystem behaviour backlog

The existing Pygame port includes the source-authored whistle-led glowfish attraction, creature-only plates, school routing and companion commands. The following broader ecosystem behaviours are documented as future F-06 work, but are **not implemented in the JavaScript reference game either**. They are therefore upstream design/implementation backlog, not missing Pygame port features.

| Behaviour | Status in JavaScript reference | Potential future work |
|---|---|---|
| General attractor/repeller fields, including flee-light | Not implemented; the F-06 handoff explicitly lists these behaviours as outstanding. | Define authored field types, influence/range rules, creature responses and puzzle use cases before implementing in either runtime. |
| Predator/prey behaviours | Not implemented; the F-06 handoff explicitly lists these behaviours as outstanding. | Define species relationships, pursuit/avoidance rules, safe recovery and solo/co-op gameplay expectations before implementation. |

See [the F-06 handoff](../../project/architecture/handoffs/AGENT_HANDOFF_F06.md) for the source-side scope and [the Zone 4 creature-cooperation design](../../docs/level-design/ZONE_4_CREATURE_COOPERATION.md) for the existing creature interaction design.

## Known gaps and acceptance

Only genuinely incomplete or unported source features belong in this section.

| Area | Remaining work |
|---|---|
| Campaign and bonus acceptance | Complete end-to-end playthroughs and visual acceptance for Levels 1–21, Echo 1–7 and Convergence; finish source-parity review. |

### Verification still required

- Complete desktop and Pygbag/browser acceptance for the Journal, including spoken output with supported assistive technology and visual layout/navigation.
- Launch the desktop build and verify representative campaign, guardian, co-op and bonus encounters.
- Package and run Pygbag in a browser; record runtime and visual acceptance.
- Complete the source-vs-Python behaviour review across movement, combat, puzzles, audio, accessibility, UI, save/restore and progression.

The [migration status checklist](MIGRATION_STATUS.md) tracks the detailed implementation inventory. The latest recorded full suite ran 767 tests and passed all 767, including both Journal integration tests added in PR #138. Desktop playthroughs and Pygbag/browser acceptance are still not recorded as complete. Do not treat regression coverage as a substitute for execution or gameplay acceptance.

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

---


## User trying out

User trying out: Runtime

User trying out: Campaign and level introductions

User trying out: World map

User trying out: Expedition Journal and sonar discovery

User trying out: Core systems

User trying out: Gameplay HUD

User trying out: Enemies and guardians

User trying out: Level content and Level 18 Pressure Throne

User trying out: Bonus content

User trying out: Local co-op

User trying out: Presentation and accessibility

User trying out: Audio

User trying out: Save portability and JavaScript live-save import

User trying out: Environmental systems and valve-gated water

User trying out: F-05 The Surface

User trying out: Entity-group currents

User trying out: Daily Tide Trials

User trying out: Movable-object physics

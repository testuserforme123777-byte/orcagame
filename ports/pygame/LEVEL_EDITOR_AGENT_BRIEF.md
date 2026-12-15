# Pygame Level Editor — Agent Brief (single source of truth for agents)

- Scope: `ports/pygame/` only (Python 3.10+, `pygame-ce>=2.5.8`).
- A0 records the latest uploaded full-suite baseline for runtime commit `f4f13dd` (2026-12-15, after PR #192). Update A0 when a newer runtime test report is uploaded.
- **This file replaces** `LEVEL_EDITOR_PARITY_COVERAGE.md` (merged into Part C) and the earlier audit/defect/work-package sections of this brief (condensed into Part D). Do not recreate those files; extend this one.
- Other editor documents and what they are for:
  - `LEVEL_EDITOR.md` — user guide: launch, controls, keyboard-only walkthrough, file format, examples.
  - `orca_game/editor/AGENTS.md` — editor requirements and code layout (replaces the former ARCHITECTURE.md).
  - `project/architecture/handoffs/AGENT_HANDOFF_PYGAME_LEVEL_EDITOR.md` — chronological per-agent change log (repo convention; append to it, do not merge it here).

**How to use this file:** Part A = where things stand and what to do next. Part B = the original requirements baseline (numbering B1–B14 = the old §1–§14). Part C = campaign-parity requirement, source inventory, family coverage and the implemented slices. Part D = resolved defects, rules and reproduction commands.

---

# PART A — Current state and remaining work

<!-- state-review-2026-12-15 -->
## A0. Latest uploaded automated test baseline (2026-12-15; tested commit `0c76353`)

The latest uploaded full-suite report was generated on **2026-12-15 at 14:52:56 UTC** against commit `0c76353df78c5fd86f5a8ce18c80c71efb9cde6e` (the merge of PR #211). It records **1,425 tests: 1,188 passed, 237 failed, 0 errors and 0 skipped**. The 232 failures sharing `AttributeError: 'CustomLevelPuzzle' object has no attribute 'campaign_root_objects'` came from one constructor initialization-order defect. Five additional failures were the stale Level 1 boss assertion, missing selected companion-start inspector fields, the companion-task `"none"` sentinel being saved as a string, click-only testing of rectangle-only breath/pressure tools, and a stale source-branch count.

PR #212 fixes those reported failure groups and has merged to `main`. The report has **not** been rerun on the merged fix, and no matching GitHub Actions/check result is currently recorded. Do not treat the merge itself as a green test result.

Earlier uploaded reports on 2026-12-15 recorded 1,374/1,375 at 12:41 UTC (`f84a05f`) and 1,358/1,358 at 10:08 UTC (`f4f13dd`). Those are historical pytest results for earlier commits, not evidence for the current main branch. Uploaded pytest reports do not establish native desktop/HiDPI acceptance, Pygbag/browser play, physical assistive-technology acceptance or complete manual campaign playthroughs.

**Baseline rules for agents:**
1. Quote test counts only with the tested commit SHA and report generation time. A later runtime-code change needs a fresh report before its result can be called green.
2. Do not describe an uploaded report as a GitHub Actions/CI pass unless a matching workflow/check result exists.
3. Keep automated test success separate from desktop, browser, assistive-technology and manual gameplay acceptance.
4. Preserve `tests/test_import_all_levels_playable.py`: all 21 campaign levels must import, validate with zero errors and run in the custom runtime. Do not weaken it.

---

## A1. Snapshot

| Item | Result |
|---|---|
| Tests | Latest uploaded full-suite report: **1,188 passed / 1,425 tests, 237 failed, 0 errors, 0 skipped** on `0c76353`, generated 2026-12-15 14:52 UTC. 232 failures share a `CustomLevelPuzzle.campaign_root_objects` initialization-order error; five independent failures concern the Level 1 boss assertion, companion inspector handling, rectangle-only breath/pressure palette tools, and the level-number branch audit. Follow-up fixes are in PR #212; rerun the full suite before treating the status as green. |
| Editor | Rectangle selection, Select All, complete keyboard cycling, nested-object editing, centre-aware drag/nudge/resize and consistent mechanic hit-testing are present. This branch adds native canvas/inspector authoring for Acoustic Memory, Norn's Shade, companion anchors and breath/pressure profiles; its focused regression tests are added but not yet run. Native desktop/browser/assistive-technology sessions remain unverified. |
| Palette | 109 tools, including Acoustic chamber/console, Norn's Shade plate, companion start/task, breath zone/refill pocket and pressure zone/dome/field/emitter/relay, alongside the existing mechanic tools. |
| In-game access | The title-screen/atlas Custom Levels catalog (`U`) and `main.py --level file` have automated coverage in the current full-suite run; no human desktop session is recorded. |
| Campaign import | In the latest report, all 21 parameterized `test_import_all_levels_playable` cases failed during `CustomLevelPuzzle` construction because of the shared `campaign_root_objects` initialization-order defect. PR #212 moves that initialization before root-position derivation; rerun all 21 cases on the merged fix. This remains automated smoke coverage, not 21 human playthroughs or complete source-parity acceptance. |
| Editor code | `editor/` separates model/history/geometry, shared dependencies, rendering, inspector, dialogs, menus, editing, accessibility, event routing, recovery, palette management and runtime lifecycle. `editor/app.py` is the 231-line `Editor` composition root; the under-1,000-line requirement is met and enforced by `test_editor_architecture.py`. |
| Validation | 16 warning kinds (outside world, near start/exit, embedded collectible, density, unknown kinds, …), dependency-cycle detection, reference checks. |
| Robustness | `tests/test_editor_fuzz.py` passed all 8 deterministic seeds × 30 generated events in the current full-suite report. Each sequence drives the window-backed `Editor` through `handle()` and `draw()` under SDL's dummy driver. |
| Acceptance | The current report passes the six editor acceptance tests covering four simulated window sizes, UI-scale bounds/persistence and sprite-preview fallback. Standalone editor focus narration is implemented through the shared `Narrator` adapter (PR #198), but its focused regression test has not yet been executed. These are automated SDL-dummy tests; no native desktop/HiDPI session, Pygbag build/browser play-test or physical screen-reader/Braille acceptance is recorded. |
| Examples | Six bundled examples are present. The `mechanics_showcase` validation/round-trip/custom-conversion regression passed in the current full-suite report. Manual gameplay acceptance remains open. |

## A2. Remaining implementation gaps

Only unfinished code or authoring capabilities belong here. Automated tests that already pass, manual playtests, platform acceptance, CI administration and documentation upkeep are tracked separately and are not implementation gaps.

**Campaign-to-custom mechanic parity.** The custom-level importer/runtime still uses a generic device/dependency model for some source-authored puzzle behavior. Implement the remaining authored ordered completion sequences and bespoke side effects that cannot be represented by that model, plus campaign-specific optical effects beyond the generic light network. Preserve each level's source-authored prerequisites, state transitions and recovery behavior rather than flattening them into decorative devices. Levels 20–21 root weights, cradle links and root-gravity routing are implemented on the current follow-up branch; their new regressions still need execution.

**Active JavaScript run-state import.** Extend the current strict partial live-save importer with validated adapters for progressed puzzle state, campaign boss/encounter state, Echo/Convergence guardian state and the co-op partner. Unsupported or ambiguous snapshots must continue to fail safely to the explicit profile/progression-only fallback without overwriting existing Pygame resume data.

---

# PART B — Requirements baseline

These are the original requirements. Numbering B1–B14 equals the old §1–§14, so a reference such as "§6.4" in older commits and handoffs means B6.4. Unless Part A lists an item as open, treat these as satisfied.

### B1. Deliverables

1. **Level file format** (JSON, versioned) and a documented schema. See §4.
2. **Loader/validator module** `orca_game/custom_level.py` that turns a level file into the existing `CampaignLevel` dataclass (`orca_game/world.py`) and reports validation errors/warnings. No pygame dependency in this module, so it is unit-testable.
3. **Engine integration** so a custom level can be played with all normal gameplay (movement, enemies, power-ups, checkpoints, lives, boss, exit). See §5.
4. **The editor**: package `orca_game/editor/` started with `python -m orca_game.editor [file.json]` and from `main.py --editor`. See §6–§8.
5. **Icons** for every placeable element, generated procedurally at runtime (no new binary assets required). See §7.
6. **Play-test from the editor** (one key) and return to the editor at the same view/selection afterwards.
7. **Tests** under `ports/pygame/tests/` (headless, `SDL_VIDEODRIVER=dummy`, `SDL_AUDIODRIVER=dummy`). See §10.
8. **Docs**: a short `docs`-style section in `ports/pygame/README.md` plus `ports/pygame/LEVEL_EDITOR.md` (usage, shortcuts, file format) and a handoff file in `project/architecture/handoffs/AGENT_HANDOFF_PYGAME_LEVEL_EDITOR.md` following the style of the existing handoffs (what changed, what was verified, what was *not* verified).
9. Add the new packages to `[tool.setuptools] packages` in `pyproject.toml` (currently only `orca_game` and `orca_game.bonus`; a new `orca_game.editor` package will not be installed otherwise).

### B2. Facts about the code that drove the design (written for the original brief; several rows are now historical — see Part A for the current state)

These were checked in the repo when the brief was written.

| # | Fact | Where | Consequence |
|---|---|---|---|
| 1 | Every campaign level is a hand-written function (`_create_coral_level_two()` …, 21 of them) returning a frozen `CampaignLevel`. There is no external level file. | `orca_game/world.py` (`create_campaign_level`) | A file format and loader are required (§4). Do **not** convert or edit the 21 authored levels. |
| 2 | `CampaignLevel` fields: `number, id, name, world_id, world_name, width, height, start, exit_bounds, background, theme, platforms, hazards, decorations, enemy_spawn_points, collectibles, boss_id, surface_profile`. | `world.py` | The editor must be able to produce all of these except `surface_profile` (v2). |
| 3 | `EnemySpawnPoint(x, y, platform_index)` carries **no enemy type**. Types are chosen randomly from a table gated by `level.number` (`WalkerSystem._choose_type`), and the count is computed (`BASE_ENEMY_COUNT=4 + number//3`, ×1.5 on hard, repeated across spawn points). | `enemies.py` ~lines 233–425 | For an editor, "place a lionfish here" must spawn exactly a lionfish. **Engine change required**: optional explicit type per spawn point and an "exact placement" mode (§5.2). |
| 4 | There are 15 regular enemy types: walker, flyer, shooter, razorfin, electricRay, undertowEel, bubbleMine, frostWisp, angelfish, clownfish, piranha, swordfish, lionfish, lanternfish, barracuda. Sprites in `assets/enemies/<type>/`. | `enemies.py` `ENEMY_PALETTES`, `AERIAL_TYPES` | Icons/previews can reuse the real enemy sprite sheets via `EnemySpriteSheets` (`orca_game/enemy_sprites.py`). |
| 5 | The puzzle object is chosen by level number (`LevelOnePuzzle` … `LevelTwentyOnePuzzle`), and `Game._check_exit` refuses the exit until `puzzle.completed`. Boss spawn also waits for `puzzle.completed`. About 88 places in `game.py`/`puzzle.py` branch on level number. | `game.py` ~lines 95–120, `_check_exit` ~1189 | Custom levels need a **generic puzzle** (§5.3) and a way to avoid every level-number branch (§5.1). There is a precedent: `Game(tide_trial=...)` swaps `self.world` and uses `TideTrialPuzzle` (`tide_trials.py`). Follow that pattern. |
| 6 | Boss arena = the **last non-one-way platform**, arena rect `(x, y, width, 210)`. `BossSystem.spawn` raises `ValueError` if `arena[2] <= definition.width` or the boss id is unknown. | `game.py` ~157, `bosses.py` ~185 | The editor must enforce/validate: a boss needs a wide solid last platform (§9). |
| 7 | Boss ids (7 campaign): coral-warden, ruin-colossus, abyss-emperor, kelp-guardian, ice-leviathan, hadal-sovereign, frost-jotunn. Sprites exist for them in `assets/bosses/<id>/sheet.svg` (4×6 grid, 512 px frames, loaded by `BossSpriteSheets`, requires an SVG rasterizer). | `boss_sprites.py` | Boss icon in the palette can use frame (row 0, col 0) of the real sheet. If loading fails, fall back to a drawn placeholder; never crash. |
| 8 | Collectible kinds: `powerup` (with `power_up` in `sea-berry`, `golden-krill`, `bubble-shell`, `double-shot`), `life`, `checkpoint`, `badge`. Collectibles have unique string ids; collected state is tracked by id. | `world.py`, `game.py` ~984, `renderer.py` `_draw_collectibles` | Editor must generate unique ids. Power-ups, life, checkpoint, badge are all in scope. |
| 9 | Hazard kinds in authored data: `spikes`, `vent`. Hazard = `(id, kind, x, y, width, height)`. | `world.py` | Support exactly these two in v1. |
| 10 | Decoration kinds in authored data (all purely cosmetic): coral, fan, shell, coral-arch, reef-fan, shell-bed, coral-tower, bubble-column, kelp, kelp-arch, root-pillar, root-tree, vine-wall, leaf-canopy, forest-flower, flower, pillar, statue, urn, mosaic, broken-column, ruin-arch, sunken-vault, seal, rune-stones, rune-arch, crystal, ice-crystal, iceberg, ice-arch, glacier-spire, frozen-cave, snowflake, aurora-ribbon, fjord-bridge, angler, angler-lantern, glow-sponge, biolume-pillar, abyss-crystal, vent, vent-stack, trench-rock, hadal-chimney, pressure-rift, rift-portal, rift-spire. `(kind, x, y, scale)`. Derive this list from `world.py` at runtime (scan authored levels) instead of hard-coding it, so it stays correct. | `world.py` | The game draws decorations **procedurally** (`Renderer._draw_decorations`, a few shape families keyed by substring such as "bubble"/"shell"). There are no decoration image assets. |
| 11 | Theme = 5 pairs: `terrain`, `trim`, `accent`, `detail` colours (hex) and `style` ∈ {coral, ruins, trench, kelp, arctic, hadal, nordic}. Background = `(top_hex, bottom_hex)` gradient. | `world.py` | Provide colour pickers/presets (copy presets from the 7 realms). |
| 12 | `Platform(x, y, width, height, one_way, id, angle)`; width/height must be > 0, angle finite (radians). `GROUND_Y=480`, `WORLD_WIDTH=4800`, `WORLD_HEIGHT=840`, window 960×540, player 66×43. | `models.py`, `config.py` | Use these as defaults and for sanity checks. |
| 13 | Many authored levels also have special mechanics that live in per-level modules: currents, water volumes, pressure domes, movable objects, light beams, devices/puzzles, moving ice floes, surface profile. | `level_*.py`, `puzzle.py`, `environment.py`, `renderer.py` | **Out of scope for v1** (§11). Do not try to expose them. |
| 14 | Progress/saves/badges/journal/resume data are keyed by campaign level number 1–21 and are strictly validated. | `save_data.py`, `resume_data.py`, `journal.py` | Custom levels must **never write to campaign progression, badges, journal or resume data** (§5.4). |
| 15 | The app renders at a fixed 960×540 logical surface scaled to a resizable window (`display_scale.py`: `map_event`, `present`). F1–F21 jump to levels. | `app.py` | The editor is a separate window/loop. It may be larger (suggest 1280×720 default, resizable). F-keys are already taken in the game — don't reuse them in the game loop. |
| 16 | The test suite is 800+ tests and passes; tests construct `Presentation()` and `Game(...)` directly. | `tests/` | Existing tests must keep passing with **no edits** except where a test legitimately needs updating (explain in the handoff). |

### B3. Non-goals and hard constraints

- Do not modify or regenerate the 21 authored levels, the Echo/Convergence stages, boss definitions, or enemy AI.
- Do not add dependencies beyond `pygame-ce` (already required). No tkinter-only features; no native file dialogs (they are unreliable under pygame and absent in the Pygbag/web build). Build an in-app file browser instead (§6.7).
- Keep the style of the codebase: `from __future__ import annotations`, frozen/slotted dataclasses for data, type hints, small modules, comments only where they explain non-obvious behaviour.
- Everything must work with `pygame-ce` on Windows/macOS/Linux and must not crash when the SVG rasterizer or audio is missing.
- The editor must be fully usable **without a mouse** for core actions (the project cares about accessibility). See §6.5.

### B4. Level file format (v1)

JSON, UTF-8, extension `.orcalevel.json`. Default folder: `ports/pygame/custom_levels/` (create on first save; add to `.gitignore` only the `*.autosave.json` files).

```jsonc
{
  "format": "orca-level",
  "version": 1,
  "name": "My Reef Run",
  "author": "",
  "description": "",
  "realm": "coral-coast",            // theme preset id, informational
  "width": 4800,                      // 1600..20000, step 10
  "height": 840,                      // 540..2000
  "start": {"x": 80, "y": 432},
  "exit": {"x": 4690, "y": 390, "w": 70, "h": 90},
  "background": {"top": "#0b7189", "bottom": "#43c6ac"},
  "theme": {"terrain": "#a94f54", "trim": "#ffb36b", "accent": "#ff6f91",
            "detail": "#ffe0a8", "style": "coral"},
  "objective": {"type": "reach_exit"},   // see §5.3
  "boss": null,                       // or {"id": "coral-warden"}
  "platforms": [
    {"id": "p1", "x": 0, "y": 480, "w": 760, "h": 80, "one_way": false, "angle": 0.0}
  ],
  "hazards":      [{"id": "h1", "kind": "spikes", "x": 690, "y": 458, "w": 70, "h": 22}],
  "decorations":  [{"kind": "coral", "x": 350, "y": 470, "scale": 1.2}],
  "enemies": [
    {"id": "e1", "type": "walker", "x": 300, "y": 360, "platform": "p1"}
  ],
  "collectibles": [
    {"id": "c1", "kind": "powerup", "power_up": "sea-berry", "x": 520, "y": 350},
    {"id": "c2", "kind": "life", "x": 4200, "y": 410},
    {"id": "c3", "kind": "checkpoint", "x": 2200, "y": 465},
    {"id": "c4", "kind": "badge", "x": 2740, "y": 378}
  ]
}
```

Rules:
- Platforms are referenced by **id** in the file (not by index); the loader converts to `platform_index` for `EnemySpawnPoint`. Moving/deleting platforms must keep references valid (deleting a platform detaches its enemies and warns).
- Unknown top-level keys are preserved on load/save (forward compatibility). Unknown `kind`/`type` values load as a visible "unknown" placeholder and raise a validation **warning**, not a crash.
- A bad file must produce a readable error list in the editor, never a traceback.
- Write atomically (temp file + rename) and keep one `.bak` of the previous save.
- Provide `to_campaign_level(data) -> CampaignLevel` and `from_campaign_level(level) -> dict` (the second lets the editor **import any of the 21 authored levels as a starting point** — a very useful feature; simple fields only, mechanics from §2 row 13 are dropped with a notice).

### B5. Engine integration (keep changes minimal and covered by tests)

#### B5.1 Entry point
Add a way to start a game from a custom level without touching level-number branches: for example `Game(custom_level=<CampaignLevel + objective info>, difficulty=..., coop=...)` modelled on how `tide_trial` is handled in `Game.__init__`. Use a reserved level number for internal logic (suggest `0` or a high sentinel such as `900`) and make sure that **no** level-number-specific code (puzzle classes, `PressureDepthSystem` for 18, surface/breath systems, walker type gating) is triggered by it. Audit the ~88 `number ==` / `level_number ==` sites and list in the handoff which you checked.

#### B5.2 Explicit enemy placement
- Add optional `enemy_type: str | None = None` to `EnemySpawnPoint` (default `None` keeps every existing level byte-for-byte identical — assert this with a test that compares the spawn roll results of all 21 levels before/after).
- In `WalkerSystem._spawn_level_walkers`, when the level is a custom/exact level: create **exactly one enemy per placed spawn point** with its declared type, at the placed `x, y`, with patrol bounds from the referenced platform, no random extra enemies, no difficulty count multiplier (hard mode still applies speed/damage via `DIFFICULTY`). Make sure the shared `self.rng` consumption stays deterministic.

#### B5.3 Generic objective/puzzle
Create `CustomLevelPuzzle` implementing exactly the attributes/methods that `Game` uses on `self.puzzle` (see the list below) with a data-driven objective:
- `reach_exit` (default): `completed = True` immediately.
- `collect_all_badges`, `collect_n` (count of badges or power-ups), `defeat_boss` (requires a boss), `defeat_all_enemies`.
`Game` accesses on `self.puzzle`: `last_hint, update, states, progress, completed, sonar, update_boss_station, is_boss_vulnerable, floe_transform, emit_call, update_environment, update_entities_current, update_companion, update_anchor, thermal_warning, player_is_riding_floe, nearest, light_obstacles, interact, interact_from_shade, gate_blocked, devices, definition, update_shade_occupancy, update_floes`. Match the signatures by reading `TideTrialPuzzle` and a simple authored puzzle; no-op the ones that do not apply. `progress` must return `(solved, total)` so the existing "route is sealed (x/y)" message works.
- If the level has a boss, the boss must spawn when the objective prerequisites are met (default: on first reaching the boss arena start, or immediately when objective is `reach_exit`/`defeat_boss`) and the exit must stay locked until the boss-defeat event, as in authored levels. Reuse `_start_boss_if_ready`; document the chosen trigger.

#### B5.4 Isolation from campaign progress
Custom runs must not: unlock levels, award campaign badges, write the Expedition Journal, create/overwrite the campaign resume snapshot, or appear in the world map atlas. Easiest: a `custom` flag on `Game` that the app/progress code checks before saving. Verify with a test that completing a custom level leaves the save data unchanged.

#### B5.5 Launching custom levels outside the editor
Add a minimal "Custom Levels" entry to the title/atlas flow (or a command line `main.py --level path.orcalevel.json`) that lists files in `custom_levels/` and plays one. Keep it small; the editor's play-test is the primary path. (Note: another change is in flight so that campaign navigation routes to the atlas rather than the text "worlds" menu — do not depend on the `worlds` screen.)

### B6. Editor UX specification

#### B6.1 Layout (default 1280×720, resizable, minimum 960×540)
```
┌──────────────────────────────────────────────────────────────────────────┐
│ Menu bar: File  Edit  View  Level  Play  Help                            │
├────────┬─────────────────────────────────────────────────┬───────────────┤
│ Tool   │                                                 │ Properties    │
│ palette│                 Canvas (scrollable world view)  │ (selected     │
│ (icons │                                                 │  object / or  │
│ grid)  │                                                 │  level props) │
│        │                                                 │               │
├────────┴─────────────────────────────────────────────────┴───────────────┤
│ Status bar: cursor world x,y | zoom | snap | selection | validation count│
└──────────────────────────────────────────────────────────────────────────┘
        + mini-map (bottom-right of canvas), + validation panel (toggle)
```
The canvas draws the level as the game would: the vertical gradient background, platforms in theme colours (reuse the game's drawing code where practical — `Renderer._draw_platforms`, `_draw_hazards`, `_draw_decorations`, `_draw_collectibles`, `_draw_exit` — by refactoring them to accept a camera/world; if reuse is invasive, write editor-specific draw code that matches the look). Enemies are drawn with their real sprites (frame 0 of the idle row). Overlay (toggle): grid, platform ids, enemy patrol ranges, boss arena rectangle, player jump-reach guide, camera-viewport rectangle (960×540) at the cursor.

#### B6.2 Palette (left) — every placeable thing has an icon, name and tooltip
Tabs or collapsible groups, 40×40 px icons (see §7), searchable (type to filter):
1. **Select / Move** (default), **Pan**, **Erase**
2. **Terrain**: solid platform, one-way platform, slope (one-way with angle)
3. **Hazards**: spikes, vent
4. **Enemies**: all 15 types
5. **Collectibles**: sea-berry, golden-krill, bubble-shell, double-shot, extra life, checkpoint, badge
6. **Decorations**: all kinds (scrollable grid)
7. **Markers**: player start, exit zone
8. **Boss**: 7 guardians (single boss max; placing replaces)

#### B6.3 Mouse controls
| Action | Input |
|---|---|
| Place selected item | Left click (platforms/hazards/exit: click-drag a rectangle; shows live size) |
| Select | Left click on object; Shift-click adds/removes; drag empty space = box select |
| Move | Drag selection (snaps to grid; hold Alt to disable snap) |
| Resize rectangle objects | Drag the 8 handles |
| Rotate sloped platform | Drag rotate handle (snap 5°; Shift = free) |
| Pan | Middle-mouse drag, or Space + left drag, or right-drag on empty space |
| Zoom | Mouse wheel (zoom to cursor), Ctrl+wheel = horizontal scroll, Shift+wheel = vertical scroll |
| Context menu | Right-click on object: Duplicate, Delete, Bring to front, Properties… |
| Erase | Erase tool click, or Delete key on selection |
| Palette | Click icon to arm tool; double-click an object in canvas to arm the same kind |
| Tooltips | Hover 0.5 s over any icon or button |

#### B6.4 Keyboard shortcuts (all must appear in a Help overlay on `F1` or `?`)
| Key | Action |
|---|---|
| `Ctrl+N/O/S`, `Ctrl+Shift+S` | New / Open / Save / Save as |
| `Ctrl+Z`, `Ctrl+Y` / `Ctrl+Shift+Z` | Undo / Redo (unlimited within session, ≥200 steps) |
| `Ctrl+C/X/V`, `Ctrl+D` | Copy / Cut / Paste (at cursor) / Duplicate |
| `Delete`/`Backspace` | Delete selection |
| `Ctrl+A`, `Esc` | Select all / Clear selection or cancel tool |
| Arrow keys | Nudge selection by one grid step; `Shift` = 10 steps; `Alt` = 1 px |
| `G` | Toggle grid; `Shift+G` cycle grid size (10/20/40/80) |
| `S` | Toggle snap |
| `+` / `-` / `0` | Zoom in / out / reset (1:1) |
| `Home`, `End` | Jump to start marker / exit marker |
| `Tab` / `Shift+Tab` | Cycle selection through objects in x order (keyboard-only editing) |
| `1`–`8` | Switch palette group; `[` `]` cycle item within group |
| `Enter` | Place the armed item at the canvas centre/cursor (keyboard-only placement) |
| `F5` | Play-test from the start; `Shift+F5` play-test from the cursor/selected checkpoint |
| `F6` | Toggle validation panel; `F7` toggle overlays; `F8` toggle mini-map |
| `Ctrl+L` | Level properties (name, size, theme, objective, boss) |
| `PageUp/PageDown` | Move selection forward/back in draw order (decorations) |

#### B6.5 Keyboard-only and accessibility requirements
- Every command reachable by mouse is reachable by keyboard (menus open with `Alt+letter` or `F10`, arrow-navigable, Enter to activate, Esc to close).
- Visible focus ring on the focused widget; text fields support typing numbers, `Tab` to next field, `Enter` to commit, `Esc` to revert.
- Sufficient contrast, UI scalable with `Ctrl+Shift++` / `Ctrl+Shift+-` (UI scale 100–200%), colour-blind-safe validation markers (use icon + shape, not colour alone).
- Optional: announce selection/validation changes through the same spoken-output hook the game already uses for accessibility if one exists (`accessibility` extra in `pyproject.toml`: `accessible-output3`, `pyttsx3`); degrade silently if unavailable.

#### B6.6 Properties panel (right)
Shows editable fields for the selection (numeric fields with drag-scrub and typed entry, dropdowns, colour pickers with hex entry and the 7 realm presets, checkboxes):
- Platform: x, y, w, h, one-way, angle, id
- Hazard: kind, x, y, w, h
- Enemy: type, x, y, host platform (dropdown or "nearest"), read-only patrol range
- Collectible: kind / power-up, x, y (auto-generated id shown read-only)
- Decoration: kind, x, y, scale (0.5–3.0)
- Start/exit: x, y, (exit) w, h
- Level (nothing selected): name, author, description, width, height, background gradient, theme colours + style, objective type/target, boss
- Multi-selection: shared fields only (x/y offset, delete, align left/right/top/bottom/centre, distribute evenly)

#### B6.7 File handling
- In-app file browser dialog (list of `custom_levels/*.orcalevel.json`, new-name field, delete/rename, preview thumbnail optional).
- "Import authored level…" lists the 21 campaign levels; creates an editable copy (see §4).
- Autosave every 60 s to `<name>.autosave.json`; offer recovery on next launch after a crash.
- Dirty-flag in the title bar (`*`); confirm dialog (Save / Discard / Cancel) on New, Open, Quit.

#### B6.8 Play-test
- `F5` saves a temp copy, validates (errors block play with a clear message and select the offending object; warnings do not), launches the real `Game` in the same window using the existing renderer/controls/display scaling, and on `Esc` → "Return to editor" (or on level complete/quit) restores the editor state exactly (view, selection, undo history).
- `Shift+F5` starts from the selected checkpoint or the cursor position (set the player start for that run only).
- Play-test must not touch campaign saves (§5.4).

### B7. Icons

No external art is required. Generate every icon procedurally into a cache at startup (lazy, per palette group) and keep them crisp at 40×40 and 24×24:
- **Enemies**: crop the idle frame from the real sheets in `assets/enemies/<type>/` via `EnemySpriteSheets`; fall back to a coloured circle using `ENEMY_PALETTES[type]` with the first letter if loading fails.
- **Boss**: first frame of `assets/bosses/<id>/sheet.svg` (guarded; fallback silhouette with the boss colour).
- **Collectibles**: reuse the colours/shapes in `Renderer._draw_collectibles` (sea-berry `(255,183,109)`, golden-krill `(255,220,111)`, bubble-shell `(141,225,238)`, life `(255,139,158)`, checkpoint `(128,232,198)`, badge `(255,232,151)`) with a small glyph per kind so they are distinguishable without colour.
- **Terrain/hazards/markers**: simple vector glyphs drawn with `pygame.draw` (solid block, thin one-way bar with arrows, slope, spike triangles, vent with bubbles, flag for start, door/portal for exit).
- **Decorations**: render each kind with the game's own decoration drawer onto a small surface and scale to fit; since that drawer only has a few shape families, add a small per-kind tint/label so e.g. `iceberg` and `kelp` look different in the palette.
- Optional extra: a script `tools/export_editor_icons.py` that dumps all icons to `custom_levels/icons/*.png` for documentation.

### B8. Architecture suggestions (adapt if the code suggests better)

```
orca_game/
  custom_level.py          # schema, load/save, validate, to/from CampaignLevel (no pygame)
  custom_puzzle.py         # CustomLevelPuzzle (generic objectives)
  editor/
    __init__.py, __main__.py   # `python -m orca_game.editor`
    app.py                 # main loop, window, mode switch (edit <-> playtest)
    model.py               # EditorDocument: mutable level model, ids, selection
    commands.py            # undo/redo command objects (add/remove/move/resize/edit-prop/batch)
    canvas.py              # world view, camera, zoom, hit-testing, handles, overlays
    palette.py             # tool groups, icon grid, search
    icons.py               # procedural icon cache
    panels.py              # properties panel, validation panel, mini-map
    widgets.py             # button, text/number field, dropdown, colour picker, menu, dialog, tooltip
    files.py               # in-app file browser, autosave, recovery
    input_map.py           # all key/mouse bindings in one table (also feeds the Help overlay)
```
Keep all editing operations as undoable commands operating on the document model, with the canvas/panels as views. Hit-testing and snapping must be unit-testable without a display.

### B9. Validation (shown live in a panel; click an entry to jump to the object)

**Errors (block play-test/save-as-playable; saving the file itself is always allowed):**
- Missing start/exit; start or exit outside the world bounds
- No platform under the start position within 200 px (player would fall out immediately)
- Exit rectangle not reachable-ish: no platform within 300 px horizontally of it
- Platform with w/h ≤ 0 or non-finite angle; duplicate ids
- Enemy referencing a missing platform
- Boss selected but the **last non-one-way platform** is narrower than the boss width (`BOSS_DEFINITIONS[id].width`, e.g. Coral Warden 96) — message must name the rule from §2 row 6; offer a one-click "add boss arena platform at the end" fix
- Objective `defeat_boss` without a boss; `collect_*` with fewer items than required

**Warnings (play-test allowed):**
- Gap between consecutive platforms larger than a conservative jump/swim reach (make this a configurable constant; the game is a swimming platformer, so be generous)
- Enemy overlapping start position (within 150 px); hazard overlapping start/exit
- Collectible embedded inside a solid platform; checkpoint not supported by a platform
- More than N (suggest 60) enemies, or very dense clusters
- Unknown element kinds from a newer file version
- Objects outside the world bounds

### B10. Tests and verification

Add focused tests (do not rely on a display; use SDL dummy drivers and `pygame.Surface`):
1. **Format**: round-trip load/save is lossless (including unknown keys); malformed files give error lists; every authored level 1–21 survives `from_campaign_level → to_campaign_level` for the supported fields.
2. **Loader**: `to_campaign_level` produces a valid `CampaignLevel` (frozen dataclasses, correct `platform_index`, `exit_bounds` tuple, theme tuple-of-pairs).
3. **Engine**: a custom level starts via `Game(custom_level=...)` for each objective type; placed enemies spawn exactly as authored (types, counts, positions); level-number-gated random enemies do not appear; boss arena validation; exit locked/unlocked by objective; hard mode still works.
4. **Regression**: all 21 authored levels produce identical enemy spawn lists before/after the `enemy_type` field (capture a golden snapshot first); **the whole existing suite still passes** (report the exact count before and after).
5. **Isolation**: completing a custom level does not change save data, badges, journal, resume snapshot or the atlas.
6. **Editor logic (headless)**: undo/redo for every command type, hit-testing, snapping, resize handles, copy/paste, multi-select align/distribute, validation rules, palette filtering, keyboard-only placement (`Tab`/`Enter`/arrows).
7. **Smoke**: instantiate the editor app, feed synthetic `pygame.event.Event`s (place a platform, enemy, collectible, set start/exit, save, press F5, return), assert the document and saved file.
8. **Icons**: every palette entry has a non-empty icon surface, including when enemy/boss sprite loading is forced to fail.

In the handoff file state honestly what was and was not run (as the existing handoffs do). Run the full suite (`py -m pytest` from `ports/pygame/`) and include the result.

### B11. Phases (suggested order; each phase should leave the repo green)

1. **Format + loader + validation** (§4, §9, tests 1–2). No UI.
2. **Engine hooks** (§5; tests 3–5). Prove a hand-written JSON level is playable via `main.py --level`.
3. **Editor core**: window, canvas, camera, select/move/place for platforms, start/exit, undo/redo, save/load.
4. **Palette + icons + all element types** (enemies, collectibles, hazards, decorations, boss) and the properties panel.
5. **Productivity**: multi-select, copy/paste, align/distribute, snapping options, mini-map, overlays, validation panel, import authored level.
6. **Play-test round-trip**, autosave/recovery, help overlay, UI scale, polish, docs, handoff.

**Out of scope for v1 (list as "future work" in the handoff, do not half-build):** currents and water volumes, pressure domes, surface/breath zones, light beams, movable objects, ice floes, puzzle devices and sequences, per-level bespoke boss rules, Echo/Convergence stages, co-op-specific placement, undo history persisted across sessions, multi-level campaigns/world packs, sharing/export to the web build.

### B12. Acceptance criteria

- A person can launch the editor, place a start, platforms, an exit, several enemy types, every power-up kind, a checkpoint, a life, a badge, hazards and decorations using only the mouse, save, press `F5`, and play the level to completion in the real game.
- The same level can be built **keyboard-only** (documented in `LEVEL_EDITOR.md`).
- Placing e.g. one lionfish and one piranha on a custom level yields exactly those two enemies in the game.
- Every palette entry has an icon and tooltip; the Help overlay lists every shortcut from `input_map.py`.
- Invalid levels never crash the editor or the game; they produce readable messages.
- Authored levels 1–21, Echo stages, Tide Trials and all existing tests behave exactly as before.
- Custom play leaves campaign progression untouched.

### B13. Open decisions (use these defaults unless the project owner says otherwise)

| Question | Default |
|---|---|
| Editor window size | 1280×720 resizable; UI scale persisted in a small settings file next to `custom_levels/` |
| Grid size | 20 px (cycle 10/20/40/80); snap on |
| Reserved level number for custom runs | `0` (verify nothing indexes arrays by it) |
| Boss trigger | Boss spawns when the objective prerequisites are met; for `reach_exit`/`defeat_boss` it spawns when the player enters the arena's left edge |
| Max level width | 20 000 px (camera and world assumptions: verify nothing breaks above the authored 4 800) |
| Where custom levels live | `ports/pygame/custom_levels/` (gitignored autosaves, committed examples allowed) |
| Include 2–3 example levels | Yes: `examples/tutorial_reef.orcalevel.json`, one with a boss, one enemy showcase (used by tests too) |

### B14. File map for quick orientation

- Level data & dataclasses: `orca_game/world.py`, `orca_game/models.py`, `orca_game/config.py`
- Game construction and level-number branches: `orca_game/game.py` (`Game.__init__`, `_check_exit`, `_start_boss_if_ready`)
- Enemies and spawn logic: `orca_game/enemies.py` (`ENEMY_PALETTES`, `_choose_type`, `_spawn_level_walkers`, `WalkerSystem`)
- Enemy / boss art loaders: `orca_game/enemy_sprites.py`, `orca_game/boss_sprites.py`, `orca_game/svg_spritesheet.py`; assets in `assets/enemies/`, `assets/bosses/`
- Bosses: `orca_game/bosses.py` (`BOSS_DEFINITIONS`, `BossSystem.spawn`)
- Drawing of level elements: `orca_game/renderer.py` (`_draw_platforms`, `_draw_hazards`, `_draw_decorations`, `_draw_collectibles`, `_draw_exit`)
- Generic-puzzle precedent and data-driven level precedent: `orca_game/tide_trials.py` (`TideTrialPuzzle`) and the `tide_trial` branch of `Game.__init__`
- App loop, scaling, key map: `orca_game/app.py`, `orca_game/display_scale.py`, `orca_game/presentation.py`
- Save/progress (must not be touched by custom play): `orca_game/save_data.py`, `orca_game/resume_data.py`, `orca_game/journal.py`
- Handoff style to imitate: `project/architecture/handoffs/AGENT_HANDOFF_PYGAME_PORT_BOSS.md`
- Run locally from `ports/pygame/`: `py -m pip install -e ".[test]"`, `py -m pytest`, `py main.py`

---

# PART C — Campaign parity

## C1. Requirement and definition of done

**Requirement.** For each of the 21 authored levels, a person must be able to *import it into the editor, edit it, save it, and play it in the custom runtime with the same gameplay mechanics as the campaign* (puzzle graph, completion rule, currents, light, movable objects, breath/pressure, floes, boss encounter rules, etc.), and a level built from scratch must be able to use the same mechanics. Geometry-only import is **not** parity.

Constraints (unchanged from B5): no campaign level-number branches for custom levels; campaign behaviour and the 21 authored factories must not change; custom runs never touch campaign saves; unknown or not-yet-editable data must survive load/save (preserve-but-warn).

**Definition of done for a mechanic family** (all required before the family is called "supported"):
1. Typed, versioned schema section with IDs and references; validation of references, ranges, ordering and cycles; migration note from v1.
2. Importer fills it from the authored level (and keeps the raw snapshot as a fallback).
3. Editor: a palette tool or inspector section to create, move, resize, link and delete the objects, plus a canvas overlay that shows them. No field that can only be edited by hand-typing JSON.
4. Runtime: a generic, data-driven system built from the document (no `number ==` branches) with the same constants as the campaign source.
5. Tests: unit tests for schema/validation, an editor test (place, edit, undo, save, reload), and a **parity test** that drives the campaign `Game` and the imported custom `Game` with the same scripted inputs and asserts equal puzzle states / completion / boss-trigger results for at least one authored level using the family.

## C2. Source inventory — level by level

Source-level inventory from the 2026-12-12 audit (level layout factories in `world.py`; puzzle sources: levels 1–4 in `puzzle.py`, levels 5–21 in `level_five.py` … `level_twenty_one.py`; shared mechanics in `environment.py`, `light_beams.py`, `movable_objects.py`, `ecosystem_fields.py`, `school_runtime.py`, `predator_prey.py`, `surface.py`). It lists what each stage contains; it is **not** a statement of what the editor already covers (that is C4).

| Level | Authored layout source | Puzzle / mechanic source | Mechanic families identified in source |
|---:|---|---|---|
| 1 | `world.py` — default branch of `create_campaign_level(1)` | `puzzle.py` — `LevelOnePuzzle` | Ordered coral devices and prerequisites; shootable timed seedshot bud; required-device completion; state-gated directional currents and swim-surface multipliers; Coral Warden weakness window. |
| 2 | `world.py` — `_create_coral_level_two` | `puzzle.py` — `LevelTwoPuzzle` | Ordered anemone sequence; pressure plate; movable pearl-shell weight with discrete stops; directional current; attract/flee ecosystem fields with source links, target tags and solid-geometry occlusion; school route and optional ecosystem/predator-prey behaviours. |
| 3 | `world.py` — `_create_coral_level_three` | `puzzle.py` — `LevelThreePuzzle` | Four-heart dependency chain; hidden device revealed by sonar; required-state completion; restored current field; timed boss vulnerability window. |
| 4 | `world.py` — `_create_sunken_ruins_level_four` | `puzzle.py` — `LevelFourPuzzle` | Multi-stage light reflection; mirror normals/orientations; prisms and receivers; bounce limits; magnetic relic, magnetic field and cradle; optional shield and harmful beam; required receiver/device states. |
| 5 | `world.py` — `_create_sunken_ruins_level_five` | `level_five.py` — `LevelFivePuzzle` | Required relic/weight puzzle; movable objects; magnetic field; object cradles and stop positions; light/device progression (full constants and transitions require detailed extraction). |
| 6 | `world.py` — `_create_sunken_ruins_level_six` | `level_six.py` — `LevelSixPuzzle` | Multi-field movable core; discrete core fields/stops; west/east cradles; required state sequence; magnetic/field-driven object movement. |
| 7 | `world.py` — `_create_deep_trench_level_seven` | `level_seven.py` — `LevelSevenPuzzle` | Required trench puzzle states; authored echo surfaces/material interactions; sonar/light or sound study interactions (exact data fields to extract). |
| 8 | `world.py` — `_create_deep_trench_level_eight` | `level_eight.py` — `LevelEightPuzzle` | Echo surfaces; vent currents; required echo/device progression; timed or state-dependent current effects. |
| 9 | `world.py` — `_create_deep_trench_level_nine` | `level_nine.py` — `LevelNinePuzzle` | Rift echo surfaces; crystal object and relay plate; movable/relay interactions; required puzzle states. |
| 10 | `world.py` — `_create_kelp_forest_level_ten` | `level_ten.py` — `LevelTenPuzzle` | Ordered seedling/root-switch sequence; kelp ecosystem fields; root anchors; root currents; field source/target configuration. |
| 11 | `world.py` — `_create_kelp_forest_level_eleven` | `level_eleven.py` — `LevelElevenPuzzle` | Ordered spore-bell sequence; garden anchors and current; living-school entity group/members; glowfish route and route devices. |
| 12 | `world.py` — `_create_kelp_forest_level_twelve` | `level_twelve.py` — `LevelTwelvePuzzle` | Ordered spore-pillar sequence; cathedral anchors/currents; companion task and its target/state requirements. |
| 13 | `world.py` — `_create_arctic_ice_shelf_level_thirteen` | `level_thirteen.py` — `LevelThirteenPuzzle` | Breath holes/safe pockets; ice mirrors and light-reflection puzzle; required mirror/device states; Arctic surface/breath interactions. |
| 14 | `world.py` — `_create_arctic_ice_shelf_level_fourteen` | `level_fourteen.py` — `LevelFourteenPuzzle` | Moving ice floes; floe routes/stops; ice currents; water basins; buoyancy stiffness, water drag, angular drag, maximum speed and mooring radius. |
| 15 | `world.py` — `_create_arctic_ice_shelf_level_fifteen` | `level_fifteen.py` — `LevelFifteenPuzzle` | Ordered low/vault/crown beacon sequence; required beacon states; Arctic progression and boss/puzzle gating. |
| 16 | `world.py` — `_create_hadal_depths_level_sixteen` | `level_sixteen.py` — `LevelSixteenPuzzle` | Explicit device definitions; pressure fields; ordered device prerequisites; deep-pressure environment interactions. |
| 17 | `world.py` — `_create_hadal_depths_level_seventeen` | `level_seventeen.py` — `LevelSeventeenPuzzle` | Explicit Hadal device definitions; required state sequence; level-specific interaction and reveal rules (full transitions require detailed extraction). |
| 18 | `world.py` — `_create_hadal_depths_level_eighteen` | `level_eighteen.py` — `LevelEighteenPuzzle`; `PressureDepthSystem` | Pressure-zone bounds; pressure domes; emitter and relay; directional pressure fields; max exposure, exposure/recovery rates, warning threshold, grace period, damage interval and pulse timings. |
| 19 | `world.py` — `_create_nordic_realms_level_nineteen` | `level_nineteen.py` — `LevelNineteenPuzzle`; `NornsShadeSystem` | Ordered runes and fjord gate; hidden/revealed devices; echo surfaces with material profiles; current and player gravity field; light source/mirror/receiver network; bounded recorded shade actor with allowed interactions and timing/sample limits. |
| 20 | `world.py` — `_create_nordic_realms_level_twenty` | `level_twenty.py` — `LevelTwentyPuzzle` | West/east movable weights and stop positions; root current fields; player gravity field; level-specific state/dependency rules. |
| 21 | `world.py` — `_create_nordic_realms_level_twenty_one` | `level_twenty_one.py` — `LevelTwentyOnePuzzle` | Ordered fjord runes; root valve/anchor/cradle; player and root gravity fields; root current and anchor speed; hidden aurora receiver; sanctum wheel/prism; boss station; boss weakness window and cooldown; solo/duet state rules. |

## C3. Shared runtime mechanic catalogue

These modules are part of the authored-level data contract and must be represented by the schema and inspectors; they are not mere renderer effects.

| Runtime module | Data / behaviour that the editor must expose |
|---|---|
| `puzzle.py` | Device IDs, positions, labels, required flags/values, prerequisite references, hidden/shootable flags, ordered sequences, interaction radius, sonar range, timers, boss weakness windows, current rectangles/vectors/surface multipliers, light mirror normals and receiver requirements. |
| `level_five.py`–`level_twenty_one.py` | Each stage's complete device graph, object specs, fields, anchors, routes, echo surfaces, state counters, hidden conditions, cooldowns and puzzle-specific transition rules. Do not flatten these to a generic list of decorative devices. |
| `environment.py` | Breath zone bounds and pockets; air capacity/drain/refill/warning/grace/damage values; directional pressure field geometry/vector/strength; pressure dome bounds; glow-source and light-propagation configuration. |
| `light_beams.py` | Light source origin/direction/range; mirror positions/radii/orientation normals; prism/receiver/blocker definitions; maximum bounces/segments; occlusion and resulting beam path. |
| `movable_objects.py` | Object IDs, dimensions, allowed movement bounds, authored stops, snap radius, magnetic field IDs/radii/targets and initial/current discrete state. |
| `ecosystem_fields.py` | Field IDs/types/shapes/centres/radii/strength/falloff/target tags/source IDs/occlusion/max acceleration. |
| `school_runtime.py`, `predator_prey.py` | Entity group/member definitions, species/relationships, routes, response tags, attraction/flee/hunt settings and deterministic runtime state that is part of authored gameplay. |
| `surface.py` | Surface profile, waterline/openings, ice cover/breach configuration and surface-action settings; distinguish authored profile data from runtime-derived state. |
| `game.py`, `bosses.py` | Level-number-selected puzzle system, boss identity/station/arena, prerequisites, vulnerability windows/cooldowns/weakness labels and trigger conditions. |

## C4. Coverage today, by mechanic family

<!-- state-review-2026-12-15 -->
> **Automated verification status (2026-12-15).** The latest uploaded full-suite report records **1,188/1,425 passed, 237 failed, 0 errors** on `0c76353`, generated at 14:52 UTC. 232 failures cascade from the `CustomLevelPuzzle.campaign_root_objects` initialization-order bug; five further failures are isolated editor/test assertion issues. PR #212 addresses all six failure groups. The suite has not yet been rerun on the fix branch, so no passing result is claimed.

The following is a source review of the implementation plus the RW-5 follow-up changes; it is not a claim that the latest uploaded suite is green. The newest test report and unresolved rerun status are recorded above. Rectangle selection and Select All enumerate the supported top-level and nested canvas collections. Keyboard nudging translates authored centre coordinates for magnetic, ecosystem and gravity fields. "Runtime" means a generic custom-level path exists; a green scripted parity test is not a substitute for end-to-end playthroughs or platform acceptance.

| Family | Imported for | Editor | Custom runtime | Remaining gap |
|---|---|---|---|---|
| Base geometry, enemies, collectibles, boss id | 1–21 | yes | yes | — |
| Completion rule `complete_devices` | 1–21 | inspector | yes | Authored ordered sequences and bespoke side effects are not comprehensively imported. |
| Puzzle devices and timed transitions | 1–21 | palette + inspector | generic switch/dependency model | Bespoke device types and level-specific transition logic. |
| Movable objects + magnetic fields | L2, L4–L6, L20–L21 | object/stop/field tools; campaign import adds the two Yggdrasil weights and Ragnarok root anchor with one-to-one cradles | shared push physics, bounds/collision checks, source-gated per-object attract/repel wells and saved physical positions | Fresh runtime report plus desktop/browser interaction acceptance. |
| Ecosystem fields | L2, L6 | tool + inspector | attract/flee/lure field evaluation | No source-authored predator/prey roster is wired into the Pygame campaign; school-route parity is covered for the authored L2/L11 school profiles. |
| Kelp fields | L10 | palette + linked-device inspector + canvas overlay/resize + native gate enabled/X/Y/width/height/threshold controls | growth, current response, thresholded gate platform and entanglement | The native gate inspector/validation regression passed in the latest report; custom-import runtime parity cases were blocked by the shared `CustomLevelPuzzle` initialization failure. Rerun after merged PR #212; desktop/browser acceptance remains. |
| Current zones | L1–L3, L5–L6, L8, L10–L12, L14, L19–L21 | tool + inspector + rectangle resize | centre/overlap tests, device gates and surface multipliers | New parity matrix covers all 13 levels with imported diver-current zones plus all eight levels without such zones. For each zone it compares campaign/custom flow and surf multiplier with gates enabled/disabled, diver-centre vs body-overlap boundaries and exact edge-touch. Level 8 is centre-tested; L10–L12 and L14 use body overlap. Level 11's school/companion exclusion is not a diver-current exclusion. Tests are added but not yet run on this branch; desktop/browser acceptance remains. |
| Echo surfaces / sonar | L7–L9, L19 | tool + material inspector + canvas resize | material-labelled sonar returns and hidden-device reveal | Existing material-return cases cover each imported surface in L8, L9 and L19. The added Level 7 matrix checks four origins across the absorbing wall, stone and hollow surfaces, including unobstructed, occluded and cross-surface attenuated returns against the campaign recorder. Tests are added but not yet run on this branch; timed acoustic recording/replay remains a separate mechanic. |
| Level 7 acoustic memory | L7 | Acoustic chamber/console canvas tools, typed profile inspector and echo-surface multi-select | bounded pulse recording, spaced-origin validation, timed replay and cache reveal | Native desktop/browser visual and assistive-technology acceptance. |
| Light network | L4, L13, L19 | inspector + canvas source/mirror/receiver tools, ray preview and normal handles | typed ray tracing, blockers and receiver states | Campaign-specific optical effects beyond the graph. |
| Surface profile | L13–L15 | Surface profile/opening tools + inspector | SurfaceSystem and derived breath behaviour | Schema, validation and editor regressions passed in the latest report; custom-runtime tests that instantiate `CustomLevelPuzzle` were blocked by its initialization-order failure. Rerun after merged PR #212; desktop/browser acceptance remains. |
| Breath / pressure profiles | L13, L16, L18 | Typed profile inspector; canvas zones, refill pockets, safety domes, directional fields, emitters and relays | shared breath, pressure, field and emitter/relay systems; imported Level 13 runtime derives its breath-zone boundary from the surface-profile waterline while preserving the original exported breath-profile zone | Campaign-specific parity and desktop/browser light-range/visual tuning. |
| Boss station | L3, L6, L9, L12, L15, L18, L21 (all seven guardians); legacy L1 profile retained | Boss/Mechanics palette: dedicated station marker, range ring, hit-test, drag, delete, copy/paste and typed inspector | sonar- or device-triggered weakness windows; imported guardian completion, station-radius, cooldown and recovery gates | Regression matrix compares campaign/custom activation, mid-window exposure and expiry for all seven guardian levels; it checks source constants for L15/L18/L21, L15 frost recovery, L18 rejection while dashing/defeated/below its recovery threshold, and cooldown lockout. Legacy L1 import has a round-trip regression. Canvas test covers place/select/hit-test/configure/move/save-reload/delete. Current-branch test execution and desktop/browser visual acceptance remain pending. |
| Moving ice floes | L14 | moving-platform/floe tool + inspector | buoyancy, basin water, valve currents, drift and mooring | Scripted campaign/custom parity now covers pushes from both directions on all three floes, rider translation/rotation and detachment, each mooring/valve gate, and diver fall recovery. Desktop/browser acceptance remains. |
| Norn's Shade | L19 | Shade interaction-device multi-select; plate canvas placement, selection and typed plate inspector | bounded recording/playback actor and allowed device interactions | Scripted campaign/custom parity covers shade-only plate occupancy and independent co-op trace/playback; native desktop/browser and assistive-technology acceptance. |
| Gravity fields | L19–L21 (player wells); L20–L21 (root-object wells) | gravity tool + inspector + overlay; campaign import exports separate player and allowlisted root-object wells | gated attract/repel forces for active divers and the specifically linked root weights/anchor; object polarity, prerequisite gates and physical positions remain separate from player gravity | Fresh runtime report plus desktop/browser interaction acceptance. |
| School / entity group | L2, L11 | objective school profile + entity-group runtime | route/lure/plate dwell, obstacles and gated mass/drag currents | Campaign/custom scripted parity covers the authored L2 and L11 school progression. |
| Companion / co-op | L10–L12; L21 role occupancy | Companion start/task canvas markers, drag/nudge, typed position and behaviour inspector; advanced profile JSON retained | follow/wait/assist tasks, per-level recovery policies, slot-specific plates and solo-release cache; the generic imported Level 21 adapter reveals the sanctum cache on duet readiness but activates it only through the solo fallback | Latest report companion runtime cases were blocked by the shared custom-puzzle constructor failure, and the selected companion-start inspector test failed. PR #212 fixes the constructor and inspector issues; rerun before claiming these regressions pass. Manual co-op and native visual acceptance remain. |
| Authored puzzle snapshot (`authored_puzzle`) | 1–21 | read-only markers, settings inspector, "convert to editable device" | no | Reference data only; it is not executed. |
| Raw source preservation (`campaign_mechanics`) | 1–21 | none | no | Inert UTF-8 source + SHA-256, never executed. |

## C5. Implemented slices (condensed log of the former parity document)

| Slice | What it added | Limits stated at the time |
|---|---|---|
| Preservation bridge | `campaign_mechanics` envelope: puzzle module + shared mechanic modules as inert UTF-8 source with SHA-256, validated on load, never executed; typed `surface_profile` (waterline, identified openings, breach speed, air gravity, airtime, spyhop, drag). | Source text, not typed objects; not editable. |
| Device graph | `puzzle_devices`: id, label, position, initial state (bool/int), required flag, interaction radius, `requires` as `{"id","state"}` objects, hidden/shootable flags, up to 16 timed transitions (`from_state`, `to_state`, `after_seconds` 0.1–600). Validation of duplicates, self/missing references, bounds. Palette tool, inspector, runtime with dependency gating. `object:<movable-id>` references a movable object's stop index. | Generic switch behaviour only. |
| Authored inventory | `authored_puzzle` snapshot from instantiating the campaign puzzle class: devices (ids, labels, positions, states, flags, dependencies), initial states, required-state requirements, public settings and module constants. Amber markers, hit-testing, settings/constants inspector, convert-to-editable. | Read-only reference; cannot infer completion logic that is not declarative. |
| Movable objects | `movable_objects` (position, size, bounds, stops, snap radius, response tags and device prerequisites) with the shared `MovableObjectSet` push simulation, nearest-stop tracking (`Game.movable_object_stops`), renderer (bodies, routes, stops), and exact object-position checkpoints. | Campaign-specific object families still need source-by-source parity review. |
| Magnetic fields | `movable_fields` (controller device, position, radius, strength, stop radius, target ids, optional field-level `requires`); editor tool; radial `MagneticFieldSpec` extraction for L4 and L5 (L5 gate `west-current-gate`). | Only the simple radial family. |
| Root weights and cradle routing | Level 20 exports independent West/East root weights, source-defined bounds/stops, a valve-gated attract well and a second-rune-gated repel well; each weight drives only its own cradle. Level 21 exports the final root anchor, its root-valve movement prerequisite, the source-defined root gravity well and its linked sanctum cradle. Root object stops/plate overlap now derive from actual collision-aware `MovableObjectSet` positions, not elapsed-time interpolation; checkpoint restore writes the exact saved position back into the simulator. | Added physics, interaction-gate, linked-cradle and position-resume regressions; execution is pending on this branch. Native desktop/browser acceptance remains separate. |
| Ecosystem fields and currents | L2 attract/flee fields and L6 `CORE_FIELDS` → `ecosystem_fields`; typed source/target validation and custom movable-object field runtime; custom predator/prey profiles now advance from the main `Game._step` loop with solid-platform occluders. | Campaign Level 2 has no authored predator/prey roster to import. Optional custom school/companion/predator checkpoints are now persisted through a per-document resume sidecar (or browser local storage), autosaved during play, restored only when the source-level SHA-256 identity matches, and cleared on completion. Campaign-authored predator/prey data remains unavailable and is not fabricated. |
| Echo surfaces | L7 (5), L8 (3), L9 and L19 → `echo_surfaces`; imported custom runtime reveals material-labelled returns through sonar; L7 acoustic-memory configuration is retained separately. Regression coverage exercises L9/L19 after JSON save/reload. | Campaign-specific timed acoustic recording/replay, attenuation and occlusion remain distinct from basic material-return surfaces. |
| Light network | L4, L13, L19 → `light_network`; inspector fields, canvas source/mirror/receiver authoring, direct hit-testing, rendered bounds, box selection, bounded ray preview and draggable state-indexed mirror-normal handles. | Campaign-specific optical effects beyond the typed graph remain out of scope. |
| Completion rules | Objective types: `reach_exit`, `collect_all_badges`, `collect_n`, `defeat_boss`, `defeat_all_enemies`, plus `complete_devices` (import promotes authored `required_states`) and `sequence_devices` / alias `complete_sequence` (ordered steps, ≤64, optional 0–600 s deadline, reset to initial states). | Campaign-specific side effects not reproduced. |
| Boss station | `defeat_boss` objective may carry `boss_station` with sonar/device trigger, station coordinates/radius, completion gate, device state, weakness window and cooldown; Level 15 frost recovery and Level 18 boss recovery gates are imported. | All seven guardian encounters (L3, L6, L9, L12, L15, L18, L21) import station profiles and have a scripted campaign/custom activation-and-expiry matrix. The legacy L1 profile is also round-trip tested. The canvas authoring regression exercises placement, selection, hit-testing, typed configuration, movement, JSON save/reload and deletion. Current-branch execution plus manual desktop/browser acceptance are still separate verification gates. |
| Breath and pressure | `breath_profile` (zone, refill pockets, capacity/drain/refill, warning, grace, damage interval) and `pressure_profile` (crush zone, device-gated domes, per-diver exposure/recovery, directional fields) on the shared `BreathSystem` / `PressureDepthSystem`; typed inspector tuning and native canvas editing for zones, pockets, domes, fields, emitters and relays. Campaign import exports Level 13 breath data, Level 16 directional pressure and Level 18 crush-depth/safety/pressure-network data. On imported Level 13 runtime, the active breath zone follows `surface_profile.waterline_y` without mutating the authored/exported `breath_profile.zone`. |
| Companion / co-op | Optional `objective.companion`, `objective.duet`, and `objective.diver_plates` profiles are editable in the objective inspector; companion start and task locations also have native canvas markers. Follow/wait/assist tasks, per-level recovery policies, co-op recovery and shared devices are executed by the custom runtime. | Campaign/custom progression regressions cover L10–L12 and L21 occupancy; the generic imported Level 21 adapter reveals the sanctum cache on co-op duet readiness while keeping cache activation solo-only. Native Level 21 behavior is separate. |

## C6. Document sections (schema reference)

Top-level keys of the `orca-level` v1 document as implemented. Core: `format`, `version`, `name`, `author`, `description`, `realm`, `width`, `height`, `start`, `exit`, `background`, `theme`, `objective`, `boss`, `platforms`, `hazards`, `decorations`, `enemies`, `collectibles`. Mechanics: `puzzle_devices`, `movable_objects`, `movable_fields`, `ecosystem_fields`, `current_zones`, `echo_surfaces`, `gravity_fields`, `moving_platforms`, `kelp_fields`, `light_network`, `surface_profile`, `breath_profile`, `pressure_profile`. Objective extension sections used by campaign imports include `required_states`, `steps`, `boss_station`, `acoustic_memory`, `shade`, `companion`, `school`, `diver_plates` and `duet`. These are additive optional fields within v1; older files remain valid because `load_level` fills absent optional collections and unknown fields are preserved. `new_document()` produces the current normalized shape.

---

# PART D — History, rules and reproduction

## D1. Resolved defects (kept so they are not reintroduced)

| ID | Defect | Resolution |
|---|---|---|
| D-01 | `editor/app.py` did not import (`IndentationError`, half-merged edit in `b1733d03`). | Fixed in `ddeed85a`. |
| D-02 | `Editor.__init__` never set `ui_scale`/`settings_path` (crash on first draw). | Fixed in `ddeed85a`. |
| D-03 | `hit_test` raised `KeyError` on documents without optional keys (all shipped examples). | Fixed; documents are normalised on load. |
| D-04 | `validate_level` unpacked platform dicts as tuples (broke F5 on nearly every level). | Fixed. |
| D-05 | Editor tests used `Editor.__new__` fixtures, stale expectations. | Fixed over several PRs; last four corrections applied by `patch_editor_final.py`. |
| D-06 | 12 failures in campaign, ecosystem-field, level-six, level-two and predator-prey tests. | Gone in the current suite (only RW-1's test fails). |
| D-07, D-10 | Tracked `*.bak` files and one-off patch scripts. | Backups removed in `dbfd0902`; **two patch scripts are again at the repo root** (RW-1). |
| D-08 | CI not gating merges. | **Open** (RW-1). |
| D-09 | No test drove the real `Editor`. | `tests/test_editor_smoke.py`, `test_editor_design_errors.py`, `test_editor_architecture.py` exist. |
| R-01 | Importer wrote requirements as `[id, state]` pairs; levels 1, 3, 18 failed to import. | Objects `{"id","state"}`. |
| R-02 | `new_document()` lacked optional keys, so save/reload changed the document. | Complete document. |
| R-03 | Deep JSON relied on `RecursionError` (Python-version dependent). | Explicit nesting limit (100). |
| R-04 | Tab in the level-text dialog discarded the typed field. | Commits before switching. |
| R-05 | "Detach and delete" left the dialog open. | Closes it. |
| R-06 | `convert_authored_device()` missing. | Added with context-menu entry. |
| R-07 | Any validation error replaced the editor with a repair screen and ignored input (including undo). | Only malformed documents (`Invalid level document:`) block; design errors go to the validation panel. |
| R-08 | Timers compared floats with `== 0`. | Epsilon. |
| RW-2 | Level 3 imported as `reach_exit` despite its four-heart puzzle gating completion. | `LevelThreePuzzle.required` explicitly exposes all four hearts as required true states; campaign-import regression test verifies the imported objective and custom-runtime completion. |

<!-- state-review-2026-12-14 -->
## D1a. Defects found in the 2026-12-14 review

| ID | Defect | Resolution |
|---|---|---|
| D-11 | Level 2 could not be imported or played: the importer activated the garden ecosystem fields (`garden-cache-school-attractor`, `garden-flee-lamp-field`) although their target, the glowfish school, is not imported; the validator correctly rejects inert fields, so `to_campaign_level` raised. | R-09 (interim): only fields with a compatible movable target are activated; the others stay preserved in `authored_puzzle["ecosystem_fields"]`. Remove the filter once the school import lands and its tests pass. |
| D-12 | `ports/pygame/test-reports/{junit.xml,report.json,REPORT.md}` are tracked although `AGENTS.md` says the directory is git-ignored. Every local run rewrites them, and the committed copy went stale (claimed 1,162 tests / 0 failures while the real result was 1,317 / 44). | Untrack `junit.xml` and `report.json` (`git rm --cached`) and ignore them; quote CI results instead. `REPORT.md` may stay only if it is explicitly labelled historical. |
| D-13 | At least 25 PRs merged while the suite was red (first red: #166, 11:15; 44 failures at head). | Required status check and the xfail rule in A0. |
| D-14 | `test_game_level_number_branches_are_fully_audited` expected 10 sites in `custom_level.py`; there are 44, all inside `_campaign_puzzle_snapshot` (import time, authored level number). | T-08. |
| D-15 | This brief overclaimed ("implementation complete", "scripted parity covers …") for families whose parity tests fail. | A0 and the C4 status override; keep claims tied to a green run. |
| D-16 | Level 14 custom-imported floes received an extra global linear damping factor (`exp(-3.6 * dt)`) that the campaign floe simulation does not apply; only basin drag is applied to linear velocity. This caused campaign/custom motion parity drift. | PR #385 sets imported Level 14 floe linear damping to `0.0`, preserving basin drag and the existing campaign/custom parity assertions. The Level 14 campaign/custom regression passed in the 2026-12-15 uploaded full-suite report on `f4f13dd`; desktop/browser acceptance remains separate. |
| D-17 | Custom predator/prey actors could enter the runtime without the persisted `lifecycle_state` field, although lifecycle transitions, recovery and checkpoints consume it. Invalid supplied states were also not rejected at roster construction. | Runtime initialization now defaults the field to `active` and rejects values outside the lifecycle state vocabulary; regression coverage checks defaults and invalid values. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |
| D-18 | Multi-object align/distribute treated nested canvas objects (surface openings, predator/prey actors, light-network objects and boss stations) as top-level arrays or dictionaries. This could create unrelated top-level keys, leave nested objects unmoved, or shift centre-based coordinates incorrectly. | Selection editing now resolves the authored record for each supported canvas object and translates it by the change in its rendered bounds, preserving centre-based anchors and linked light-device positions. Regression coverage aligns and distributes a predator/prey actor and light source alongside a platform. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |
| D-21 | Select All included only the original platforming collections and surface openings, silently excluding mechanic fields, moving platforms, nested predator/prey actors/refuges and light-network objects. Multi-object operations therefore omitted visible editable objects. | Select All now gathers every supported copyable canvas collection, including nested and light-network objects, while leaving non-copyable singleton markers out. Regression coverage asserts the extended categories are selected. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |
| D-20 | Hit-testing for movable and gravity fields read only legacy `x`/`y` coordinates, although centre-authored fields are positioned by `center`. Their visible marker could not be selected at its rendered location and could instead be selected near the origin. | Hit-testing now uses the authored `center` pair, with the legacy `x`/`y` fallback retained. Regression coverage checks both field families and ensures the origin is not treated as their location. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |
| D-19 | Keyboard nudging wrote `x`/`y` keys onto ecosystem fields, whose authored position is stored in `center`, and did not move the nested boss-station record. The visible object therefore stayed in place despite the editor accepting the nudge. | Keyboard nudge now updates the ecosystem field centre and `objective.boss_station` coordinates directly. Regression coverage checks both objects and asserts that no stray position keys are introduced. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |
| D-22 | Copy/paste offset centre-authored magnetic, ecosystem and gravity fields by writing legacy `x`/`y` keys instead of changing `center`, so pasted fields retained their original visible positions. | Paste now offsets the authored `center` pair for these field families and retains the legacy coordinate path for other objects. Regression coverage copies and pastes all three families and checks that no stray `x`/`y` keys are added. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |
| D-23 | Canvas dragging treated centre-authored magnetic, ecosystem and gravity fields as top-left-origin objects and accessed nonexistent `x`/`y` keys, raising an error instead of moving the selected field. | Drag now translates the authored `center` pair for these field families. Regression coverage drives the mouse-release drag path for all three and checks that no stray coordinate keys are created. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |
| D-24 | Rectangle (box) selection only enumerated the original platforming objects and predator/prey actors/refuges, so visible mechanic collections, surface openings, light-network objects and boss stations could not join a box-selected group. | Box selection now enumerates the same copyable collections as Select All and additionally includes the boss-station singleton, while preserving the existing start/exit/boss handling. Regression coverage exercises a real mouse-release selection over top-level and nested mechanic objects. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |
| D-25 | Boss stations were selectable, movable, alignable and deletable as nested objective objects, but the generic clipboard path looked for a top-level `boss_station` list. Copying silently skipped the selected station. | Copy now resolves `objective.boss_station`; paste offsets its position, gives an authored ID a fresh unique value, and restores the nested objective record. Regression coverage checks the copied settings, offset coordinates and selection state. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |

## D2. Rules for every agent

- **Run the code.** Compile, run the full suite and a headless smoke before every PR; paste real counts. If you could not run something, say so; never write "should pass".
- One concern per PR. Do not mix refactors with behaviour changes.
- Do not edit the 21 authored levels, boss definitions, enemy AI or save formats without a regression test first.
- Never leave a half-merged edit (D-01, D-02 were exactly that). Re-read your own diff.
- Never commit backups, generated reports or one-off patch scripts.
- The `orca-level` v1 format stays backward compatible; a schema change needs a `version` bump and a migration test. Preserve unknown data and show a "preserved but not editable" notice.
- Custom levels use internal level number `0`; never add a `level_number ==` branch that a custom run could reach without recording it in `tests/test_wp7_engine_hardening.py`.
- Update Part A and C4 in the same PR that changes what is implemented.

## D3. How to reproduce the checks

```bash
cd ports/pygame
pip install -e ".[test]"
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy

# 1. Syntax / import check (failed before ddeed85a: D-01)
python -m compileall -q orca_game && python -c "import orca_game.editor"

# 2. Tests; counts are in test-reports/junit.xml
python -m pytest tests/test_custom_level.py            # editor + custom-level group (122 tests)
python -m pytest --ignore=tests/test_custom_level.py   # everything else (888 tests)

# 3. Headless editor smoke (failed before ddeed85a: D-02, D-03, D-04)
python - <<'EOF'
import pygame
from orca_game.editor.app import Editor
from orca_game import custom_level as cl
from orca_game.game import Game
ed = Editor("examples/tutorial_reef.orcalevel.json")
ed.draw(); ed.hit_test((100.0, 400.0))
issues = cl.validate_level(ed.doc)
g = Game(custom_level=cl.to_campaign_level(ed.doc), custom_objective=ed.doc["objective"])
for _ in range(120): g.update(1/60)
print("ok", len(g.walkers.enemies), "enemies")
EOF

# 4. Import every authored level and run it in the custom runtime
python - <<'EOF'
from orca_game import custom_level as cl
from orca_game.world import create_campaign_level
from orca_game.game import Game
for n in range(1, 22):
    d = cl.from_campaign_level(create_campaign_level(n))
    g = Game(custom_level=cl.to_campaign_level(d), custom_objective=d["objective"])
    for _ in range(30): g.update(1/60)
print("21/21 ran")
EOF
```

| D-26 | Light-network sources, mirrors and receivers were drawn on the canvas and included in box-selection enumeration, but geometry had no corresponding object bounds or point hit-testing. Clicking these visible objects could not select them, and box selection silently skipped them because their bounds were `None`. | Added rendered-size bounds for sources and radius-based bounds for mirrors/receivers, plus point hit-testing in topmost draw order. Regression coverage checks all three object types, their bounds and a nearby miss. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |
| D-27 | The resize-handle whitelist excluded movable objects and moving platforms, even though both have editable width/height and canvas bounds. Their authored `x/y` values represent centres, so applying the generic top-left resize math would also corrupt their positions. | Enabled resize handles for both families and converted the resized rectangle back to centre-based `x/y` while preserving width/height. Regression coverage verifies expansion from the east handle and the resulting bounds. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |

| D-28 | The editor shell overrode geometry's light-network bounds with a fixed default radius of 10, while point hit-testing and the geometry bounds used the authored/default light radius (7 for sources; authored or 20 for mirrors/receivers). Rectangle selection could therefore use a smaller box than the actual selectable/rendered region. | The editor now delegates all object bounds to the shared geometry helper, so point hit-testing and box selection use the same light-object extents. Regression coverage compares the editor bounds against geometry for sources, mirrors and receivers. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |

| D-29 | Keyboard nudging updated the authored centre for ecosystem fields only. Centre-authored magnetic and gravity fields fell through to the generic x/y path, leaving their visible positions unchanged while adding stray coordinates. | Keyboard nudge now handles movable, ecosystem and gravity fields together, translating their centre pair and retaining the legacy x/y fallback. Regression coverage nudges all three families and checks that no stray coordinates are introduced. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |


| D-30 | Tab/Shift+Tab selection cycling only enumerated the original platforming collections and surface openings. Puzzle devices, mechanic fields, moving platforms, nested predator/prey and light objects, and singleton markers were unreachable through keyboard selection. | Selection cycling now gathers all supported top-level and nested canvas objects, adds authored puzzle markers and singleton start/exit/boss/boss-station objects, and orders them by rendered horizontal centre. Reverse cycling from an empty selection starts at the last item. Regression coverage verifies a full cycle and reverse-start behaviour. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |


| D-31 | The editor's own point hit-test intercepted light-network objects using a generic minimum 14px/default 10px radius, while shared geometry and rendered bounds use 7px for sources and 20px (or the authored radius) for mirrors/receivers. This made click selection disagree with visible object bounds. | Removed the duplicate light-network shortcut and delegated all point hit-testing to the shared geometry implementation. Added regression checks for source misses outside its 7px radius and mirror/receiver hits within their 20px default radii. The associated regression is covered by the 2026-12-15 full-suite report on `f4f13dd` (1,358/1,358 passed); desktop/browser acceptance remains a separate gate. |

# Source review ledger

Working list for the review of the current Pygame source (the JavaScript implementation is removed; reference is tag `javascript-final`). Each module is `pending`, `reviewed` (read and its requirements written to the document in *Requirements go to*) or `partial` (named sections reviewed). Update this table in the same commit as the requirements, so a review can stop and resume at any module.

Requirements go to [MODULE_REQUIREMENTS.md](MODULE_REQUIREMENTS.md). Review date column is the commit date of the review.

Resume rule: take the first `pending` or `partial` row in table order, review it against its tests in `tests/`, add requirements, then update the row.


## 1 Foundation

| Module | Lines | Status | Notes |
|---|---|---|---|
| `orca_game/models.py` | 85 | reviewed | 2026-12-21 |
| `orca_game/config.py` | 26 | reviewed | 2026-12-21 |
| `orca_game/camera.py` | 44 | reviewed | 2026-12-21 |
| `orca_game/controls.py` | 97 | reviewed | 2026-12-21 |
| `orca_game/display_scale.py` | 60 | reviewed | 2026-12-21 |
| `orca_game/physics.py` | 270 | reviewed | 2026-12-21 |
| `orca_game/world.py` | 1610 | partial | 2026-12-21: campaign factory rejects non-integer/out-of-range level IDs; hazard-avoiding pickup placement rejects unsafe fallback; Levels 7–9 carry immutable, validated PP-12 trench-light source records; per-level puzzle/mechanic authoring review remains pending |
| `orca_game/surface.py` | 368 | reviewed | 2026-12-21 |
| `orca_game/moving_platforms.py` | 253 | reviewed | 2026-12-21 |
| `orca_game/movable_objects.py` | 451 | reviewed | 2026-12-21 |
| `orca_game/visuals.py` | 27 | reviewed | 2026-12-21 |
| `orca_game/narration.py` | 162 | reviewed | 2026-12-21 |
| `orca_game/journal.py` | 128 | reviewed | 2026-12-21 |

## 2 Game core

| Module | Lines | Status | Notes |
|---|---|---|---|
| `orca_game/game.py` | 2189 | partial | 2026-12-21: frame loop, init, damage, score, respawn, exit, shooting, sonar, calls, campaign puzzle factory and class-keyed update adapters reviewed; `transition_environment` atomic geometry validation and strict custom current/gravity state gates reviewed; other custom environment helpers, boss start, interact, geometry sync, remaining ecosystem snapshot details pending; custom shade trace resume reviewed |
| `orca_game/app.py` | 543 | partial | 2026-12-21: entry, save rules, loop reviewed; menu event routing pending |
| `orca_game/hud.py` | 93 | reviewed | 2026-12-21 |
| `orca_game/world_map.py` | 287 | partial | 2026-12-21: unlock and hit-test logic reviewed; drawing pending |
| `orca_game/level_introductions.py` | 29 | reviewed | 2026-12-21 |
| `orca_game/sonar_radar.py` | 69 | reviewed | 2026-12-21 |
| `orca_game/puzzle.py` | 1555 | partial | 2026-12-21: Levels 1-4 contracts reviewed; Level 4 delegates optics to the shared bounded tracer; Level 2 geometry and bounded predator/prey event-ledger handoff reviewed; remaining puzzle/runtime wiring pending |
| `orca_game/light_beams.py` | 395 | reviewed | 2026-12-21: ray stepping, mirror/prism interaction, receiver activation, obstacle handling, work bounds and strict typed prerequisite matching reviewed with regression coverage |
| `orca_game/environment.py` | 773 | reviewed | 2026-12-21: Trench lighting validates typed per-level profiles; empty profiles disable trench darkness |
| `orca_game/ecosystem_fields.py` | 273 | reviewed | 2026-12-21 |
| `orca_game/campaign_state_machines.py` | 133 | reviewed | 2026-12-21: ordered/cycle transitions, requirements, effects and invalid-state recovery reviewed |

## 3 Level runtimes

| Module | Lines | Status | Notes |
|---|---|---|---|
| `orca_game/level_five.py` | 222 | pending | |
| `orca_game/level_six.py` | 310 | pending | |
| `orca_game/level_seven.py` | 584 | pending | |
| `orca_game/level_eight.py` | 159 | pending | |
| `orca_game/level_nine.py` | 178 | pending | |
| `orca_game/level_ten.py` | 269 | pending | |
| `orca_game/level_eleven.py` | 431 | pending | |
| `orca_game/level_twelve.py` | 336 | pending | |
| `orca_game/level_thirteen.py` | 249 | pending | |
| `orca_game/level_fourteen.py` | 392 | pending | |
| `orca_game/level_fifteen.py` | 269 | pending | |
| `orca_game/level_sixteen.py` | 799 | partial | 2026-12-21: pressure emitter and Game enemy-knockback adapter reviewed; remaining runtime pending |
| `orca_game/level_seventeen.py` | 324 | partial | 2026-12-21: pressure emitter and Game enemy-knockback adapter reviewed; remaining runtime pending |
| `orca_game/level_eighteen.py` | 405 | pending | |
| `orca_game/level_nineteen.py` | 538 | partial | 2026-12-21: campaign Norn's Shade trace validation remains default-allowlisted; custom resume accepts per-level allowlists only after matching the active authored config |
| `orca_game/level_twenty.py` | 206 | pending | |
| `orca_game/level_twenty_one.py` | 318 | pending | |

## 4 Encounters

| Module | Lines | Status | Notes |
|---|---|---|---|
| `orca_game/enemies.py` | 1117 | pending | |
| `orca_game/bosses.py` | 665 | pending | |
| `orca_game/predator_prey.py` | 1133 | partial | 2026-12-21: capture commit and bounded processed-event window reviewed; target selection, steering and full lifecycle parity remain pending |
| `orca_game/predator_prey_runtime.py` | 399 | pending | |
| `orca_game/school_runtime.py` | 386 | partial | 2026-12-21: processed scatter-event retention and snapshot restore boundary reviewed; movement and destination planning remain pending |
| `orca_game/bonus_runtime.py` | 586 | pending | |
| `orca_game/bonus/data.py` | 1373 | pending | |
| `orca_game/bonus/bosses.py` | 780 | pending | |
| `orca_game/bonus/levels.py` | 199 | pending | |
| `orca_game/bonus/__init__.py` | 9 | pending | |
| `orca_game/tide_trials.py` | 641 | pending | |

## 5 Persistence

| Module | Lines | Status | Notes |
|---|---|---|---|
| `orca_game/save_data.py` | 587 | pending | |
| `orca_game/resume_data.py` | 1132 | partial | 2026-12-21: custom resume snapshots persist and validate per-player shade traces against the saved allowlist; restore binds that allowlist to the active level before resuming playback; other resume paths remain pending |
| `orca_game/save_transfer.py` | 76 | pending | |
| `orca_game/import_transaction.py` | 68 | pending | |
| `orca_game/javascript_live_import.py` | 1534 | pending | |

## 6 Presentation and assets

| Module | Lines | Status | Notes |
|---|---|---|---|
| `orca_game/renderer.py` | 2842 | pending | |
| `orca_game/presentation.py` | 1587 | pending | |
| `orca_game/audio.py` | 732 | pending | |
| `orca_game/sprites.py` | 154 | pending | |
| `orca_game/enemy_sprites.py` | 255 | pending | |
| `orca_game/boss_sprites.py` | 180 | pending | |
| `orca_game/sprite_manifest.py` | 101 | pending | |
| `orca_game/svg_spritesheet.py` | 143 | pending | |

## 7 Custom levels

| Module | Lines | Status | Notes |
|---|---|---|---|
| `orca_game/custom_level.py` | 4872 | pending | |
| `orca_game/custom_puzzle.py` | 3160 | pending | |
| `orca_game/custom_level_catalog.py` | 51 | pending | |

## 8 Editor

| Module | Lines | Status | Notes |
|---|---|---|---|
| `orca_game/editor/__init__.py` | 10 | pending | |
| `orca_game/editor/__main__.py` | 4 | pending | |
| `orca_game/editor/accessibility.py` | 94 | pending | |
| `orca_game/editor/app.py` | 240 | pending | |
| `orca_game/editor/commands.py` | 39 | pending | |
| `orca_game/editor/dialogs.py` | 335 | pending | |
| `orca_game/editor/editing.py` | 2908 | pending | |
| `orca_game/editor/events.py` | 741 | pending | |
| `orca_game/editor/geometry.py` | 412 | pending | |
| `orca_game/editor/icons.py` | 157 | pending | |
| `orca_game/editor/inspector.py` | 2068 | pending | |
| `orca_game/editor/lifecycle.py` | 95 | pending | |
| `orca_game/editor/menus.py` | 100 | pending | |
| `orca_game/editor/model.py` | 96 | pending | |
| `orca_game/editor/palette.py` | 75 | pending | |
| `orca_game/editor/predator_prey_inspector.py` | 140 | pending | |
| `orca_game/editor/recovery.py` | 113 | pending | |
| `orca_game/editor/rendering.py` | 1173 | pending | |
| `orca_game/editor/shared.py` | 104 | pending | |
| `orca_game/editor/typed_collections.py` | 1168 | pending | |
| `orca_game/editor/validation_panel.py` | 18 | pending | |
| `orca_game/editor/widgets.py` | 14 | pending | |

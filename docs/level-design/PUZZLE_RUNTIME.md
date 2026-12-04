# Environmental Puzzle Runtime

This document describes the puzzle systems used by campaign levels 1–21 and the boundary between working runtime behaviour and planned simulation work.

## Player controls

| Action | Player 1 | Player 2 |
|---|---|---|
| Interact with a nearby device | E | Numpad 0 |
| Sonar pulse | Q | Numpad . |

Interactions trigger once per key press. Hold/release is tracked separately per player.

## Runtime architecture

- `src/worlds/puzzle-data.js` defines per-level devices, required states, sequences, currents, light paths and scripted creature routes.
- `src/worlds/PuzzleSystem.js` owns interaction range, device state, sequence logic, sonar reveal, current forces, magnetic polarity/field forces, glowfish route movement, creature companion commands, external receiver state, visual feedback, and state validation. Zone 3 adds bounded acoustic surface responses, absorbing-wall occlusion, resonant relay routing and timed visual echo traces while retaining the existing hidden-device reveal. Zone 4 adds bounded follow/wait/assist companions with explicit activate-task allowlists, command ownership, safe-distance recovery and snapshot persistence. Obstacle-aware navigation and species-specific behaviour remain pending.
- `src/worlds/LightBeamSystem.js` traces data-authored sources through state-oriented mirrors, solid platform rectangles and receivers. Traces are deterministic and derived from current puzzle state.
- `src/worlds/LightBeamSystem.js` traces data-authored light sources through state-oriented mirrors, solid platform rectangles and receivers. Traces are deterministic and derived from current puzzle state.
- `src/worlds/WorldSystem.js` starts/resets the puzzle and light network with the level, updates both each simulation step, gates boss spawning and level completion, and serializes puzzle state.
- `src/worlds/LevelRenderer.js` renders devices, beam segments, current arrows, magnetic coil/field/relic feedback, glowfish, a sealed exit, and the objective/progress HUD.
- `src/worlds/levels.js` uses each authored 4,800px layout directly for all 21 regular campaign levels; there is no remaining legacy expansion path for the main campaign.

Levels 10–21 now have data-authored puzzle definitions and use their individual 4,800px layouts directly.

Puzzle state is included in world save snapshots. Snapshot validation checks the puzzle ID, device IDs/types, state values, sequence progress and completion consistency. A legacy save without a puzzle field starts the new puzzle in its initial state; it cannot complete the level until the new objective is solved. New optional magnetic devices, objects and plates use explicit restore defaults so saves made before the Zone 2 addition remain loadable; unfinished saves remain unfinished, and already-completed saves stay completed.

## Creature cooperation — Zone 4

Levels 10–12 can author one companion each. Interact near the creature to cycle follow → wait → assist. Assist moves only toward the next authored activate-device task, checks that device's prerequisites and sequence gate, and emits the same device-changed event as player interaction. The companion follows its owning player, stays inside authored bounds, and returns to its recovery point if separation exceeds its configured limit. Companion mode, position, task index and owner are saved; older snapshots without companion data initialize at the authored spawn in follow mode. Companion assistance is optional: the existing required puzzle chain remains player-solvable. Navigation currently uses direct bounded movement; obstacle avoidance/pathfinding and deeper species-specific behaviours are not implemented.

## Implemented level mechanics

| Level | Runtime behaviour |
|---|---|
| 1 — The Living Reef | Five persistent coral/shell/anemone activators gate the reef exit. |
| 2 — Anemone Gardens | Three anemones must be activated in order; a scripted glowfish school advances along the route; the lantern unlocks after the sequence. |
| 3 — Heart of the Reef | Three independently activated reef hearts gate the boss arena and exit. |
| 4 — Forgotten Entrance | A polarity coil attracts a marked iron relic into its linked forecourt cradle; that cradle unlocks the first mirror. Three rotatable mirrors then redirect independent light sources into three receivers; solid platforms occlude rays. |
| 5 — Flooded Archives | Opening the west current valve enables a repelling field that moves a marked iron relic into its linked cradle; this unlocks the east waterwheel sluice. Existing currents then help carry the separate stone weight into its pressure cradle. |
| 6 — Colossus Sanctuary | A magnetic core is attracted into a western cradle; this unlocks a separate repeller that carries it to an eastern cradle. The eastern cradle unlocks the observatory mirror, which must light the Colossus prism alongside the sanctuary weight plate and two engine valves. |
| 7 — Echo Caverns | Existing Q reveal is extended with sharp stone and resonant hollow signatures; a movable crystal relays sonar around an absorbing-rock dead zone to linked receivers. |
| 8 — Vent Labyrinth | Acoustic surface signatures help map hidden vent channels; the existing baffles, regulator and periodic phases route the three vent lanes. |
| 9 — Rift Below | A resonant crystal relays sonar beneath the absorbing wall to reveal the hidden Current Anchor; all three persistent anchors still gate the boss arena and exit. |
| 10 — Tangled Forest | A root-bud sequence, rotatable kelp fan and conditional current route open the forest gate. |
| 11 — Spore Gardens | Three ordered spore bells, a crosswind fan, frond toggle and scripted glowfish route wake the central bloom. |
| 12 — Kelp Cathedral | Tide routing, a three-bell spore sequence and a linked seed-stone pressure cradle restore the root pillars and gate the Kelp Guardian. |
| 13 — Frozen Labyrinth | Sonar reveals a hidden frost receiver; three independent ice-mirror paths must light the shore, frost and aurora prisms, with mirror alignment gating the hidden receiver. |
| 14 — Drifting Ice Fields | Three separate pushable floes ride individually enabled current lanes into their own linked moorings; all three must register. |
| 15 — Aurora Vault | Sonar reveals an archive receiver; three aurora beacons are activated in order, then a traced prism-wheel reflection must light the vault prism to open the Ice Leviathan arena. |
| 16 — Pressure Stations | Three valves enable separate current routes; sonar reveals the sponge-gallery receiver, and two relief devices complete the transit gate. |
| 17 — Black Smoker Fields | A repeating smoker surge phase gates a current lane that carries the basalt core to its linked cradle; sonar and two baffles stabilize the other vents. |
| 18 — Abyssal Engine | Intake and pressure valves route three current lanes; sonar reveals the echo coil, while two traced mirror paths light the intake and engine prisms before the engine restarts. |
| 19 — Rune Fjords | A sonar-revealed sky rune completes an ordered three-rune sequence; the fjord gate must reflect its source into the fjord prism. |
| 20 — Roots of Yggdrasil | Two independently linked root weights are carried by separate current lanes to their own cradles; hidden runes and a traced World Tree mirror light the root prism. |
| 21 — Ragnarok Sanctum | A three-rune sequence, a current-driven root anchor and a sonar-revealed aurora seal lead to a traced sanctum-wheel reflection that lights the final prism and opens the Frost Jötunn arena. |

## Current implementation boundaries

The following are real runtime behaviours:
- Current zones apply directional acceleration to players and can also move configured pushable puzzle objects while those objects overlap an active volume.
- Data-authored periodic phases advance deterministically, gate current conditions, show a world-space SURGE/QUIET indicator and persist elapsed phase time in puzzle snapshots.
- Step-position objects change their world position when interacted with and their state is saved.
- Magnetic coils use the existing Interact action to cycle off/attract/repel. A magnetic field moves only its explicitly listed, `magnetic: true` pushable objects, applies a bounded radial force with distance falloff, respects object bounds and device prerequisites, and updates linked pressure plates in the same simulation tick. The field controller state and object positions use the existing puzzle snapshot format.
- Devices can declare exact state prerequisites on other devices; blocked interactions emit a contextual puzzle hint instead of changing state. Frozen Labyrinth uses this to require both mirrors before its hidden receiver, then the receiver before the final aurora mirror.
- Levels 4, 6, 13, 15, 18, 19, 20 and 21 trace actual source rays through state-driven mirrors using vector reflection; platform rectangles occlude rays, and receiver activation is fed back into puzzle state so mirror orientation alone cannot satisfy the objective.
- The glowfish school moves along a scripted route as the anemone sequence progresses.
- Hidden sonar devices appear temporarily when a pulse reaches them. Acoustic surface data is capped at 64 surfaces per level, relay graphs at 16 relays with 8 receivers each, and live echo traces at 256 so repeated pulses cannot grow the render workload without bound.
- After solving the main puzzle on boss levels 3, 6, 9, 12, 15, 18 and 21, sonar exposes the boss core for a short authored window. The HUD shows whether the core is exposed or shielded.
- Puzzle completion prevents further interaction, so a solved mechanism cannot accidentally be undone.

The following are intentionally not claimed as complete:
- Step-position weights now support simple swim-pushing and current-driven movement between authored bounds/stops. They are not yet full rigid-body objects with platform collision, inertia, stacking or general object-to-object physics.
- Currents do not transport creatures and do not simulate dynamic water levels.
- Periodic phases are deterministic repeating windows; they do not simulate physical pressure, temperature or dynamic water volumes.
- Glowfish are scripted route followers, not independently steerable creature AI.
- Real reflected, occluded light tracing is implemented for every campaign level that previously used authored beam segments. Future mirror rooms should use `lightNetwork` definitions and external receiver devices rather than decorative line segments.
- Pressure plates count distinct occupants in their sensor area. They can accept players, pushable objects, or both; optionally restrict objects to one linked ID or a list of IDs; filter by object tags; and require a configured number of simultaneous occupants. Player IDs are tracked per co-op slot, so a two-player plate releases when either player leaves. Optional continuous dwell timers require the threshold to remain satisfied before activation, reset immediately when occupancy drops, and persist through save/restore. The plate renders its live occupancy count. This is still an authored sensor over players and configured puzzle objects, not a general rigid-body mass/weight simulation; edge hysteresis and enemy/creature sensing remain future extensions.
- Bosses at the end of Levels 3, 6, 9, 12, 15, 18 and 21 have a timed sonar weak-point window after the main puzzle is solved. Sonar exposes the core briefly; projectiles are absorbed while the boss shield is closed. This is a timed vulnerability window, not a full station-driven multi-phase boss fight.

When extending these systems, implement the complete loop: input/interaction, world simulation, visual feedback, recovery/reset, save validation, and automated tests. Keep each new mechanic data-driven so designers can compose it without adding level-specific branches to `WorldSystem`.

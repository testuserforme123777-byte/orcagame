# New Mechanics Backlog

This is the canonical backlog for mechanics proposed by the remaining-world design pass and future campaign expansion. These are **ideas, not implemented features**. A level may depend on an item only after the mechanic has a tested runtime implementation and its design brief is updated to match shipped behaviour.

## Prioritised roadmap

| Priority | Mechanic | Player-facing value | First candidate use | Dependencies and acceptance criteria |
|---|---|---|---|---|
| Done (current runtime) | One-to-one linked movable objects and plates | Several floes/weights can occupy separate targets without one plate accepting the wrong object | Level 14 — Drifting Ice Fields | `linkedObject` already binds each plate to one stable pushable-device ID; Levels 14 uses three independent object/plate pairs with bounds, authored stops, recovery and save/restore tests. General tag filters and multi-object logic remain future work |
| Done (current campaign) | Individual authored layouts for Levels 1–21 | Removes repeated five-section expansion and gives each puzzle room meaningful geography | All 21 regular campaign levels | Each level now uses its own authored 4,800px region graph, landmarks, routes, spawn/hazard/pickup placement and bounds; preserve this standard for any new campaign content |
| Done (current runtime) | Reusable periodic phase / pulse controller | Supports repeating vent, smoker and beacon rhythms without one-shot timing | Level 17 — Black Smoker Fields | Implemented data-authored period, phase offset and active interval; deterministic current gating, world-space SURGE/QUIET cue, snapshot validation/restore and integration coverage. Pause-on-menu is inherited from the world simulation; no physical pressure simulation is implied |
| In progress | Current surfing | Turns existing gentle current nudges into a controllable ride-aligned speed mechanic | Levels 1–3 — Coral Coast | Implemented in this branch: opt-in surf fields, player flow vector, direction-aligned speed bonus, counter-steering, reset handling and wake feedback, with focused regression tests added. Still pending: execute the full test/check/build suite, tune the feel in-browser, and verify co-op/level transitions |
| In progress | Magnetic field control | Adds polarity-based attraction/repulsion for marked metal relics | Levels 4–6 — Sunken Ruins | Implemented in this branch: off/attract/repel polarity controls, data-authored conditional fields, whitelisted magnetic pushables, bounded attraction/repulsion, field/coil/relic visuals, linked cradles and optional-device save migration. Focused mechanic and three-level integration tests added; execute full test/check/build suite and browser/co-op verification before marking done |
| In progress | Advanced echo navigation | Gives sonar distinct surface signatures and relay-based route inference | Levels 7–9 — Deep Sea Trench | Implemented acoustic surface profiles, absorbing-rock occlusion, bounded resonant relay routing, temporary echo traces, hidden receiver reveals, data validation and focused tests. Still pending: execute full test/check/build suites, verify visual/audio/accessibility feedback in-browser and tune co-op/performance before marking done |
| In progress | Creature cooperation | Lets befriended wildlife follow, wait and assist with authored world mechanisms | Levels 10–12 — Kelp Forest | Implemented bounded follow/wait/assist companions, authored activate-task allowlists, command ownership, safe-distance recovery, state persistence and solo-solvable objectives with focused tests. Still pending: obstacle-aware navigation, full co-op/browser play, full test/check/build verification and species-specific tuning |
| P1 | Light refraction | Extends reflected beams with prism splitting/refraction and colour-specific receivers | Levels 13–15 — Arctic Ice Shelf | Deterministic prism nodes, beam colour/intensity, receiver requirements, occlusion, invalidation/caching and geometry tests |
| P1 | Pressure manipulation | Adds short directed pressure bursts that propel, move eligible objects or interrupt telegraphed attacks | Levels 16–18 — Hadal Depths | Pressure emitters/relays, impulse and cooldown rules, common force helper, enemy interrupt contract, telegraphs, recovery and co-op tests |
| P1 | Gravity wells | Adds bounded pull/repel fields controlled by rune anchors | Levels 19–21 — Nordic Realms | Data-authored radius/strength/polarity/falloff, eligible targets, shared force integration, collision stability, boss hooks and save policy |
| P1 | Boss station and phase controller | Makes each guardian culminate in its world's puzzle vocabulary rather than a generic timed shield | Levels 12, 15, 18, 21 | Data-authored stations, attack-state hooks, telegraph/recovery windows, safe interaction windows, boss health/phase save policy, co-op behaviour and tests |
| In progress (campaign migration) | Dynamic light tracing and occlusion | Turns beams into actual spatial routes that can be blocked, reflected and received | Levels 4, 6, 13, 15, 18, 19, 20, 21 | Deterministic source rays, state-driven mirror reflection, platform-rectangle occlusion, external receiver state, save compatibility and geometric tests are implemented across all current beam puzzles; complete CI, visual and performance verification before marking done |
| P1 | Dynamic water level / pressure fields | Changes traversable routes and machinery state through water level and pressure | Levels 14, 16, 18 | Bounded room volumes, player/object buoyancy response, gate/pressure state, safe transitions, save/restore and accessibility cues |
| P2 | Steerable creature guidance AI | Makes glowfish schools respond to lures, obstacles and current routes | Optional expansion of Levels 11–12 | Lure attraction, waypoint/avoidance blend, safe-basin recovery, no permanent scattering, deterministic save policy and tests |
| P2 | Currents that affect creatures and authored entity groups | Lets water routing guide living schools and selected non-puzzle entities in addition to players and configured pushable puzzle objects | Optional Arctic/Hadal expansion | Per-entity force participation, mass/drag tuning, authored exclusion zones, bounds and recovery; tests against unintended displacement |
| P2 | Thermal / temperature fields | Makes heat, frost and vent systems affect devices and routes, not only act as hazards | Levels 15 and 17 | Field volumes, device thresholds, transition hysteresis, visual feedback, safe exposure, save policy and tests |
| Done (current runtime) | General pressure sensors and multi-entity plates | Supports player, object and co-op combinations beyond the existing one-to-one linked-object plates | Optional co-op rooms and object-weight secrets | Plates support player and pushable-object occupants, linked-object lists, tag filters, configurable occupant thresholds and continuous dwell timers; occupancy feedback, strict definition validation, timer save/restore and cooperative/object-filter tests are included. Edge hysteresis and generalized enemy/creature sensors remain future extensions |
| P3 | Kelp growth and entanglement simulation | Lets plants grow, retract, form gates and respond to water flow | Optional advanced Kelp Forest remix | Deterministic growth stages, collision-safe transitions, no player trapping, reset/save semantics and visual feedback |
| P3 | Ice floe rigid-body / buoyancy model | Lets floating ice drift, collide, rotate and settle naturally | Optional advanced Level 14 | Stable buoyancy, damping, collision resolution, player push interaction, recoverable bounds, performance and deterministic snapshots |
| P3 | Sonar material / echo signatures | Gives different materials and spaces distinct sonar responses for richer navigation puzzles | Optional Trench/Nordic secrets | Material response profiles, occlusion/attenuation, readable non-colour cues, bounded reveal effects and tests |
| P3 | Cooperative puzzle roles | Makes two-player play meaningfully collaborative without making solo progression impossible | Future optional secrets/challenge rooms | Solo fallback, player occupancy semantics, reconnect/revive handling, shared state and dedicated co-op tests |

## Additional expansion concepts

These are candidates for future worlds, bonus stages or optional challenge rooms. They are intentionally not required by the 21-level main campaign.

### Acoustic memory chambers
A chamber records the last few sonar pulses and replays their echoes as visible wavefronts. The player pulses from different positions to map a hidden route. Requires echo signatures and pulse-memory logic.

### Symbiotic switch networks
Two or more organisms respond to one another: opening one closes another, while a third blooms only when both are in a compatible state. Could begin with device dependencies and later become a general state-machine authoring tool.

### Tidal clockwork
A large mechanism has a repeating cycle of intake, release and rest. The player changes its phase by redirecting a current rather than waiting for a narrow timing window. Requires periodic phase control and readable state transitions.

### Thermal migration
Warm vents create temporary safe corridors through icy rooms, while cold flow stabilises fragile mechanisms. The player routes heat rather than simply avoiding it. Requires thermal fields and dynamic state transitions.

### Living map / environmental memory
Previously activated mechanisms leave luminous traces in the environment. The world itself becomes a persistent map of discoveries, useful for large interconnected spaces and optional secrets.

### Boss arena remix
After a guardian's first defeat, replayable challenge versions remix its arena using the world's puzzle vocabulary: route a current during a telegraph, expose a weak point with a reflector, or use a pressure pulse to interrupt a charge. Requires the boss station/phase controller and fair co-op rules.

### Optional ecosystem restoration
Side branches let the player restore a habitat by reconnecting water, light and shelter. Rewards are visual changes, new ambient life and collectibles rather than mandatory currency gates. Requires creature AI and persistent world-state presentation.

## Backlog governance

- Keep this file as the source of truth for unimplemented mechanics.
- When work starts, move the item into an implementation issue/PR with an owner and acceptance tests; do not mark it implemented because a level brief references it.
- Promote a mechanic only after code, tests, save/restore behaviour and visible/audio feedback are complete.
- Prefer generic, data-driven primitives over level-number checks in WorldSystem.
- Update PUZZLE_RUNTIME.md, the level brief and this backlog together when a mechanic ships.
- New mandatory mechanics must be taught in a safe space before they are combined with hazards or boss combat.

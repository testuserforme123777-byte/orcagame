# Remaining Worlds — Level Design Plan

**Scope:** Worlds 4–7, campaign Levels 10–21. This plan completes the authored design brief for the existing 21-level campaign; it does not add campaign levels or claim new simulation features are implemented.

## Design contract

- Preserve seven worlds and three regular levels per world.
- Every level needs a distinct spatial composition, objective, puzzle chain, optional discovery and visible success feedback.
- Design for the current 2D side-scrolling swimming movement. Do not rely on free 3D navigation, precision platform jumps or invisible barriers.
- Prefer environmental dependencies over key hunts: change a world state to open the route.
- Existing runtime primitives include activate/toggle/rotate/step-position devices, ordered sequences, short-range sonar reveals, directional current zones, reflected light networks with occluded rays and receiver state, scripted glowfish routes, linked pushable-weight plates, objective progress, save/restore and puzzle-gated exits/bosses.
- A proposed mechanic is not implemented merely because it appears in this plan. See the [Mechanic Backlog](MECHANIC_BACKLOG.md).
- All 21 regular campaign levels now use individual authored 4,800px layouts.

## World 4 — Kelp Forest

**World fantasy:** A living maze of towering kelp, root arches, drifting spores and hidden clearings. The player learns to read growth patterns and redirect gentle water movement. Move from sunlit green-gold shallows to deep emerald cathedral spaces.

**World vocabulary:** kelp gates, spore pods, root anchors, seed clusters, gentle currents and sonar-readable growth patterns.
**Combined mechanic set — existing mechanics plus proposed addition**

- **Existing:** kelp gates and root arches; spore pods and ordered spore-bell sequences; root anchors and movable seed stones; gentle, valve/fan-controlled currents; sonar-readable growth patterns; scripted glowfish routes and linked root cradles.
- **New addition — Creature Cooperation (proposed, not implemented):** befriend selected wildlife and issue simple commands: follow, wait/hold position, and interact. Each companion species has one legible role, such as a small fish reaching a narrow switch, a turtle helping move a seed stone, or a fast creature briefly distracting a patrol. Puzzle schools remain distinct from commandable companions.
- **How they combine:** companions help reach root switches and operate spore mechanisms while the player redirects currents, opens kelp gates and positions seed stones. Companions should never be required for ordinary movement or be vulnerable to permanent loss.
- **Level rollout:** Level 10 introduces one friendly creature and a safe follow/hold interaction; Level 11 combines a companion command with the ordered spore bells and current routing; Level 12 uses two complementary creature roles in an optional root route and a fair Kelp Guardian station opportunity.
- **Required implementation changes:** add a companion entity/state machine, small command vocabulary, species capability data, follow/hold/interact behaviours, simple obstacle avoidance and safe recovery; add interaction prompts, animation/audio feedback and co-op ownership rules; define persistence for befriended companions and last-safe positions; test command interruption, path recovery, enemy separation, save/restore and solo fallback.


### Level 10 — Tangled Forest
**Role:** Introduce living route logic without relying on creature AI.

**Objective:** Open the three root gates that lead to the forest clearing.

**Spatial composition:** Canopy Entrance frames three closed root arches and luminous root veins; Snag Corridor contains a rotating kelp fan and a blocked side channel; Seedling Grotto houses a dormant root switch; Heart Clearing displays three gate indicators converging on a central arch.

**Puzzle chain:** activate the visible seedling switch → rotate the kelp fan to align a current with Snag Corridor → activate the side-root switch revealed by the changed flow → set the final root gate → return to the clearing as all three veins glow and the arch opens.

**Optional secret:** Follow a faint spore trail against the main current to a collectible behind a root curtain.

**Hazards and recovery:** One slow patrol enemy in the outer clearing. The current guides but never traps the player. Switches persist and the fan can be re-aimed.

**Runtime fit:** Implementable with activate/rotate devices, conditional current zones and persistent requirements. Actual kelp growth animation and physical gate movement are presentation work; collision must not depend on unimplemented plant growth.

### Level 11 — Spore Gardens
**Role:** Combine ordered interactions with route-reading and a deliberate exploration loop.

**Objective:** Activate the garden's three spore bells in the correct ecological sequence to wake the central bloom.

**Spatial composition:** Pollen Pool presents a dark central bloom and three coloured spore streams; Amber Beds teach the first bell; Crosswind Bowl has two channels controlled by a rotating fan; Mooncap Conservatory hides the last bell behind a folded frond; Bloom Chamber shows the central flower opening step by step.

**Puzzle chain:** read the three spore colours → activate amber, teal, then violet bell → rotate the fan to route the current through Crosswind Bowl → activate the paired frond control → complete the final bell → the bloom opens the exit.

**Optional secret:** A harmless wrong-order sequence reveals a brief spore constellation pointing to a collectible; it never resets main progress.

**Hazards and recovery:** Spore clouds are slow, visible hazard volumes with wide safe lanes. A wrong order gives clear audio/visual feedback and a recoverable sequence reset.

**Runtime fit:** Implementable with ordered sequences, rotate/toggle devices, currents and persistent objective state. Spore streams are authored visual guidance, not a simulated wind field.

### Level 12 — Kelp Cathedral
**Role:** Master the living forest vocabulary and culminate in the Kelp Guardian encounter.

**Objective:** Restore the three ancient root pillars to open the cathedral heart and challenge the Kelp Guardian.

**Spatial composition:** Root Nave displays three dark pillars; Tide Pillar is a current-routing branch; Spore Pillar contains an ordered three-bell sequence; Anchor Pillar uses a swim-pushable seed stone and linked root cradle; Guardian Choir is a wide arena with three visible pillar emblems.

**Puzzle chain:** restore Tide, Spore and Anchor pillars in any order → each sends a pulse to the nave → the cathedral heart opens → the Kelp Guardian awakens. Sonar core exposure may be used after the arena objective is complete; station-driven attack phases remain backlog work.

**Optional secret:** A fourth, unlit root vein leads to a collectible alcove and environmental mural.

**Hazards and recovery:** Keep branches mostly enemy-free. The seed stone has a return route and authored stops. Boss attacks need clear telegraphs and safe swim lanes.

**Runtime fit:** Implementable with currents, sequences, step-position weights and a generic bossWeakness definition. Full plant growth, root entanglement physics and boss station phases are backlog items.

## World 5 — Arctic Ice Shelf

**World fantasy:** A cold, open shelf of ice caverns, drifting floes, blue crevasses and aurora-lit ruins. The player learns to read reflection and the slow movement of large ice masses. Keep the visual language crisp and high-contrast.

**World vocabulary:** mirror ice, ice gates, floe weights, reflected light, thermal vents and aurora prisms.
**Combined mechanic set — existing mechanics plus proposed addition**

- **Existing:** rotatable ice mirrors and reflected light networks; occluded beam paths and external receivers; ice gates; movable floe weights and linked moorings; thermal vents; sonar-revealed receivers; aurora prisms.
- **New addition — Light Refraction (proposed, not implemented):** introduce rotatable or placeable ice prisms that split a beam into authored colour components or refract it toward a new direction. Receivers may require a particular colour and direction. Existing mirrors continue to reflect a beam; prisms add splitting/refraction rather than replacing mirrors.
- **How they combine:** the player routes light with mirrors, moves floes to expose or block routes, uses sonar to discover hidden receivers, and positions prisms to deliver the correct colour to multiple locks. Thermal vents may temporarily fog or clear an optional route, but the main puzzle must remain recoverable.
- **Level rollout:** Level 13 introduces one prism that redirects a single beam; Level 14 combines a prism route with moving floes and mirror alignment; Level 15 chains multiple prisms and receivers in the Aurora Vault before the Ice Leviathan encounter.
- **Required implementation changes:** extend the light-network schema with prism nodes, orientation, split/refraction rules, beam colour/intensity and receiver requirements; keep tracing deterministic and occlusion-aware; add prism rendering and clear non-colour cues; invalidate cached beam paths only when relevant devices change; test reflection/refraction chains, multiple receivers, occlusion, save compatibility and performance.


### Level 13 — Frozen Labyrinth
**Role:** Introduce reflection and orientation in a compact frozen ruin.

**Objective:** Align the ice mirrors to guide the beacon through the frozen labyrinth.

**Spatial composition:** Blue Crevasse shows the exit beacon through translucent ice; Mirror Alcove teaches quarter-turn alignment; Shatter Gallery contains a sonar-revealed passage and second mirror; Beacon Hall shows three independent light paths ending at the shore, frost and aurora prisms.

**Puzzle chain:** align the shore and blue-cavern mirrors until their rays light the first two prisms → pulse sonar to reveal the frost receiver, which only activates after its prism is lit → align the aurora mirror to light the final prism → the seal opens.

**Optional secret:** Aim one reflector at a secondary receiver to illuminate a collectible alcove; the main route remains recoverable.

**Hazards and recovery:** Slow frost wisps patrol outside mirror alcoves. Mirrors snap to four readable orientations and may always be re-aimed.

**Runtime fit:** Implemented with three independent reflected light paths, external prism receivers, platform occlusion, sonar discovery and a receiver-gated frost activator. Refraction through ice and curved transparent materials remain future extensions.

### Level 14 — Drifting Ice Fields
**Role:** Teach movable-object routing in a more open environment.

**Objective:** Bring three marked floes into their matching moorings to stabilise the crossing.

**Spatial composition:** Floe Nursery shows three marked floes and matching moorings; Crossing Current carries one floe toward a visible stop; Shelter Pocket contains a second floe and a return current; Mooring Basin displays three cradles and the sealed crossing gate.

**Puzzle chain:** open each crossing-current valve → its bounded current lane carries only the floe in that basin toward its authored mooring → each linked cradle registers its own floe → the gate opens when all three moorings are occupied.

**Optional secret:** A temporary current diversion exposes a quiet ice cave with a collectible.

**Hazards and recovery:** Use slow, predictable current changes and broad swim lanes. Floes need authored bounds and recovery stops; do not require free-form rigid-body stacking.

**Runtime fit:** Implemented as three independent step-position objects, three exact `linkedObject` pressure plates and three separately gated current lanes. The runtime already supports object identity, bounds, authored stops and save/restore; natural ice drift, collision and momentum remain backlog items.

### Level 15 — Aurora Vault
**Role:** Combine reflection, sonar discovery and multi-step environmental state as the world capstone.

**Objective:** Focus the aurora through three prism locks to open the vault and face the Ice Leviathan.

**Spatial composition:** Aurora Threshold frames a sealed door under a ribbon of light; Prism Gallery contains rotatable reflectors; Hidden Ice Archive has a sonar-revealed receiver; Thermal Chamber has two toggles controlling safe vent channels; Vault Arena displays three prism emblems around the guardian.

**Puzzle chain:** activate the low, vault and crown beacons in their visible pulse order → align the prism wheel until its reflected ray lights the aurora prism → pulse sonar to reveal and activate the now-powered hidden archive receiver → the vault opens → challenge the Ice Leviathan.

**Optional secret:** A fourth beam route lights a hidden aurora mural and collectible without being required.

**Hazards and recovery:** Thermal bursts are telegraphed with safe gaps. Prism orientations persist and can be reconfigured; frost-clear toggles are reversible.

**Runtime fit:** Implemented with sonar reveal, an ordered beacon sequence, a rotatable prism wheel, a traced/occluded ray and an external aurora-prism receiver that gates the hidden archive activator. Temperature simulation, refraction and multi-stage boss prism stations remain backlog items.

## World 6 — Hadal Depths

**World fantasy:** A vast, pressurised trench of black-smoker chimneys, glowing sponge forests and ancient pressure machinery. The player learns to read pressure rhythms and use safe flow corridors. Keep the mood immense and dark but never visually unreadable.

**World vocabulary:** pressure valves, vent deflectors, glow markers, pressure locks, sonar silhouettes and black-smoker pulses.
**Combined mechanic set — existing mechanics plus proposed addition**

- **Existing:** pressure valves and locks; rotatable vent deflectors; conditional current lanes; periodic SURGE/QUIET phases; sonar-revealed silhouettes/receivers; movable pressure cores; black-smoker pulse timing.
- **New addition — Pressure Manipulation (proposed, not implemented):** let the player trigger a short-range pressure pulse from an authored pressure source or acquired ability charge. A pulse creates a directed burst that can propel the orca, move eligible puzzle objects, and interrupt a telegraphed enemy action. It is distinct from the existing continuous current force and timed vent phase.
- **How they combine:** valves determine where pressure is stored or routed; deflectors aim the pulse; smoker phases determine safe activation windows; sonar reveals pressure relays; a pulse can move a core into its cradle or briefly expose a guardian weak point. No pulse may pin the player against a hazard.
- **Level rollout:** Level 16 introduces a safe vent that pushes the player across a gap; Level 17 combines pulse timing with SURGE/QUIET phases and a movable basalt core; Level 18 chains valves and deflectors to expose a pressure station during the Hadal Sovereign encounter.
- **Required implementation changes:** add data-authored pressure emitters/relays, direction, radius, impulse, cooldown/charge and activation rules; reuse a common force/impulse helper for players and opted-in objects; add an enemy interrupt interface with explicit permitted states; provide strong telegraph, sound and particle feedback; test impulse bounds, hazard safety, phase timing, co-op, save policy and object recovery.


### Level 16 — Pressure Stations
**Role:** Introduce pressure routing as a clear cause-and-effect network.

**Objective:** Bring three pressure stations online to open the trench transit gate.

**Spatial composition:** Transit Hub shows the sealed gate and three dark lamps; North Chimney has a valve/current channel and visible turbine marker; Sponge Gallery contains a sonar-revealed receiver; Lower Lock has the final valve; Transit Gate displays all three indicators.

**Puzzle chain:** open the North Chimney valve → rotate the deflector to align the current with the turbine marker → sonar-reveal and activate the Sponge Gallery receiver → open the Lower Lock valve → all station lamps light and the gate opens.

**Optional secret:** Redirect a side current to reveal a warm sponge grotto with a collectible.

**Hazards and recovery:** Current lanes push gently and never pin the player against hazards. The player can swim out; valve states persist.

**Runtime fit:** Implemented with toggles, a sonar-revealed receiver, a rotatable relief wheel and three conditional current lanes. Current forces affect players and configured pushable puzzle objects, not a simulated pressure fluid or turbine physics; turbine motion is visual feedback only.

### Level 17 — Black Smoker Fields
**Role:** Add a readable rhythm challenge to current routing without demanding precision timing.

**Objective:** Stabilise three smoker chimneys by routing their vent pulses through the correct deflectors.

**Spatial composition:** Smoker Rim shows three chimneys pulsing at distinct rates; Basalt Baffles contains two rotatable deflectors; Quiet Pocket has a sonar-revealed receiver; Crystal Junction brings three route indicators together.

**Puzzle chain:** pulse sonar to reveal the hidden smoker receiver → rotate the western baffle to align the first current lane → watch the repeating SURGE/QUIET cue as the surge carries the basalt core toward its linked cradle → rotate the eastern baffle to settle the final vent → activate the regulator once the core is seated.

**Optional secret:** Enter a safe pocket during the longest lull to find a trench record and collectible; the lull repeats and is never a one-shot window.

**Hazards and recovery:** Vent attacks are telegraphed by bubbles and brightness. Timing windows repeat indefinitely and the player can wait in a safe observation alcove.

**Runtime fit:** Implemented with a data-authored periodic phase controller, a visible SURGE/QUIET world cue, phase-gated current movement, a linked pushable core and snapshot persistence. The phase is a deterministic gameplay window, not a physical pressure simulation.

### Level 18 — Abyssal Engine
**Role:** Master pressure routing, sonar and current deflection; culminate in the Hadal Sovereign encounter.

**Objective:** Restart the three engine rings and confront the guardian of the Hadal Engine.

**Spatial composition:** Engine Crown displays three dark ring indicators; Intake Ring routes a current through two valves; Echo Ring has two sonar-revealed receivers; Vent Ring contains a rotatable deflector and regulator; Sovereign Chamber is a broad arena with the three emblems visible.

**Puzzle chain:** activate Intake, Echo and Vent rings in any order → each sends a pulse to the crown → the engine restarts and the arena opens → the Hadal Sovereign awakens. A timed sonar core window can be the first boss integration; station-driven phase changes remain backlog work.

**Optional secret:** A fourth, low-power ring opens an observation chamber containing a lore collectible.

**Hazards and recovery:** Keep puzzle branches free of overlapping enemy attacks. Valves and receivers persist; a boss retry must not require re-solving the rings.

**Runtime fit:** Implemented with conditional current lanes, a sonar-revealed echo receiver, two traced mirror paths and external intake/engine prism receivers; the engine heart remains gated by its lit prism. Station-driven boss phases remain backlog work.

## World 7 — Nordic Realms

**World fantasy:** A mythic underwater interpretation of northern fjords: rune-carved stone, submerged bridges, world-tree roots, aurora ribbons and colossal halls. The player learns to interpret environmental symbols and combine established vocabulary.

**World vocabulary:** rune sequences, root anchors, rune mirrors, pressure locks, currents and sonar-revealed inscriptions.
**Combined mechanic set — existing mechanics plus proposed addition**

- **Existing:** ordered rune sequences; movable root anchors/weights and linked cradles; rune mirrors and reflected light receivers; pressure locks; current lanes; sonar-revealed inscriptions and receivers; guardian weak-point windows.
- **New addition — Gravity Wells (proposed, not implemented):** rune anchors create local fields that pull or repel the player and explicitly marked objects. The player can activate or reverse a well through a rune device. Field strength falls off with distance, and safe swim control remains available outside the centre.
- **How they combine:** gravity repositions root weights, changes how the player approaches rune switches, and can bend eligible projectiles or alter a boss attack lane. The player combines gravity polarity with currents, mirror alignment and rune order; gravity must not silently move every object in the level.
- **Level rollout:** Level 19 introduces one stationary pull well with a visible safe boundary; Level 20 combines two wells with root weights, current routing and the World Tree mirror; Level 21 chains polarity changes with rune seals and prism alignment, then uses a readable gravity interaction during the Frost Jötunn encounter.
- **Required implementation changes:** add data-authored well radius, strength, polarity, falloff and eligible target categories; create a shared bounded force-field update for players, opted-in objects and projectiles; define collision/overlap and platform interaction; add clear field-boundary and polarity visuals; define boss hooks and save/restore policy; test stacking, cancellation, maximum speed, collision stability, co-op and performance.


### Level 19 — Rune Fjords
**Role:** Introduce rune logic as a visual observation and ordered-interaction puzzle.

**Objective:** Activate the three fjord runestones in the sequence shown by the carved shoreline.

**Spatial composition:** Fjord Landing shows three distinct stones; Carved Shore has a relief depicting their order; Rune Bridge is reached by rotating a current deflector; Echo Grotto hides the final rune receiver; Fjord Gate shows the three illuminated runes.

**Puzzle chain:** inspect the relief's shape order → sonar-reveal the sky rune in Echo Grotto → activate shore, tide and sky runes in sequence → align the fjord gate wheel → the gate illuminates and opens.

**Optional secret:** An incomplete rune pattern on a side wall hints at a hidden collectible, not the main solution.

**Hazards and recovery:** Wrong-order activation produces a distinct low chime and resets only the sequence. The clue remains visible and the player can retry immediately.

**Runtime fit:** Implemented with an ordered three-rune sequence, a sonar-revealed final rune, a rotatable gate mirror and a traced ray that must light the fjord prism. Symbols remain environmental art; no separate rune-matching UI is required.

### Level 20 — Roots of Yggdrasil
**Role:** Combine spatial object placement with rune observation and interdependent chambers.

**Objective:** Seat two root weights and align the World Tree mirror to reconnect the submerged World Tree.

**Spatial composition:** Root Basin shows two dark branches; Fallen Branch and East Root Hall each contain a movable root weight with its own linked cradle; the central valve opens two separated current lanes; Rune Hollow contains two sonar-revealed ordered runes; World-Tree Heart displays the reconnecting roots and mirror beam.

**Puzzle chain:** open the root-current valve → let each current carry its own root weight into its linked cradle → sonar-reveal and activate the two Rune Hollow runes in order → align the World Tree mirror until its reflected ray lights the root prism → both roots and the illuminated prism reconnect the trunk.

**Optional secret:** A side root glows when the mirror is aimed at a secondary beam segment, revealing a collectible and environmental story beat.

**Hazards and recovery:** The seed stone has safe authored stops and a return path. No object can be trapped behind a one-way gate; the mirror can be re-aimed.

**Runtime fit:** Implemented with two bounded pushable weights, two exact linked-object plates, two conditional current lanes, a sonar-revealed ordered rune pair, a traced World Tree mirror and an external root-prism receiver. Natural free movement and general collision remain backlog items.

### Level 21 — Ragnarok Sanctum
**Role:** Final regular campaign level. Test the established puzzle vocabulary, then culminate in the Frost Jötunn encounter.

**Objective:** Reignite the three sanctum seals to open the Ragnarok gate and challenge the Frost Jötunn.

**Spatial composition:** Sanctum Approach displays three empty seal sockets and a mural; Fjord Seal uses a rune sequence and current channel; Root Seal combines a movable anchor weight, linked cradle and mirror; Aurora Seal contains a sonar-revealed receiver and two prisms; Ragnarok Arena keeps the three seal emblems visible.

**Puzzle chain:** sonar-reveal and complete the three fjord runes in order → open the World Root valve and let the anchor settle into its linked cradle → align the sanctum wheel until its reflected ray lights the sanctum prism → sonar-reveal and activate the aurora seal → the three emblems light, the gate opens and the Frost Jötunn awakens → use the established sonar weak-point window during the encounter.

**Optional secret:** A fourth seal fragment hidden behind a non-required beam alignment unlocks a collectible chamber.

**Hazards and recovery:** Combine familiar hazards but introduce no new mandatory mechanic. Give the player a safe read of each branch before mixing them. Each seal persists independently and boss retry skips completed branches.

**Runtime fit:** Implemented with an ordered rune sequence, a bounded pushable root anchor and linked cradle, two sonar-revealed devices, a traced sanctum wheel and external prism receiver, and the timed sonar weak-point window. A bespoke multi-phase Jötunn fight or boss station transitions remain backlog items.

## Campaign pacing and reuse

- World 4 turns living systems into a navigable maze rather than another switch corridor.
- World 5 changes the spatial rhythm with broad floe basins and reflective chambers.
- World 6 makes pressure and scale the fantasy. Use silhouettes, repeating pulses and safe observation zones.
- World 7 is the synthesis world. Its novelty comes from combinations and environmental symbolism, not a mandatory new control in every level.
- Each world's first level introduces its vocabulary, second level combines it, and third masters it before the guardian. Vary branch order and composition to avoid a formulaic three-key hunt.
- Secrets should use optional combinations of known mechanics. Do not gate the main campaign behind an unimplemented backlog feature.

## Implementation sequence

1. **Completed:** author data-driven puzzle definitions and individual 4,800px layouts for Levels 10–12.
2. **Completed:** implement Levels 13–15 with sonar discovery, mirror alignment, three independently linked floes, ordered aurora beacons and the Ice Leviathan weak-point window.
3. **Completed in this pass:** implement Level 16 Pressure Stations with sonar discovery, three conditional current routes and relief-wheel alignment; use its individual 4,800px layout.
4. **Completed in this pass:** add the reusable save-safe pulse-phase primitive and use it in Level 17 Black Smoker Fields.
5. **Completed in this pass:** implement Level 18 Abyssal Engine and Levels 19–21 Nordic Realms using validated sonar, sequence, current, linked-object and beam primitives; Level 21 gates the Frost Jötunn with its timed sonar weak-point window.
6. **Completed:** replace legacy repeated layout expansion with individual authored regions for all 21 regular campaign levels.
7. Promote backlog mechanics only after implementation, feedback, reset/save semantics and automated tests are complete.

## Definition of done for Levels 10–21

- Each level has its own data-authored objective and puzzle chain.
- No main-path dependency is marked new-system-required unless the implementation is merged.
- Each device has visible state change and clear interaction affordance.
- Optional secrets are genuinely optional and recoverable.
- Puzzle state survives save/load and reset behaviour is covered by tests.
- Boss access is gated by the level objective; retries do not reset solved branches.
- Every level has an individual layout with distinct landmarks and spatial composition; palette swaps and repeated mirrored sections do not count.

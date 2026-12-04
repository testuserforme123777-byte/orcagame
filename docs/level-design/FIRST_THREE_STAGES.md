# First Three Worlds — Level Design Plan

**Scope:** Worlds 1–3, campaign Levels 1–9. This is the design authority for the first nine campaign levels. The puzzle-runtime branch implements the shared interaction and progression layer described in the runtime-status section; the remaining simulation gaps are called out explicitly.

## Shared campaign rules

- Every world contains three distinct levels with different spatial compositions and puzzle identities.
- A level is an explorable 2D underwater space in the current game. Design around the actual side-scrolling camera and movement constraints; do not assume free 3D swimming until the player and camera systems support it.
- Use broad navigable water volumes as the mental model, but make the main route depend on visible environmental state changes rather than platform jumps.
- Each level has a primary objective, at least one optional secret, a safe first encounter with its key mechanic, and a clear visual state change when a puzzle step succeeds.
- Avoid fivefold mirrored layout expansion for these authored puzzle levels. Each section must contribute a new spatial or puzzle beat.
- Levels 1–9 use individual 4,800px authored layouts rather than fivefold mirrored expansion. Each has a data-authored puzzle definition and a puzzle-gated exit.

---

# World 1 — Coral Coast
**World identity:** A living reef that responds to the orca. The player learns to read and influence biological systems. Palette and art should feel warm, colourful, welcoming, and increasingly ancient toward the heart of the reef.

**Puzzle vocabulary:** responsive coral, shell organisms, glowing fish, anemone switches, living gates, simple water currents.
**Combined mechanic set — existing mechanics plus proposed addition**

- **Existing:** responsive coral buds and gates; shell organisms; anemone switches; glowing-fish schools; simple, conditionally activated current volumes; persistent puzzle-device states. The runtime already applies basic current forces to players and configured pushable puzzle objects.
- **New addition — Current Surfing (implementation in progress):** an orca inside a surf-enabled current can catch its direction and gain a controllable speed bonus while swimming with the flow. Swimming across or against the flow remains possible, so a current guides rather than takes control away from the player. Flow lanes should carry readable visual streams and lead to shortcuts, higher routes or optional secrets.
- **How they combine:** coral and anemone interactions open or redirect current lanes; the player rides the resulting flow to reach the next living mechanism. Glowfish routes may visually echo the flow, but creature movement must not be assumed to receive current forces until that support is implemented.
- **Level rollout:** Level 1 teaches one gentle, wide current after the first coral bloom; Level 2 asks the player to choose and ride between anemone-controlled channels while guiding the school; Level 3 combines alternate current routes with the Tide Heart and a safe, telegraphed Coral Warden vulnerability opportunity.
- **Required implementation changes:** extend current definitions with opt-in surfing parameters; expose the active current vector to each player; let OrcaPhysics apply a direction-aligned swim-speed bonus while preserving counter-steering; clear flow state immediately on leaving a field or changing levels; add current-stream rendering feedback and deterministic tests for entry, exit, aligned/opposed input, overlapping fields and co-op. Keep basic non-surf currents backward-compatible.


### Level 1 — The Living Reef
**Role:** Introduce the idea that the reef is alive and that the player's actions can change its shape.

**Objective:** Awaken the reef gate by activating three nearby coral growths.

**Spatial composition:**
- **Outer Lagoon:** A broad, safe entry space. Show a closed coral arch in the distance and three dormant coral buds. One bud visibly reacts when the orca approaches or interacts.
- **Shell Nursery:** A side chamber with a shell organism that opens and closes. Its behaviour demonstrates the basic interaction cue and reveals the first coral bud.
- **Reef Channels:** Two connected passages. One is blocked by folded coral; the player discovers a nearby living anemone that opens the coral when activated.
- **Reef Gate:** The three awakened growths visibly connect to the arch. When all three are active, the arch blooms open.

**Puzzle chain:** observe the dormant buds and their matching luminous filaments → activate the easy bud in the Outer Lagoon → follow the illuminated filament into the Shell Nursery and trigger the shell organism → use the opened passage to reach the second bud → activate the anemone in the Reef Channels to unfold the final coral barrier → activate the third bud → return to the now-open Reef Gate.

**Optional secret:** A tucked-away shell bed contains a badge/bonus collectible, revealed by noticing a small trail of bubbles.

**Hazards/enemies:** Minimal. One slow patrol creature in a side pocket after the player has learned the interaction. Avoid placing damage hazards next to the first puzzle clue.

**Recovery/readability:** Each bud stays activated. If the player leaves an area, its state remains changed. The reef filament remains illuminated to indicate progress.

**Runtime dependencies:** Persistent interactable coral buds, proximity/interaction handling, shell/anemone state, puzzle state persistence, exit gate condition — **core puzzle interaction implemented; see runtime status below for remaining simulation work**. Existing platforms, decorations, enemies and pickups — **implemented**.

### Level 2 — Anemone Gardens
**Role:** Combine living mechanisms with guiding creatures and reading environmental feedback.

**Objective:** Guide a school of glowfish through three garden basins to illuminate the central reef lantern.

**Spatial composition:**
- **Garden Entrance:** A central dark lantern and three visible feeder channels establish the goal.
- **Blue Basin:** A glowfish school follows a visible food/light lure. The player learns to guide it into a feeder channel by activating a sequence of anemones.
- **Crosscurrent Basin:** Two water channels intersect. Activating the wrong anemone sends the school into a safe loop; changing the current redirects it toward the second feeder.
- **Lantern Hollow:** The final feeder is blocked by closed coral petals. The player opens them by activating two anemones from opposite sides, then guides the fish into the lantern.

**Puzzle chain:** activate the lure in Blue Basin → open the first anemone route → redirect the school at the Crosscurrent Basin → open the paired coral petals at Lantern Hollow → guide the school into the central lantern → the lantern lights and opens the exit.

**Optional secret:** A hidden glowfish breaks away from the school and leads to a secluded collectible nook if followed.

**Hazards/enemies:** Gentle current hazards and one enemy that patrols outside the fish route. Combat must not be able to kill or permanently scatter the puzzle fish.

**Recovery/readability:** Glowfish return to the last safe basin if the player loses track of them. Currents have clear visual flow direction. No timed chase; the player can observe and retry.

**Runtime dependencies:** Creature guidance/AI, current volumes, anemone controls, lantern multi-condition, recoverable creature reset — **new systems required**.

### Level 3 — Heart of the Reef
**Role:** Master the living reef vocabulary and culminate in the Coral Warden encounter.

**Objective:** Restore the three reef hearts to expose and challenge the Coral Warden.

**Spatial composition:**
- **Outer Heart Ring:** Three radial routes branch from a central sealed heart chamber.
- **Tide Heart:** A current-routing puzzle; awaken two coral fans to direct water through the heart's intake.
- **Glow Heart:** A living-light puzzle; guide glowfish through a coral lattice to illuminate three nodes.
- **Root Heart:** A spatial/living puzzle; move a loose coral seed into a root cradle and activate the surrounding anemones.
- **Warden Arena:** A wide, readable arena with three environmental stations. The Warden's armour opens briefly when the player activates the matching station during its attack recovery.

**Puzzle chain:** complete the Tide, Glow and Root Heart routes in any order → each restored heart sends a visible pulse to the central chamber → central seal opens → boss arena activates. During the boss encounter, repeat the world's three mechanics as readable vulnerability opportunities rather than requiring a long puzzle while under attack.

**Optional secret:** A fourth, hidden reef-heart fragment opens a safe alcove with a high-value collectible; it is not required for the boss.

**Hazards/enemies:** Few enemies in the puzzle branches; boss arena has clearly telegraphed attacks and safe observation windows.

**Recovery/readability:** Each heart remains restored. Boss stations reset independently after each attack cycle; no long re-solve after damage.

**Runtime dependencies:** All Level 1/2 living and current systems, multi-branch objective state, boss vulnerability hooks, puzzle-aware exit/boss gating — **new systems required**. Existing Coral Warden encounter — **implemented**, but environmental station integration — **needs extension**.

---

# World 2 — Sunken Ruins
**World identity:** An ancient submerged archive built around mechanical cause and effect. The player learns to manipulate physical objects and route light/water through interconnected chambers. The palette shifts to sandstone, bronze, and deep blue.

**Puzzle vocabulary:** rotatable statues, movable stone blocks, mirrors/prisms, sluice gates, water channels, pressure plates, ancient glyphs.
**Combined mechanic set — existing mechanics plus proposed addition**

- **Existing:** rotatable guardian statues and mirrors; movable stone blocks and weights; reflected light-beam routes and receivers; sluice gates and water channels; pressure plates; ancient glyphs and mechanical traps.
- **New addition — Magnetic Field Control (implementation in progress):** interact with an authored magnetic coil using the existing interaction control to cycle its polarity through off → attract → repel. Only explicitly marked magnetic pushable objects respond; ordinary stone weights and unrelated devices are unaffected. Each field is data-authored with a controller, centre, radius, strength, optional activation condition and an explicit target-object list.
- **How they combine:** magnetic bronze/iron relics become movable puzzle pieces. Attraction draws a relic into the Level 4 forecourt cradle before the mirror route can be aligned. Repulsion pushes the Level 5 relic against the routed current into a second cradle, unlocking the waterwheel sluice. Level 6 chains attraction into a western cradle with repulsion from a second coil toward an eastern cradle before the observatory mirror unlocks. Existing stone weights remain governed by their current pushable rules.
- **Level rollout:** Level 4 introduces attraction; Level 5 introduces repulsion alongside sluice/current routing; Level 6 requires both polarities in a two-stage transfer.
- **Implemented runtime pieces:** three-state polarity devices, data-authored bounded magnetic fields, explicit magnetic-object whitelists, condition gating, magnetic coil/field/relic rendering, and save migration for newly added optional devices/objects/plates. Fields move only eligible pushable objects and reuse their authored bounds and pressure-plate identity.
- **Remaining verification:** execute the full test, syntax-check and build suites; verify all three routes in a browser and tune movement speed/field radius. Do not describe the mechanic as shipped until those checks and co-op play verification are complete.


### Level 4 — Forgotten Entrance
**Role:** Teach spatial manipulation and observation through a compact temple approach.

**Objective:** Align three guardian statues to focus sunlight onto the sealed entrance.

**Spatial composition:**
- **Forecourt:** A sealed door, three statues, and a visible beam path etched into the floor/wall.
- **Fallen Gallery:** One statue is partially obstructed by a fallen column; moving the column reveals its rotation handle.
- **Mirror Court:** A movable mirror redirects the beam around a broken section of the original path.
- **Guardian Door:** Three beams converge on a central sun glyph, opening the door.

**Puzzle chain:** use the forecourt coil's attract polarity to draw the marked iron relic into its linked cradle → the cradle unlocks the first statue → inspect the sun glyph and etched beam path → move the fallen column → rotate the first statue toward the mirror court → slide/rotate the mirror to bridge the broken beam path → align the final two statues → activate all three beam receivers → entrance opens.

**Optional secret:** A glyph in the wrong-facing statue's shadow reveals a concealed wall niche with a collectible.

**Hazards/enemies:** Slow dart traps only activate after the player has seen their firing direction; no enemy ambushes during alignment.

**Recovery/readability:** All objects can be repositioned freely. Beam lines show the direction and receiver state. Statues snap to generous orientation increments.

**Runtime dependencies:** Existing rotatable mirrors and traced light receivers, plus the magnetic polarity control, marked relic, bounded attraction field and linked cradle — **magnetic runtime implemented in progress; full verification pending**.

### Level 5 — Flooded Archives
**Role:** Teach water-level/current routing across interconnected rooms. This is the recommended first full puzzle-system prototype.

**Objective:** Restore power to the archive lift by routing water through three sluice-controlled channels and moving an ancient weight into its pressure cradle.

**Spatial composition:**
- **Central Archive:** Main hub with a sealed lift, a waterwheel, a pressure cradle, and three visible channels. The player can see the final mechanism from the start.
- **East Scriptorium:** A sluice gate controls flow into the waterwheel channel. A movable stone weight is stranded in a dry side alcove.
- **West Stacks:** A second gate changes the current direction through a connecting channel. A carved mural depicts the correct flow pattern.
- **Lower Reservoir:** A third gate controls the water level in the weight passage. A return current lets the player recover a misplaced weight.
- **Lift Chamber:** The wheel powers the lift only when the water route is correct and the weight sits in its cradle.

**Puzzle chain:** inspect the hub and mural → open the reservoir gate → open the west current valve → switch the magnetic coil to repel and carry the marked iron relic into its linked cradle against the west current → the cradle unlocks the east waterwheel sluice → redirect the stone weight through the routed water channels → guide the stone weight into its pressure cradle → the waterwheel and stone weight jointly activate the lift → exit opens.

**Optional secret:** A dry archive alcove contains a hidden scroll/collectible, reachable by temporarily diverting the waterwheel current.

**Hazards/enemies:** A slow current hazard and one guardian patrol in a side aisle. No lethal current or enemy placement near the movable weight.

**Recovery/readability:** The weight can always be returned by the reservoir's recovery current. Gate positions persist. The wheel visibly spins faster as correct flow is restored; the cradle glows when weighted.

**Runtime dependencies:** Existing sluices, currents, pushable stone weight and linked pressure cradle, extended with a conditional repelling field and marked iron relic; new magnetic devices are optional when restoring older saves. Full physics remains bounded to authored object ranges.

### Level 6 — Colossus Sanctuary
**Role:** Combine spatial manipulation, pressure and light as the capstone of the Ruins world.

**Objective:** Awaken the Colossus by restoring the sanctuary weight, transferring the magnetic core between two cradles, focusing the observatory beam and balancing both pressure valves.

**Spatial composition:**
- **Sanctuary Hub:** A dormant Colossus behind a sealed inner gate. Three distinct side chambers branch from the hub.
- **Magnetic Gallery:** A marked iron core begins between two linked cradles. A western attractor draws it into the first cradle; once seated, an eastern repeller becomes available and pushes it into the far cradle.
- **Weight Gallery:** Move two stone blocks onto matching pressure plates; one plate is visible, the other is hinted by a floor mosaic.
- **Sunken Observatory:** Rotate mirrors and statues to focus a beam on the Colossus' eye.
- **Flooded Engine:** Set sluice gates to balance water pressure across two pistons; the pistons raise the inner gate.
- **Colossus Court:** The awakened Colossus is the boss. During its attack cycle, the player can activate one of the three restored systems to expose a weak point.

**Puzzle chain:** set the sanctuary weight on its plate → attract the magnetic core into the western cradle → activate the eastern repeller and transfer the core to the second cradle → align the observatory mirror to light the Colossus prism → open both pressure valves → the status lamps illuminate and inner gate rises → Colossus awakens → the boss arena retains the existing sonar weak-point window.

**Optional secret:** A hidden fourth pressure plate reveals a treasure vault, not required to awaken the Colossus.

**Hazards/enemies:** Mechanical sentries patrol the corridors; traps are telegraphed and can be disabled by the same pressure system.

**Recovery/readability:** Blocks remain movable and never lock behind doors. Mirrors can be re-aimed. Water pressure returns to neutral if the player resets the two main valves.

**Runtime dependencies:** Existing linked weights, reflected light and pressure currents, plus two conditional magnetic fields and polarity controls. The magnetic transfer is wired into the observatory gate condition; boss station-driven phases remain separate backlog work.

---

# World 3 — Deep Sea Trench
**World identity:** An abyssal environment where visibility and information are the puzzle. The player learns to use sound/sonar, bioluminescent signals, and safe navigation through darkness. Use strong silhouettes, sparse points of light, and a sense of scale.

**Puzzle vocabulary:** sonar pulses, echo receivers, resonant crystals, sound-blocking stone, light beacons, safe/unsafe current lanes.
**Combined mechanic set — existing mechanics plus proposed addition**

- **Existing:** radial sonar pulses; temporary reveals of hidden devices and geometry; echo receivers; movable resonant crystals; sound-blocking stone; light beacons; safe and unsafe current lanes.
- **New addition — Advanced Echo Navigation (implementation in progress):** sonar communicates spatial material signatures, not just hidden-object proximity. Solid stone returns a sharp, short echo; hollow chambers return a longer resonant echo; sound-absorbing rock attenuates or blocks the pulse. Authored resonant crystals relay pulses around dead zones to linked receivers. Feedback uses pulse shape, timing, spatial trace and audio/text cues, never colour alone.
- **How they combine:** the player first uses the familiar sonar reveal to locate a safe test surface, then compares echo signatures to identify hollow routes and acoustic dead zones. Moving a resonant crystal changes the pulse path to remote receivers; current lanes and light beacons orient the player after the route is mapped.
- **Level rollout:** Level 7 teaches sharp versus resonant returns and one crystal relay in a safe, low-hazard cavern. Level 8 combines attenuating basalt, two relay placements and the existing repeating vent phase to map and route three vent channels. Level 9 chains multiple relays and receiver feedback to locate the Echo Anchor; the boss arena retains the existing sonar weak-point window until dedicated boss-station hooks exist.
- **Implementation requirements:** data-authored acoustic surfaces and material signatures; bounded deterministic pulse propagation with occlusion/attenuation and predictable response timing; movable relay crystals with explicit receiver links; short-lived world-space echo traces; distinct audio and non-colour visual cues; tests for occlusion, relay placement, range, reveal expiry, save/restore and performance. Preserve the existing sonar reveal behaviour and unlimited/generous pulse availability.


### Level 7 — Echo Caverns
**Role:** Introduce sonar as a way to reveal hidden geometry and communicate with the environment.

**Objective:** Activate three echo beacons to reveal the passage through the cavern.

**Spatial composition:**
- **Cavern Mouth:** A safe dark chamber with a visible beacon and a wall that briefly outlines when the player sends a sonar pulse.
- **Resonance Gallery:** Two stone surfaces return different echoes. The player learns to distinguish a solid wall from a hollow passage.
- **Split Echo Chamber:** Sound-blocking stone creates a dead zone. Move a resonant crystal into a socket so the pulse reaches a remote receiver.
- **Beacon Vault:** Three receivers must be activated from different positions; their echoes illuminate the exit route.

**Puzzle chain:** pulse sonar at the safe Cavern Mouth surface → compare the sharp stone return with the longer hollow-chamber ring → follow the hollow return to the Resonance Gallery → move the resonant crystal into the marked relay socket to route a pulse around sound-blocking stone → use the three receiver responses to activate the beacons → the beacons illuminate the exit corridor.

**Optional secret:** A hidden echo pattern points to a concealed collectible alcove. The pattern is environmental, not a text prompt.

**Hazards/enemies:** Enemies are silhouettes that become visible during sonar pulses. One slow ambush creature appears only after the player has learned the pulse rhythm.

**Recovery/readability:** Sonar is unlimited or has a very generous recharge. Revealed geometry remains outlined briefly; receiver activation is persistent.

**Runtime dependencies:** Existing sonar input/reveal layer plus acoustic surface profiles, bounded echo traces, resonant relay state and linked receivers — **Zone 3 implementation in progress; full verification pending**.

### Level 8 — Vent Labyrinth
**Role:** Combine sound/perception with current manipulation and object routing.

**Objective:** Redirect three thermal vents to stabilize the rift gate.

**Spatial composition:**
- **Vent Threshold:** The rift gate is visible but unstable. Three vent plumes pulse in distinct rhythms.
- **Basalt Maze:** Movable basalt baffles redirect vent flow. Sonar reveals hidden channels behind dark rock.
- **Thermal Junction:** Two vent streams must be combined and directed through a crystal regulator; incorrect routes are harmless and reversible.
- **Rift Gate:** The three stabilized flows feed the gate in sequence.

**Puzzle chain:** use sonar to map hidden channels → move the first baffle to redirect a vent → observe the plume rhythm and align the second baffle during its safe interval → route both streams through the crystal regulator → redirect the third vent into the gate → the rift stabilizes.

**Optional secret:** A vent's unused branch reveals a warm cavern with a collectible and environmental story detail.

**Hazards/enemies:** Vent bursts are telegraphed by pressure bubbles and glow changes. Enemies patrol outside the narrow routing spaces.

**Recovery/readability:** Baffles can be repositioned. Vent timing repeats predictably; no one-shot timing window. The gate visibly stabilizes one segment at a time.

**Runtime dependencies:** Existing current/phase/baffle systems plus the new acoustic surface signatures and short-lived echo traces — **Zone 3 implementation in progress; full verification pending**.

### Level 9 — Rift Below
**Role:** Master the Trench vocabulary and culminate in the Abyss boss.

**Objective:** Stabilize three rift anchors and confront the abyssal guardian.

**Spatial composition:**
- **Rift Rim:** A central vertical-looking but currently side-scrolling hub with three visible anchor routes.
- **Echo Anchor:** Use sonar and resonant crystals to locate and activate a hidden receiver.
- **Current Anchor:** Redirect vent currents through a crystal ring to hold the anchor steady.
- **Light Anchor:** Guide bioluminescent creatures through a dark channel to illuminate the anchor glyph.
- **Abyss Arena:** The guardian's shield is maintained by the three anchors. During boss phases, the player can destabilize one anchor to expose the boss.

**Puzzle chain:** activate the Echo Anchor → use the resonant crystal to relay sonar beneath the absorbing wall and reveal the hidden Current Anchor → stabilize the Current and Light Anchors → each sends a visible pulse to the rift rim → the guardian's shield drops → boss encounter begins. The existing sonar weak-point window remains the combat hook; puzzle-station boss phases are future work.

**Optional secret:** A concealed side pocket contains an ancient trench record and a collectible, revealed only by combining sonar with a distant light beacon.

**Hazards/enemies:** Strong silhouette language; threats are introduced against safe backgrounds before being placed in darkness. Boss attacks are clearly telegraphed with sound and light cues.

**Recovery/readability:** Anchor progress persists. Sonar reveals threats before contact. The boss can be retried without repeating the three anchor puzzles.

**Runtime dependencies:** Existing sonar/current and multi-anchor objective systems plus the resonant relay; boss station-driven vulnerability hooks remain future work — **Zone 3 implementation in progress; full verification pending**.

---

## Cross-world progression and mechanic reuse

- Coral Coast teaches the player that living things and currents can be influenced.
- Sunken Ruins adds physical object manipulation, light routing, sluices and pressure systems.
- Deep Sea Trench adds information gathering through sonar and combines it with earlier current/object concepts.
- Do not require the player to know a mechanic before it has been demonstrated safely.
- Reuse old mechanics in new combinations rather than adding a completely new interaction in every level.

## Recommended implementation order

1. Build a reusable puzzle-state/objective layer in the world runtime. Ordinary exits must be able to require explicit objective completion.
2. Implement the smallest complete set for **Flooded Archives (Level 5)**: movable stone, sluice state, current zones, pressure cradle, objective state, save/restore, renderer feedback.
3. Test that prototype end-to-end before expanding the same systems into other worlds.
4. Implement Coral Coast living interactions and the Sunken Ruins light/pressure systems.
5. Implement sonar and trench-specific systems last, reusing the shared objective and interaction infrastructure.
6. Replace fivefold mirrored expansion with individually authored region layouts for these puzzle-driven levels. Preserve total campaign length and existing progression/unlocks.


## Runtime status — first-three-world puzzle implementation

The shared implementation lives in `src/worlds/PuzzleSystem.js` and `src/worlds/puzzle-data.js`.

### Implemented in this branch
- **E** interaction for Player 1; **Numpad 0** for Player 2. Interactions are edge-triggered and work with the existing keyboard controller.
- **Q** sonar for Player 1; **Numpad .** for Player 2. Sonar reveals nearby hidden echo devices for a short duration.
- Persistent activate/toggle devices, four-way rotatable devices, step-position movable devices, ordered sequences, and puzzle progress.
- Puzzle state is serialized and validated with world saves. Old saves without puzzle data load with a fresh puzzle state.
- Ordinary exits stay sealed until all required puzzle conditions are satisfied. Bosses in puzzle worlds do not spawn until the world puzzle is complete; boss defeat is still required to finish boss levels.
- Current volumes apply directional acceleration to players and render visible flow arrows.
- Levels 4 and 6 use deterministic reflected light networks: live mirror orientation redirects rays, solid platform rectangles occlude them, and external receivers feed their lit state into puzzle completion.
- The Anemone Gardens glowfish school moves along its authored route as the player completes the anemone sequence.
- Objective title and mechanism progress are displayed during play.

### Deliberate limitations still requiring follow-up
- Movable weights support simple swim-pushing and current-driven movement between authored stops; full rigid-body/platform collision, inertia, stacking and general object physics remain future work.
- Current zones currently influence players, not puzzle objects or creatures. There is no full fluid/water-level simulation.
- Glowfish currently follow sequence progress on a scripted route; they are not yet freely steerable by a lure or independently simulated fish AI.
- Light networks use geometric ray-circle mirror/receiver intersections, vector reflection and platform-rectangle occlusion. Refraction, curved/transparent optical materials and general moving-object occlusion remain future work.
- Linked-object pressure plates detect the configured movable weight; generalized collision/weight sensing remains future work.
- Coral, anemone, shell, heart and anchor devices use the shared interactable state layer; richer growth/animation and creature ecology remain art/behaviour extensions.
- Boss arenas are puzzle-gated, but the boss vulnerability phases do not yet consume individual puzzle stations as separate combat mechanics.

These limitations are intentional and visible in the design. Do not describe the remaining systems as implemented until their physics, interaction, rendering, persistence and tests are added.

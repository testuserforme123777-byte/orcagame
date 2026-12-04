# Zone 4 — Kelp Forest: Creature Cooperation

**Campaign scope:** Levels 10–12 (Tangled Forest, Spore Gardens, Kelp Cathedral).

**Player promise:** The player befriends a small local creature and learns to give it simple, reliable instructions. The companion follows at a safe distance, can be told to wait, and can assist with one clearly marked nearby mechanism. The creature is a helper, not a second player or a source of timed pressure.

## Core mechanic

- **Follow:** the companion trails the commanding player, smoothing its movement and keeping a readable following distance.
- **Wait:** the companion holds its current safe position. Waiting is persistent until commanded again.
- **Assist:** the companion travels to the next authored, currently eligible task and activates its designated mechanism when within interaction range. It never activates arbitrary devices.
- **Recover:** if separated too far, trapped behind geometry, or left outside the authored safe area, the companion returns to a safe recovery point. Recovery must not reset puzzle progress.
- **Solo-first:** all required objectives remain solvable by the player alone. Companion assistance is an alternate route or convenience, not a mandatory gate.
- **Co-op:** companion commands are owned by the nearest/commanding player; a second player must not accidentally steal or overwrite the first player's companion order. If ownership is not available in the current actor contract, use the first player as the deterministic default and document the limitation.

## Shared runtime contract

Each authored companion has a unique ID, spawn position, bounded movement area, speed, follow distance, command radius, recovery position, and an explicit list of assist tasks. A task names one activate device and may include prerequisites. Runtime validates all references at level start. Companion positions and modes (follow, wait, assist) are included in puzzle snapshots and validated on restore. Legacy saves without companion data initialize companions at authored spawn points in follow mode.

Commands use the existing Interact action when the player is within the companion's command radius. A compact world-space prompt explains the next command. No new key binding is required. Commands are edge-triggered and the same interaction cannot both command a companion and operate a nearby puzzle device.

Movement is deterministic and bounded. Companions move at a capped speed, do not exert physics forces, do not push puzzle objects, and cannot complete a task through walls. A task can only change its explicitly named activate device from false to true after its prerequisites are satisfied. Invalid or blocked tasks remain pending; the companion returns to follow mode only when the authored task list is exhausted.

## Level rollout

### Level 10 — Tangled Forest
Introduce one gentle kelp sprite in a safe clearing. Teach follow and wait beside a visible side-root switch. The player can activate the switch themselves; commanding the sprite to assist is an alternate way to open the side route. Keep the existing seedling → kelp fan → side-root sequence and the main root gate.

### Level 11 — Spore Gardens
Use the companion to demonstrate assist across a longer but unobstructed route. The player may send it to the crosswind bell/switch after the teal spore bell is active, then recall it to follow. Preserve the existing three-bell order and glowfish progression. Add a safe basin as the recovery point.

### Level 12 — Kelp Cathedral
Capstone: use wait to hold the companion outside a current lane, then assist with one optional support mechanism while the player handles the tide valve, light deflector, three root pillars and seed-stone cradle. The Kelp Guardian remains gated by the existing required objective; companion assistance is never required to summon or defeat it.

## Acceptance tests

- Follow mode trails the player at the authored offset; wait mode holds position; assist mode reaches only an authored task and activates it once.
- Companion movement respects bounds, speed caps and recovery distance; it never teleports through obstacles during ordinary movement.
- A task with unmet prerequisites remains pending; a task cannot target a missing device, non-activate device or arbitrary object.
- Interaction near a companion issues a command and does not also activate a nearby device.
- Multiple actors do not issue duplicate commands in one tick; ownership is deterministic.
- Snapshot/restore preserves mode and position; legacy snapshots initialize companions safely.
- All existing Levels 10–12 puzzle objectives remain solvable without using the companion.
- Test deterministic co-op behavior, scene/level reset and companion recovery.

## Implementation status

Implementation in progress: bounded follow/wait/assist commands, authored task allowlists, recovery, command ownership and snapshot persistence are wired into the shared puzzle runtime, with focused tests added. Obstacle-aware navigation and species-specific behaviour remain future work. Do not mark complete until focused tests, the full test/check/build suite, browser playthroughs and co-op verification have been run.

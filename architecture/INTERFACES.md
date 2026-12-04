# Orca Adventure Shared Interface Contract

**Contract:** 1.0.0 · **Runtime state version:** 1 · **Portable save version:** 3

This contract describes the integrated game in `src/`. Source code is authoritative when an implementation detail changes; update this document alongside public contract changes.

## Runtime composition

- Browser application: HTML Canvas 2D, CSS and JavaScript ES modules.
- Composition root: `createGameRuntime()` in `src/main.js`.
- One shared `EventBus`, one mutable app-state snapshot from `createGameState()`, and one requestAnimationFrame loop.
- The campaign runtime is composed from the player, progression managers, save manager, audio manager, UI manager and `WorldSystem`.
- The reusable modules in `src/engine/` are not automatically the active campaign loop, camera or collision implementation.
- No subsystem should create a second application loop.

## Canonical campaign identifiers

The canonical configuration is `src/game-config.js`.

- Regular level IDs: integers **1–21**.
- World IDs, in campaign order: `coral-coast`, `sunken-ruins`, `deep-sea-trench`, `kelp-forest`, `arctic-ice-shelf`, `hadal-depths`, `nordic-realms`.
- Three regular levels belong to each world; each world has one guardian encounter.
- Guardian IDs: `coral-warden`, `ruin-colossus`, `abyss-emperor`, `kelp-guardian`, `ice-leviathan`, `hadal-sovereign`, `frost-jotunn`.
- Bonus campaign: seven echo stages, separate from regular level IDs and campaign badge rewards.
- Final stage ID: `final-convergence`; final boss ID: `primordial-convergence`.
- Difficulty IDs: `easy`, `hard`.
- Character IDs: `orca`, `raccoon`, `octopus`, `fox`. Fox is selectable in `GAME_CONFIG`; its final sprite artwork is still pending.
- Power-up IDs: `sea-berry`, `golden-krill`, `bubble-shell`, `double-shot`.

### Power-up composition

- Sea Berry and Golden Krill are mutually exclusive size/jump upgrade tiers; collecting one replaces the other.
- Bubble Shell is an independent one-hit protection effect and overlays the active upgrade, including Double Shot.
- Every power-up pickup refreshes protection to one hit. Double Shot fires two normal-damage projectiles with a slight vertical spread for each player shot.
- Consuming protection clears only the shield. Active Sea Berry, Golden Krill or Double Shot effects remain.
- `clearPowerUp()` and all-lives-lost recovery clear all effects. The manager's serialized state retains the `active` and `protectionHits` fields.

## Coordinate and simulation rules

- World coordinates use pixels, origin at the world top-left, positive X right and positive Y down.
- Physics values use pixels and seconds.
- The canonical physics tuning (including world dimensions and maximum sub-step) is in `GAME_CONFIG.physics`; do not duplicate numeric tuning in new systems.
- Camera offsets are render/world-view state, not a second source of player world coordinates.
- `main.js` bounds frame delta and divides simulation updates into sub-steps using `GAME_CONFIG.physics.maxStep`.

## Ownership

- `game-state.js` creates the shared application snapshot. Domain managers remain authoritative for their own serializable state; the composition root synchronizes UI-facing mirrors at integration boundaries.
- `event-bus.js` owns synchronous event dispatch. `on` returns an unsubscribe function; `off`, `once`, `emit`, `clear` and listener counting are supported.
- The player owns movement/animation state; progression managers own lives, score, checkpoints, power-ups and campaign progression.
- `WorldSystem` owns active-level lifecycle, collectibles, encounters and world serialization/restoration.
- `SaveManager` validates the complete portable save before applying it. Pass the same live manager instances used by the runtime; do not construct duplicate managers for save operations.
- UI and audio consume the runtime and shared events; they must not maintain competing campaign progression state.

## Event contract

Event names are dotted identifiers. Producers emit plain payload objects, not a redundant `{ type, ...payload }` envelope. Important shared events include:

`player.jump`, `player.shoot`, `player.damaged`, `player.protectionConsumed`, `player.recovered`, `enemy.defeated`, `powerup.collected`, `powerup.applied`, `powerup.consumed`, `powerup.cleared`, `bonusLife.collected`, `checkpoint.activated`, `score.changed`, `life.gained`, `life.lost`, `difficulty.changed`, `level.started`, `level.completed`, `boss.started`, `boss.damaged`, `boss.defeated`, `boss.unlocked`, `bonus.unlocked`, `bonus.level.completed`, `final-stage.unlocked`, `final-stage.completed`.

- `player.damaged` represents applied damage, not a blocked hit while invulnerable or a hit absorbed by protection.
- Progression consumes each actual damage occurrence once.
- Bonus Life uses `bonusLife.collected`, not `powerup.collected`.
- `level.started` identifies normal, bonus and final-stage starts so audio can select the appropriate track.
- Completion and unlock events must be idempotent where repeated frame/update paths could otherwise duplicate progression.

## Runtime construction

The composition root creates one shared set of instances in dependency order: state/input/event bus; player; checkpoint and power-up managers; life and score managers; progression manager; profile/audio/save services; world; then UI. Audio playback is unlocked from a user gesture. The root owns the sole animation loop and disposes listeners, systems and services together.

Public entry point:

```js
import { createGameRuntime } from './src/main.js';

const game = createGameRuntime({
  canvas,                 // optional Canvas element
  uiRoot,                 // optional UI mount element
  profile,                // optional name, color, characterType and badges
  audioEnabled: true,
  onStartLevel,
  onStartBonusLevel,
  onMainMenu,
  onInput,
  onRuntimeError // optional callback for an unrecoverable frame exception
});

game.startLevel(1);
game.start();
game.dispose();
```

The runtime also exposes `startBonusLevel(index)`, `startFinalLevel()`, `stop()`, `unlockAudio()`, `registerSystem(system)`, `resume()`, `runtimeError`, the shared managers/state/event bus and the input controller. If an update or render system throws, the runtime pauses simulation and audio, releases held controls and calls `onRuntimeError`; the animation loop keeps the DOM UI responsive. Call `resume()` after addressing the fault to resume audio and retry simulation.

## Save contract

- `GAME_CONFIG.stateVersion` is the in-memory runtime snapshot version (currently 1).
- `SAVE_VERSION` in `src/save/SaveManager.js` is the portable JSON format version (currently 3). These versions are distinct and must not be conflated.
- Save validation completes before mutation. Unknown save versions and inconsistent state are rejected.
- Runtime pause state is transient and is not included in portable saves.
- Active-world state is serialized through `WorldSystem.serializeState()` and restored through its validated, side-effect-free restore path.
- Do not silently migrate an unknown future save version. Update `docs/SAVE_API.md` whenever the save schema changes.

## Verification

Run from `src/`:

```sh
npm test
npm run check
npm run build
```

Automated success does not replace browser acceptance of movement, collisions, UI, audio, save/load, responsive layout and all campaign/bonus/final encounters.

import { GAME_CONFIG, BOSS_UNLOCKS } from './game-config.js';
import { createGameState } from './game-state.js';
import { EventBus } from './event-bus.js';
import { Orca } from './player/index.js';
import { PowerUpManager, LifeManager, ScoreManager, CheckpointManager, ProgressionManager } from './progression/index.js';
import { SaveManager } from './save/index.js';
import { AudioManager } from './audio/index.js';
import { createUIManager } from './ui/index.js';
import { WorldSystem } from './worlds/WorldSystem.js';
import { bindWorldEvents } from './ui/bindWorldEvents.js';
import { FixedStepper } from './engine/FixedStepper.js';
import { createCoopPlayer } from './player/CoopPlayer.js';
import { createInputController, resolveKey, codeForEvent, PREVENT_DEFAULT_CODES } from './input/controls.js';

const { totalLevels: TOTAL_LEVELS, bonusStages: BONUS_STAGES } = GAME_CONFIG.progression;
const FIXED_STEP = GAME_CONFIG.physics.maxStep;
const MAX_FRAME_TIME = 1 / 15; // slower than 15 fps runs in slow motion instead of jumping
const PALETTE_HEX = { classic: '#101820', midnight: '#142d50', teal: '#075b62', rose: '#553448', gold: '#56451b' };
const sanitizeBadges = list => [...new Set((list ?? []).filter(n => Number.isInteger(n) && n >= 1 && n <= TOTAL_LEVELS))];
/** Compose specialist systems around one state/event bus and one animation loop. */
export function createGameRuntime({ canvas = null, uiRoot = null, profile = {}, audioEnabled = true, onStartLevel = null, onStartBonusLevel = null, onMainMenu = null, onInput = null, onRuntimeError = null } = {}) {
  const state = createGameState();
  const input2 = createInputController();
  const input = createInputController({ linked: [input2] }); // releasing player 1's keys releases player 2's too
  let playerCount = 1;
  let coop = null; // player 2 (created the first time two-player mode is chosen)
  let world = null;
  let ui = null;
  const gameplayInfo = () => ({ level: world.levelLabel, world: world.level.world.name });
  const bus = new EventBus();
  const player = new Orca({ x: state.player.x, y: state.player.y, name: profile.name ?? state.player.name, color: profile.color ?? state.player.color, characterType: profile.characterType ?? state.player.characterType ?? 'orca', events: bus });
  const checkpoints = new CheckpointManager({ events: bus });
  const powerUps = new PowerUpManager({ player, events: bus });
  const lives = new LifeManager({ player, powerUps, checkpoints, events: bus, levelStart: { ...GAME_CONFIG.gameplay.levelStart } });
  const score = new ScoreManager({ lives, events: bus });
  const progression = new ProgressionManager({ events: bus, totalLevels: TOTAL_LEVELS, bonusStages: BONUS_STAGES, bossUnlocks: BOSS_UNLOCKS, orcalordRequiresAllHard: GAME_CONFIG.progression.orcalordRequiresAllHard });
  const badgeCollection = sanitizeBadges(profile.badges);
  const playerProfile = Object.defineProperties({}, {
    name: { enumerable: true, get: () => player.name, set: value => player.customize({ name: value }) },
    colour: { enumerable: true, get: () => PALETTE_HEX[player.color] ?? PALETTE_HEX.classic, set: value => { const match = Object.entries(PALETTE_HEX).find(([, hex]) => hex.toLowerCase() === String(value).toLowerCase()); player.customize({ color: match?.[0] ?? 'classic' }); } },
    characterType: { enumerable: true, get: () => player.characterType, set: value => player.customize({ characterType: value }) },
    cheatUnlocked: { enumerable: true, get: () => Boolean(state.progression.cheatUnlocked), set: value => { state.progression.cheatUnlocked = Boolean(value); } },
    badges: { enumerable: true, get: () => badgeCollection, set: value => { badgeCollection.splice(0, badgeCollection.length, ...new Set((value ?? []).filter(n => Number.isInteger(n) && n >= 1 && n <= TOTAL_LEVELS))); } }
  });
  const audio = audioEnabled ? new AudioManager({ musicEnabled: state.settings.musicEnabled, soundEnabled: state.settings.soundEnabled }) : null;
  if (audio) {
    bus.on('player.jump', () => audio.playSound('jump'));
    bus.on('player.shoot', () => audio.playSound('shoot'));
    bus.on('enemy.defeated', () => audio.playSound('enemyDefeat'));
    bus.on('powerup.collected', () => audio.playSound('powerUp'));
    bus.on('bonusLife.collected', () => audio.playSound('bonusLife'));
    bus.on('player.damaged', () => audio.playSound('playerDamage'));
    bus.on('checkpoint.activated', () => audio.playSound('checkpoint'));
    bus.on('level.started', ({bonus,bonusIndex,finalStage}) => {
      audio.resumeAudio?.()?.catch?.(() => {});
      return finalStage ? audio.playConvergenceMusic() : bonus ? audio.playBonusMusic(bonusIndex) : audio.playMusic();
    });
    bus.on('boss.started', ({ bossId }) => audio.playBossMusic(bossId));
    bus.on('boss.damaged', () => audio.playSound('bossDamage'));
    bus.on('boss.defeated', () => { audio.playSound('bossDefeat'); });
    bus.on('level.completed', () => { audio.playMusic(); audio.playSound('levelComplete'); audio.playVictoryFanfare(); });
  }
  const saves = new SaveManager({ player, progression, lives, score, powerUps, checkpoints, profile: playerProfile,
    totalLevels: TOTAL_LEVELS, bonusStages: BONUS_STAGES, characterTypes: GAME_CONFIG.playableCharacters.map(c => c.id),
    getGameplayState: () => ({ elapsedSeconds: state.gameplay.elapsedSeconds, cameraX: state.gameplay.cameraX, paused: state.gameplay.paused, player: { x: player.x, y: player.y, vx: player.vx, vy: player.vy, grounded: player.grounded, facing: player.facing < 0 ? 'left' : 'right', animationState: player.animationState, characterType: player.characterType }, world: world?.serializeState?.() ?? null }),
    validateGameplayState: snapshot => world?.validateSnapshot?.(snapshot),
    setGameplayState: snapshot => {
      input.releaseAll();
      world.restore(snapshot.world ?? null);
      state.gameplay.elapsedSeconds = snapshot.elapsedSeconds ?? 0;
      state.gameplay.cameraX = snapshot.cameraX ?? 0;
      state.gameplay.paused = snapshot.paused ?? false;
      if (snapshot.player) {
        for (const key of ['x','y','vx','vy','grounded','animationState','characterType']) if (snapshot.player[key] !== undefined) player[key] = snapshot.player[key];
        if (snapshot.player.facing) player.facing = snapshot.player.facing === 'left' ? -1 : 1;
        if (snapshot.player.characterType && player.animation) player.animation.characterType = snapshot.player.characterType;
      }
      if (world.level) {
        player.x = Math.max(0, Math.min(world.level.width - player.width, player.x));
        player.y = Math.min(player.y, GAME_CONFIG.physics.groundY - player.height);
        player.physics.resetTransientState?.();
        player.shootWasDown = false;
        world.alignCoop(); // player 2 is not saved: stand them beside the restored player
        ui?.showGameplay?.(gameplayInfo());
        ui?.updateHUD?.({ ...gameplayInfo(), difficulty: progression.difficulty });
      } else {
        ui?.showMainMenu?.();
      }
    }
  });
  bus.on('score.changed', ({ score: value }) => { state.player.score = value; });
  bus.on('life.gained', ({ lives: value }) => { state.player.lives = value; });
  bus.on('life.lost', ({ lives: value }) => { state.player.lives = value; });
  bus.on('player.recovered', ({ lives: value, deathCount } = {}) => { if (typeof value !== 'number') return; state.player.lives = value; state.player.deathCount = deathCount; });
  bus.on('checkpoint.activated', checkpoint => { state.checkpoint = checkpoint; });
  bus.on('difficulty.changed', ({ difficulty }) => { state.progression.difficulty = difficulty; });
  bus.on('level.completed', result => { state.progression.currentLevel = Math.min(GAME_CONFIG.progression.totalLevels, result.level + 1); });
  let raf = null, previous = null, running = false, runtimeFault = false, lastRuntimeError = null;
  // One fixed-step simulation clock: identical physics at 30, 60 or 144 fps.
  const stepper = new FixedStepper({ step: FIXED_STEP, maxFrameTime: MAX_FRAME_TIME, maxSubSteps: 5 });
  const systems = [];
  const handleUIInput = action => {
    if (action?.type === 'control') input.setControl(action.control, action.pressed);
    if (action?.type === 'resume' || action?.type === 'recover') {
      resumeRuntime();
      if (world.level) ui?.showGameplay?.(gameplayInfo());
    }
    onInput?.(action);
  };
  const runtime = { get runtimeError() { return lastRuntimeError; }, resume: resumeRuntime, get profile() { return playerProfile; }, get player() { return player; }, get state() { return state; }, get progression() { return progression; }, get score() { return score; }, get lives() { return lives; }, get powerUps() { return powerUps; }, get saves() { return saves; }, get audio() { return audio; }, get world() { return world; }, get playerCount() { return playerCount; }, get player2() { return coop?.player ?? null; }, setPlayerCount: count => setPlayerCount(count) };
  world = new WorldSystem({ canvas, player, state, events: bus, progression, score, lives, powerUps, checkpoints, profile: playerProfile });
  /** One player (default) or local two-player co-op on a shared keyboard. */
  const setPlayerCount = count => {
    const wanted = count === 2 ? 2 : 1;
    if (wanted === playerCount) return playerCount;
    if (wanted === 2) coop ??= createCoopPlayer({ events: bus, first: player });
    playerCount = wanted;
    input.releaseAll();
    world.setCoop(wanted === 2 ? { player: coop.player, input: input2, powerUps: coop.powerUps } : null);
    bus.emit('players.changed', { count: playerCount });
    return playerCount;
  };
  const startLevel = level => { input.releaseAll(); const result = world.startLevel(level); onStartLevel?.(level); return result; };
  const startBonusLevel=index=>{input.releaseAll();const result=world.startBonusLevel(index);onStartBonusLevel?.(index);return result;};
  const startFinalLevel=()=>{input.releaseAll();return world.startFinalLevel();};
  const returnToMenu = () => { world.stop(); onMainMenu?.(); };
  ui = uiRoot ? createUIManager({ root: uiRoot, runtime, onStartLevel: startLevel, onStartBonusLevel:startBonusLevel, onStartFinalLevel:startFinalLevel, onMainMenu: returnToMenu, onInput: handleUIInput }) : null;
  const unbindUi = bindWorldEvents(bus, ui);
  ui?.showMainMenu();
    const keyTarget = typeof document !== 'undefined' ? document : (typeof window !== 'undefined' ? window : null);
  const blurTarget = typeof window !== 'undefined' ? window : keyTarget;
  const isInteractiveTarget = target => Boolean(target?.closest?.('input,textarea,select,[contenteditable="true"]'));
  const onKeyDown = event => {
    if (event.code === 'Escape' && ui && world.level) {
      event.preventDefault();
      if (state.gameplay.paused) {
        resumeRuntime();
        audio?.resumeAudio?.();
        ui.showGameplay(gameplayInfo());
      } else ui.showPauseMenu();
      return;
    }
    if (!world.level || world.completed || state.gameplay.paused) return;
    if (isInteractiveTarget(event.target)) return;
    const code = codeForEvent(event);
    const presses = resolveKey(code, playerCount);
    if (!presses.length) return;
    for (const { slot, action } of presses) (slot === 0 ? input : input2).setControl(action, true);
    if (PREVENT_DEFAULT_CODES.has(code)) event.preventDefault();
  };
  const onKeyUp = event => {
    // Release under both layouts so a key held while the player count changes can never stick.
    const code = codeForEvent(event);
    for (const { slot, action } of [...resolveKey(code, 1), ...resolveKey(code, 2)]) (slot === 0 ? input : input2).setControl(action, false);
  };
  const onBlur = () => input.releaseAll();
  const onVisibilityChange = () => {
    if (typeof document !== 'undefined' && document.hidden) {
      input.releaseAll();
      if (world.level && !state.gameplay.paused) ui?.showPauseMenu?.();
      audio?.pauseAudio?.();
    } else if (!world.level) {
      audio?.resumeAudio?.()?.catch?.(() => {});
    }
  };
  keyTarget?.addEventListener('keydown', onKeyDown, { capture: true });
  keyTarget?.addEventListener('keyup', onKeyUp, { capture: true });
  blurTarget?.addEventListener('blur', onBlur);
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', onVisibilityChange);
  systems.push(world);
  function resumeRuntime() {
    runtimeFault = false;
    lastRuntimeError = null;
    state.gameplay.paused = false;
    previous = null;
    stepper.reset();
    audio?.resumeAudio?.()?.catch?.(() => {});
    return true;
  }
  function frame(timestamp) {
    if (!running) return;
    try {
      const frameDt = previous === null ? 0 : (timestamp - previous) / 1000;
      previous = timestamp;
      // A failed system is isolated: pause simulation and leave the DOM UI responsive.
      if (!runtimeFault) {
        if (!state.gameplay.paused) {
          stepper.advance(frameDt, stepDt => {
            for (const system of systems) system.update?.(stepDt, state, bus, input);
          }, () => !state.gameplay.paused);
        } else stepper.reset();
        if (canvas) {
          const ctx = canvas.getContext('2d');
          ctx.clearRect(0, 0, canvas.width, canvas.height);
          for (const system of systems) system.render?.(ctx, state, bus, input);
          if (!systems.some(s => s.render)) player.render(ctx, state.gameplay.cameraX);
        }
      }
    } catch (error) {
      runtimeFault = true;
      lastRuntimeError = error;
      state.gameplay.paused = true;
      input.releaseAll();
      stepper.reset();
      audio?.pauseAudio?.()?.catch?.(() => {});
      try {
        if (typeof onRuntimeError === 'function') onRuntimeError(error);
        else console.error('[Orca Adventure] Runtime paused after a frame error:', error);
      } catch (reportError) {
        console.error('[Orca Adventure] Runtime error reporter failed:', reportError);
      }
    }
    if (running) raf = requestAnimationFrame(frame);
  }
  return {
    config: GAME_CONFIG, state, events: bus, player, profile: playerProfile, checkpoints, powerUps, lives, score, progression, saves, audio, ui, input, world,
    startLevel,
    startBonusLevel, startFinalLevel,
    get playerCount() { return playerCount; }, get player2() { return coop?.player ?? null; }, setPlayerCount, input2,
    registerSystem(system) { if (!system || typeof system !== 'object') throw new TypeError('System must be an object'); systems.push(system); return () => { const i = systems.indexOf(system); if (i >= 0) systems.splice(i,1); }; },
    start() { if (running || typeof requestAnimationFrame !== 'function') return false; running = true; previous = null; stepper.reset(); raf = requestAnimationFrame(frame); return true; },
    stop() { running = false; if (raf !== null && typeof cancelAnimationFrame === 'function') cancelAnimationFrame(raf); raf = null; previous = null; input.releaseAll(); },
    async unlockAudio() { return audio?.unlockAudio(); },
    dispose() { this.stop(); keyTarget?.removeEventListener('keydown', onKeyDown, { capture: true }); keyTarget?.removeEventListener('keyup', onKeyUp, { capture: true }); blurTarget?.removeEventListener('blur', onBlur); if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', onVisibilityChange); unbindUi(); world.dispose(); coop?.dispose(); ui?.dispose?.(); audio?.dispose?.(); bus.clear(); }
  };
}

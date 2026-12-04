import test from 'node:test';
import assert from 'node:assert/strict';
import { PuzzleSystem } from '../../src/worlds/PuzzleSystem.js';
import { LightBeamSystem } from '../../src/worlds/LightBeamSystem.js';
import { PUZZLE_LEVELS } from '../../src/worlds/puzzle-data.js';
import { createLevel, createBonusLevel, createFinalLevel } from '../../src/worlds/levels.js';

function harness(config) {
  const events = [];
  const puzzles = new PuzzleSystem({ emit: (name, payload) => events.push({ name, payload }) });
  puzzles.start(config);
  const controls = { interact: false, sonar: false, isDown(action) { return this[action] === true; } };
  const player = { x: 0, y: 0, vx: 0, vy: 0, width: 30, height: 24 };
  const actor = { index: 0, player, input: controls };
  const lightBeams = new LightBeamSystem();
  lightBeams.configure(config?.lightNetwork ?? null, []);
  const tick = () => {
    puzzles.update(1 / 60, [actor]);
    const result = lightBeams.update(puzzles.states);
    for (const receiver of result.receivers) puzzles.setExternalState(receiver.id, receiver.active);
  };
  return { puzzles, events, controls, player, actor, lightBeams, tick };
}

test('activating a nearby device completes a puzzle-gated objective', () => {
  const h = harness({
    id: 'reef-test',
    devices: [{ id: 'bud', type: 'activate', x: 45, y: 12, label: 'Bud' }],
    required: [{ deviceId: 'bud', value: true }]
  });
  h.tick();
  h.controls.interact = true;
  h.tick();
  assert.equal(h.puzzles.isComplete(), true);
  assert.equal(h.puzzles.getProgress().solved, 1);
  assert.ok(h.events.some(event => event.name === 'puzzle.completed'));
});

test('external puzzle receivers are non-interactable and gate completion from traced state', () => {
  const config = {
    id: 'beam-receiver-test',
    devices: [
      { id: 'mirror', type: 'rotate', x: 45, y: 12, label: 'Mirror' },
      { id: 'receiver', type: 'receiver', x: 45, y: 12, label: 'Receiver', external: true }
    ],
    required: [{ deviceId: 'receiver', value: true }]
  };
  const h = harness(config);
  h.tick();
  h.controls.interact = true; h.tick();
  assert.equal(h.puzzles.states.get('receiver'), false, 'players cannot manually activate an external receiver');
  assert.equal(h.puzzles.isComplete(), false);
  assert.equal(h.puzzles.setExternalState('receiver', true), true);
  assert.equal(h.puzzles.isComplete(), true);
  const saved = h.puzzles.serialize();
  const restored = new PuzzleSystem();
  restored.start(config);
  assert.equal(restored.restore(saved), true);
  assert.equal(restored.states.get('receiver'), true);
});

test('legacy puzzle snapshots may omit newly introduced external light receivers', () => {
  const config = {
    id: 'legacy-beam-save',
    devices: [
      { id: 'mirror', type: 'rotate', x: 45, y: 12, label: 'Mirror', target: 1 },
      { id: 'receiver', type: 'receiver', x: 145, y: 12, label: 'Receiver', external: true }
    ],
    required: [{ deviceId: 'mirror', value: 1 }, { deviceId: 'receiver', value: true }]
  };
  const oldSnapshot = {
    id: config.id,
    states: { mirror: 1 },
    objects: {},
    phases: {},
    plateHoldTimes: {},
    sequenceProgress: 0,
    completed: true
  };
  const restored = new PuzzleSystem();
  restored.start(config);
  assert.equal(restored.restore(oldSnapshot), true);
  assert.equal(restored.states.get('receiver'), false, 'new external state starts safely dark');
  restored.setExternalState('receiver', true);
  assert.equal(restored.isComplete(), true, 'the restored mirror alignment can relight the receiver');
});

test('toggle and movable devices cycle predictably and survive save/restore', () => {
  const config = {
    id: 'archive-test',
    devices: [
      { id: 'valve', type: 'toggle', x: 40, y: 12, label: 'Valve' },
      { id: 'weight', type: 'move', x: 220, y: 12, label: 'Weight', positions: 3 }
    ],
    required: [{ deviceId: 'valve', value: true }, { deviceId: 'weight', value: 2 }]
  };
  const h = harness(config);
  h.tick();
  h.controls.interact = true; h.tick(); h.controls.interact = false; h.tick();
  // Move the test player close to the weight after the valve has been toggled.
  h.player.x = 205; h.player.y = 0;
  h.controls.interact = true; h.tick(); h.controls.interact = false; h.tick();
  h.controls.interact = true; h.tick();
  assert.equal(h.puzzles.isComplete(), true);
  const saved = h.puzzles.serialize();
  const restored = new PuzzleSystem();
  restored.start(config);
  assert.equal(restored.restore(saved), true);
  assert.equal(restored.isComplete(), true);
});

test('sequence puzzles reset on an incorrect interaction and unlock dependent devices', () => {
  const h = harness({
    id: 'sequence-test',
    sequence: ['a', 'b'],
    devices: [
      { id: 'a', type: 'activate', x: 45, y: 12, label: 'A' },
      { id: 'b', type: 'activate', x: 145, y: 12, label: 'B' },
      { id: 'finish', type: 'activate', x: 245, y: 12, label: 'Finish', requiresSequence: true }
    ],
    required: ['a', 'b', 'finish'].map(deviceId => ({ deviceId, value: true }))
  });
  h.tick();
  h.controls.interact = true; h.tick(); // A
  h.controls.interact = false; h.tick();
  h.controls.interact = true; h.tick(); // A again: wrong next step, reset
  assert.equal(h.puzzles.serialize().sequenceProgress, 0);
  h.controls.interact = false; h.tick();
  h.controls.interact = true; h.tick(); // A
  h.controls.interact = false; h.tick();
  h.player.x = 130;
  h.controls.interact = true; h.tick(); // B
  assert.equal(h.puzzles.serialize().sequenceProgress, 2);
});

test('sonar reveals hidden devices only within pulse range', () => {
  const h = harness({
    id: 'sonar-test',
    sonarRange: 100,
    devices: [{ id: 'hidden', type: 'activate', x: 70, y: 12, label: 'Echo', hidden: true }],
    required: [{ deviceId: 'hidden', value: true }]
  });
  h.tick();
  h.controls.sonar = true; h.tick();
  assert.equal(h.puzzles.devices[0].revealMs > 0, true);
  h.controls.sonar = false; h.tick();
  h.controls.interact = true; h.tick();
  assert.equal(h.puzzles.isComplete(), true);
});


test('pushable weights respond to player movement and update their target state', () => {
  const h = harness({
    id: 'push-test',
    devices: [{
      id: 'weight', type: 'move', x: 45, y: 12, label: 'Weight', positions: 2, pushable: true,
      stops: [{ x: 45, y: 12 }, { x: 100, y: 12 }],
      bounds: { minX: 30, maxX: 110, minY: 0, maxY: 30 }
    }],
    required: [{ deviceId: 'weight', value: 1 }]
  });
  h.player.vx = 180;
  const before = h.puzzles.objectPositions.get('weight').x;
  h.tick();
  assert.ok(h.puzzles.objectPositions.get('weight').x > before);
  const saved = h.puzzles.serialize();
  assert.equal(saved.objects.weight.x, h.puzzles.objectPositions.get('weight').x);
  const restored = new PuzzleSystem();
  restored.start({ id: 'push-test', devices: [{ id: 'weight', type: 'move', x: 45, y: 12, label: 'Weight', positions: 2, pushable: true, stops: [{ x: 45, y: 12 }, { x: 100, y: 12 }], bounds: { minX: 30, maxX: 110, minY: 0, maxY: 30 } }], required: [{ deviceId: 'weight', value: 1 }] });
  assert.equal(restored.restore(saved), true);
  assert.equal(restored.objectPositions.get('weight').x, saved.objects.weight.x);
});

test('linked-object pressure plates activate only when their puzzle weight reaches them', () => {
  const h = harness({
    id: 'plate-test',
    devices: [
      { id: 'weight', type: 'move', x: 45, y: 12, label: 'Weight', positions: 2, pushable: true, stops: [{ x: 45, y: 12 }, { x: 100, y: 12 }], bounds: { minX: 30, maxX: 110, minY: 0, maxY: 30 } },
      { id: 'plate', type: 'plate', x: 100, y: 12, label: 'Plate', w: 60, h: 40, linkedObject: 'weight' }
    ],
    required: [{ deviceId: 'plate', value: true }]
  });
  h.puzzles.objectPositions.set('weight', { x: 100, y: 12 });
  h.tick();
  assert.equal(h.puzzles.states.get('plate'), true);
  assert.equal(h.puzzles.isComplete(), true);
});

test('pressure plates can require both co-op players and preserve occupancy rules', () => {
  const h = harness({
    id: 'co-op-plate-test',
    devices: [
      { id: 'team-plate', type: 'plate', x: 100, y: 12, w: 110, h: 48, acceptPlayer: true, acceptPushable: false, requiredCount: 2 }
    ],
    required: [{ deviceId: 'team-plate', value: true }]
  });
  h.player.x = 82;
  h.player.y = 0;
  h.tick();
  assert.equal(h.puzzles.states.get('team-plate'), false);
  assert.deepEqual(h.puzzles.plateOccupancy.get('team-plate'), { count: 1, required: 2, elapsedMs: 0, holdMs: 0 });

  const partner = { x: 92, y: 0, width: 30, height: 24 };
  const partnerActor = { index: 1, player: partner, input: { isDown: () => false } };
  h.puzzles.update(1 / 60, [h.actor, partnerActor]);
  assert.equal(h.puzzles.states.get('team-plate'), true);
  assert.deepEqual(h.puzzles.plateOccupancy.get('team-plate'), { count: 2, required: 2, elapsedMs: 0, holdMs: 0 });

  const saved = h.puzzles.serialize();
  const restored = new PuzzleSystem();
  restored.start({
    id: 'co-op-plate-test',
    devices: [
      { id: 'team-plate', type: 'plate', x: 100, y: 12, w: 110, h: 48, acceptPlayer: true, acceptPushable: false, requiredCount: 2 }
    ],
    required: [{ deviceId: 'team-plate', value: true }]
  });
  assert.equal(restored.restore(saved), true);
  restored.update(1 / 60, [h.actor, partnerActor]);
  assert.equal(restored.isComplete(), true);
  restored.update(1 / 60, [h.actor]);
  assert.equal(restored.states.get('team-plate'), false, 'a dual-player plate releases when one player leaves');
});

test('pressure plate dwell time must elapse continuously and survives save/restore', () => {
  const config = {
    id: 'dwell-plate-test',
    devices: [
      { id: 'team-plate', type: 'plate', x: 100, y: 12, w: 110, h: 48, acceptPlayer: true, acceptPushable: false, requiredCount: 2, holdMs: 500 }
    ],
    required: [{ deviceId: 'team-plate', value: true }]
  };
  const h = harness(config);
  h.player.x = 82;
  h.player.y = 0;
  const partner = { x: 92, y: 0, width: 30, height: 24 };
  const partnerActor = { index: 1, player: partner, input: { isDown: () => false } };

  h.puzzles.update(0.25, [h.actor, partnerActor]);
  assert.equal(h.puzzles.states.get('team-plate'), false);
  assert.equal(h.puzzles.plateHoldTimes.get('team-plate'), 250);

  const saved = h.puzzles.serialize();
  const restored = new PuzzleSystem();
  restored.start(config);
  assert.equal(restored.restore(saved), true);
  assert.equal(restored.plateHoldTimes.get('team-plate'), 250);
  restored.update(0.25, [h.actor, partnerActor]);
  assert.equal(restored.states.get('team-plate'), true);
  assert.equal(restored.isComplete(), true);

  restored.update(1 / 60, [h.actor]);
  assert.equal(restored.plateHoldTimes.get('team-plate'), 0);
  assert.equal(restored.states.get('team-plate'), false, 'leaving the plate resets its dwell timer');
});

test('saved pressure plate dwell timers reject impossible activation states', () => {
  const config = {
    id: 'dwell-validation-test',
    devices: [{ id: 'plate', type: 'plate', x: 0, y: 0, holdMs: 800 }],
    required: [{ deviceId: 'plate', value: true }]
  };
  const h = harness(config);
  const snapshot = h.puzzles.serialize();
  snapshot.states.plate = true;
  snapshot.completed = true;
  snapshot.plateHoldTimes.plate = 300;
  assert.throws(() => h.puzzles.validateSnapshot(snapshot), /dwell timer/);
});

test('multi-object pressure plates filter tags and count distinct linked weights', () => {
  const h = harness({
    id: 'multi-weight-plate-test',
    devices: [
      { id: 'ice-weight', type: 'move', x: 100, y: 12, pushable: true, tags: ['ice'], w: 36, h: 28, stops: [{ x: 100, y: 12 }, { x: 160, y: 12 }] },
      { id: 'stone-weight', type: 'move', x: 100, y: 12, pushable: true, tags: ['stone'], w: 36, h: 28, stops: [{ x: 100, y: 12 }, { x: 160, y: 12 }] },
      { id: 'weight-cradle', type: 'plate', x: 100, y: 12, w: 100, h: 50, linkedObjects: ['ice-weight', 'stone-weight'], acceptedTags: ['ice'], requiredCount: 2 }
    ],
    required: [{ deviceId: 'weight-cradle', value: true }]
  });
  h.puzzles.objectPositions.set('ice-weight', { x: 100, y: 12 });
  h.puzzles.objectPositions.set('stone-weight', { x: 100, y: 12 });
  h.tick();
  assert.equal(h.puzzles.plateOccupancy.get('weight-cradle').count, 1, 'non-matching material is ignored');
  assert.equal(h.puzzles.states.get('weight-cradle'), false);

  h.puzzles.objectPositions.set('stone-weight', { x: 100, y: 12 });
  h.puzzles.devices.find(item => item.id === 'stone-weight').tags = ['ice'];
  h.tick();
  assert.equal(h.puzzles.plateOccupancy.get('weight-cradle').count, 2);
  assert.equal(h.puzzles.states.get('weight-cradle'), true);
});

test('pressure plate definitions reject unknown linked objects and invalid thresholds', () => {
  assert.throws(() => new PuzzleSystem().start({
    id: 'invalid-plate',
    devices: [{ id: 'plate', type: 'plate', x: 0, y: 0, linkedObject: 'missing' }]
  }), /Invalid pressure plate/);
  assert.throws(() => new PuzzleSystem().start({
    id: 'invalid-threshold',
    devices: [{ id: 'plate', type: 'plate', x: 0, y: 0, requiredCount: 0 }]
  }), /Invalid pressure plate/);
  assert.throws(() => new PuzzleSystem().start({
    id: 'invalid-links',
    devices: [{ id: 'plate', type: 'plate', x: 0, y: 0, linkedObjects: 'not-an-array' }]
  }), /Invalid pressure plate/);
});

test('active current volumes influence swimming physics', () => {
  const h = harness({
    id: 'current-test',
    devices: [{ id: 'sluice', type: 'toggle', x: 900, y: 900, label: 'Sluice' }],
    currents: [{ x: 0, y: 0, w: 120, h: 100, vx: 180, vy: -30 }],
    required: [{ deviceId: 'sluice', value: true }]
  });
  h.tick();
  assert.ok(h.player.vx > 0);
  assert.ok(h.player.vy < 0);
});

test('current fields can carry pushable puzzle objects', () => {
  const h = harness({
    id: 'object-current-test',
    devices: [{
      id: 'weight', type: 'move', x: 45, y: 12, label: 'Weight', positions: 2, pushable: true,
      stops: [{ x: 45, y: 12 }, { x: 100, y: 12 }],
      bounds: { minX: 30, maxX: 110, minY: 0, maxY: 30 }
    }],
    currents: [{ x: 0, y: 0, w: 120, h: 100, vx: 120, vy: 0 }],
    required: [{ deviceId: 'weight', value: 1 }]
  });
  const before = h.puzzles.objectPositions.get('weight').x;
  h.tick();
  assert.ok(h.puzzles.objectPositions.get('weight').x > before);
});

test('glowfish school advances along its route as the sequence progresses', () => {
  const h = harness({
    id: 'school-test',
    sequence: ['a', 'b'],
    devices: [
      { id: 'a', type: 'activate', x: 45, y: 12, label: 'A' },
      { id: 'b', type: 'activate', x: 145, y: 12, label: 'B' }
    ],
    schools: [{ id: 'school', x: 0, y: 0, route: [{ x: 60, y: 20 }, { x: 160, y: 20 }, { x: 260, y: 20 }], speed: 100 }],
    required: [{ deviceId: 'a', value: true }, { deviceId: 'b', value: true }]
  });
  h.tick();
  const startX = h.puzzles.schools[0].x;
  h.controls.interact = true; h.tick();
  h.controls.interact = false; h.tick();
  h.controls.interact = true; h.player.x = 130; h.tick();
  assert.ok(h.puzzles.schools[0].x > startX);
});

test('saved puzzle state rejects mismatched or inconsistent data', () => {
  const h = harness({
    id: 'validation-test',
    devices: [{ id: 'switch', type: 'toggle', x: 45, y: 12, label: 'Switch' }],
    required: [{ deviceId: 'switch', value: true }]
  });
  const invalid = { id: 'validation-test', states: { switch: false }, objects: {}, sequenceProgress: 0, completed: true };
  assert.throws(() => h.puzzles.validateSnapshot(invalid), /inconsistent/);
});


test('sonar exposes an early-world boss weak point only after its puzzle is solved', () => {
  const h = harness({
    id: 'boss-window-test',
    bossWeakness: { label: 'Test core', windowMs: 900 },
    devices: [{ id: 'heart', type: 'activate', x: 45, y: 12, label: 'Heart' }],
    required: [{ deviceId: 'heart', value: true }]
  });
  h.tick();
  assert.equal(h.puzzles.isBossVulnerable(), false);
  h.controls.interact = true; h.tick();
  assert.equal(h.puzzles.isComplete(), true);
  h.controls.interact = false; h.tick();
  h.controls.sonar = true; h.tick();
  assert.equal(h.puzzles.isBossVulnerable(), true);
  assert.ok(h.events.some(event => event.name === 'boss.weakpointExposed'));
  h.controls.sonar = false; h.tick();
  for (let i = 0; i < 60; i++) h.tick();
  assert.equal(h.puzzles.isBossVulnerable(), false);
});


function pushObjectToStop(h, deviceId, frames = 300) {
  for (let frame = 0; frame < frames; frame += 1) {
    const position = h.puzzles.objectPositions.get(deviceId);
    h.player.x = position.x - 20;
    h.player.y = position.y - 12;
    h.player.vx = 180;
    h.player.vy = 0;
    h.tick();
  }
  h.player.vx = 0;
  h.player.vy = 0;
  h.tick();
}

function interactAt(h, x, y) {
  h.player.x = x - h.player.width / 2;
  h.player.y = y - h.player.height / 2;
  h.controls.interact = true;
  h.tick();
  h.controls.interact = false;
  h.tick();
}

test('Living Reef opens a physically sealed upper grotto after awakening the bubble gate', () => {
  const level = createLevel(1);
  const h = harness(level.puzzle);

  assert.equal(level.puzzle.gates.length, 1);
  assert.deepEqual(level.puzzle.gates[0].when, { deviceId: 'bubble-vent', value: true });
  assert.ok(level.platforms.some(platform => platform.id === 'bubble-perch'));
  assert.ok(level.platforms.some(platform => platform.id === 'upper-reef-crown'));
  assert.ok(level.collectibles.some(item => item.type === 'powerup' && item.powerUp === 'golden-krill' && item.x === 1660 && item.y === 250),
    'the sealed upper grotto contains a reward on its crown ledge');

  interactAt(h, 850, 430);
  assert.equal(h.puzzles.states.get('bubble-vent'), false, 'the gate switch waits for the first bloom');
  interactAt(h, 620, 385);
  assert.equal(h.puzzles.states.get('outer-bud'), true);
  interactAt(h, 850, 430);
  assert.equal(h.puzzles.states.get('bubble-vent'), true, 'the bubble mechanism opens the passage');
  assert.equal(level.puzzle.gates[0].when.deviceId, 'bubble-vent');
  assert.equal(level.puzzle.currents.some(current => current.when?.deviceId === 'bubble-vent'), false,
    'the switch changes world access rather than adding a redundant upward push');

  for (const [x, y] of [[1510, 260], [2130, 395], [3020, 255], [3900, 375]]) interactAt(h, x, y);
  assert.equal(h.puzzles.isComplete(), true);
});

test('Anemone Gardens uses the pearl shell as a pressure-plate key and opens a crossing current', () => {
  const h = harness(createLevel(2).puzzle);
  interactAt(h, 700, 390);
  interactAt(h, 2100, 255);
  assert.equal(h.puzzles.sequenceProgress, 2);

  pushObjectToStop(h, 'garden-shell-weight', 220);
  assert.equal(h.puzzles.states.get('garden-shell-weight'), 2);
  assert.equal(h.puzzles.states.get('shell-plate'), true, 'the shell activates its linked pressure plate');
  assert.equal(h.puzzles.schools[0].route.length, 5);
  assert.deepEqual(h.puzzles.schools[0].routeDevices, [
    'blue-anemone', 'crosscurrent-anemone', 'shell-plate', 'hollow-anemone', 'garden-lantern'
  ]);

  h.player.x = 3150;
  h.player.y = 410;
  h.player.vx = 0;
  h.player.vy = 0;
  h.tick();
  assert.ok(h.player.vx > 0 && h.player.vy < 0, 'the open current carries the player across the sharp-shell gap');

  interactAt(h, 3300, 390);
  interactAt(h, 4100, 270);
  assert.equal(h.puzzles.isComplete(), true);
});

test('Heart of the Reef teaches sonar discovery before the hidden echo shell unlocks the final heart', () => {
  const h = harness(createLevel(3).puzzle);
  interactAt(h, 820, 260);
  interactAt(h, 2250, 390);

  interactAt(h, 3650, 265);
  assert.equal(h.puzzles.states.get('root-heart'), false, 'the root heart is locked before the echo shell is restored');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && /echo shell/i.test(event.payload.message)));

  h.player.x = 3200 - h.player.width / 2;
  h.player.y = 340 - h.player.height / 2;
  h.controls.sonar = true;
  h.tick();
  h.controls.sonar = false;
  h.tick();
  const echoShell = h.puzzles.devices.find(item => item.id === 'deep-echo-shell');
  assert.ok(echoShell.revealMs > 0, 'sonar reveals the hidden echo shell in the reef passage');

  interactAt(h, 3200, 340);
  assert.equal(h.puzzles.states.get('deep-echo-shell'), true);
  interactAt(h, 3650, 265);
  assert.equal(h.puzzles.isComplete(), true);

  h.controls.sonar = true;
  h.tick();
  assert.equal(h.puzzles.isBossVulnerable(), true, 'sonar still exposes the Warden core after the expanded puzzle');
});



test('Flooded Archives combines magnetic repulsion with sluice and stone-weight routing', () => {
  const h = harness(PUZZLE_LEVELS[5]);
  interactAt(h, 720, 340);
  interactAt(h, 1900, 340);
  assert.equal(h.puzzles.states.get('west-current-gate'), true);

  interactAt(h, 3250, 220);
  interactAt(h, 3250, 220);
  for (let frame = 0; frame < 420; frame += 1) h.tick();
  assert.equal(h.puzzles.states.get('archive-iron-relic'), 1, 'repulsion moves the iron relic into its magnetic cradle');
  assert.equal(h.puzzles.states.get('archive-magnetic-cradle'), true);

  interactAt(h, 3050, 340);
  assert.equal(h.puzzles.states.get('east-waterwheel-gate'), true);
  const weight = h.puzzles.objectPositions.get('archive-weight');
  assert.equal(weight.x, 3860, 'opening the sluices does not pull the stone weight into the current');
  for (let frame = 0; frame < 60; frame += 1) h.tick();
  assert.equal(weight.x, 3860, 'the stone weight stays put until the player pushes it east');

  for (let frame = 0; frame < 260 && !h.puzzles.isComplete(); frame += 1) {
    const position = h.puzzles.objectPositions.get('archive-weight');
    h.player.x = position.x - 20; h.player.y = 338; h.player.vx = 180; h.player.vy = 0;
    h.tick();
  }
  assert.equal(h.puzzles.states.get('archive-weight'), 2, 'the current helps seat the stone weight at the final stop');
  assert.equal(h.puzzles.states.get('archive-cradle'), true, 'the linked cradle recognizes the stone weight');
  assert.equal(h.puzzles.isComplete(), true, 'magnetic routing, all sluices and the stone weight are required');
});

test('Colossus Sanctuary seats its weight before the traced observatory beam opens the gate', () => {
  const h = harness(PUZZLE_LEVELS[6]);
  for (let frame = 0; frame < 220; frame += 1) {
    const position = h.puzzles.objectPositions.get('weight-gallery');
    h.player.x = position.x - 20;
    h.player.y = 333;
    h.player.vx = 180;
    h.tick();
  }
  h.player.vx = 0;
  assert.equal(h.puzzles.states.get('weight-gallery'), 1);
  assert.equal(h.puzzles.objectPositions.get('weight-gallery').x, 1150);
  assert.equal(h.puzzles.states.get('colossus-pressure-plate'), true);

  interactAt(h, 1200, 230);
  for (let frame = 0; frame < 240; frame += 1) h.tick();
  assert.equal(h.puzzles.states.get('colossus-core-cradle-west'), true,
    'attraction seats the magnetic core in the western cradle');

  interactAt(h, 2850, 230);
  interactAt(h, 2850, 230);
  for (let frame = 0; frame < 650; frame += 1) h.tick();
  assert.equal(h.puzzles.states.get('colossus-core-cradle-east'), true,
    'repulsion carries the magnetic core to the eastern cradle');

  for (let turn = 0; turn < 2; turn += 1) interactAt(h, 2300, 330);
  interactAt(h, 3400, 340);
  interactAt(h, 3900, 340);

  assert.equal(h.puzzles.states.get('colossus-prism'), true);
  assert.equal(h.puzzles.isComplete(), true);

  h.player.x = 3400; h.player.y = 330; h.player.vx = 0; h.player.vy = 0;
  h.tick();
  assert.ok(h.player.vx > 0 && h.player.vy < 0, 'the first pressure valve opens an up-current');
  h.player.x = 3900; h.player.y = 330; h.player.vx = 0; h.player.vy = 0;
  h.tick();
  assert.ok(h.player.vx > 0 && h.player.vy > 0, 'the second pressure valve opens a down-current');
  h.controls.sonar = true; h.tick();
  assert.equal(h.puzzles.isBossVulnerable(), true, 'sonar still exposes the boss core after the sanctuary is restored');
});

test('Tangled Forest and Spore Gardens complete through their authored environmental chains', () => {
  const forest = harness(PUZZLE_LEVELS[10]);
  for (const [x, y] of [[540, 340], [1370, 330], [2350, 340], [3910, 340]]) interactAt(forest, x, y);
  assert.equal(forest.puzzles.isComplete(), true);
  assert.equal(forest.puzzles.states.get('kelp-fan'), 1);

  const garden = harness(PUZZLE_LEVELS[11]);
  for (const [x, y] of [[520, 340], [1710, 330], [2200, 330], [3020, 335], [3650, 340], [4200, 320]]) interactAt(garden, x, y);
  assert.equal(garden.puzzles.isComplete(), true);
  assert.equal(garden.puzzles.sequenceProgress, 3);
  assert.ok(garden.puzzles.schools[0].route.length >= 6);
  assert.deepEqual(garden.puzzles.schools[0].routeDevices, [
    'amber-spore-bell', 'teal-spore-bell', 'crosswind-fan',
    'violet-spore-bell', 'mooncap-frond', 'central-bloom'
  ]);
});

test('Spore Gardens glowfish guide the fan and frond steps between the three bells', () => {
  const h = harness(PUZZLE_LEVELS[11]);
  const school = h.puzzles.schools[0];
  interactAt(h, 520, 340);
  for (let frame = 0; frame < 20; frame += 1) h.tick();
  assert.ok(school.x > 330, 'the school leaves the first bell toward the teal bell');

  interactAt(h, 1710, 330);
  for (let frame = 0; frame < 20; frame += 1) h.tick();
  assert.ok(school.x < 2200, 'the school guides the player to the crosswind fan before the violet bell');

  interactAt(h, 2200, 330);
  for (let frame = 0; frame < 20; frame += 1) h.tick();
  assert.ok(school.x < 3020, 'the school moves on to the violet bell after the fan is aligned');
});

test('Kelp Cathedral completes when the seed stone reaches its linked root cradle', () => {
  const h = harness(PUZZLE_LEVELS[12]);
  interactAt(h, 3190, 350);
  assert.equal(h.puzzles.objectPositions.get('root-seed-stone').x, 3190, 'seed stone is locked until all root pillars are restored');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && /all three root pillars/i.test(event.payload.message)));

  interactAt(h, 470, 340);
  assert.equal(h.puzzles.states.get('tide-valve'), true);
  interactAt(h, 1010, 330);
  assert.equal(h.puzzles.states.get('tide-deflector'), 1);
  assert.equal(h.puzzles.states.get('tide-receiver'), true, 'the aligned deflector lights the external receiver');

  for (const [x, y] of [[1980, 340], [2300, 340], [2610, 340]]) interactAt(h, x, y);

  for (let frame = 0; frame < 220; frame += 1) {
    const position = h.puzzles.objectPositions.get('root-seed-stone');
    h.player.x = position.x - 20;
    h.player.y = 338;
    h.player.vx = 180;
    h.player.vy = 0;
    h.tick();
  }

  assert.equal(h.puzzles.states.get('root-seed-stone'), 1);
  assert.equal(h.puzzles.states.get('root-cradle'), true);
  assert.equal(h.puzzles.isComplete(), true);
  const saved = h.puzzles.serialize();
  const restored = new PuzzleSystem();
  restored.start(PUZZLE_LEVELS[12]);
  assert.equal(restored.restore(saved), true);
  assert.equal(restored.isComplete(), true);
});


test('Frozen Labyrinth uses sonar discovery before the mirror chain can complete', () => {
  const h = harness(PUZZLE_LEVELS[13]);
  h.player.x = 2700 - h.player.width / 2;
  h.player.y = 318;
  h.controls.sonar = true; h.tick();
  assert.ok(h.puzzles.devices.find(item => item.id === 'hidden-frost-receiver').revealMs > 0);
  h.controls.sonar = false; h.tick();
  interactAt(h, 2820, 330);
  assert.equal(h.puzzles.states.get('hidden-frost-receiver'), false, 'receiver stays dormant until both mirrors are aligned');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'shore-mirror'));
  interactAt(h, 2130, 335);
  assert.equal(h.puzzles.states.get('blue-mirror'), 0, 'the blue mirror stays locked until the shore prism is lit');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'shore-prism'));
  interactAt(h, 700, 340);
  for (let turn = 0; turn < 3; turn += 1) interactAt(h, 2130, 335);

  const saved = h.puzzles.serialize();
  const resumed = harness(PUZZLE_LEVELS[13]);
  assert.equal(resumed.puzzles.restore(saved), true, 'mirror alignment survives a save');
  resumed.player.x = 2700 - resumed.player.width / 2;
  resumed.player.y = 318;
  resumed.controls.sonar = true; resumed.tick();
  resumed.controls.sonar = false; resumed.tick();
  interactAt(resumed, 2820, 330);
  for (let turn = 0; turn < 2; turn += 1) interactAt(resumed, 3980, 335);
  assert.equal(resumed.puzzles.states.get('shore-mirror'), 1);
  assert.equal(resumed.puzzles.states.get('blue-mirror'), 3);
  assert.equal(resumed.puzzles.states.get('hidden-frost-receiver'), true);
  assert.equal(resumed.puzzles.states.get('aurora-mirror'), 2);
  assert.equal(resumed.puzzles.isComplete(), true);
});

test('Drifting Ice Fields gates each floe behind the previous mooring and keeps currents off seated floes', () => {
  const h = harness(PUZZLE_LEVELS[14]);
  interactAt(h, 1690, 340);
  assert.equal(h.puzzles.states.get('west-current-valve'), false, 'the first crossing cannot open before its floe is moored');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'west-mooring'));

  const middleStart = h.puzzles.objectPositions.get('middle-floe');
  h.player.x = middleStart.x - 20; h.player.y = 333; h.player.vx = 180; h.player.vy = 0; h.tick();
  assert.equal(middleStart.x, 2200, 'the middle floe stays locked until the western crossing opens');
  h.player.vx = 0;

  const pushToMooring = (deviceId) => {
    for (let frame = 0; frame < 240; frame += 1) {
      const position = h.puzzles.objectPositions.get(deviceId);
      h.player.x = position.x - 20; h.player.y = 333; h.player.vx = 180; h.player.vy = 0;
      h.tick();
    }
    h.player.vx = 0;
    h.tick();
  };

  pushToMooring('west-floe');
  assert.equal(h.puzzles.states.get('west-mooring'), true);
  interactAt(h, 1690, 340);
  assert.equal(h.puzzles.states.get('west-current-valve'), true);
  const westFloeX = h.puzzles.objectPositions.get('west-floe').x;
  for (let frame = 0; frame < 120; frame += 1) h.tick();
  assert.equal(h.puzzles.objectPositions.get('west-floe').x, westFloeX, 'the crossing current does not dislodge the moored western floe');

  pushToMooring('middle-floe');
  assert.equal(h.puzzles.states.get('middle-mooring'), true);
  interactAt(h, 2860, 340);
  pushToMooring('east-floe');
  assert.equal(h.puzzles.states.get('east-mooring'), true);
  interactAt(h, 4100, 340);
  h.player.x = 4550; h.player.y = 440; h.player.vx = 0; h.player.vy = 0;
  for (let frame = 0; frame < 120; frame += 1) h.tick();

  for (const id of ['west-floe', 'middle-floe', 'east-floe']) {
    assert.equal(h.puzzles.states.get(id), 1, `${id} reaches its authored mooring stop`);
  }
  for (const id of ['west-mooring', 'middle-mooring', 'east-mooring']) {
    assert.equal(h.puzzles.states.get(id), true, `${id} only registers its linked floe`);
  }
  assert.equal(h.puzzles.isComplete(), true);
  const saved = h.puzzles.serialize();
  const restored = new PuzzleSystem();
  restored.start(PUZZLE_LEVELS[14]);
  assert.equal(restored.restore(saved), true);
  assert.equal(restored.isComplete(), true);

  const wrongObject = new PuzzleSystem();
  wrongObject.start(PUZZLE_LEVELS[14]);
  wrongObject.objectPositions.set('west-floe', { x: 2520, y: 345 });
  wrongObject.update(1 / 60, []);
  assert.equal(wrongObject.states.get('middle-mooring'), false, 'a floe cannot activate another floe\'s linked mooring');
});

test('Aurora Vault gates the beacon order, then places the sonar archive beside the final prism', () => {
  const h = harness(PUZZLE_LEVELS[15]);
  h.player.x = 4200 - h.player.width / 2;
  h.player.y = 318;
  h.controls.sonar = true; h.tick();
  assert.ok(h.puzzles.devices.find(item => item.id === 'hidden-archive-receiver').revealMs > 0);
  h.controls.sonar = false; h.tick();
  interactAt(h, 2240, 335);
  assert.equal(h.puzzles.states.get('vault-beacon'), false, 'the vault beacon cannot precede the low beacon');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'low-beacon'));
  interactAt(h, 4250, 330);
  assert.equal(h.puzzles.states.get('hidden-archive-receiver'), false, 'the archive waits for the aurora prism');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'aurora-prism'));
  for (const [x, y] of [[760, 335], [2240, 335], [3730, 335], [4050, 330], [4050, 330], [4250, 330]]) {
    interactAt(h, x, y);
  }
  assert.equal(h.puzzles.sequenceProgress, 3);
  assert.equal(h.puzzles.states.get('prism-wheel'), 2);
  assert.equal(h.puzzles.isComplete(), true);
  assert.equal(h.puzzles.config.bossWeakness.windowMs, 1900);
  h.controls.sonar = true; h.tick();
  assert.equal(h.puzzles.isBossVulnerable(), true);
  assert.ok(h.events.some(event => event.name === 'boss.weakpointExposed'));
});


test('Pressure Stations completes after sonar discovery and the three station routes are restored', () => {
  const h = harness(PUZZLE_LEVELS[16]);
  h.player.x = 2500 - h.player.width / 2;
  h.player.y = 318;
  h.controls.sonar = true; h.tick();
  assert.ok(h.puzzles.devices.find(item => item.id === 'hidden-sponge-receiver').revealMs > 0);
  h.controls.sonar = false; h.tick();

  interactAt(h, 1450, 335);
  assert.equal(h.puzzles.states.get('north-deflector'), 0, 'the deflector remains locked until the intake valve opens');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'north-station-valve'));
  interactAt(h, 700, 340);
  for (let turn = 0; turn < 2; turn += 1) interactAt(h, 1450, 335);
  interactAt(h, 3500, 340);
  assert.equal(h.puzzles.states.get('lower-lock-valve'), false, 'the lower lock waits for the sonar relay');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'hidden-sponge-receiver'));
  interactAt(h, 2500, 330);
  interactAt(h, 3500, 340);
  interactAt(h, 4250, 330);

  assert.equal(h.puzzles.states.get('north-station-valve'), true);
  assert.equal(h.puzzles.states.get('north-deflector'), 2);
  assert.equal(h.puzzles.states.get('hidden-sponge-receiver'), true);
  assert.equal(h.puzzles.states.get('lower-lock-valve'), true);
  assert.equal(h.puzzles.states.get('transit-relief-wheel'), 1);
  assert.equal(h.puzzles.isComplete(), true);
});


test('Black Smoker Fields repeats a save-safe surge phase to move its basalt core', () => {
  const h = harness(PUZZLE_LEVELS[17]);
  h.player.x = 760 - h.player.width / 2;
  h.player.y = 323;
  h.controls.sonar = true; h.tick();
  assert.ok(h.puzzles.devices.find(item => item.id === 'hidden-smoker-receiver').revealMs > 0);
  h.controls.sonar = false; h.tick();

  interactAt(h, 1500, 335);
  assert.equal(h.puzzles.states.get('west-basalt-baffle'), 0, 'the western baffle waits for the hidden sonar receiver');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'hidden-smoker-receiver'));
  const coreStart = h.puzzles.objectPositions.get('smoker-core');
  h.puzzles.phaseTimes.set('smoker-pulse', 0);
  h.player.x = 4550; h.player.y = 440; h.player.vx = 0; h.player.vy = 0;
  h.tick();
  assert.equal(coreStart.x, 2500, 'the active surge cannot move the locked core');

  interactAt(h, 760, 335);
  for (let turn = 0; turn < 2; turn += 1) interactAt(h, 1500, 335);
  for (let frame = 0; frame < 650; frame += 1) h.tick();
  assert.equal(h.puzzles.states.get('smoker-cradle'), true, 'the timed surge seats the core');
  for (let turn = 0; turn < 3; turn += 1) interactAt(h, 3600, 335);
  interactAt(h, 4250, 330);

  assert.equal(h.puzzles.states.get('smoker-core'), 1);
  assert.equal(h.puzzles.states.get('smoker-cradle'), true);
  assert.equal(h.puzzles.isComplete(), true);
  const saved = h.puzzles.serialize();
  assert.ok(saved.phases['smoker-pulse'] >= 0 && saved.phases['smoker-pulse'] < 4200);
  const restored = new PuzzleSystem();
  restored.start(PUZZLE_LEVELS[17]);
  assert.equal(restored.restore(saved), true);
  assert.equal(restored.isComplete(), true);
  assert.equal(restored.serialize().phases['smoker-pulse'], saved.phases['smoker-pulse']);
});


test('Abyssal Engine restores its three rings and exposes the Sovereign core with sonar', () => {
  const h = harness(PUZZLE_LEVELS[18]);
  h.player.x = 2300 - h.player.width / 2;
  h.player.y = 318;
  h.controls.sonar = true; h.tick();
  assert.ok(h.puzzles.devices.find(item => item.id === 'hidden-echo-receiver').revealMs > 0);
  h.controls.sonar = false; h.tick();

  interactAt(h, 2300, 330);
  assert.equal(h.puzzles.states.get('hidden-echo-receiver'), false, 'the echo coil waits for the intake prism');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'intake-prism'));
  interactAt(h, 1450, 335);
  assert.equal(h.puzzles.states.get('intake-deflector'), 0, 'the intake deflector waits for its valve');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'intake-valve'));
  interactAt(h, 700, 340);
  for (let turn = 0; turn < 2; turn += 1) interactAt(h, 1450, 335);
  interactAt(h, 2300, 330);
  interactAt(h, 3000, 340);
  for (let turn = 0; turn < 3; turn += 1) interactAt(h, 3600, 335);
  interactAt(h, 4250, 330);

  assert.equal(h.puzzles.isComplete(), true);
  assert.equal(h.puzzles.states.get('intake-deflector'), 2);
  assert.equal(h.puzzles.states.get('light-coil'), 3);
  h.controls.sonar = true; h.tick();
  assert.equal(h.puzzles.isBossVulnerable(), true);
  assert.ok(h.events.some(event => event.name === 'boss.weakpointExposed'));
});


test('Rune Fjords reveals the final rune and opens the gate after the ordered sequence', () => {
  const h = harness(PUZZLE_LEVELS[19]);
  h.player.x = 3650 - h.player.width / 2;
  h.player.y = 318;
  h.controls.sonar = true; h.tick();
  assert.ok(h.puzzles.devices.find(item => item.id === 'sky-rune').revealMs > 0);
  h.controls.sonar = false; h.tick();
  interactAt(h, 2150, 335);
  assert.equal(h.puzzles.states.get('tide-rune'), false, 'the tide rune waits for the shore rune');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'shore-rune'));
  interactAt(h, 3650, 335);
  assert.equal(h.puzzles.states.get('sky-rune'), false, 'the sky rune waits for the tide rune');
  interactAt(h, 4250, 330);
  assert.equal(h.puzzles.states.get('fjord-gate'), 0, 'the fjord gate remains locked until the runes are restored');
  interactAt(h, 700, 335);
  interactAt(h, 2150, 335);
  interactAt(h, 3650, 335);
  interactAt(h, 4250, 330);
  assert.equal(h.puzzles.sequenceProgress, 3);
  assert.equal(h.puzzles.states.get('fjord-gate'), 1);
  assert.equal(h.puzzles.isComplete(), true);
});

test('Roots of Yggdrasil seats two distinct root weights and preserves both in a save', () => {
  const h = harness(PUZZLE_LEVELS[20]);
  h.player.x = 2450 - h.player.width / 2;
  h.player.y = 318;
  h.controls.sonar = true; h.tick();
  assert.ok(h.puzzles.devices.find(item => item.id === 'hidden-root-rune-a').revealMs > 0);
  assert.ok(h.puzzles.devices.find(item => item.id === 'hidden-root-rune-b').revealMs > 0);
  h.controls.sonar = false; h.tick();
  interactAt(h, 2650, 330);
  assert.equal(h.puzzles.states.get('hidden-root-rune-b'), false, 'the second root rune waits for the first');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'hidden-root-rune-a'));
  interactAt(h, 2300, 330);
  interactAt(h, 2300, 330);
  assert.equal(h.puzzles.states.get('hidden-root-rune-a'), false, 'the root runes wait for the World Tree current');
  interactAt(h, 2200, 340);
  interactAt(h, 2300, 330);
  interactAt(h, 2650, 330);
  interactAt(h, 4150, 335);
  assert.equal(h.puzzles.states.get('world-tree-mirror'), 0, 'the mirror waits for both root weights');
  for (let turn = 0; turn < 2; turn += 1) interactAt(h, 4150, 335);

  h.player.x = 4550; h.player.y = 440; h.player.vx = 0; h.player.vy = 0;
  for (let frame = 0; frame < 240; frame += 1) h.tick();

  assert.equal(h.puzzles.states.get('west-root-weight'), 1);
  assert.equal(h.puzzles.states.get('west-root-plate'), true);
  assert.equal(h.puzzles.states.get('east-root-weight'), 1);
  assert.equal(h.puzzles.states.get('east-root-plate'), true);
  interactAt(h, 4150, 335);
  interactAt(h, 4150, 335);
  assert.equal(h.puzzles.states.get('world-tree-mirror'), 2);
  assert.equal(h.puzzles.isComplete(), true);
  const saved = h.puzzles.serialize();
  const restored = new PuzzleSystem();
  restored.start(PUZZLE_LEVELS[20]);
  assert.equal(restored.restore(saved), true);
  assert.equal(restored.isComplete(), true);
});

test('Ragnarok Sanctum combines the rune sequence, root anchor and aurora seal', () => {
  const h = harness(PUZZLE_LEVELS[21]);
  h.player.x = 2500 - h.player.width / 2;
  h.player.y = 318;
  h.controls.sonar = true; h.tick();
  assert.ok(h.puzzles.devices.find(item => item.id === 'fjord-rune-c').revealMs > 0);
  h.controls.sonar = false; h.tick();
  interactAt(h, 1500, 335);
  assert.equal(h.puzzles.states.get('fjord-rune-b'), false, 'the second rune waits for the first');
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'fjord-rune-a'));
  interactAt(h, 2850, 340);
  assert.equal(h.puzzles.states.get('root-valve'), false, 'the World Root valve waits for the rune sequence');
  interactAt(h, 4250, 330);
  assert.equal(h.puzzles.states.get('sanctum-wheel'), 0, 'the Ragnarok wheel waits for the root anchor');
  interactAt(h, 700, 335);
  interactAt(h, 1500, 335);
  interactAt(h, 2500, 335);

  h.player.x = 3650 - h.player.width / 2;
  h.player.y = 318;
  h.controls.sonar = true; h.tick();
  assert.ok(h.puzzles.devices.find(item => item.id === 'hidden-aurora-receiver').revealMs > 0);
  h.controls.sonar = false; h.tick();
  interactAt(h, 3650, 330);
  assert.equal(h.puzzles.states.get('hidden-aurora-receiver'), false, 'the aurora seal waits for the sanctum prism');
  interactAt(h, 2850, 340);

  h.player.x = 4550; h.player.y = 440; h.player.vx = 0; h.player.vy = 0;
  for (let frame = 0; frame < 240; frame += 1) h.tick();
  assert.equal(h.puzzles.states.get('root-anchor'), 1);
  assert.equal(h.puzzles.states.get('root-cradle'), true);
  for (let turn = 0; turn < 2; turn += 1) interactAt(h, 4250, 330);

  h.player.x = 3650 - h.player.width / 2;
  h.player.y = 318;
  h.controls.sonar = true; h.tick();
  h.controls.sonar = false; h.tick();
  interactAt(h, 3650, 330);

  assert.equal(h.puzzles.sequenceProgress, 3);
  assert.equal(h.puzzles.isComplete(), true);
  h.controls.sonar = true; h.tick();
  assert.equal(h.puzzles.isBossVulnerable(), true);
  assert.ok(h.events.some(event => event.name === 'boss.weakpointExposed'));
});

test('successful interactions create a visible pulse that fades without affecting saved puzzle state', () => {
  const h = harness(PUZZLE_LEVELS[1]);
  interactAt(h, 620, 385);
  const bud = h.puzzles.devices.find(item => item.id === 'outer-bud');
  assert.equal(h.puzzles.states.get('outer-bud'), true);
  assert.ok(bud.pulseMs > 1000, 'a successful press starts a strong activation pulse');
  const saved = h.puzzles.serialize();
  assert.equal(Object.hasOwn(saved.states, 'outer-bud'), true);
  h.puzzles.update(1.5, [h.actor]);
  assert.equal(bud.pulseMs, 0, 'the visual pulse naturally fades');
  assert.equal(h.puzzles.states.get('outer-bud'), true, 'the activated state remains persistent');
});

test('the first reef bloom activates a gentle current toward the next raised switch', () => {
  const h = harness(PUZZLE_LEVELS[1]);
  interactAt(h, 620, 385);
  h.player.x = 900;
  h.player.y = 320;
  h.player.vx = 0;
  h.player.vy = 0;
  h.tick();
  assert.ok(h.player.vx > 0, 'the first bloom pushes the player along the reef route');
  assert.ok(h.player.vy < 0, 'the current also guides the player toward the higher next bloom');
});

test('first-three puzzle families render distinct vector icon details', () => {
  const calls = [];
  const ctx = new Proxy({}, {
    get(target, key) {
      if (!(key in target)) target[key] = (...args) => calls.push(String(key));
      return target[key];
    },
    set(target, key, value) {
      target[key] = value;
      return true;
    }
  });

  for (const levelNumber of [1, 2, 3]) {
    const puzzle = new PuzzleSystem();
    puzzle.start(PUZZLE_LEVELS[levelNumber]);
    calls.length = 0;
    puzzle.render(ctx);
    assert.ok(calls.includes('bezierCurveTo'), `level ${levelNumber} should draw illustrated icon curves`);
    assert.ok(calls.includes('ellipse'), `level ${levelNumber} should draw layered icon shapes`);
    assert.ok(calls.includes('stroke') && calls.includes('fill'), `level ${levelNumber} should draw outlined, filled art`);
  }
});

test('Reef Hearts glowfish join the player after the Tide Heart is restored', () => {
  const h = harness(PUZZLE_LEVELS[3]);
  const school = h.puzzles.schools[0];
  const startingX = school.x;
  h.tick();
  assert.equal(school.x, startingX, 'the glowfish wait near the dormant Tide Heart');

  interactAt(h, 820, 260);
  assert.equal(h.puzzles.states.get('tide-heart'), true);
  assert.equal(school.following, true, 'the school switches into companion mode after the Tide Heart is restored');

  h.player.x = 1100;
  h.player.y = 310;
  h.player.facing = 1;
  for (let frame = 0; frame < 90; frame += 1) h.tick();

  const followTargetX = h.player.x + h.player.width / 2 - 108;
  const followTargetY = h.player.y + h.player.height / 2 - 14;
  assert.ok(school.x > startingX, 'the school swims after the player as they progress');
  assert.ok(Math.abs(school.x - followTargetX) < 24, 'the school settles behind the player');
  assert.ok(Math.abs(school.y - followTargetY) < 24, 'the school follows the player vertically too');
});

test('Forgotten Entrance, Flooded Archives and Colossus mechanisms render purpose-built vector icons', () => {
  const calls = [];
  const ctx = new Proxy({}, {
    get(target, key) { if (!(key in target)) target[key] = (...args) => calls.push(String(key)); return target[key]; },
    set(target, key, value) { target[key] = value; return true; }
  });
  for (const levelNumber of [4, 5, 6]) {
    const puzzle = new PuzzleSystem();
    puzzle.start(PUZZLE_LEVELS[levelNumber]);
    calls.length = 0;
    puzzle.render(ctx);
    assert.ok(calls.includes('quadraticCurveTo') || calls.includes('bezierCurveTo'), `level ${levelNumber} should draw illustrated mechanism details`);
    assert.ok(calls.includes('stroke') && calls.includes('fill'), `level ${levelNumber} should draw layered, outlined art`);
  }
});

test('Living Reef glowfish join the player after the first coral bud is awakened', () => {
  const h = harness(PUZZLE_LEVELS[1]);
  const school = h.puzzles.schools[0];
  const startingX = school.x;
  h.tick();
  assert.equal(school.x, startingX, 'the glowfish wait near the dormant first bloom');

  interactAt(h, 620, 385);
  assert.equal(h.puzzles.states.get('outer-bud'), true);
  assert.equal(school.following, true, 'the school switches into companion mode after the first bloom');

  h.player.x = 900;
  h.player.y = 300;
  h.player.facing = 1;
  for (let frame = 0; frame < 90; frame += 1) h.tick();

  const followTargetX = h.player.x + h.player.width / 2 - 108;
  const followTargetY = h.player.y + h.player.height / 2 - 14;
  assert.ok(school.x > startingX, 'the school swims after the player as they progress');
  assert.ok(Math.abs(school.x - followTargetX) < 24, 'the school settles behind the player');
  assert.ok(Math.abs(school.y - followTargetY) < 24, 'the school follows the player vertically too');
});


test('Echo 1: the Tidal Chorus follows the glowfish sequence and lights the crown prism', () => {
  const h = harness(createBonusLevel(1).puzzle);
  interactAt(h, 1650, 330);
  assert.equal(h.puzzles.states.get('echo-pearl-b'), false, 'the second pearl stays locked until the first is awakened');
  interactAt(h, 650, 345);
  interactAt(h, 1650, 330);
  interactAt(h, 2920, 345);
  interactAt(h, 3550, 330);
  assert.equal(h.puzzles.states.get('tidal-vane'), 1);
  for (let turn = 0; turn < 2; turn += 1) interactAt(h, 4100, 330);
  assert.equal(h.puzzles.states.get('coral-crown-mirror'), 2);
  assert.equal(h.puzzles.states.get('coral-echo-prism'), true);
  assert.equal(h.puzzles.isComplete(), true);
  assert.equal(h.puzzles.config.bossWeakness.label, 'Ascendant Warden heart');
});

test('Echo 2: the Foundry bridge unlocks the second weight only after the first cradle seats', () => {
  const h = harness(createBonusLevel(2).puzzle);
  interactAt(h, 1600, 340);
  assert.equal(h.puzzles.states.get('resonance-switch'), false);
  assert.ok(h.events.some(event => event.name === 'puzzle.hint' && event.payload.requiredDeviceId === 'foundry-west-cradle'));

  pushObjectToStop(h, 'foundry-west-weight', 280);
  assert.equal(h.puzzles.states.get('foundry-west-cradle'), true);
  interactAt(h, 1600, 340);
  assert.equal(h.puzzles.states.get('resonance-switch'), true);

  const eastStart = h.puzzles.objectPositions.get('foundry-east-weight');
  h.player.x = eastStart.x - 20; h.player.y = eastStart.y - 12; h.player.vx = 180; h.player.vy = 0; h.tick();
  assert.ok(eastStart.x > 2700, 'the eastern weight becomes pushable after the bridge opens');
  pushObjectToStop(h, 'foundry-east-weight', 280);
  assert.equal(h.puzzles.states.get('foundry-east-cradle'), true);
  interactAt(h, 3650, 330);
  for (let turn = 0; turn < 2; turn += 1) interactAt(h, 4100, 330);
  assert.equal(h.puzzles.states.get('foundry-seal-prism'), true);
  assert.equal(h.puzzles.isComplete(), true);
});

test('Echo 3: sonar finds the ordered void signatures while the void tide changes currents', () => {
  const h = harness(createBonusLevel(3).puzzle);
  h.player.x = 1100; h.player.y = 300; h.player.vx = 0; h.player.vy = 0;
  h.puzzles.phaseTimes.set('void-tide', 0);
  h.tick();
  assert.ok(h.player.vx > 0, 'the active void tide pulls the player through the first current lane');

  const findAndActivate = (x, y, id) => {
    h.player.x = x - h.player.width / 2; h.player.y = y - h.player.height / 2;
    h.controls.sonar = true; h.tick();
    h.controls.sonar = false; h.tick();
    assert.ok(h.puzzles.devices.find(item => item.id === id).revealMs > 0, id + ' is revealed by sonar');
    interactAt(h, x, y);
  };
  findAndActivate(680, 330, 'void-signature-a');
  findAndActivate(2220, 330, 'void-signature-b');
  findAndActivate(3650, 330, 'void-signature-c');
  interactAt(h, 4310, 330);
  assert.equal(h.puzzles.sequenceProgress, 3);
  assert.equal(h.puzzles.states.get('void-heart-anchor'), true);
  assert.equal(h.puzzles.isComplete(), true);
});

test('Echo 4: the Thornheart current carries its seed into the cradle after the bloom sequence', () => {
  const h = harness(createBonusLevel(4).puzzle);
  interactAt(h, 1680, 335);
  assert.equal(h.puzzles.states.get('thorn-bloom-b'), false);
  interactAt(h, 620, 340);
  interactAt(h, 1680, 335);
  interactAt(h, 2820, 335);
  for (let turn = 0; turn < 2; turn += 1) interactAt(h, 3340, 330);
  assert.equal(h.puzzles.states.get('thornheart-fan'), 2);

  for (let frame = 0; frame < 260; frame += 1) h.tick();
  assert.equal(h.puzzles.states.get('thornheart-seed'), 1);
  assert.equal(h.puzzles.states.get('thornheart-cradle'), true);
  interactAt(h, 4450, 330);
  assert.equal(h.puzzles.states.get('thornheart-seal'), true);
  assert.equal(h.puzzles.isComplete(), true);
});

test('Echo 5: Whiteout prisms form a staged three-beam route with a sonar shard gate', () => {
  const h = harness(createBonusLevel(5).puzzle);
  for (let turn = 0; turn < 3; turn += 1) interactAt(h, 2130, 335);
  assert.equal(h.puzzles.states.get('whiteout-mirror-b'), 0, 'the glacier mirror waits for the shoreline prism');
  interactAt(h, 700, 340);
  assert.equal(h.puzzles.states.get('whiteout-prism-a'), true);

  for (let turn = 0; turn < 3; turn += 1) interactAt(h, 2130, 335);
  assert.equal(h.puzzles.states.get('whiteout-prism-b'), true);
  h.player.x = 3400 - h.player.width / 2; h.player.y = 318;
  h.controls.sonar = true; h.tick();
  h.controls.sonar = false; h.tick();
  assert.ok(h.puzzles.devices.find(item => item.id === 'hidden-whiteout-shard').revealMs > 0);
  interactAt(h, 3400, 330);
  for (let turn = 0; turn < 2; turn += 1) interactAt(h, 3980, 335);
  assert.equal(h.puzzles.states.get('whiteout-prism-c'), true);
  assert.equal(h.puzzles.isComplete(), true);
});

test('Echo 6: the deep pressure cycle respects valve locks and transports the core in pulses', () => {
  const h = harness(createBonusLevel(6).puzzle);
  const core = h.puzzles.objectPositions.get('deep-pressure-core');
  h.puzzles.phaseTimes.set('deep-pressure-pulse', 0);
  h.player.x = 4550; h.player.y = 440; h.tick();
  assert.equal(core.x, 2500, 'the pressure pulse cannot move a locked core');

  interactAt(h, 1550, 340);
  assert.equal(h.puzzles.states.get('deep-pressure-valve-b'), false);
  interactAt(h, 700, 340);
  interactAt(h, 1550, 340);
  for (let frame = 0; frame < 650; frame += 1) h.tick();
  assert.equal(h.puzzles.states.get('deep-pressure-core'), 1);
  assert.equal(h.puzzles.states.get('deep-pressure-cradle'), true);
  interactAt(h, 3600, 335);
  interactAt(h, 4300, 330);
  assert.equal(h.puzzles.states.get('pressure-relief-wheel'), 1);
  assert.equal(h.puzzles.states.get('deep-pressure-seal'), true);
  assert.equal(h.puzzles.isComplete(), true);
});

test('Echo 7: the last root current seats its anchor before the prism and aurora seal', () => {
  const h = harness(createBonusLevel(7).puzzle);
  const reveal = (x, y, id) => {
    h.player.x = x - h.player.width / 2; h.player.y = y - h.player.height / 2;
    h.controls.sonar = true; h.tick();
    h.controls.sonar = false; h.tick();
    assert.ok(h.puzzles.devices.find(item => item.id === id).revealMs > 0);
  };
  interactAt(h, 1600, 335);
  assert.equal(h.puzzles.states.get('echo-rune-b'), false);
  interactAt(h, 650, 335);
  interactAt(h, 1600, 335);
  reveal(2550, 335, 'echo-rune-c');
  interactAt(h, 2550, 335);
  interactAt(h, 2950, 340);
  for (let frame = 0; frame < 260; frame += 1) h.tick();
  assert.equal(h.puzzles.states.get('echo-root-anchor'), 1);
  assert.equal(h.puzzles.states.get('echo-root-cradle'), true);

  for (let turn = 0; turn < 2; turn += 1) interactAt(h, 4200, 330);
  assert.equal(h.puzzles.states.get('ragnarok-echo-prism'), true);
  reveal(3900, 330, 'hidden-aurora-seal');
  interactAt(h, 3900, 330);
  assert.equal(h.puzzles.states.get('hidden-aurora-seal'), true);
  assert.equal(h.puzzles.isComplete(), true);
});

test('The Convergence finale combines four ordered fragments with two live beam relays', () => {
  const h = harness(createFinalLevel().puzzle);
  interactAt(h, 1600, 335);
  assert.equal(h.puzzles.states.get('convergence-shard-b'), false);
  interactAt(h, 620, 340);
  interactAt(h, 1600, 335);
  interactAt(h, 2700, 335);
  interactAt(h, 3650, 335);
  assert.equal(h.puzzles.sequenceProgress, 4);

  interactAt(h, 1050, 330);
  assert.equal(h.puzzles.states.get('convergence-west-prism'), true);
  for (let turn = 0; turn < 2; turn += 1) interactAt(h, 3450, 330);
  assert.equal(h.puzzles.states.get('convergence-east-prism'), true);
  interactAt(h, 4200, 330);
  assert.equal(h.puzzles.states.get('convergence-heart'), true);
  assert.equal(h.puzzles.isComplete(), true);
});

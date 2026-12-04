import test from 'node:test';
import assert from 'node:assert/strict';
import { PuzzleSystem } from '../../src/worlds/PuzzleSystem.js';
import { PUZZLE_LEVELS } from '../../src/worlds/puzzle-data.js';

function makeHarness(config) {
  const events = [];
  const puzzle = new PuzzleSystem({ emit: (name, payload) => events.push({ name, payload }) });
  puzzle.start(config);
  const input = { interact: false, isDown(action) { return this[action] === true; } };
  const player = { x: 80, y: 88, width: 30, height: 24, vx: 0, vy: 0, facing: 1 };
  const actor = { index: 0, player, input };
  return { puzzle, events, input, player, actor, tick(dt = 0) { puzzle.update(dt, [actor]); } };
}

const fixture = {
  id: 'companion-fixture',
  devices: [
    { id: 'key', type: 'activate', x: 400, y: 100, label: 'Key', initial: true },
    { id: 'helper-switch', type: 'activate', x: 200, y: 100, label: 'Helper switch', requiresDevices: [{ deviceId: 'key', value: true }] }
  ],
  required: [{ deviceId: 'helper-switch', value: true }],
  companions: [{ id: 'sprite', x: 100, y: 100, speed: 100, commandRadius: 120, recoverDistance: 900, followDistance: 20, bounds: { minX: 50, maxX: 500, minY: 50, maxY: 200 }, recovery: { x: 100, y: 100 }, tasks: [{ deviceId: 'helper-switch', range: 44 }] }]
};

test('companion commands cycle follow, wait and assist without also using a device', () => {
  const h = makeHarness(fixture);
  h.input.interact = true; h.tick();
  assert.equal(h.puzzle.companions[0].mode, 'wait');
  assert.equal(h.puzzle.states.get('helper-switch'), false);
  h.input.interact = false; h.tick();
  h.input.interact = true; h.tick();
  assert.equal(h.puzzle.companions[0].mode, 'assist');
  assert.equal(h.events.filter(event => event.name === 'puzzle.companionCommand').length, 2);
});

test('follow moves toward the player and wait holds the authored command position', () => {
  const h = makeHarness(fixture);
  h.puzzle.companions[0].x = 50;
  h.tick(0.1);
  assert.ok(h.puzzle.companions[0].x > 50);
  h.puzzle.companions[0].mode = 'wait';
  h.puzzle.companions[0].waitX = 120;
  h.puzzle.companions[0].waitY = 100;
  h.puzzle.companions[0].x = 120;
  h.tick(0.1);
  assert.equal(h.puzzle.companions[0].x, 120);
});

test('assist activates only its authored task after prerequisites are met', () => {
  const h = makeHarness(fixture);
  const companion = h.puzzle.companions[0];
  companion.mode = 'assist'; companion.x = 160; companion.y = 100;
  h.tick(0);
  assert.equal(h.puzzle.states.get('helper-switch'), true);
  assert.equal(h.puzzle.completed, true);
  assert.ok(h.events.some(event => event.name === 'puzzle.deviceChanged' && event.payload.source === 'companion'));
});

test('assist remains pending when a device prerequisite is not met', () => {
  const blocked = { ...fixture, id: 'blocked-companion', devices: fixture.devices.map(device => device.id === 'key' ? { ...device, initial: false } : device), required: [] };
  const h = makeHarness(blocked);
  h.puzzle.companions[0].mode = 'assist'; h.puzzle.companions[0].x = 160;
  h.tick(0);
  assert.equal(h.puzzle.states.get('helper-switch'), false);
  assert.equal(h.puzzle.companions[0].mode, 'assist');
});

test('companion position, mode and task progress survive save and restore', () => {
  const h = makeHarness(fixture);
  Object.assign(h.puzzle.companions[0], { x: 150, y: 110, mode: 'wait', waitX: 150, waitY: 110, taskIndex: 0, ownerIndex: 1 });
  const snapshot = h.puzzle.serialize();
  const restored = new PuzzleSystem(); restored.start(fixture);
  assert.equal(restored.restore(snapshot), true);
  assert.deepEqual({ x: restored.companions[0].x, y: restored.companions[0].y, mode: restored.companions[0].mode, ownerIndex: restored.companions[0].ownerIndex }, { x: 150, y: 110, mode: 'wait', ownerIndex: 1 });
  const legacy = { ...snapshot }; delete legacy.companions;
  assert.equal(restored.restore(legacy), true);
  assert.equal(restored.companions[0].mode, 'follow');
  assert.deepEqual({ x: restored.companions[0].x, y: restored.companions[0].y }, { x: 100, y: 100 });
});

test('invalid companion task targets are rejected and campaign companions are authored', () => {
  const invalid = { ...fixture, id: 'invalid-companion', companions: [{ ...fixture.companions[0], tasks: [{ deviceId: 'missing-switch' }] }] };
  assert.throws(() => new PuzzleSystem().start(invalid), /Invalid companion definition/);
  for (const level of [10, 11, 12]) {
    assert.equal(PUZZLE_LEVELS[level].companions.length, 1);
    assert.ok(PUZZLE_LEVELS[level].companions[0].tasks.length > 0);
  }
});

test('companion recovers to its safe spawn after excessive separation', () => {
  const h = makeHarness(fixture);
  h.player.x = -1000;
  h.puzzle.companions[0].x = 490;
  h.tick(0);
  assert.equal(h.puzzle.companions[0].x, 100);
  assert.ok(h.events.some(event => event.name === 'puzzle.companionRecovered'));
});

test('co-op commands assign companion ownership to the commanding player', () => {
  const h = makeHarness(fixture);
  const secondInput = { interact: true, isDown(action) { return this[action] === true; } };
  const secondPlayer = { x: 80, y: 88, width: 30, height: 24, vx: 0, vy: 0, facing: 1 };
  h.player.x = -500;
  h.puzzle.companions[0].mode = 'assist';
  h.tick(0);
  h.puzzle.update(0, [{ index: 0, player: h.player, input: h.input }, { index: 1, player: secondPlayer, input: secondInput }]);
  assert.equal(h.puzzle.companions[0].ownerIndex, 1);
  secondInput.interact = false;
  secondPlayer.x = 300;
  h.puzzle.update(0.1, [{ index: 0, player: h.player, input: h.input }, { index: 1, player: secondPlayer, input: secondInput }]);
  assert.ok(h.puzzle.companions[0].x > 100, 'companion follows the player who issued the command');
});

test('all three Kelp Forest companion task graphs initialize and assist their authored mechanisms', () => {
  const taskIds = new Map([[10, 'heart-root-gate'], [11, 'central-bloom'], [12, 'root-current-switch']]);
  for (const levelNumber of [10, 11, 12]) {
    const config = PUZZLE_LEVELS[levelNumber];
    const puzzle = new PuzzleSystem();
    puzzle.start(config);
    const companion = puzzle.companions[0];
    const target = config.devices.find(device => device.id === taskIds.get(levelNumber));
    assert.ok(target, `level ${levelNumber} has its authored companion target`);
    if (levelNumber === 10) {
      puzzle.states.set('kelp-fan', 1);
      puzzle.sequenceProgress = 2;
    } else if (levelNumber === 11) {
      puzzle.states.set('violet-spore-bell', true);
      puzzle.states.set('crosswind-fan', 1);
      puzzle.states.set('mooncap-frond', true);
      puzzle.sequenceProgress = 3;
    }
    companion.x = target.x - 20;
    companion.y = target.y;
    companion.mode = 'assist';
    const player = { x: target.x - 70, y: target.y - 12, width: 30, height: 24, vx: 0, vy: 0 };
    puzzle.update(0, [{ index: 0, player, input: { isDown: () => false } }]);
    assert.equal(puzzle.states.get(target.id), true, `level ${levelNumber} companion assists its authored target`);
  }
});

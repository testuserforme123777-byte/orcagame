import test from 'node:test';
import assert from 'node:assert/strict';
import { PuzzleSystem } from '../../src/worlds/PuzzleSystem.js';
import { PUZZLE_LEVELS } from '../../src/worlds/puzzle-data.js';

function harness(config) {
  const puzzles = new PuzzleSystem();
  puzzles.start(config);
  const player = { x: 10, y: 10, width: 30, height: 20, vx: 0, vy: 0 };
  const input = { interact: false, sonar: false, isDown: () => false };
  const actor = { index: 0, player, input };
  const tick = () => puzzles.update(1 / 60, [actor]);
  return { puzzles, player, tick };
}

test('surf-enabled current exposes its flow vector and multiplier to an overlapping player', () => {
  const h = harness({
    id: 'surf-flow-test',
    devices: [],
    currents: [{ x: 0, y: 0, w: 100, h: 100, vx: 120, vy: -30, surfMultiplier: 1.28 }],
    required: []
  });

  h.tick();

  assert.equal(h.player.currentFlowX, 120);
  assert.equal(h.player.currentFlowY, -30);
  assert.equal(h.player.currentSurfMultiplier, 1.28);
});

test('surf state is cleared on the first update after a player leaves the current', () => {
  const h = harness({
    id: 'surf-exit-test',
    devices: [],
    currents: [{ x: 0, y: 0, w: 100, h: 100, vx: 120, vy: 0, surfMultiplier: 1.3 }],
    required: []
  });

  h.tick();
  assert.equal(h.player.currentSurfMultiplier, 1.3);

  h.player.x = 150;
  h.tick();

  assert.equal(h.player.currentFlowX, 0);
  assert.equal(h.player.currentFlowY, 0);
  assert.equal(h.player.currentSurfMultiplier, 1);
});

test('conditional surf current only exposes flow while its device condition is active', () => {
  const h = harness({
    id: 'conditional-surf-test',
    devices: [{ id: 'fan', type: 'toggle', x: 500, y: 500, label: 'Fan' }],
    currents: [{
      x: 0, y: 0, w: 100, h: 100, vx: 90, vy: 10,
      surfMultiplier: 1.2,
      when: { deviceId: 'fan', value: true }
    }],
    required: [{ deviceId: 'fan', value: true }]
  });

  h.tick();
  assert.equal(h.player.currentSurfMultiplier, 1);

  h.puzzles.states.set('fan', true);
  h.tick();
  assert.equal(h.player.currentFlowX, 90);
  assert.equal(h.player.currentFlowY, 10);
  assert.equal(h.player.currentSurfMultiplier, 1.2);
});

test('surf current definitions reject unsafe multipliers and zero-direction fields', () => {
  assert.throws(() => new PuzzleSystem().start({
    id: 'bad-surf-multiplier',
    currents: [{ x: 0, y: 0, w: 100, h: 100, vx: 100, vy: 0, surfMultiplier: 1.8 }]
  }), /Invalid current surfing definition/);

  assert.throws(() => new PuzzleSystem().start({
    id: 'bad-surf-direction',
    currents: [{ x: 0, y: 0, w: 100, h: 100, vx: 0, vy: 0, surfMultiplier: 1.2 }]
  }), /Invalid current surfing definition/);
});


test('all Coral Coast campaign levels author at least one surf-enabled current', () => {
  for (const levelNumber of [1, 2, 3]) {
    const currents = PUZZLE_LEVELS[levelNumber].currents ?? [];
    assert.ok(currents.length > 0, `level ${levelNumber} should contain a current route`);
    assert.ok(
      currents.every(current => current.surfMultiplier > 1),
      `level ${levelNumber} should opt every authored current into surfing`
    );
  }
});

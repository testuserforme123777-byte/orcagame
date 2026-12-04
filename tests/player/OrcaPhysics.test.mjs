import test from 'node:test';
import assert from 'node:assert/strict';
import { OrcaPhysics } from '../../src/player/OrcaPhysics.js';

function swimmer(overrides = {}) {
  return {
    x: 0, y: 0, width: 40, height: 28,
    vx: 0, vy: 0, sizeScale: 1, jumpScale: 1,
    facing: 1, grounded: false,
    currentFlowX: 0, currentFlowY: 0,
    currentSurfMultiplier: 1, isSurfingCurrent: false,
    ...overrides
  };
}

function inputFor(...actions) {
  const active = new Set(actions);
  return { isDown: action => active.has(action) };
}

function physics() {
  return new OrcaPhysics({
    moveSpeed: 100, acceleration: 10000,
    swimSpeed: 100, swimAcceleration: 10000,
    waterDrag: 0
  });
}

test('swimming with an active current provides the configured speed bonus', () => {
  const movement = physics();
  const player = swimmer({
    currentFlowX: 100,
    currentSurfMultiplier: 1.28
  });

  movement.update(player, 1 / 30, inputFor('right'), []);

  assert.equal(player.vx, 128);
  assert.equal(player.isSurfingCurrent, true);
});

test('swimming against a current remains controllable without the surf bonus', () => {
  const movement = physics();
  const player = swimmer({
    currentFlowX: 100,
    currentSurfMultiplier: 1.35
  });

  movement.update(player, 1 / 30, inputFor('left'), []);

  assert.equal(player.vx, -100);
  assert.equal(player.isSurfingCurrent, false);
});

test('diagonal input can surf a diagonal current', () => {
  const movement = physics();
  const player = swimmer({
    currentFlowX: 100,
    currentFlowY: -100,
    currentSurfMultiplier: 1.25
  });

  movement.update(player, 1 / 30, inputFor('right', 'jump'), []);

  assert.equal(player.vx, 125);
  assert.equal(player.vy, -125);
  assert.equal(player.isSurfingCurrent, true);
});

test('resetTransientState clears derived current-surf state', () => {
  const movement = physics();
  const player = swimmer({
    currentFlowX: 120,
    currentFlowY: -30,
    currentSurfMultiplier: 1.3,
    isSurfingCurrent: true
  });

  movement.resetTransientState(player);

  assert.equal(player.currentFlowX, 0);
  assert.equal(player.currentFlowY, 0);
  assert.equal(player.currentSurfMultiplier, 1);
  assert.equal(player.isSurfingCurrent, false);
});

import test from 'node:test';
import assert from 'node:assert/strict';
import { createGameRuntime } from '../../src/main.js';

const cleanup = game => {
  game.dispose();
  game.world.encounters.clearEnemies();
};

test('light-beam traces are reused until a mirror state changes', () => {
  const game = createGameRuntime({ audioEnabled: false });
  try {
    game.startLevel(6);
    const network = game.world.lightBeams.network;
    assert.ok(network?.mirrors?.length, 'level 6 should exercise a mirror network');

    const originalUpdate = game.world.lightBeams.update.bind(game.world.lightBeams);
    let traceCount = 0;
    game.world.lightBeams.update = states => {
      traceCount += 1;
      return originalUpdate(states);
    };

    for (let frame = 0; frame < 8; frame += 1) {
      game.world.update(1 / 60, game.state, game.events, game.input);
    }
    assert.equal(traceCount, 1, 'unchanged mirror state should only trace once');

    const mirror = network.mirrors[0];
    const current = game.world.puzzles.states.get(mirror.deviceId) ?? 0;
    game.world.puzzles.states.set(mirror.deviceId, (current + 1) % mirror.normals.length);
    game.world.update(1 / 60, game.state, game.events, game.input);
    assert.equal(traceCount, 2, 'changing a mirror should retrace the network');
  } finally {
    cleanup(game);
  }
});

test('puzzle gates are only inserted or removed when their state changes', () => {
  const game = createGameRuntime({ audioEnabled: false });
  try {
    const level = game.startLevel(1);
    const gate = level.puzzle.gates[0];
    const platformId = `puzzle-gate-${gate.id}`;
    const gatePlatform = () => level.platforms.find(platform => platform.id === platformId);

    game.world.update(1 / 60, game.state, game.events, game.input);
    const closedPlatform = gatePlatform();
    assert.ok(closedPlatform, 'unsatisfied gate should be solid');

    for (let frame = 0; frame < 8; frame += 1) {
      game.world.update(1 / 60, game.state, game.events, game.input);
    }
    assert.equal(level.platforms.filter(platform => platform.id === platformId).length, 1);
    assert.equal(gatePlatform(), closedPlatform, 'unchanged gate should retain its platform object');

    game.world.puzzles.states.set(gate.when.deviceId, gate.when.value);
    game.world.update(1 / 60, game.state, game.events, game.input);
    assert.equal(gatePlatform(), undefined, 'satisfied gate should be removed');

    game.world.puzzles.states.set(gate.when.deviceId, !gate.when.value);
    game.world.update(1 / 60, game.state, game.events, game.input);
    assert.equal(gatePlatform(), closedPlatform, 'reclosing the gate should reuse its platform object');
  } finally {
    cleanup(game);
  }
});

test('world update reuses encounter and puzzle frame containers and refreshes co-op slots', () => {
  const game = createGameRuntime({ audioEnabled: false });
  try {
    game.startLevel(1);
    const encounterWorld = game.world.encounterWorld;
    const actors = game.world.puzzleActors;
    const combatants = game.world.combatPlayers;

    for (let frame = 0; frame < 5; frame += 1) {
      game.world.update(1 / 60, game.state, game.events, game.input);
    }
    assert.equal(game.world.encounterWorld, encounterWorld);
    assert.equal(game.world.puzzleActors, actors);
    assert.equal(game.world.combatPlayers, combatants);
    assert.equal(game.world.combatPlayers.length, 1);

    game.setPlayerCount(2);
    assert.equal(game.world.combatPlayers.length, 2);
    assert.equal(game.world.puzzleActors.length, 2);
    game.world.update(1 / 60, game.state, game.events, game.input);
    game.setPlayerCount(1);
    assert.equal(game.world.combatPlayers.length, 1);
    assert.equal(game.world.puzzleActors.length, 1);
  } finally {
    cleanup(game);
  }
});

import test from 'node:test';
import assert from 'node:assert/strict';
import { createGameRuntime } from '../src/main.js';

test('a frame failure pauses simulation, releases input and reports once without killing the RAF loop', () => {
  const originalRequest = globalThis.requestAnimationFrame;
  const originalCancel = globalThis.cancelAnimationFrame;
  const queue = [];
  globalThis.requestAnimationFrame = callback => { queue.push(callback); return queue.length; };
  globalThis.cancelAnimationFrame = () => {};

  try {
    const errors = [];
    const runtime = createGameRuntime({ audioEnabled: true, onRuntimeError: error => errors.push(error) });
    const unregister = runtime.registerSystem({ update() { throw new Error('system failed'); } });
    runtime.input.setControl('right', true);

    assert.equal(runtime.start(), true);
    queue.shift()(16); // establish the first frame timestamp
    queue.shift()(50); // the next fixed-step update invokes the failing system

    assert.equal(runtime.state.gameplay.paused, true);
    assert.equal(runtime.audio.paused, true, 'audio is suspended while the runtime is faulted');
    assert.equal(runtime.input.isDown('right'), false, 'held controls are released on failure');
    assert.equal(runtime.runtimeError?.message, 'system failed');
    assert.equal(errors.length, 1);
    assert.equal(queue.length, 1, 'the frame loop remains available for UI recovery');

    queue.shift()(66);
    assert.equal(errors.length, 1, 'a paused fault is not reported on every frame');

    unregister();
    assert.equal(runtime.resume(), true);
    assert.equal(runtime.state.gameplay.paused, false);
    assert.equal(runtime.audio.paused, false, 'audio resumes with the runtime');
    queue.shift()(82);
    assert.equal(runtime.runtimeError, null);
    runtime.dispose();
  } finally {
    globalThis.requestAnimationFrame = originalRequest;
    globalThis.cancelAnimationFrame = originalCancel;
  }
});

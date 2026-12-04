/** Buoyant, frame-rate independent swimming physics shared by every playable character. */
export const PLAYER_CONTROLS = Object.freeze({
  left: ['ArrowLeft', 'KeyA', 'a', 'A'],
  right: ['ArrowRight', 'KeyD', 'd', 'D'],
  jump: ['Space', 'ArrowUp', 'KeyW', ' ', 'w', 'W'],
  down: ['ArrowDown', 'KeyS', 's', 'S'],
  shoot: ['KeyX', 'KeyF', 'x', 'X', 'f', 'F']
});

const pw = p => p.width ?? p.w ?? 0;
const ph = p => p.height ?? p.h ?? 0;
const isOneWay = p => p.oneWay === true || p.isOneWay === true || p.type === 'oneWay';

export function inputDown(input, keys, action = null) {
  if (!input) return false;
  if (action && typeof input.isDown === 'function' && input.isDown(action)) return true;
  if (action && input[action] === true) return true;
  for (const key of keys) {
    if (typeof input.isDown === 'function' && input.isDown(key)) return true;
    if (typeof input.isKeyDown === 'function' && input.isKeyDown(key)) return true;
    if (input.keys?.[key] || input[key] === true) return true;
  }
  return false;
}

const approach = (value, target, amount) => value < target
  ? Math.min(target, value + amount)
  : Math.max(target, value - amount);

export class OrcaPhysics {
  constructor(options = {}) {
    this.moveSpeed = options.moveSpeed ?? 250;
    this.acceleration = options.acceleration ?? 1800;
    this.swimSpeed = options.swimSpeed ?? 230;
    this.swimAcceleration = options.swimAcceleration ?? 1400;
    this.waterDrag = options.waterDrag ?? 8;
    // Retained as readable compatibility settings; buoyant movement never applies gravity.
    this.gravity = 0;
    this.maxFallSpeed = this.swimSpeed;
    this.jumpVelocity = this.swimSpeed;
    this.airControl = 1;
    this.jumpWasDown = false;
  }

  resetTransientState(orca = null) {
    this.jumpWasDown = false;
    if (orca) {
      orca.currentFlowX = 0;
      orca.currentFlowY = 0;
      orca.currentSurfMultiplier = 1;
      orca.isSurfingCurrent = false;
    }
  }

  update(orca, deltaTime, input, platforms = [], hooks = {}) {
    const dt = Math.min(Math.max(deltaTime, 0), 1 / 30);
    const left = inputDown(input, PLAYER_CONTROLS.left, 'left');
    const right = inputDown(input, PLAYER_CONTROLS.right, 'right');
    const down = inputDown(input, PLAYER_CONTROLS.down, 'down');
    const jump = inputDown(input, PLAYER_CONTROLS.jump, 'jump');
    const jumpPressed = jump && !this.jumpWasDown;
    this.jumpWasDown = jump;

    const direction = (right ? 1 : 0) - (left ? 1 : 0);
    const verticalDirection = (down ? 1 : 0) - (jump ? 1 : 0);
    if (direction) orca.facing = direction;

    // Surf-enabled current fields provide a speed reward only when the player
    // deliberately swims with the flow. Normal current forces still provide
    // the underlying environmental push, and opposing input remains steerable.
    const flowX = Number.isFinite(orca.currentFlowX) ? orca.currentFlowX : 0;
    const flowY = Number.isFinite(orca.currentFlowY) ? orca.currentFlowY : 0;
    const flowLength = Math.hypot(flowX, flowY);
    const inputLength = Math.hypot(direction, verticalDirection);
    const alignment = flowLength > 0 && inputLength > 0
      ? (direction * flowX + verticalDirection * flowY) / (flowLength * inputLength)
      : 0;
    const configuredSurfMultiplier = Number.isFinite(orca.currentSurfMultiplier)
      ? Math.max(1, Math.min(1.4, orca.currentSurfMultiplier))
      : 1;
    const surfMultiplier = alignment >= 0.5 ? configuredSurfMultiplier : 1;
    orca.isSurfingCurrent = surfMultiplier > 1;

    const targetVx = direction * this.moveSpeed * orca.sizeScale * surfMultiplier;
    orca.vx = approach(orca.vx, targetVx, this.acceleration * dt);
    if (!direction) orca.vx *= Math.exp(-this.waterDrag * dt);

    const targetVy = verticalDirection * this.swimSpeed *
      (verticalDirection < 0 ? orca.jumpScale : 1) * surfMultiplier;
    orca.vy = approach(orca.vy, targetVy, this.swimAcceleration * dt);
    if (!verticalDirection) orca.vy *= Math.exp(-this.waterDrag * dt);
    if (jumpPressed) hooks.onJump?.();

    const previousTop = orca.y;
    const previousBottom = orca.y + orca.height;
    const previousLeft = orca.x;
    const previousRight = orca.x + orca.width;

    orca.x += orca.vx * dt;
    this.#resolveHorizontal(orca, platforms, previousLeft, previousRight);

    orca.y += orca.vy * dt;
    orca.grounded = false;
    this.#resolveVertical(orca, platforms, previousTop, previousBottom);
    // "Grounded" now means resting against a support surface, not being required
    // for movement. In open water the player remains buoyant with grounded=false.
    if (Math.abs(orca.vy) < 0.01) {
      const feet = orca.y + orca.height;
      orca.grounded = platforms.some(p =>
        orca.x + orca.width > p.x &&
        orca.x < p.x + pw(p) &&
        Math.abs(feet - p.y) <= 0.5
      );
    }
    orca.animationState = Math.abs(orca.vx) > 12 || Math.abs(orca.vy) > 12
      ? 'swim'
      : 'idle';
  }

  #resolveHorizontal(orca, platforms, previousLeft, previousRight) {
    for (const p of platforms) {
      if (isOneWay(p) || orca.y + orca.height <= p.y || orca.y >= p.y + ph(p)) continue;
      if (orca.vx > 0 && previousRight <= p.x && orca.x + orca.width > p.x) {
        orca.x = p.x - orca.width;
        orca.vx = 0;
      } else if (orca.vx < 0 && previousLeft >= p.x + pw(p) && orca.x < p.x + pw(p)) {
        orca.x = p.x + pw(p);
        orca.vx = 0;
      }
    }
  }

  #resolveVertical(orca, platforms, previousTop, previousBottom) {
    for (const p of platforms) {
      if (orca.x + orca.width <= p.x || orca.x >= p.x + pw(p)) continue;
      if (isOneWay(p)) {
        // One-way surfaces allow swimming upward through them, but stop downward movement.
        if (orca.vy <= 0) continue;
        if (previousBottom <= p.y + 2 && orca.y + orca.height >= p.y) {
          orca.y = p.y - orca.height;
          orca.vy = 0;
        }
        continue;
      }
      if (orca.vy > 0 && previousBottom <= p.y + 2 && orca.y + orca.height > p.y) {
        orca.y = p.y - orca.height;
        orca.vy = 0;
      } else if (orca.vy < 0 && previousTop >= p.y + ph(p) - 2 && orca.y < p.y + ph(p)) {
        orca.y = p.y + ph(p);
        orca.vy = 0;
      }
    }
  }
}

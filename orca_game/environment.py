"""Reusable environmental simulation shared by campaign levels.

The systems are data-driven: level code supplies zones, safe pockets, domes and
light networks; this module owns bounded simulation and per-diver state.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from collections.abc import Mapping, Sequence
from typing import Any

from .light_beams import trace_light_network
from .models import Player


def _same_typed_state(actual: Any, expected: Any) -> bool:
    """Match puzzle-state values without Python's bool/int aliasing."""
    return type(actual) is type(expected) and actual == expected


def _validate_finite_survival_values(
    zone: Sequence[int | float], *values: int | float, label: str,
) -> None:
    """Apply the shared finite-number contract for breath and pressure zones."""
    numbers = (*zone, *values)
    if len(zone) != 4 or not all(
        type(value) in (int, float) and math.isfinite(value) for value in numbers
    ):
        raise ValueError(f"{label} system values must be finite numbers")


def _validate_survival_thresholds(
    capacity: float,
    warning_at: float,
    grace_seconds: float,
    damage_interval_seconds: float,
    *,
    label: str,
) -> None:
    """Keep the shared warning, grace and repeating-damage bounds consistent."""
    if (warning_at < 0 or warning_at >= capacity
            or grace_seconds < 1.0 or damage_interval_seconds < 1.0):
        raise ValueError(f"Invalid {label} survival settings")


@dataclass(frozen=True, slots=True)
class BreathPocket:
    id: str
    x: float
    y: float
    width: float
    height: float


@dataclass(slots=True)
class BreathState:
    air: float
    grace_remaining: float
    damage_remaining: float
    warning_shown: bool = False


class BreathSystem:
    """Independent air budgets for any number of divers in an authored zone."""

    def __init__(
        self,
        *,
        zone: tuple[float, float, float, float],
        pockets: Sequence[BreathPocket],
        max_air: float = 100.0,
        drain_per_second: float = 4.0,
        refill_per_second: float = 40.0,
        warning_at: float = 30.0,
        grace_seconds: float = 5.0,
        damage_interval_seconds: float = 2.5,
    ) -> None:
        _validate_finite_survival_values(
            zone, max_air, drain_per_second, refill_per_second, warning_at,
            grace_seconds, damage_interval_seconds, label="Breath",
        )
        zx, zy, zw, zh = zone
        if zw <= 0 or zh <= 0 or max_air <= 0 or drain_per_second < 0:
            raise ValueError("Breath zone and air capacity must be positive")
        if refill_per_second <= 0:
            raise ValueError("Invalid breath survival settings")
        _validate_survival_thresholds(
            max_air, warning_at, grace_seconds, damage_interval_seconds,
            label="breath",
        )
        if not isinstance(pockets, Sequence) or isinstance(pockets, (str, bytes)) or not 1 <= len(pockets) <= 32:
            raise ValueError("Breath system requires between 1 and 32 pockets")
        pocket_ids: set[str] = set()
        for pocket in pockets:
            if (not isinstance(pocket, BreathPocket) or not pocket.id or pocket.id in pocket_ids
                    or any(type(value) not in (int, float) or not math.isfinite(value)
                           for value in (pocket.x, pocket.y, pocket.width, pocket.height))
                    or pocket.width <= 0 or pocket.height <= 0
                    or pocket.x < zx or pocket.y < zy
                    or pocket.x + pocket.width > zx + zw
                    or pocket.y + pocket.height > zy + zh):
                raise ValueError("Invalid breathing-pocket definition")
            pocket_ids.add(pocket.id)
        self.zone = tuple(float(value) for value in zone)
        self.pockets = tuple(pockets)
        self.max_air = float(max_air)
        self.drain_per_second = float(drain_per_second)
        self.refill_per_second = float(refill_per_second)
        # A caller may lower max_air without overriding the default warning
        # threshold. Keep the threshold meaningful for that smaller air tank.
        self.warning_at = min(float(warning_at), float(max_air) * 0.75)
        self.grace_seconds = float(grace_seconds)
        self.damage_interval_seconds = float(damage_interval_seconds)
        self.states: dict[int, BreathState] = {}

    @staticmethod
    def _overlaps(rect: tuple[float, float, float, float], player: Player) -> bool:
        x, y, width, height = rect
        return (player.x < x + width and player.x + player.width > x
                and player.y < y + height and player.y + player.height > y)

    def state_for(self, player_index: int) -> BreathState:
        if type(player_index) is not int or player_index < 0:
            raise ValueError("Player index must be a non-negative integer")
        if player_index not in self.states:
            self.states[player_index] = BreathState(
                self.max_air, self.grace_seconds, self.damage_interval_seconds
            )
        return self.states[player_index]

    def update(self, player: Player, delta_time: float, player_index: int = 0) -> dict[str, Any]:
        dt = max(0.0, float(delta_time))
        state = self.state_for(player_index)
        in_zone = self._overlaps(self.zone, player)
        pocket = next((
            item for item in self.pockets
            if self._overlaps((item.x, item.y, item.width, item.height), player)
        ), None) if in_zone else None
        damage = False
        if not in_zone:
            state.air = self.max_air
            state.grace_remaining = self.grace_seconds
            state.damage_remaining = self.damage_interval_seconds
            state.warning_shown = False
        elif pocket is not None:
            state.air = min(self.max_air, state.air + self.refill_per_second * dt)
            state.grace_remaining = self.grace_seconds
            state.damage_remaining = self.damage_interval_seconds
            if state.air > self.warning_at:
                state.warning_shown = False
        else:
            air_before_drain = state.air
            state.air = max(0.0, state.air - self.drain_per_second * dt)
            if state.air > 0:
                state.grace_remaining = self.grace_seconds
                state.damage_remaining = self.damage_interval_seconds
                if state.air > self.warning_at:
                    state.warning_shown = False
            elif air_before_drain > 0:
                # Start the grace period when the tank empties; do not also
                # consume that newly-started grace interval in the same tick.
                state.grace_remaining = self.grace_seconds
                state.damage_remaining = self.damage_interval_seconds
            elif state.grace_remaining > 0:
                state.grace_remaining = max(0.0, state.grace_remaining - dt)
            else:
                state.damage_remaining -= dt
                if state.damage_remaining <= 0:
                    state.damage_remaining = self.damage_interval_seconds
                    damage = True
        # Match the source system: depletion is a distinct state, not a
        # low-air warning. The warning clears when the tank reaches zero.
        warning = 0 < state.air <= self.warning_at
        warning_started = warning and not state.warning_shown
        # The source clears the warning when air is depleted or refilled above
        # the threshold, so a later low-air episode can announce again.
        state.warning_shown = warning
        return {
            "in_zone": in_zone, "pocket_id": pocket.id if pocket else None,
            "air": state.air, "max_air": self.max_air, "warning": warning,
            "warning_started": warning_started,
            "grace_remaining": state.grace_remaining,
            "damage_remaining": state.damage_remaining, "damage": damage,
        }

    def resume_state(self) -> dict[str, Any]:
        """Serialize independent per-diver air, grace and damage timers."""
        return {
            "version": 1,
            "states": {
                str(index): {
                    "air": state.air,
                    "grace_remaining": state.grace_remaining,
                    "damage_remaining": state.damage_remaining,
                    "warning_shown": state.warning_shown,
                }
                for index, state in sorted(self.states.items())
            },
        }

    def validate_resume_state(self, data: Any, *, coop: bool) -> bool:
        if not isinstance(data, dict) or set(data) != {"version", "states"} or data.get("version") != 1:
            return False
        states = data.get("states")
        if not isinstance(states, dict) or len(states) > (2 if coop else 1):
            return False
        allowed = {"0", "1"} if coop else {"0"}
        for index, saved in states.items():
            if index not in allowed or not isinstance(saved, dict) or set(saved) != {
                "air", "grace_remaining", "damage_remaining", "warning_shown"
            }:
                return False
            if type(saved["warning_shown"]) is not bool:
                return False
            limits = (
                ("air", self.max_air),
                ("grace_remaining", self.grace_seconds),
                ("damage_remaining", self.damage_interval_seconds),
            )
            for key, maximum in limits:
                value = saved[key]
                if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= maximum:
                    return False
        return True

    def restore_resume_state(self, data: Any, *, coop: bool) -> None:
        if not self.validate_resume_state(data, coop=coop):
            raise ValueError("Invalid Arctic breath resume state.")
        self.states = {
            int(index): BreathState(
                air=float(saved["air"]),
                grace_remaining=float(saved["grace_remaining"]),
                damage_remaining=float(saved["damage_remaining"]),
                warning_shown=saved["warning_shown"],
            )
            for index, saved in data["states"].items()
        }

    def reset(self, player_index: int | None = None) -> None:
        if player_index is None:
            self.states.clear()
        else:
            self.states.pop(player_index, None)


@dataclass(frozen=True, slots=True)
class DirectionalPressureField:
    """A sustained, device-gated directional force over a rectangular swim volume."""

    id: str
    x: float
    y: float
    width: float
    height: float
    vx: float
    vy: float
    strength: float = 1.0
    device_id: str | None = None
    device_value: bool | int | str | None = None


def apply_pressure_fields(
    fields: Sequence[DirectionalPressureField],
    states: Mapping[str, Any],
    actors: Sequence[Player | None],
    delta_time: float,
) -> None:
    """Apply continuous source-authored acceleration to divers inside active fields."""
    dt = max(0.0, min(float(delta_time), 0.05))
    if dt <= 0.0:
        return
    for field in fields:
        if field.device_id is not None and not _same_typed_state(
            states.get(field.device_id), field.device_value,
        ):
            continue
        for actor in actors:
            if actor is None or not (
                actor.x < field.x + field.width and actor.x + actor.width > field.x
                and actor.y < field.y + field.height and actor.y + actor.height > field.y
            ):
                continue
            actor.vx = max(-300.0, min(300.0,
                actor.vx + field.vx * field.strength * dt))
            actor.vy = max(-260.0, min(260.0,
                actor.vy + field.vy * field.strength * dt))


@dataclass(frozen=True, slots=True)
class PressureEmitter:
    """A pulse source that applies an impulse inside a directional cone."""

    id: str
    x: float
    y: float
    direction: tuple[float, float]
    range: float
    half_angle: float
    strength: float
    cooldown: float = 0.0


@dataclass(frozen=True, slots=True)
class PressureRelay:
    """A downstream pressure outlet activated by a connected emitter."""

    id: str
    x: float
    y: float
    direction: tuple[float, float]
    range: float
    half_angle: float
    strength_multiplier: float = 1.0


class PressureNetwork:
    """Reusable, bounded emitter-to-relay pulse simulation.

    A pulse affects each actor at most once per stage and follows only the
    explicitly authored emitter-to-relay connection; relay output is not
    recursively routed back through the network.
    """

    def __init__(
        self,
        emitter: PressureEmitter,
        relays: Sequence[PressureRelay] = (),
        *,
        max_horizontal_speed: float = 360.0,
        max_vertical_speed: float = 300.0,
    ) -> None:
        self._validate_source(emitter.id, emitter.x, emitter.y, emitter.direction,
                             emitter.range, emitter.half_angle, emitter.strength)
        if emitter.cooldown < 0 or not math.isfinite(emitter.cooldown):
            raise ValueError("Pressure emitter cooldown must be finite and non-negative")
        if len({relay.id for relay in relays}) != len(relays):
            raise ValueError("Pressure relay IDs must be unique")
        for relay in relays:
            self._validate_source(relay.id, relay.x, relay.y, relay.direction,
                                  relay.range, relay.half_angle, relay.strength_multiplier)
            if relay.strength_multiplier < 0:
                raise ValueError("Pressure relay strength multiplier must be non-negative")
        if (not math.isfinite(max_horizontal_speed) or max_horizontal_speed <= 0
                or not math.isfinite(max_vertical_speed) or max_vertical_speed <= 0):
            raise ValueError("Pressure network speed limits must be finite and positive")
        self.emitter = emitter
        self.relays = tuple(relays)
        self.max_horizontal_speed = float(max_horizontal_speed)
        self.max_vertical_speed = float(max_vertical_speed)

    @staticmethod
    def _validate_source(
        source_id: str, x: float, y: float, direction: tuple[float, float],
        reach: float, half_angle: float, strength: float,
    ) -> None:
        values = (x, y, *direction, reach, half_angle, strength)
        if not source_id or len(direction) != 2 or any(
            type(value) not in (int, float) or not math.isfinite(value) for value in values
        ):
            raise ValueError("Pressure source geometry must contain finite values and an ID")
        if reach < 0 or not 0 <= half_angle <= math.pi or strength < 0:
            raise ValueError("Pressure source range, angle or strength is invalid")
        if math.hypot(*direction) <= 1e-9:
            raise ValueError("Pressure source direction must be non-zero")

    @staticmethod
    def inside_cone(
        source: PressureEmitter | PressureRelay, target: tuple[float, float]
    ) -> bool:
        dx, dy = target[0] - source.x, target[1] - source.y
        distance = math.hypot(dx, dy)
        if distance > source.range:
            return False
        if distance < 1.0:
            return True
        direction_length = math.hypot(*source.direction)
        dot = (dx * source.direction[0] + dy * source.direction[1]) / (
            distance * direction_length
        )
        return dot >= math.cos(source.half_angle)

    def _apply_impulse(
        self, source: PressureEmitter | PressureRelay, actor: Player | None, strength: float
    ) -> bool:
        if actor is None or not self.inside_cone(source, (actor.center_x, actor.center_y)):
            return False
        direction_length = math.hypot(*source.direction)
        actor.vx = max(-self.max_horizontal_speed, min(
            self.max_horizontal_speed,
            actor.vx + source.direction[0] / direction_length * strength,
        ))
        actor.vy = max(-self.max_vertical_speed, min(
            self.max_vertical_speed,
            actor.vy + source.direction[1] / direction_length * strength,
        ))
        return True

    def fire(self, actors: Sequence[Player | None]) -> list[dict[str, object]]:
        """Apply one pulse and return render-ready records for each active stage."""
        emitter = self.emitter
        emitter_hits = sum(
            self._apply_impulse(emitter, actor, emitter.strength) for actor in actors
        )
        bursts: list[dict[str, object]] = [{
            "emitter_id": emitter.id, "relay_id": None,
            "x": emitter.x, "y": emitter.y, "direction": emitter.direction,
            "strength": emitter.strength, "affected_players": emitter_hits,
        }]
        for relay in self.relays:
            if not self.inside_cone(emitter, (relay.x, relay.y)):
                continue
            strength = emitter.strength * relay.strength_multiplier
            relay_hits = sum(
                self._apply_impulse(relay, actor, strength) for actor in actors
            )
            bursts.append({
                "emitter_id": emitter.id, "relay_id": relay.id,
                "x": relay.x, "y": relay.y, "direction": relay.direction,
                "strength": strength, "affected_players": relay_hits,
            })
        return bursts


@dataclass(frozen=True, slots=True)
class PressureDome:
    id: str
    x: float
    y: float
    width: float
    height: float
    device_id: str | None = None
    device_value: bool | int | str | None = None


class PressureDepthSystem:
    """Reusable per-diver crush-depth exposure with conditional safe domes."""

    def __init__(
        self,
        zone: tuple[float, float, float, float],
        domes: Sequence[PressureDome],
        *,
        max_exposure: float = 100.0,
        exposure_per_second: float = 16.0,
        recovery_per_second: float = 32.0,
        warning_at: float = 60.0,
        grace_seconds: float = 5.0,
        damage_interval_seconds: float = 2.5,
    ) -> None:
        _validate_finite_survival_values(
            zone, max_exposure, exposure_per_second, recovery_per_second, warning_at,
            grace_seconds, damage_interval_seconds, label="Pressure",
        )
        zx, zy, zw, zh = zone
        if zw <= 0 or zh <= 0:
            raise ValueError("Pressure zone bounds must be positive")
        if max_exposure <= 0 or exposure_per_second <= 0 or recovery_per_second <= 0:
            raise ValueError("Invalid pressure survival settings")
        _validate_survival_thresholds(
            max_exposure, warning_at, grace_seconds, damage_interval_seconds,
            label="pressure",
        )
        if not isinstance(domes, Sequence) or isinstance(domes, (str, bytes)) or not 1 <= len(domes) <= 12:
            raise ValueError("Pressure system requires between 1 and 12 domes")
        dome_ids: set[str] = set()
        for dome in domes:
            if (not isinstance(dome, PressureDome) or not dome.id or dome.id in dome_ids
                    or any(type(value) not in (int, float) or not math.isfinite(value)
                           for value in (dome.x, dome.y, dome.width, dome.height))
                    or dome.width <= 0 or dome.height <= 0
                    or dome.x < zx or dome.y < zy
                    or dome.x + dome.width > zx + zw
                    or dome.y + dome.height > zy + zh
                    or (dome.device_id is not None and (
                        not isinstance(dome.device_id, str) or not dome.device_id
                        or type(dome.device_value) not in (bool, int, str)
                    ))):
                raise ValueError("Invalid pressure dome definition")
            dome_ids.add(dome.id)
        self.zone = tuple(float(value) for value in zone)
        self.domes = tuple(domes)
        self.max_exposure = float(max_exposure)
        self.exposure_per_second = float(exposure_per_second)
        self.recovery_per_second = float(recovery_per_second)
        self.warning_at = float(warning_at)
        self.grace_seconds = float(grace_seconds)
        self.damage_interval_seconds = float(damage_interval_seconds)
        self.exposure = 0.0
        self.grace_remaining = 0.0
        self.damage_cooldown = 0.0
        self.warning = False
        self.dome_id: str | None = None

    def reset(self) -> None:
        self.exposure = self.grace_remaining = self.damage_cooldown = 0.0
        self.warning = False
        self.dome_id = None

    @staticmethod
    def _overlaps(rect: tuple[float, float, float, float], player: Player) -> bool:
        x, y, width, height = rect
        return (player.x < x + width and player.x + player.width > x
                and player.y < y + height and player.y + player.height > y)

    def update(self, player: Player, delta_time: float, puzzle_states: Mapping[str, Any]) -> dict[str, Any]:
        dt = max(0.0, float(delta_time))
        in_zone = self._overlaps(self.zone, player)
        dome = next((
            item for item in self.domes
            if self._overlaps((item.x, item.y, item.width, item.height), player)
            and (item.device_id is None or _same_typed_state(
                puzzle_states.get(item.device_id), item.device_value,
            ))
        ), None) if in_zone else None
        previous_exposure, previous_warning = self.exposure, self.warning
        damage = False
        if not in_zone or dome is not None:
            self.exposure = max(0.0, self.exposure - self.recovery_per_second * dt)
        else:
            self.exposure = min(self.max_exposure, self.exposure + self.exposure_per_second * dt)
            if self.exposure >= self.max_exposure:
                if previous_exposure < self.max_exposure:
                    self.grace_remaining = self.grace_seconds
                    self.damage_cooldown = 0.0
                elif self.grace_remaining > 0:
                    self.grace_remaining = max(0.0, self.grace_remaining - dt)
                    if self.grace_remaining == 0:
                        self.damage_cooldown = self.damage_interval_seconds
                        damage = True
                else:
                    self.damage_cooldown -= dt
                    if self.damage_cooldown <= 0:
                        self.damage_cooldown = self.damage_interval_seconds
                        damage = True
        if self.exposure < self.max_exposure:
            self.grace_remaining = self.damage_cooldown = 0.0
        self.warning = self.exposure >= self.warning_at
        self.dome_id = dome.id if dome else None
        return {
            "in_zone": in_zone, "protected": dome is not None,
            "dome_id": self.dome_id, "exposure": self.exposure,
            "max_exposure": self.max_exposure, "warning": self.warning,
            "warning_started": self.warning and not previous_warning,
            "critical": self.exposure >= self.max_exposure,
            "grace_remaining": self.grace_remaining, "damage": damage,
            "recovering": self.exposure < previous_exposure,
        }


@dataclass(frozen=True, slots=True)
class GlowSource:
    id: str
    x: float
    y: float
    radius: float = 150.0
    colour: tuple[int, int, int] = (91, 220, 226)
    intensity: float = 0.55


class BioluminescenceSystem:
    """Bounded local light emitters derived from authored world-space sources."""

    def __init__(self, sources: Sequence[GlowSource] = ()) -> None:
        self.sources = tuple(
            item for item in sources
            if isinstance(item, GlowSource)
            and all(math.isfinite(value) for value in (item.x, item.y, item.radius, item.intensity))
            and item.radius > 0 and 0 <= item.intensity <= 1
            and len(item.colour) == 3 and all(type(channel) is int and 0 <= channel <= 255 for channel in item.colour)
        )[:64]

    @classmethod
    def from_decorations(cls, decorations: Sequence[Any]) -> "BioluminescenceSystem":
        # Authored decoration kinds provide local light landmarks in every
        # campaign realm. These emitters are visual-only and remain bounded.
        palette = {
            # Coral Coast
            "coral": ((255, 164, 125), 105.0), "coral-arch": ((255, 183, 132), 145.0),
            "coral-tower": ((255, 151, 119), 155.0), "reef-fan": ((117, 230, 211), 130.0),
            "shell-bed": ((255, 218, 164), 120.0), "bubble-column": ((125, 226, 242), 145.0),
            # Sunken Ruins
            "mosaic": ((235, 196, 120), 150.0), "sunken-vault": ((231, 180, 105), 175.0),
            # Deep Sea Trench
            "crystal": ((111, 178, 255), 175.0), "abyss-crystal": ((135, 125, 255), 205.0),
            "angler": ((123, 236, 213), 190.0), "angler-lantern": ((123, 236, 213), 210.0),
            "rift-portal": ((173, 132, 255), 190.0), "rift-spire": ((145, 130, 255), 150.0),
            "glow-sponge": ((111, 220, 210), 170.0),
            # Kelp Forest
            "flower": ((174, 237, 142), 125.0), "forest-flower": ((164, 235, 126), 150.0),
            "kelp": ((111, 231, 160), 135.0), "root-pillar": ((139, 218, 151), 145.0),
            "root-tree": ((160, 235, 164), 185.0), "leaf-canopy": ((177, 229, 141), 155.0),
            # Arctic Ice Shelf
            "aurora-ribbon": ((116, 225, 255), 205.0), "frozen-cave": ((135, 194, 255), 175.0),
            "glacier-spire": ((164, 215, 255), 185.0), "ice-crystal": ((151, 224, 255), 160.0),
            "ice-arch": ((155, 215, 255), 145.0),
            # Hadal Depths
            "hadal-chimney": ((255, 150, 100), 175.0), "pressure-rift": ((185, 128, 255), 190.0),
            "vent-stack": ((255, 166, 112), 145.0), "biolume-pillar": ((120, 223, 212), 165.0),
            # Nordic Realms
            "rune-stones": ((154, 193, 255), 155.0), "rune-arch": ((167, 193, 255), 175.0),
            "seal": ((206, 177, 255), 145.0), "fjord-bridge": ((145, 214, 235), 135.0),
        }
        sources = []
        for index, decoration in enumerate(decorations):
            kind = getattr(decoration, "kind", "")
            if kind not in palette:
                continue
            colour, radius = palette[kind]
            sources.append(GlowSource(
                f"decoration-{index}-{kind}", float(decoration.x),
                float(decoration.y) - 24.0, radius, colour, 0.5
            ))
        return cls(sources)

    def visible_sources(self, camera: Any, viewport_width: int, viewport_height: int) -> tuple[tuple[GlowSource, float, float], ...]:
        visible = []
        for source in self.sources:
            x, y = camera.world_to_screen(source.x, source.y)
            if -source.radius <= x <= viewport_width + source.radius and -source.radius <= y <= viewport_height + source.radius:
                visible.append((source, x, y))
        return tuple(visible)


class LightPropagationSystem:
    """Stateful facade for the shared bounded reflection/refraction ray tracer."""

    def __init__(self, network: Mapping[str, Any] | None = None) -> None:
        self.network = network
        self.obstacles: tuple[Any, ...] = ()
        self.result: dict[str, list[dict[str, Any]]] = {"segments": [], "receivers": []}

    def configure(self, network: Mapping[str, Any] | None, obstacles: Sequence[Any] = ()) -> dict[str, list[dict[str, Any]]]:
        self.network = network
        self.obstacles = tuple(obstacles)
        return self.update({})

    def update(self, states: Mapping[str, Any], dynamic_obstacles: Sequence[Any] = ()) -> dict[str, list[dict[str, Any]]]:
        obstacles = self.obstacles + tuple(dynamic_obstacles)
        self.result = trace_light_network(self.network, states, obstacles)
        return self.result


@dataclass(frozen=True, slots=True)
class TrenchLight:
    """One bounded world-space light used by the Deep Sea Trench darkness layer."""

    id: str
    x: float
    y: float
    radius: float
    kind: str


class TrenchLightingSystem:
    """Source-parity light roster and bounded visibility polygons for Levels 7–9."""

    AMBIENT_ALPHA = 0.72
    PLAYER_RADIUS = 184.0
    SPORE_RADIUS = 96.0
    MAX_LIGHTS = 12
    MAX_PLAYER_LIGHTS = 2
    MAX_AUTHORED_LIGHTS = 8
    MAX_RADIUS = 280.0
    def __init__(self, authored_sources: Sequence[Any] = ()) -> None:
        sources: list[TrenchLight] = []
        seen_ids: set[str] = set()
        for item in authored_sources:
            try:
                source = TrenchLight(item.id, item.x, item.y, item.radius, item.kind)
            except AttributeError as error:
                raise ValueError("Invalid authored trench light source") from error
            if (
                not isinstance(source.id, str) or not source.id
                or not isinstance(source.kind, str) or not source.kind
                or source.id in seen_ids
                or any(
                    type(value) not in (int, float) or not math.isfinite(value)
                    for value in (source.x, source.y, source.radius)
                )
                or not 0 < source.radius <= self.MAX_RADIUS
            ):
                raise ValueError("Invalid authored trench light source")
            seen_ids.add(source.id)
            sources.append(source)
        if len(sources) > self.MAX_AUTHORED_LIGHTS:
            raise ValueError("Trench lighting profile exceeds the authored source limit")
        self.enabled = bool(sources)
        self.ambient_alpha = (
            max(0.0, min(1.0, float(self.AMBIENT_ALPHA)))
            if self.enabled else 0.0
        )
        self.authored_sources = tuple(sources)

    def sources_for(
        self, players: Sequence[Player | None], projectiles: Sequence[Any] = ()
    ) -> tuple[TrenchLight, ...]:
        if not self.enabled:
            return ()
        lights: list[TrenchLight] = []
        for index, player in enumerate(players):
            if len(lights) >= self.MAX_PLAYER_LIGHTS:
                break
            if player is not None:
                player_radius = max(1.0, min(
                    float(self.MAX_RADIUS), float(self.PLAYER_RADIUS),
                ))
                lights.append(TrenchLight(
                    f"player-lantern-{index}", player.center_x, player.center_y,
                    player_radius, "lantern",
                ))
        for source in self.authored_sources[:self.MAX_AUTHORED_LIGHTS]:
            if len(lights) >= self.MAX_LIGHTS:
                break
            lights.append(source)
        for index, projectile in enumerate(projectiles):
            if len(lights) >= self.MAX_LIGHTS:
                break
            if projectile is None or not getattr(projectile, "alive", False):
                continue
            spore_radius = max(1.0, min(
                float(self.MAX_RADIUS), float(self.SPORE_RADIUS),
            ))
            lights.append(TrenchLight(
                f"glow-spore-{index}", float(projectile.x), float(projectile.y),
                spore_radius, "spore",
            ))
        return tuple(lights)

    @staticmethod
    def visibility_polygon(
        light: TrenchLight, obstacles: Sequence[Any] = (), ray_count: int = 32
    ) -> tuple[tuple[float, float], ...]:
        """Cast bounded rays at uniform angles and every blocking rectangle corner."""
        if light.radius <= 0 or ray_count < 8:
            return ()
        rectangles: list[tuple[float, float, float, float]] = []
        angles = [index * math.tau / ray_count for index in range(ray_count)]
        for obstacle in obstacles:
            if isinstance(obstacle, Mapping):
                if obstacle.get("blocksLight", True) is False:
                    continue
                x = float(obstacle.get("x", 0))
                y = float(obstacle.get("y", 0))
                width = float(obstacle.get("width", obstacle.get("w", 0)))
                height = float(obstacle.get("height", obstacle.get("h", 0)))
            else:
                if getattr(obstacle, "blocksLight", True) is False:
                    continue
                x = float(getattr(obstacle, "x", 0))
                y = float(getattr(obstacle, "y", 0))
                width = float(getattr(obstacle, "width", getattr(obstacle, "w", 0)))
                height = float(getattr(obstacle, "height", getattr(obstacle, "h", 0)))
            if width <= 0 or height <= 0:
                continue
            rectangles.append((x, y, width, height))
            for cx, cy in ((x, y), (x + width, y), (x + width, y + height), (x, y + height)):
                angle = math.atan2(cy - light.y, cx - light.x)
                angles.extend((angle - 0.0001, angle, angle + 0.0001))
        points = []
        for angle in sorted(angles):
            dx, dy = math.cos(angle), math.sin(angle)
            distance = min(light.radius, TrenchLightingSystem.MAX_RADIUS)
            for x, y, width, height in rectangles:
                near, far = 0.0, distance
                for origin, velocity, minimum, maximum in (
                    (light.x, dx, x, x + width), (light.y, dy, y, y + height)
                ):
                    if abs(velocity) < 1e-6:
                        if origin < minimum or origin > maximum:
                            near, far = distance, -1.0
                            break
                        continue
                    a, b = (minimum - origin) / velocity, (maximum - origin) / velocity
                    if a > b:
                        a, b = b, a
                    near, far = max(near, a), min(far, b)
                if near <= far and near > 1e-6:
                    distance = min(distance, near)
            points.append((light.x + dx * distance, light.y + dy * distance))
        return tuple(points)

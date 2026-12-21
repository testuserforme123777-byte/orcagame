"""Level 1 puzzle devices ported from src/worlds/puzzle-data.js."""

from __future__ import annotations

from dataclasses import dataclass
import math

from .models import Player
from .movable_objects import MagneticFieldSpec, MovableObjectSet, ObjectSpec, inside_plate
from .ecosystem_fields import FieldSpec, FieldTarget, evaluate_fields, RESPONSE_TAGS
from .school_runtime import AuthoredSchoolRuntime, SchoolMemberRuntime
from .predator_prey import (
    MAX_PROCESSED_EVENT_IDS,
    create_species_registry, create_hunt_relationships, step_predator_prey_frame,
    commit_predator_prey_frame, resolve_hunt_outcome, apply_hunt_outcome_to_roster,
    step_prey_lifecycle_recovery, step_prey_recovery_grace,
)
from .light_beams import trace_light_network


def _same_typed_state(actual: object, expected: object) -> bool:
    """Compare authored puzzle states without Python's bool/int aliasing."""
    return type(actual) is type(expected) and actual == expected


def _segment_intersects_rect(start, end, rect):
    """Return whether a world-space segment intersects an x/y/w/h rectangle."""
    x, y, width, height = rect
    dx, dy = end[0] - start[0], end[1] - start[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, start[0] - x), (dx, x + width - start[0]),
                 (-dy, start[1] - y), (dy, y + height - start[1])):
        if p == 0:
            if q < 0:
                return False
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return False
    return True


@dataclass(frozen=True, slots=True)
class PuzzleDevice:
    id: str
    x: float
    y: float
    label: str
    requires: tuple[tuple[str, bool], ...] = ()
    shootable: bool = False
    hidden: bool = False


@dataclass(slots=True)
class CurrentField:
    x: float
    y: float
    width: float
    height: float
    vx: float
    vy: float
    surf_multiplier: float
    when: str


LEVEL_ONE_DEVICES = (
    PuzzleDevice("outer-bud", 620, 385, "Outer coral bud"),
    PuzzleDevice(
        "bubble-vent", 850, 430, "Wake the bubble gate",
        (("outer-bud", True),),
    ),
    PuzzleDevice(
        "seedshot-bud", 1100, 345, "Seedshot coral bud",
        (("outer-bud", True),), shootable=True,
    ),
    PuzzleDevice(
        "shell-organism", 1510, 260, "Open the shell nursery",
        (("bubble-vent", True),),
    ),
    PuzzleDevice("nursery-bud", 2130, 395, "Nursery coral bud"),
    PuzzleDevice("reef-anemone", 3020, 255, "Wake the reef anemone"),
    PuzzleDevice("gate-bud", 3900, 375, "Final coral bud"),
)

REQUIRED_LEVEL_ONE_DEVICES = (
    "outer-bud",
    "bubble-vent",
    "shell-organism",
    "nursery-bud",
    "reef-anemone",
    "gate-bud",
)

LEVEL_ONE_CURRENTS = (
    CurrentField(680, 245, 760, 180, 82, -18, 1.28, "outer-bud"),
    CurrentField(1540, 250, 520, 190, 62, 24, 1.28, "shell-organism"),
    CurrentField(2170, 245, 770, 190, 88, -18, 1.28, "nursery-bud"),
    CurrentField(3070, 250, 760, 190, 66, 24, 1.28, "reef-anemone"),
)


class LevelOnePuzzle:
    """Small deterministic subset for the first authored puzzle."""

    interaction_radius = 112.0

    def __init__(self) -> None:
        self.devices = LEVEL_ONE_DEVICES
        self.states = {device.id: False for device in self.devices}
        self.school_actor = AuthoredSchoolRuntime.for_campaign_level(1)
        self.shootable_remaining = 0.0
        self.nearby: PuzzleDevice | None = None
        self.last_hint = ""
        self.boss_window_seconds = 0.0
        self.boss_weakness_label = "Coral Warden core"
        self.boss_weakness_window_seconds = 2.2

    @property
    def completed(self) -> bool:
        return all(self.states[device_id] for device_id in REQUIRED_LEVEL_ONE_DEVICES)

    @property
    def progress(self) -> tuple[int, int]:
        solved = sum(self.states[device_id] for device_id in REQUIRED_LEVEL_ONE_DEVICES)
        return solved, len(REQUIRED_LEVEL_ONE_DEVICES)

    def nearest(self, player: Player) -> PuzzleDevice | None:
        best: PuzzleDevice | None = None
        best_distance = self.interaction_radius
        for device in self.devices:
            if device.shootable or self.states[device.id]:
                continue
            distance = math.hypot(player.center_x - device.x, player.center_y - device.y)
            if distance <= best_distance:
                best = device
                best_distance = distance
        self.nearby = best
        return best

    def interact(self, player: Player) -> str:
        device = self.nearest(player)
        if device is None:
            self.last_hint = "Swim closer to a coral device."
            return self.last_hint

        unmet = next(
            (
                device_id
                for device_id, expected in device.requires
                if self.states.get(device_id) is not expected
            ),
            None,
        )
        if unmet:
            if device.id == "bubble-vent":
                self.last_hint = "Awaken the outer coral bud first."
            else:
                self.last_hint = "Open the bubble gate before entering the shell nursery."
            return self.last_hint

        self.states[device.id] = True
        self.last_hint = f"{device.label} awakened."
        return self.last_hint

    def update_currents(self, player: Player) -> None:
        player.current_flow_x = 0.0
        player.current_flow_y = 0.0
        player.current_surf_multiplier = 1.0
        for current in LEVEL_ONE_CURRENTS:
            if not self.states[current.when]:
                continue
            inside = (
                current.x <= player.center_x <= current.x + current.width
                and current.y <= player.center_y <= current.y + current.height
            )
            if inside:
                player.current_flow_x = current.vx
                player.current_flow_y = current.vy
                player.current_surf_multiplier = current.surf_multiplier
                return

    def activate_seedshot_bud(self) -> bool:
        if not self.states["outer-bud"]:
            self.last_hint = "Awaken the outer coral bud before firing a seedshot."
            return False
        self.states["seedshot-bud"] = True
        self.shootable_remaining = 14.0
        self.last_hint = "Seedshot coral shelf grown."
        return True

    def sonar(self, player: Player) -> tuple[str, ...]:
        """Open the Coral Warden weakness window after the heart sequence."""
        if self.completed:
            self.boss_window_seconds = self.boss_weakness_window_seconds
            self.last_hint = "CORAL WARDEN CORE EXPOSED — FIRE!"
        else:
            self.last_hint = "Sonar sweep complete. The coral hearts are still dormant."
        return ()

    def is_boss_vulnerable(self) -> bool:
        return self.boss_window_seconds > 0.0

    def update(self, delta_time: float, players=()) -> None:
        self.boss_window_seconds = max(
            0.0, self.boss_window_seconds - max(0.0, float(delta_time))
        )
        if self.school_actor is not None:
            self.school_actor.update(delta_time, self.states, players)
        if self.shootable_remaining > 0:
            self.shootable_remaining = max(0.0, self.shootable_remaining - delta_time)
            if self.shootable_remaining == 0:
                self.states["seedshot-bud"] = False



# Coral Coast — Dive 2 (Anemone Gardens)
LEVEL_TWO_SEQUENCE = ("blue-anemone", "crosscurrent-anemone", "hollow-anemone")
LEVEL_TWO_REQUIRED_STATES = (
    ("blue-anemone", True),
    ("crosscurrent-anemone", True),
    ("hollow-anemone", True),
    ("garden-lantern", True),
    ("garden-shell-weight", 2),
    ("shell-plate", True),
)
REQUIRED_LEVEL_TWO = tuple(device_id for device_id, _ in LEVEL_TWO_REQUIRED_STATES)
LEVEL_TWO_DEVICES = (
    PuzzleDevice("blue-anemone", 700, 390, "Blue basin anemone"),
    PuzzleDevice("crosscurrent-anemone", 2100, 255, "Crosscurrent anemone"),
    PuzzleDevice("hollow-anemone", 3300, 390, "Lantern hollow anemone"),
    PuzzleDevice("shell-plate", 3070, 430, "Pearl-shell pressure plate"),
    PuzzleDevice("garden-flee-lamp", 3120, 300, "Switch the garden flee-light lamp"),
    PuzzleDevice("garden-lantern", 4100, 270, "Light the garden lantern"),
)
LEVEL_TWO_OPTIONAL_DEVICES = (
    PuzzleDevice("garden-resonator", 1420, 292, "Garden resonance crystal"),
    PuzzleDevice("garden-ecosystem-plate", 3650, 420, "Glowfish garden plate"),
    PuzzleDevice("garden-ecosystem-cache", 4050, 220, "Glowfish garden cache"),
    PuzzleDevice("garden-harmony-fallback", 1680, 330, "Solo harmony release"),
    PuzzleDevice("garden-harmony-cache", 1900, 330, "Harmony duet cache"),
)
LEVEL_TWO_SCHOOL_BOUNDS = (0.0, 0.0, 4500.0, 720.0)
LEVEL_TWO_SCHOOL_MEMBER_MARGIN = 20.0


def _level_two_device_position(device_id: str) -> tuple[float, float]:
    device = next(
        (item for item in LEVEL_TWO_DEVICES + LEVEL_TWO_OPTIONAL_DEVICES
         if item.id == device_id),
        None,
    )
    if device is None:
        raise KeyError(f"Unknown Level 2 authored device: {device_id}")
    return float(device.x), float(device.y)


_shell_plate_x, _shell_plate_y = _level_two_device_position("shell-plate")
_garden_plate_x, _garden_plate_y = _level_two_device_position("garden-ecosystem-plate")
LEVEL_TWO_CURRENT = CurrentField(3140, 330, 330, 140, 170, -90, 1.24, "shell-plate")
LEVEL_TWO_ECOSYSTEM_FIELDS = ({
    "id": "garden-cache-school-attractor", "type": "attract", "shape": "circle",
    "center": [_garden_plate_x, _garden_plate_y], "radius": 520, "strength": 24,
    "falloff": "smoothstep", "targets": ["attractible"],
    "source_id": "shell-plate", "max_acceleration": 24,
}, {
    "id": "garden-flee-lamp-field", "type": "flee_light", "shape": "circle",
    "center": [3260, 420], "radius": 440, "strength": 52,
    "falloff": "smoothstep", "targets": ["flee_light"],
    "source_id": "garden-flee-lamp", "occlusion": "solid_geometry",
    "max_acceleration": 52,
},)
PEARL_SHELL_SPEC = ObjectSpec(
    "garden-shell-weight", 64, 46, (2860, 3080, 405, 455),
    ((2870, 430), (2970, 430), (_shell_plate_x, _shell_plate_y)), snap_radius=34,
    requires=(("crosscurrent-anemone", True),),
)
PEARL_SHELL_PLATE = (_shell_plate_x, _shell_plate_y, 76.0, 62.0)
GARDEN_ECOSYSTEM_PLATE_RADIUS = 58.0


class LevelTwoPuzzle:
    """Anemone Gardens route plus optional crystal, glowfish and harmony systems."""

    interaction_radius = 112.0
    shell_stops = ((2870.0, 430.0), (2970.0, 430.0), (3070.0, 430.0))
    school_anchor = (430.0, 320.0)
    school_speed = 145.0
    school_follow_speed = 230.0
    school_follow_distance = 50.0
    school_follow_height = 0.0
    school_call_radius = 900.0
    school_call_duration_seconds = 8.0
    call_cooldown_seconds = 0.56
    call_wave_duration_seconds = 0.72
    contact_response_wave_duration_seconds = 0.62
    call_wave_growth_per_second = 1000.0 / 22.0
    harmony_window_seconds = 0.7
    school_bob_period_seconds = 0.28
    school_bounds = LEVEL_TWO_SCHOOL_BOUNDS
    school_member_margin = LEVEL_TWO_SCHOOL_MEMBER_MARGIN
    school_route = (
        (700.0, 390.0, "blue-anemone"),
        (2100.0, 255.0, "crosscurrent-anemone"),
        (3070.0, 430.0, "shell-plate"),
        (3300.0, 390.0, "hollow-anemone"),
        (4100.0, 270.0, "garden-lantern"),
    )

    def __init__(self, ecosystem_fields=None,
                 school_response_tags=("attractible", "repellible", "lureable", "flee_light"),
                 predator_prey=None) -> None:
        self.states: dict[str, bool | int] = {
            "blue-anemone": False, "crosscurrent-anemone": False,
            "hollow-anemone": False, "garden-lantern": False,
            "garden-shell-weight": 0, "shell-plate": False,
            "garden-resonator": False, "garden-flee-lamp": False, "garden-ecosystem-plate": False,
            "garden-ecosystem-cache": False, "garden-harmony-fallback": False,
            "garden-harmony-cache": False,
        }
        self._static_devices = LEVEL_TWO_DEVICES
        self._optional_devices = LEVEL_TWO_OPTIONAL_DEVICES
        self.sequence_index = 0
        self.nearby: PuzzleDevice | None = None
        self.last_hint = ""
        self.school_x, self.school_y = self.school_anchor
        self.school_runtime = SchoolMemberRuntime(
            school_id="level-two-glowfish",
            members=[
                {"id": f"glowfish-{index}", "x": self.school_anchor[0] + (index - 2) * 9, "y": self.school_anchor[1]}
                for index in range(5)
            ],
            safe_points=[
                {"id": "garden-north", "x": 3700.0, "y": 300.0},
                {"id": "garden-south", "x": 3700.0, "y": 540.0},
                {"id": "garden-east", "x": 3920.0, "y": 420.0},
                {"id": "garden-west", "x": 3420.0, "y": 420.0},
                {"id": "garden-deep", "x": 3650.0, "y": 600.0},
            ],
            bounds=self.school_bounds,
            anchor={"x": self.school_anchor[0], "y": self.school_anchor[1]},
        )
        self.school_follow_seconds = 0.0
        self.school_owner_index: int | None = None
        self.school_plate_seconds = 0.0
        self.predator_prey_runtime = None
        if predator_prey is not None:
            self.predator_prey_runtime = self._create_predator_prey_runtime(predator_prey)
        self.elapsed_seconds = 0.0
        self.call_cooldowns_seconds: dict[int, float] = {}
        self.call_history_seconds: list[tuple[int, str, float]] = []
        self.call_waves_seconds: list[tuple[float, float, str, int, float]] = []
        self.harmony_fallback_revealed = False
        self.harmony_cache_revealed = False
        self.shell_objects = MovableObjectSet((PEARL_SHELL_SPEC,))
        self.shell_positions = self.shell_objects.positions
        if not isinstance(school_response_tags, (tuple, list, set, frozenset)) or any(
            not isinstance(tag, str) or tag not in RESPONSE_TAGS for tag in school_response_tags
        ):
            raise ValueError("school response tags must contain known ecosystem response tags")
        if len(set(school_response_tags)) != len(school_response_tags):
            raise ValueError("school response tags must be unique")
        if "field_immune" in school_response_tags and len(school_response_tags) > 1:
            raise ValueError("field_immune cannot be combined with other school response tags")
        self.school_response_tags = frozenset(school_response_tags)
        if ecosystem_fields is None:
            ecosystem_fields = LEVEL_TWO_ECOSYSTEM_FIELDS
        if not isinstance(ecosystem_fields, (tuple, list)) or len(ecosystem_fields) > 16:
            raise ValueError("ecosystem fields must be a sequence of at most 16 definitions")
        self.ecosystem_fields = tuple(
            field if isinstance(field, FieldSpec) else FieldSpec.from_mapping(field)
            for field in ecosystem_fields
        )
        if len({field.id for field in self.ecosystem_fields}) != len(self.ecosystem_fields):
            raise ValueError("ecosystem field IDs must be unique")
        unresolved = sorted({
            field.source_id for field in self.ecosystem_fields
            if field.source_id is not None and field.source_id not in self.states
        })
        if unresolved:
            raise ValueError(f"ecosystem fields reference unknown source IDs: {unresolved}")

    @property
    def devices(self) -> tuple[PuzzleDevice, ...]:
        optional = tuple(
            PuzzleDevice(
                device.id, device.x, device.y, device.label, device.requires,
                device.shootable,
                hidden=(
                    (device.id == "garden-ecosystem-cache" and
                     not self.states["garden-ecosystem-plate"])
                    or (device.id == "garden-harmony-cache" and
                        not self.harmony_cache_revealed)
                ),
            )
            for device in self._optional_devices
        )
        return self._static_devices + (self._shell_device(),) + optional

    def _device(self, device_id: str) -> PuzzleDevice:
        device = next(
            (item for item in self._static_devices + self._optional_devices
             if item.id == device_id),
            None,
        )
        if device is None:
            raise KeyError(f"Unknown Level 2 authored device: {device_id}")
        return device

    def _device_position(self, device_id: str) -> tuple[float, float]:
        device = self._device(device_id)
        return float(device.x), float(device.y)

    @property
    def garden_ecosystem_plate_position(self) -> tuple[float, float]:
        """Authored world position used by both the school objective and renderer."""
        return self._device_position("garden-ecosystem-plate")

    @property
    def shell_position(self) -> int:
        return int(self.states["garden-shell-weight"])

    @property
    def completed(self) -> bool:
        return (
            self.sequence_index == len(LEVEL_TWO_SEQUENCE)
            and bool(self.states["garden-lantern"])
            and self.shell_position == 2
            and bool(self.states["shell-plate"])
        )

    @property
    def progress(self) -> tuple[int, int]:
        complete = sum(
            self.shell_position == 2 if key == "garden-shell-weight"
            else bool(self.states[key]) for key in REQUIRED_LEVEL_TWO
        )
        return complete, len(REQUIRED_LEVEL_TWO)

    @staticmethod
    def _create_predator_prey_runtime(definition):
        if (not isinstance(definition, dict) or
                not isinstance(definition.get("species"), (list, tuple)) or
                not isinstance(definition.get("relationships"), (list, tuple)) or
                not isinstance(definition.get("roster"), (list, tuple)) or
                len(definition["roster"]) > 256):
            raise ValueError("invalid predator-prey runtime definition")
        bounds = definition.get("bounds")
        if (not isinstance(bounds, (list, tuple)) or len(bounds) != 4 or
                any(type(value) not in (int, float) or not math.isfinite(value) for value in bounds) or
                bounds[2] < bounds[0] or bounds[3] < bounds[1]):
            raise ValueError("predator-prey bounds must be finite min-x, min-y, max-x, max-y")
        def rects(name):
            values = definition.get(name, ())
            if not isinstance(values, (list, tuple)):
                raise ValueError(f"predator-prey {name} must be a sequence")
            result = []
            for rect in values:
                if (not isinstance(rect, (list, tuple)) or len(rect) != 4 or
                        any(type(value) not in (int, float) or not math.isfinite(value) for value in rect) or
                        rect[2] < 0 or rect[3] < 0):
                    raise ValueError(f"predator-prey {name} contains an invalid rectangle")
                result.append(tuple(rect))
            return tuple(result)
        species_registry = create_species_registry(definition["species"])
        relationships = create_hunt_relationships(definition["relationships"], species_registry)
        roster = [dict(actor) for actor in definition["roster"]]
        recovery_targets = definition.get("recovery_targets", {})
        if not isinstance(recovery_targets, dict) or len(recovery_targets) > 256:
            raise ValueError("invalid predator-prey recovery targets")
        for actor_id, target in recovery_targets.items():
            actor = next((item for item in roster if item.get("id") == actor_id), None)
            if (actor is None or species_registry[actor["species_id"]].ecosystem_role != "prey" or
                    not isinstance(target, dict) or
                    any(type(target.get(key)) not in (int, float) or not math.isfinite(target[key])
                        for key in ("x", "y")) or
                    not bounds[0] <= target["x"] <= bounds[2] or
                    not bounds[1] <= target["y"] <= bounds[3]):
                raise ValueError("invalid predator-prey recovery target")
        if any(relationship.prey_recovery == "return_to_school" and
               any(actor["species_id"] == relationship.prey_species and actor["id"] not in recovery_targets
                   for actor in roster) for relationship in relationships):
            raise ValueError("return-to-school relationships require an authored target for every prey actor")
        recovery_speed = definition.get("recovery_speed", 90.0)
        if (type(recovery_speed) not in (int, float) or not math.isfinite(recovery_speed) or
                not 1 <= recovery_speed <= 260):
            raise ValueError("predator-prey recovery speed must be between 1 and 260")
        ids = set()
        for actor in roster:
            if (not isinstance(actor, dict) or not isinstance(actor.get("id"), str) or not actor["id"] or
                    actor["id"] in ids or actor.get("species_id") not in species_registry or
                    type(actor.get("active")) is not bool or
                    any(type(actor.get(key)) not in (int, float) or not math.isfinite(actor[key]) for key in ("x", "y")) or
                    not bounds[0] <= actor["x"] <= bounds[2] or not bounds[1] <= actor["y"] <= bounds[3] or
                    (actor.get("lifecycle_state") is not None and
                     (actor["lifecycle_state"] not in {
                         "active", "fleeing", "in-refuge", "consumed", "scattered",
                         "displaced", "recovering", "returned",
                     } or (actor["lifecycle_state"] in {"consumed", "recovering"}) != (actor["active"] is False)))):
                raise ValueError("invalid predator-prey actor roster")
            ids.add(actor["id"])
        puzzle_tags = definition.get("puzzle_tags", ())
        if (not isinstance(puzzle_tags, (list, tuple)) or
                any(not isinstance(item, str) or item not in {device.id for device in LEVEL_TWO_DEVICES} for item in puzzle_tags) or
                len(set(puzzle_tags)) != len(puzzle_tags)):
            raise ValueError("predator-prey puzzle tags must reference unique level-two devices")
        return {
            "species_registry": species_registry, "relationships": relationships,
            "roster": roster, "bounds": tuple(bounds), "refuges": rects("refuges"),
            "occluders": rects("occluders"), "puzzle_tags": tuple(puzzle_tags),
            "origin_positions": {actor["id"]: {"x": actor["x"], "y": actor["y"]} for actor in roster},
            "recovery_targets": {actor_id: dict(target) for actor_id, target in recovery_targets.items()},
            "recovery_speed": recovery_speed,
            "assignments": (), "hunt_states": {}, "processed_event_ids": (),
            "tick_id": 0,
        }

    def snapshot_predator_prey(self):
        """Return a detached, versioned save payload for the optional hunt runtime."""
        runtime = self.predator_prey_runtime
        if runtime is None:
            return None
        return {
            "version": 1,
            "roster": [dict(actor) for actor in runtime["roster"]],
            "assignments": [dict(item) for item in runtime["assignments"]],
            "hunt_states": {actor_id: dict(state)
                            for actor_id, state in runtime["hunt_states"].items()},
            "processed_event_ids": list(runtime["processed_event_ids"]),
            "tick_id": runtime["tick_id"],
        }

    def restore_predator_prey(self, snapshot):
        """Validate the complete hunt save payload before replacing any live runtime state."""
        runtime = self.predator_prey_runtime
        if runtime is None:
            if snapshot is None:
                return True
            raise ValueError("predator-prey snapshot supplied to a level without the runtime")
        if (not isinstance(snapshot, dict) or snapshot.get("version") != 1 or
                not isinstance(snapshot.get("roster"), (list, tuple)) or
                len(snapshot["roster"]) != len(runtime["roster"]) or
                not isinstance(snapshot.get("assignments"), (list, tuple)) or
                not isinstance(snapshot.get("hunt_states"), dict) or
                not isinstance(snapshot.get("processed_event_ids"), (list, tuple)) or
                len(snapshot["processed_event_ids"]) > MAX_PROCESSED_EVENT_IDS or
                any(not isinstance(item, str) or not item or len(item) > 128
                    for item in snapshot["processed_event_ids"]) or
                len(set(snapshot["processed_event_ids"])) != len(snapshot["processed_event_ids"]) or
                type(snapshot.get("tick_id")) is not int or snapshot["tick_id"] < 0):
            raise ValueError("invalid predator-prey snapshot")
        originals = {actor["id"]: actor for actor in runtime["roster"]}
        restored = []
        seen = set()
        dynamic_fields = {
            "x", "y", "active", "lifecycle_state", "recovery_policy", "huntable", "recovery_grace_remaining",
            "vx", "vy", "heading", "cooldown_remaining", "hunt_state",
        }
        for actor in snapshot["roster"]:
            if not isinstance(actor, dict):
                raise ValueError("invalid predator-prey snapshot roster")
            actor_id = actor.get("id")
            original = originals.get(actor_id)
            lifecycle = actor.get("lifecycle_state")
            if (original is None or actor_id in seen or
                    set(actor) - dynamic_fields != set(original) - dynamic_fields or
                    any(actor.get(key) != original.get(key) for key in set(original) - dynamic_fields) or
                    actor.get("species_id") != original["species_id"] or
                    actor.get("group_id") != original.get("group_id") or
                    actor.get("protected") != original.get("protected") or
                    type(actor.get("active")) is not bool or
                    any(type(actor.get(key)) not in (int, float) or not math.isfinite(actor[key])
                        for key in ("x", "y")) or
                    any(key in actor and (type(actor[key]) not in (int, float) or
                        not math.isfinite(actor[key]) or abs(actor[key]) > 400)
                        for key in ("vx", "vy")) or
                    ("heading" in actor and (type(actor["heading"]) not in (int, float) or
                        not math.isfinite(actor["heading"])) ) or
                    (actor.get("recovery_policy") is not None and
                     (runtime["species_registry"][actor["species_id"]].ecosystem_role != "prey" or
                      actor["recovery_policy"] not in {"return_to_school", "respawn_at_origin", "remain_absent"})) or
                    (actor.get("huntable") is not None and type(actor.get("huntable")) is not bool) or
                    (actor.get("recovery_grace_remaining") is not None and
                     (runtime["species_registry"][actor["species_id"]].ecosystem_role != "prey" or
                      lifecycle != "returned" or actor.get("huntable") is not False or
                      type(actor["recovery_grace_remaining"]) not in (int, float) or
                      not math.isfinite(actor["recovery_grace_remaining"]) or
                      not 0 < actor["recovery_grace_remaining"] <= 1.5)) or
                    (actor.get("cooldown_remaining") is not None and
                     (runtime["species_registry"][actor["species_id"]].ecosystem_role != "predator" or
                      type(actor["cooldown_remaining"]) not in (int, float) or
                      not math.isfinite(actor["cooldown_remaining"]) or
                      not 0 <= actor["cooldown_remaining"] <= 60)) or
                    (actor.get("hunt_state") is not None and
                     (runtime["species_registry"][actor["species_id"]].ecosystem_role != "predator" or
                      actor["hunt_state"] != "cooldown")) or
                    not runtime["bounds"][0] <= actor["x"] <= runtime["bounds"][2] or
                    not runtime["bounds"][1] <= actor["y"] <= runtime["bounds"][3] or
                    (lifecycle is not None and lifecycle not in {
                        "active", "fleeing", "in-refuge", "consumed", "scattered",
                        "displaced", "recovering", "returned",
                    }) or
                    (lifecycle in {"consumed", "recovering"}) != (actor["active"] is False)):
                raise ValueError("predator-prey snapshot roster does not match the authored runtime")
            seen.add(actor_id)
            restored_actor = {
                key: value for key, value in original.items() if key not in dynamic_fields
            }
            restored_actor.update({key: actor[key] for key in dynamic_fields if key in actor})
            restored.append(restored_actor)
        if seen != set(originals):
            raise ValueError("predator-prey snapshot roster is incomplete")
        restored_by_id = {actor["id"]: actor for actor in restored}
        relationship_by_id = {item.id: item for item in runtime["relationships"]}
        registry = runtime["species_registry"]
        assignments = []
        assigned_predators, assigned_prey = set(), set()
        active_tags = {tag for tag in runtime["puzzle_tags"] if self.states.get(tag) is True}
        for item in snapshot["assignments"]:
            if not isinstance(item, dict):
                raise ValueError("invalid predator-prey snapshot assignment")
            predator_id = item.get("predator_id")
            target_id = item.get("target_id")
            relationship = relationship_by_id.get(item.get("relationship_id"))
            predator = restored_by_id.get(predator_id)
            prey = restored_by_id.get(target_id)
            if (predator is None or prey is None or relationship is None or
                    predator_id in assigned_predators or target_id in assigned_prey or
                    predator["active"] is not True or prey["active"] is not True or
                    predator.get("hunt_state") == "cooldown" or
                    predator.get("cooldown_remaining", 0) > 0 or
                    prey.get("protected") is True or prey.get("huntable") is False or
                    prey.get("lifecycle_state") not in {None, "active", "fleeing", "returned"} or
                    registry[predator["species_id"]].ecosystem_role != "predator" or
                    registry[prey["species_id"]].ecosystem_role != "prey" or
                    relationship.enabled is not True or
                    any(tag not in active_tags for tag in relationship.puzzle_tags) or
                    relationship.predator_species != predator["species_id"] or
                    relationship.prey_species != prey["species_id"] or
                    sum(1 for actor in restored if actor["active"] and
                        actor["species_id"] == predator["species_id"]) < relationship.min_predator_count):
                raise ValueError("predator-prey snapshot assignment is inconsistent")
            assigned_predators.add(predator_id)
            assigned_prey.add(target_id)
            assignments.append({
                "predator_id": predator_id,
                "relationship_id": relationship.id,
                "target_id": target_id,
            })
            if relationship.max_active_hunts is not None and sum(
                1 for assignment in assignments if assignment["relationship_id"] == relationship.id
            ) > relationship.max_active_hunts:
                raise ValueError("predator-prey snapshot exceeds relationship hunt capacity")
        allowed_states = {"idle", "alert", "pursuit", "capture", "cooldown", "recover"}
        hunt_states = {}
        for actor_id, state in snapshot["hunt_states"].items():
            actor = restored_by_id.get(actor_id)
            if (actor is None or
                    registry[actor["species_id"]].ecosystem_role != "predator" or
                    not isinstance(state, dict) or state.get("state") not in allowed_states or
                    set(state) - {"state", "telegraph", "capture_ready", "telegraph_remaining",
                        "unreachable_for", "cooldown_remaining"} or
                    any(key in state and type(state[key]) is not bool
                        for key in ("telegraph", "capture_ready")) or
                    any(key in state and (
                        type(state[key]) not in (int, float) or not math.isfinite(state[key]) or
                        not 0 <= state[key] <= (10 if key == "telegraph_remaining" else 60)
                    ) for key in ("telegraph_remaining", "unreachable_for", "cooldown_remaining"))):
                raise ValueError("predator-prey snapshot hunt state is inconsistent")
            hunt_states[actor_id] = dict(state)
        # All validation completes before this transaction replaces live state.
        runtime["roster"] = restored
        runtime["assignments"] = tuple(assignments)
        runtime["hunt_states"] = hunt_states
        runtime["processed_event_ids"] = tuple(snapshot["processed_event_ids"])
        runtime["tick_id"] = snapshot["tick_id"]
        return True

    def _step_predator_prey(self, dt, collision_rects=()):
        runtime = self.predator_prey_runtime
        if runtime is None or dt <= 0:
            return
        registry = runtime["species_registry"]
        predators = [actor for actor in runtime["roster"]
                     if actor["active"] and registry[actor["species_id"]].ecosystem_role == "predator"]
        creatures = [actor for actor in runtime["roster"]
                     if registry[actor["species_id"]].ecosystem_role == "prey"]
        active_tags = tuple(tag for tag in runtime["puzzle_tags"] if self.states.get(tag) is True)
        walls = list(runtime["occluders"])
        walls.extend(tuple(rect) for rect in collision_rects)
        frame = step_predator_prey_frame(
            predators=predators, creatures=creatures, species_registry=registry,
            relationships=runtime["relationships"], bounds=runtime["bounds"],
            dt=min(0.25, dt), existing_assignments=runtime["assignments"],
            hunt_states=runtime["hunt_states"], occluders=walls,
            refuges=runtime["refuges"], active_puzzle_tags=active_tags,
            ecosystem_fields=self.ecosystem_fields,
            source_states={
                source_id: self.states[source_id]
                for field in self.ecosystem_fields
                for source_id in (
                    *((field.source_id,) if field.source_id is not None else ()),
                    *((field.when[0],) if field.when is not None else ()),
                )
                if source_id in self.states
            },
        )
        committed = commit_predator_prey_frame(
            frame=frame, roster=runtime["roster"], relationships=runtime["relationships"],
            species_registry=registry, hunt_states=runtime["hunt_states"],
            processed_event_ids=runtime["processed_event_ids"],
            event_prefix="level-two", tick_id=runtime["tick_id"],
        )
        before = {actor["id"]: actor for actor in runtime["roster"]}
        after = {actor["id"]: actor for actor in committed["roster"]}
        for outcome in committed["outcomes"]:
            prey_id = outcome["prey_transition"]["id"]
            encounter = next((item for item in frame["encounters"]
                              if item["ownership"]["target_id"] == prey_id), None)
            prey = before.get(prey_id)
            predator = after.get(encounter["ownership"]["predator_id"]) if encounter else None
            relationship = next((item for item in runtime["relationships"]
                                 if encounter and item.id == encounter["ownership"]["relationship_id"]), None)
            if (relationship and relationship.outcome == "scatter" and prey and predator and
                    prey.get("group_id") == self.school_runtime.school_id):
                self.scatter_school(
                    {"x": predator["x"], "y": predator["y"]}, obstacles=collision_rects,
                )
                self.school_runtime.record_processed_event(outcome["event_id"])
        next_roster = [dict(actor) for actor in committed["roster"]]
        recovery_obstacles = tuple(rect for rect in walls if rect[2] > 0 and rect[3] > 0)[:32]
        for index, actor in enumerate(next_roster):
            if actor.get("recovery_grace_remaining") is not None:
                next_roster[index] = step_prey_recovery_grace(actor=actor, dt=min(0.25, dt))
                continue
            if (actor.get("lifecycle_state") not in {"consumed", "scattered", "displaced", "recovering"} or
                    actor.get("recovery_policy") not in {"respawn_at_origin", "return_to_school"}):
                continue
            target = (runtime["origin_positions"].get(actor["id"])
                      if actor["recovery_policy"] == "respawn_at_origin"
                      else runtime["recovery_targets"].get(actor["id"]))
            if target is None:
                continue
            recovery = step_prey_lifecycle_recovery(
                actor=actor, target=target, bounds=runtime["bounds"], dt=min(0.25, dt),
                speed=runtime["recovery_speed"], obstacles=recovery_obstacles,
            )
            recovered = recovery["actor"]
            next_roster[index] = {
                **actor, "x": recovered["x"], "y": recovered["y"],
                "active": recovered["active"], "lifecycle_state": recovered["lifecycle_state"],
                **({"huntable": False, "recovery_grace_remaining": 1.5}
                   if recovery["recovered"] and actor.get("huntable") is not False else {}),
            }
        runtime["roster"] = next_roster
        runtime["assignments"] = tuple({
            "predator_id": item.predator_id,
            "relationship_id": item.relationship_id,
            "target_id": item.target_id,
        } for item in committed["assignments"])
        runtime["hunt_states"] = dict(committed["hunt_states"])
        runtime["processed_event_ids"] = tuple(committed["processed_event_ids"])
        runtime["tick_id"] += 1

    def update(self, delta_time: float, player: Player | None = None, partner: Player | None = None, *, collision_rects=()) -> None:
        dt = max(0.0, min(float(delta_time), 0.1))
        collision_rects = tuple(collision_rects)
        self.elapsed_seconds += dt
        self.call_cooldowns_seconds = {
            actor: remaining - dt
            for actor, remaining in self.call_cooldowns_seconds.items()
            if remaining > dt
        }
        self.call_waves_seconds = [
            (x, y, call, owner, remaining - dt)
            for x, y, call, owner, remaining in self.call_waves_seconds
            if remaining > dt
        ]
        self.call_history_seconds = [
            entry for entry in self.call_history_seconds
            if self.elapsed_seconds - entry[2] <= self.harmony_window_seconds
        ]
        # Continuous swimmer-driven movement; authored stops only determine objective state.
        self.shell_objects.positions = self.shell_positions
        locked = frozenset() if self.states["crosscurrent-anemone"] else frozenset(("garden-shell-weight",))
        stops = self.shell_objects.step(dt, (player, partner), {}, locked=locked)
        self.states["garden-shell-weight"] = max(0, stops["garden-shell-weight"])
        self.states["shell-plate"] = inside_plate(
            self.shell_positions["garden-shell-weight"], PEARL_SHELL_PLATE,
        )
        if self.school_follow_seconds > 0 and player is not None:
            self.school_follow_seconds = max(0.0, self.school_follow_seconds - dt)
            facing = player.facing
            target_x = player.center_x - facing * self.school_follow_distance
            target_y = player.center_y + self.school_follow_height
            speed = self.school_follow_speed
        else:
            next_route = next(((x, y, device_id) for x, y, device_id in self.school_route
                               if not self.states.get(device_id, False)), None)
            if next_route is None:
                target = self._device_position("garden-lantern")
            else:
                target_x, target_y, device_id = next_route
                # The authored school crosses the creature-only plate on its
                # final garden leg before continuing to the lantern.
                if device_id == "garden-lantern" and not self.states["garden-ecosystem-plate"]:
                    target_x, target_y = self._device_position("garden-ecosystem-plate")
                target = (target_x, target_y)
            target_x, target_y = target
            speed = self.school_speed
        dx, dy = target_x - self.school_x, target_y - self.school_y
        distance = math.hypot(dx, dy)
        active_fields = list(self.ecosystem_fields)
        whistle_lure_active = self.school_follow_seconds > 0 and player is not None
        if whistle_lure_active:
            # The JS school follow contract is a transient, player-centred lure.
            # Route speed remains the authored follow speed; the shared evaluator
            # supplies the steering vector and composes it with other active fields.
            active_fields.append(FieldSpec(
                id="garden-whistle-lure", type="lure",
                center=(target_x, target_y), radius=self.school_call_radius, strength=self.school_follow_speed,
                falloff="smoothstep", targets=frozenset({"lureable"}),
                max_acceleration=self.school_follow_speed,
            ))
        if distance > 1 or active_fields:
            if not active_fields:
                travel = min(distance, speed * dt)
                self.school_x += dx / distance * travel
                self.school_y += dy / distance * travel
            else:
                base_vx, base_vy = ((dx / distance * speed, dy / distance * speed)
                                     if distance > 1 and not whistle_lure_active else (0.0, 0.0))
                source_states = {
                    field.source_id: bool(self.states.get(field.source_id, False))
                    for field in active_fields if field.source_id is not None
                }
                accelerations = evaluate_fields(
                    active_fields,
                    (FieldTarget(
                        id="glowfish-school", x=self.school_x, y=self.school_y,
                        tags=self.school_response_tags,
                        lure_active=whistle_lure_active,
                    ),),
                    source_states=source_states,
                    occluders=collision_rects,
                )
                ax, ay = accelerations["glowfish-school"]
                vx, vy = base_vx + ax * dt, base_vy + ay * dt
                velocity = math.hypot(vx, vy)
                # The evaluator now owns whistle steering. Adapt its resultant
                # vector to the authored follow speed so a lone lure preserves
                # the source route timing; simultaneous fields still steer the
                # school by changing the resultant direction.
                if whistle_lure_active and velocity > 0:
                    vx, vy = vx / velocity * speed, vy / velocity * speed
                max_speed = speed * 1.35
                velocity = math.hypot(vx, vy)
                if velocity > max_speed:
                    vx, vy = vx / velocity * max_speed, vy / velocity * max_speed
                velocity = math.hypot(vx, vy)
                travel = velocity * dt
                next_x = self.school_x + (vx / max(1e-9, velocity)) * travel
                next_y = self.school_y + (vy / max(1e-9, velocity)) * travel
                # Field steering may not push the school through solid geometry.
                padded_solids = (
                    (x - 15, y - 15, width + 30, height + 30)
                    for x, y, width, height in collision_rects
                )
                if any(_segment_intersects_rect(
                    (self.school_x, self.school_y), (next_x, next_y), rect
                ) for rect in padded_solids):
                    vx, vy = base_vx, base_vy
                    travel = min(distance, speed * dt) if distance > 1 else 0.0
                    next_x = self.school_x + (dx / distance * travel if distance > 1 else 0.0)
                    next_y = self.school_y + (dy / distance * travel if distance > 1 else 0.0)
                self.school_x, self.school_y = next_x, next_y

        # Scatter/reform moves individual members; the legacy route steers their centroid.
        if self.school_runtime.state in ("scattered", "reforming"):
            nearby_school_obstacles = tuple(sorted(
                collision_rects,
                key=lambda rect: math.hypot(
                    rect[0] + rect[2] / 2 - self.school_x,
                    rect[1] + rect[3] / 2 - self.school_y,
                ),
            )[:32])
            self.school_runtime.update(dt, obstacles=nearby_school_obstacles)
            if self.school_runtime.members:
                self.school_x = sum(member["x"] for member in self.school_runtime.members) / len(self.school_runtime.members)
                self.school_y = sum(member["y"] for member in self.school_runtime.members) / len(self.school_runtime.members)
        else:
            offsets = (-18.0, -9.0, 0.0, 9.0, 18.0)
            min_x, min_y, max_x, max_y = self.school_bounds
            margin = self.school_member_margin
            for member, offset in zip(self.school_runtime.members, offsets):
                member["x"] = min(max_x - margin, max(min_x + margin, self.school_x + offset))
                member["y"] = min(
                    max_y - margin,
                    max(min_y + margin, self.school_y + math.sin(self.elapsed_seconds / self.school_bob_period_seconds + offset) * 5),
                )
                member["vx"] = member["vy"] = 0.0
                member["arrived"] = True

        self._step_predator_prey(dt, collision_rects)

        # Creature-only occupancy: each school member counts independently.
        plate_x, plate_y = self._device_position("garden-ecosystem-plate")
        on_plate = any(
            math.hypot(member["x"] - plate_x, member["y"] - plate_y)
            <= GARDEN_ECOSYSTEM_PLATE_RADIUS
            for member in self.school_runtime.members
        )
        if on_plate:
            self.school_plate_seconds += dt
            if self.school_plate_seconds >= 0.5 and not self.states["garden-ecosystem-plate"]:
                self.states["garden-ecosystem-plate"] = True
                self.last_hint = "The glowfish school settles on the hidden plate. A garden cache is revealed!"
        else:
            self.school_plate_seconds = 0.0

        if partner is not None and not self.states["garden-harmony-cache"]:
            calls = self.call_history_seconds
            for actor, call, at in calls:
                if any(other_actor != actor and other_call != call and abs(other_at - at) <= self.harmony_window_seconds
                       for other_actor, other_call, other_at in calls):
                    self.states["garden-harmony-cache"] = True
                    self.harmony_cache_revealed = True
                    self.last_hint = "Whistle and pulse harmonize. The duet cache is open!"
                    break
        elif partner is None and self.states["garden-harmony-fallback"] and self.call_history_seconds:
            self.states["garden-harmony-cache"] = True
            self.harmony_cache_revealed = True
            self.last_hint = "The solo harmony release opens the hidden cache."

    def apply_hunt_outcome_to_school(
        self, *, event_id, relationship, predator, prey, ownership,
        hunt_state, processed_event_ids=(), predator_cooldown_seconds=0.0,
        creature_roster=None,
    ):
        """Bridge an authorized scatter capture to this exact school; lifecycle remains caller-owned."""
        if (not isinstance(relationship, dict) or not isinstance(prey, dict) or
                not isinstance(predator, dict) or
                not all(type(predator.get(key)) in (int, float) and math.isfinite(predator[key])
                        for key in ("x", "y")) or
                relationship.get("outcome") != "scatter" or
                prey.get("group_id") != self.school_runtime.school_id or
                prey.get("protected") is True):
            return None
        if not isinstance(processed_event_ids, (list, tuple)) or any(
            not isinstance(item, str) or not item for item in processed_event_ids
        ):
            raise ValueError("invalid caller hunt event ledger")
        ledger = tuple(dict.fromkeys((*self.school_runtime.processed_event_ids, *processed_event_ids)))
        outcome = resolve_hunt_outcome(
            event_id=event_id, relationship=relationship, predator=predator, prey=prey,
            ownership=ownership, hunt_state=hunt_state,
            processed_event_ids=ledger,
            predator_cooldown_seconds=predator_cooldown_seconds,
        )
        if not outcome.get("applied"):
            return outcome
        if len(ledger) >= MAX_PROCESSED_EVENT_IDS:
            raise ValueError("hunt event ledger capacity reached")
        roster_transition = None if creature_roster is None else apply_hunt_outcome_to_roster(
            roster=creature_roster, outcome=outcome, processed_event_ids=ledger,
        )
        if roster_transition is not None and not roster_transition["applied"]:
            return roster_transition
        self.scatter_school({"x": predator["x"], "y": predator["y"]})
        self.school_runtime.record_processed_event(event_id)
        result = {**outcome, "processed_event_ids": tuple(self.school_runtime.processed_event_ids)}
        if roster_transition is not None:
            result["roster_transition"] = roster_transition
        return result

    def scatter_school(self, threat_position, *, obstacles=()):
        """Expose the authored predator-threat hook without changing puzzle state."""
        return self.school_runtime.scatter_school(threat_position, obstacles=obstacles)

    def emit_call(self, player: Player, call: str, actor_index: int = 0) -> bool:
        if call not in ("whistle", "pulse", "contact") or self.call_cooldowns_seconds.get(actor_index, 0) > 0:
            return False
        self.call_cooldowns_seconds[actor_index] = self.call_cooldown_seconds
        # The Level 2 duet cache is specifically a whistle/pulse harmony.
        # Contact rallies must not satisfy that separate puzzle requirement.
        if call in ("whistle", "pulse"):
            self.call_history_seconds.append((actor_index, call, self.elapsed_seconds))
        self.call_waves_seconds.append((
            player.center_x, player.center_y, call, actor_index,
            self.call_wave_duration_seconds,
        ))
        if call == "whistle":
            if math.hypot(self.school_x - player.center_x, self.school_y - player.center_y) <= self.school_call_radius:
                self.school_follow_seconds = self.school_call_duration_seconds
                self.school_owner_index = actor_index
                self.last_hint = "The glowfish school answers your whistle. Lead them through the garden!"
            resonator_x, resonator_y = self._device_position("garden-resonator")
            near_resonator = math.hypot(
                resonator_x - player.center_x, resonator_y - player.center_y,
            ) <= 420
            if (not self.states["garden-resonator"] and self.states["blue-anemone"]
                    and near_resonator):
                self.states["garden-resonator"] = True
                self.last_hint = "The garden crystal answers your whistle with a clear resonance."
            elif not self.states["blue-anemone"] and near_resonator:
                self.last_hint = "Wake the blue basin anemone before calling to the garden crystal."
        return True

    def record_contact_response(self, player: Player, actor_index: int) -> None:
        """Show the source-style contact response wave at the listening diver."""
        self.call_waves_seconds.append((
            player.center_x, player.center_y, "contact-response", actor_index,
            self.contact_response_wave_duration_seconds,
        ))

    def _shell_device(self) -> PuzzleDevice:
        position = self.shell_positions["garden-shell-weight"]
        return PuzzleDevice("garden-shell-weight", position["x"], position["y"], "Push the pearl shell onto the reef plate")

    def nearest(self, player: Player) -> PuzzleDevice | None:
        candidates = [
            device for device in self._static_devices
            if device.id != "shell-plate" and (device.id == "garden-flee-lamp" or not bool(self.states[device.id]))
        ]
        if self.shell_position < 2:
            candidates.append(self._shell_device())
        candidates.extend((
            self._device("garden-resonator")
            if not self.states["garden-resonator"] else None,
            self._device("garden-ecosystem-cache")
            if self.states["garden-ecosystem-plate"] and not self.states["garden-ecosystem-cache"] else None,
            self._device("garden-harmony-fallback")
            if not self.states["garden-harmony-fallback"] else None,
            self._device("garden-harmony-cache")
            if self.harmony_cache_revealed and not self.states["garden-harmony-cache"] else None,
        ))
        candidates = [device for device in candidates if device is not None]
        best, best_distance = None, self.interaction_radius
        for device in candidates:
            distance = math.hypot(player.center_x - device.x, player.center_y - device.y)
            if distance <= best_distance:
                best, best_distance = device, distance
        self.nearby = best
        return best

    def interact(self, player: Player) -> str:
        device = self.nearest(player)
        if device is None:
            self.last_hint = "Swim closer to an anemone, pearl shell or optional garden cache."
            return self.last_hint
        if device.id == "garden-shell-weight":
            if not self.states["crosscurrent-anemone"]:
                self.last_hint = "Wake the crosscurrent anemone before pushing the pearl shell."
                return self.last_hint
            position = min(self.shell_position + 1, len(self.shell_stops) - 1)
            self.shell_positions["garden-shell-weight"]["x"], self.shell_positions["garden-shell-weight"]["y"] = self.shell_stops[position]
            self.states["garden-shell-weight"] = position
            self.states["shell-plate"] = inside_plate(
                self.shell_positions["garden-shell-weight"], PEARL_SHELL_PLATE,
            )
            self.last_hint = (
                "Pearl shell seated on its pressure plate."
                if self.states["shell-plate"]
                else f"Pearl shell nudged to stop {position}. Continue guiding it to the plate."
            )
            return self.last_hint
        if device.id in LEVEL_TWO_SEQUENCE:
            expected = LEVEL_TWO_SEQUENCE[self.sequence_index] if self.sequence_index < len(LEVEL_TWO_SEQUENCE) else None
            if device.id != expected:
                self.last_hint = "Wake the blue basin anemone first." if self.sequence_index == 0 else "Follow the anemone sequence: blue basin, crosscurrent, then hollow."
                return self.last_hint
            self.states[device.id] = True
            self.sequence_index += 1
            self.last_hint = f"{device.label} awakened ({self.sequence_index}/3)."
            return self.last_hint
        if device.id == "garden-lantern":
            if self.sequence_index < len(LEVEL_TWO_SEQUENCE):
                self.last_hint = "Complete the three-anemone sequence first."
            elif not self.states["shell-plate"]:
                self.last_hint = "Push the pearl shell onto its pressure plate first."
            else:
                self.states["garden-lantern"] = True
                self.last_hint = "Garden lantern lit. The route is complete."
            return self.last_hint
        if device.id == "garden-flee-lamp":
            self.states[device.id] = not bool(self.states[device.id])
            self.last_hint = "Flee-light lamp on. The glowfish move away from its beam." if self.states[device.id] else "Flee-light lamp off. The glowfish can return toward the dark garden plate."
            return self.last_hint
        if device.id == "garden-resonator":
            self.last_hint = "Whistle (C) near the crystal to awaken it." if not self.states["garden-resonator"] else "The crystal is already resonating."
            return self.last_hint
        if device.id == "garden-ecosystem-cache":
            self.states["garden-ecosystem-cache"] = True
            self.last_hint = "Glowfish garden cache opened!"
            return self.last_hint
        if device.id == "garden-harmony-fallback":
            self.states["garden-harmony-fallback"] = True
            self.states["garden-harmony-cache"] = True
            self.harmony_cache_revealed = True
            self.last_hint = "Solo harmony release opens the harmony cache!"
            return self.last_hint
        if device.id == "garden-harmony-cache":
            self.states["garden-harmony-cache"] = True
            self.last_hint = "Harmony duet cache opened!"
            return self.last_hint
        return "This garden device cannot be activated yet."

    def update_currents(self, player: Player) -> None:
        player.current_flow_x = 0.0
        player.current_flow_y = 0.0
        player.current_surf_multiplier = 1.0
        if self.states["shell-plate"]:
            current = LEVEL_TWO_CURRENT
            if (current.x <= player.center_x <= current.x + current.width
                    and current.y <= player.center_y <= current.y + current.height):
                player.current_flow_x, player.current_flow_y = current.vx, current.vy
                player.current_surf_multiplier = current.surf_multiplier



# Coral Coast — Dive 3 (Heart of the Reef)
LEVEL_THREE_DEVICES = (
    PuzzleDevice("tide-heart", 820, 260, "Tide heart"),
    PuzzleDevice("glow-heart", 2250, 390, "Glow heart"),
    PuzzleDevice(
        "deep-echo-shell", 3200, 340, "Hidden echo shell",
        (("tide-heart", True), ("glow-heart", True)),
        hidden=True,
    ),
    PuzzleDevice(
        "root-heart", 3650, 265, "Root heart",
        (("deep-echo-shell", True),),
    ),
)


class LevelThreePuzzle:
    """Port of the four-heart sequence, sonar reveal and restored current field."""

    interaction_radius = 112.0
    sonar_range = 800.0

    def __init__(self) -> None:
        self.devices = LEVEL_THREE_DEVICES
        self.states = {device.id: False for device in self.devices}
        self.revealed: set[str] = set()
        self.nearby: PuzzleDevice | None = None
        self.last_hint = ""
        self.boss_window_seconds = 0.0
        self.boss_weakness_window_seconds = 2.2
        self.boss_weakness_label = "Coral Warden core"
        self.school_actor = AuthoredSchoolRuntime.for_campaign_level(3)

    @property
    def required(self) -> tuple[tuple[str, bool], ...]:
        """Expose every heart as a required completion state for custom-level import."""
        return tuple((device.id, True) for device in self.devices)

    @property
    def completed(self) -> bool:
        return all(self.states[device.id] for device in self.devices)

    @property
    def progress(self) -> tuple[int, int]:
        return sum(self.states.values()), len(self.devices)

    def update(self, delta_time: float, players=()) -> None:
        dt = max(0.0, float(delta_time))
        self.boss_window_seconds = max(0.0, self.boss_window_seconds - dt)
        if self.school_actor is not None:
            self.school_actor.update(delta_time, self.states, players)

    def is_boss_vulnerable(self) -> bool:
        return self.boss_window_seconds > 0.0

    def sonar(self, player: Player) -> tuple[str, ...]:
        """Reveal authored hidden devices within the source sonar range."""
        newly_revealed = []
        boss_window_opened = self.completed
        if boss_window_opened:
            self.boss_window_seconds = self.boss_weakness_window_seconds

        for device in self.devices:
            if not device.hidden or device.id in self.revealed:
                continue
            distance = math.hypot(
                player.center_x - device.x,
                player.center_y - device.y,
            )
            if distance <= self.sonar_range:
                self.revealed.add(device.id)
                newly_revealed.append(device.id)

        if boss_window_opened:
            self.last_hint = "CORAL WARDEN CORE EXPOSED — FIRE!"
        elif newly_revealed:
            self.last_hint = "Sonar found a hidden echo shell."
        else:
            self.last_hint = "Sonar sweep complete. No hidden reef devices nearby."
        return tuple(newly_revealed)

    def nearest(self, player: Player) -> PuzzleDevice | None:
        best: PuzzleDevice | None = None
        best_distance = self.interaction_radius
        for device in self.devices:
            if device.hidden and device.id not in self.revealed:
                continue
            if self.states[device.id]:
                continue
            distance = math.hypot(
                player.center_x - device.x,
                player.center_y - device.y,
            )
            if distance <= best_distance:
                best = device
                best_distance = distance
        self.nearby = best
        return best

    def interact(self, player: Player) -> str:
        device = self.nearest(player)
        if device is None:
            self.last_hint = "Swim closer to a reef heart."
            return self.last_hint

        unmet = next(
            (
                device_id
                for device_id, expected in device.requires
                if self.states.get(device_id) is not expected
            ),
            None,
        )
        if unmet:
            if device.id == "deep-echo-shell":
                self.last_hint = (
                    "Restore the Tide Heart and Glow Heart before awakening the echo shell."
                )
            else:
                self.last_hint = "Use sonar to reveal and awaken the hidden echo shell first."
            return self.last_hint

        self.states[device.id] = True
        self.last_hint = f"{device.label} restored."
        return self.last_hint

    def update_currents(self, player: Player) -> None:
        player.current_flow_x = 0.0
        player.current_flow_y = 0.0
        player.current_surf_multiplier = 1.0

        if not self.states["glow-heart"]:
            return

        inside = (
            2420 <= player.center_x <= 3220
            and 300 <= player.center_y <= 470
        )
        if inside:
            player.current_flow_x = 105.0
            player.current_flow_y = -12.0
            player.current_surf_multiplier = 1.3

    def activate_seedshot_bud(self) -> bool:
        self.last_hint = "The reef hearts respond to interaction, not seedshots."
        return False


# Sunken Ruins — Dive 1 (Forgotten Entrance)
SUNKEN_RUINS_REQUIRED = (
    ("forecourt-magnet", 1),
    ("forecourt-iron-relic", 1),
    ("forecourt-magnetic-cradle", True),
    ("forecourt-mirror", 1),
    ("gallery-mirror", 3),
    ("court-mirror", 2),
    ("forecourt-prism", True),
    ("gallery-prism", True),
    ("guardian-prism", True),
)

_FORECOURT_NORMALS = (
    (1.0, 0.0),
    (-0.089, 0.996),
    (0.707, 0.707),
    (0.707, -0.707),
)
_GALLERY_NORMALS = (
    (1.0, 0.0),
    (0.707, 0.707),
    (0.707, -0.707),
    (-0.089, 0.996),
)
_COURT_NORMALS = (
    (1.0, 0.0),
    (0.707, 0.707),
    (-0.089, 0.996),
    (0.707, -0.707),
)
_SENTINEL_NORMALS = (
    (1.0, 0.0),
    (math.sqrt(0.5), -math.sqrt(0.5)),
    (0.0, 1.0),
    (math.sqrt(0.5), math.sqrt(0.5)),
)


FORECOURT_RELIC = ObjectSpec(
    "forecourt-iron-relic", 52, 38, (1500, 2100, 380, 445), ((2050, 420), (1650, 420)),
)
SENTINEL_SHIELD = ObjectSpec(
    "sentinel-shield", 64, 48, (2980, 3210, 300, 340), ((3000, 320), (3200, 320)),
)
FORECOURT_FIELD = MagneticFieldSpec(
    "forecourt-relic-field", "forecourt-magnet", 1650, 420, 700, 220, ("forecourt-iron-relic",),
)
FORECOURT_CRADLE = (1650.0, 420.0, 132.0, 68.0)


class LevelFourPuzzle:
    """Mirror, receiver and magnetic-relic puzzle for Sunken Ruins — Dive 1.

    The three required lantern paths use the authored source positions, mirror
    normals and receiver locations. The optional sentinel lamp and shield are
    represented too; moving the shield exposes its vertical harmful beam.
    """

    interaction_radius = 112.0
    max_bounces = 2

    _MIRRORS = {
        "forecourt-mirror": (760.0, 340.0, _FORECOURT_NORMALS),
        "gallery-mirror": (2180.0, 340.0, _GALLERY_NORMALS),
        "court-mirror": (3630.0, 340.0, _COURT_NORMALS),
        "sentinel-deflector": (3650.0, 280.0, _SENTINEL_NORMALS),
    }
    _RECEIVERS = {
        "forecourt-prism": (1450.0, 340.0, 28.0),
        "gallery-prism": (2870.0, 340.0, 28.0),
        "guardian-prism": (4320.0, 340.0, 28.0),
        "sentinel-sensor": (3650.0, 430.0, 28.0),
    }
    _SOURCES = (
        ("forecourt-lantern", 180.0, 235.0, 580.0, 105.0, 1800.0, "#ffcf82", False, 4.0),
        ("gallery-lantern", 1600.0, 235.0, 580.0, 105.0, 1800.0, "#d9e8ff", False, 4.0),
        ("court-lantern", 3050.0, 235.0, 580.0, 105.0, 1800.0, "#ffe4a3", False, 4.0),
        ("statue-eye-beam", 3000.0, 150.0, 0.0, 1.0, 380.0, "#ff625d", True, 18.0),
        ("sentinel-lamp", 3100.0, 280.0, 1.0, 0.0, 900.0, "#9feaff", False, 4.0),
    )

    def __init__(self) -> None:
        self.states: dict[str, bool | int] = {
            "forecourt-magnet": 0,
            "forecourt-iron-relic": 0,
            "forecourt-magnetic-cradle": False,
            "forecourt-mirror": 0,
            "gallery-mirror": 0,
            "court-mirror": 0,
            "forecourt-prism": False,
            "gallery-prism": False,
            "guardian-prism": False,
            "sentinel-shield": 0,
            "sentinel-deflector": 0,
            "sentinel-sensor": False,
        }
        self.objects = MovableObjectSet((FORECOURT_RELIC, SENTINEL_SHIELD), (FORECOURT_FIELD,))
        # Public so the resume snapshot saves it; re-bound on every update after a restore.
        self.object_positions = self.objects.positions
        self.nearby: PuzzleDevice | None = None
        self.last_hint = ""
        self.beam_segments: list[dict[str, object]] = []
        self.update(0.0)

    @property
    def relic_x(self) -> float:
        return self.object_positions["forecourt-iron-relic"]["x"]

    @property
    def relic_y(self) -> float:
        return self.object_positions["forecourt-iron-relic"]["y"]

    @property
    def shield_x(self) -> float:
        return self.object_positions["sentinel-shield"]["x"]

    @property
    def shield_y(self) -> float:
        return self.object_positions["sentinel-shield"]["y"]

    @property
    def devices(self) -> tuple[PuzzleDevice, ...]:
        return self._make_devices()

    def _make_devices(self) -> tuple[PuzzleDevice, ...]:
        return (
            PuzzleDevice("forecourt-mirror", 760, 340, "Forecourt statue mirror"),
            PuzzleDevice("gallery-mirror", 2180, 340, "Gallery mirror"),
            PuzzleDevice("court-mirror", 3630, 340, "Guardian statue mirror"),
            PuzzleDevice("forecourt-magnet", 1100, 230, "Switch the forecourt magnetic coil"),
            PuzzleDevice("forecourt-magnetic-cradle", 1650, 420, "Forecourt iron cradle"),
            PuzzleDevice("forecourt-iron-relic", self.relic_x, self.relic_y, "Guide the iron relic to the cradle"),
            PuzzleDevice("forecourt-prism", 1450, 340, "Forecourt light receiver"),
            PuzzleDevice("gallery-prism", 2870, 340, "Gallery light receiver"),
            PuzzleDevice("guardian-prism", 4320, 340, "Guardian light receiver"),
            PuzzleDevice("sentinel-shield", self.shield_x, self.shield_y, "Slide the iron shield"),
            PuzzleDevice("sentinel-deflector", 3650, 280, "Aim the optional sentry deflector"),
            PuzzleDevice("sentinel-sensor", 3650, 430, "Optional sentry sensor"),
        )

    @property
    def completed(self) -> bool:
        return all(_same_typed_state(self.states[key], expected) for key, expected in SUNKEN_RUINS_REQUIRED)

    @property
    def progress(self) -> tuple[int, int]:
        complete = sum(_same_typed_state(self.states[key], expected) for key, expected in SUNKEN_RUINS_REQUIRED)
        return complete, len(SUNKEN_RUINS_REQUIRED)

    def update_currents(self, player: Player) -> None:
        player.current_flow_x = 0.0
        player.current_flow_y = 0.0
        player.current_surf_multiplier = 1.0

    def _interactive(self, device: PuzzleDevice) -> bool:
        key = device.id
        if key in self._RECEIVERS or key == "forecourt-magnetic-cradle":
            return False
        if key == "forecourt-magnet":
            return any(_same_typed_state(self.states[key], state) for state in (0, 1, 2))
        if key == "forecourt-iron-relic":
            return not _same_typed_state(self.states[key], 1)
        if key == "sentinel-shield":
            return not _same_typed_state(self.states[key], 1)
        if key in ("forecourt-mirror", "gallery-mirror", "court-mirror"):
            target = {"forecourt-mirror": 1, "gallery-mirror": 3, "court-mirror": 2}[key]
            return not _same_typed_state(self.states[key], target)
        if key == "sentinel-deflector":
            return not _same_typed_state(self.states[key], 1)
        return False

    def nearest(self, player: Player) -> PuzzleDevice | None:
        candidates = [device for device in self.devices if self._interactive(device)]
        best: PuzzleDevice | None = None
        best_distance = self.interaction_radius
        for device in candidates:
            distance = math.hypot(player.center_x - device.x, player.center_y - device.y)
            if distance <= best_distance:
                best = device
                best_distance = distance
        self.nearby = best
        return best

    def interact(self, player: Player) -> str:
        device = self.nearest(player)
        if device is None:
            self.last_hint = "Swim closer to a mirror, magnetic coil or movable relic."
            return self.last_hint

        key = device.id
        if key == "forecourt-magnet":
            self.states[key] = (int(self.states[key]) + 1) % 3
            self.last_hint = {
                0: "The forecourt magnetic coil is off.",
                1: "The forecourt magnetic coil is attracting the iron relic.",
                2: "The forecourt magnetic coil is repelling the iron relic.",
            }[self.states[key]]
        elif key == "forecourt-iron-relic":
            if not _same_typed_state(self.states["forecourt-magnet"], 1):
                self.last_hint = (
                    "Set the forecourt coil to attract before drawing the relic into its cradle."
                    if _same_typed_state(self.states["forecourt-magnet"], 2)
                    else "Switch on the forecourt magnetic coil before moving the iron relic."
                )
                return self.last_hint
            self.last_hint = "Swim into the iron relic to push it, or let the coil's attraction draw it into the cradle."
        elif key in ("forecourt-mirror", "gallery-mirror", "court-mirror"):
            if key == "forecourt-mirror" and self.states["forecourt-magnetic-cradle"] is not True:
                self.last_hint = "Use the magnetic coil to seat the iron relic in the forecourt cradle first."
                return self.last_hint
            self.states[key] = (int(self.states[key]) + 1) % 4
            self.last_hint = f"{device.label} rotated to position {self.states[key]}."
        elif key == "sentinel-shield":
            self.last_hint = "Swim into the iron shield to slide it across the statue beam."
        elif key == "sentinel-deflector":
            self.states[key] = (int(self.states[key]) + 1) % 4
            self.last_hint = f"Sentinel deflector aligned to position {self.states[key]}."

        self.update(0.0)
        return self.last_hint

    def _light_network(self) -> dict[str, object]:
        """Build Level 4's authored optics graph for the shared bounded tracer."""
        sources = [
            {
                "id": source_id,
                "x": x,
                "y": y,
                "direction": {"x": dx, "y": dy},
                "maxDistance": distance,
                "color": colour,
                "harmful": harmful,
                "hazardWidth": width,
            }
            for source_id, x, y, dx, dy, distance, colour, harmful, width in self._SOURCES
        ]
        mirrors = [
            {
                "id": mirror_id,
                "deviceId": mirror_id,
                "x": x,
                "y": y,
                "radius": 26.0,
                "normals": normals,
            }
            for mirror_id, (x, y, normals) in self._MIRRORS.items()
        ]
        receivers = [
            {"id": receiver_id, "x": x, "y": y, "radius": radius}
            for receiver_id, (x, y, radius) in self._RECEIVERS.items()
        ]
        return {
            "sources": sources,
            "mirrors": mirrors,
            "receivers": receivers,
            "maxBounces": self.max_bounces,
            "maxSegments": 64,
        }

    def update(self, delta_time: float, player: Player | None = None, partner: Player | None = None) -> None:
        self.objects.positions = self.object_positions
        stops = self.objects.step(
            delta_time, (player, partner), {"forecourt-magnet": self.states["forecourt-magnet"]},
        )
        self.states["forecourt-iron-relic"] = stops["forecourt-iron-relic"]
        self.states["sentinel-shield"] = stops["sentinel-shield"]
        self.states["forecourt-magnetic-cradle"] = inside_plate(
            self.object_positions["forecourt-iron-relic"], FORECOURT_CRADLE,
        )
        # Receiver state is derived from the beam graph; it is never latched.
        for receiver_id in self._RECEIVERS:
            self.states[receiver_id] = False
        result = trace_light_network(
            self._light_network(),
            self.states,
            obstacles=({
                # Match the Level 4 authored shield-ray rectangle exactly.
                "id": "sentinel-shield",
                "x": self.shield_x,
                "y": self.shield_y,
                "w": 64.0,
                "h": 48.0,
            },),
        )
        self.beam_segments = result["segments"]
        for receiver in result["receivers"]:
            self.states[receiver["id"]] = bool(receiver["active"])

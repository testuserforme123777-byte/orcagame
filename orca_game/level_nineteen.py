"""Nordic Realms — Rune Fjords (Level 19).

Ports the three-rune route, optional Norn's Shade cache, player gravity well,
light-reflection path and sonar material study from puzzle-data.js.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from .models import Player
from .puzzle import PuzzleDevice
from .environment import LightPropagationSystem


LEVEL_NINETEEN_REQUIRED = (
    ("shore-rune", True),
    ("tide-rune", True),
    ("sky-rune", True),
    ("fjord-gate", 1),
    ("fjord-prism", True),
)

SHADE_ALLOWED_INTERACTIONS = ("shade-memory-sigil",)
SHADE_MAX_DURATION_SECONDS = 8.0
SHADE_SAMPLE_INTERVAL_SECONDS = 0.05
SHADE_MAX_SAMPLES = 160
SHADE_MAX_INTERACTIONS = 24
SHADE_INTERACTION_RADIUS = 112.0


@dataclass(frozen=True, slots=True)
class FjordEchoSurface:
    id: str
    x: float
    y: float
    width: float
    height: float
    material: str


LEVEL_NINETEEN_ECHO_SURFACES = (
    FjordEchoSurface("fjord-stone-return", 980, 250, 86, 150, "stone"),
    FjordEchoSurface("fjord-crystal-return", 1320, 240, 100, 160, "crystal"),
    FjordEchoSurface("fjord-soft-silt-return", 1680, 255, 110, 145, "soft"),
    FjordEchoSurface("fjord-basalt-sound-wall", 1960, 250, 72, 165, "absorbing"),
)

ECHO_MATERIAL_PROFILES = {
    "stone": ("sharp", 0.9, 0.08, 1.05),
    "crystal": ("faceted", 0.96, 0.12, 1.55),
    "soft": ("muffled", 0.48, 0.38, 0.9),
    "absorbing": ("damped", 0.52, 0.92, 0.85),
}

FJORD_CURRENT = (2600.0, 280.0, 700.0, 180.0, 105.0)
FJORD_GRAVITY_FIELD = (2850.0, 330.0, 500.0, 150.0, 18.0)
SHADE_MEMORY_PLATE = (1320.0, 355.0, 116.0, 48.0)
SHADE_MEMORY_SWITCH = "shade-secret-switch"
SHADE_MEMORY_CACHE = "shade-memory-cache"


def _finite_shade_number(value: object) -> bool:
    """Match JavaScript Number.isFinite for recorded player coordinates and dt."""
    return type(value) in (int, float) and math.isfinite(value)

LEVEL_NINETEEN_LIGHT_NETWORK = {
    "sources": [{
        "id": "fjord-lantern", "x": 3650.0, "y": 205.0,
        "direction": {"x": 600.0, "y": 125.0}, "maxDistance": 1300.0,
    }],
    "mirrors": [{
        "deviceId": "fjord-gate", "x": 4250.0, "y": 330.0, "radius": 26.0,
        "normals": [
            {"x": 1.0, "y": 0.0},
            {"x": -0.103, "y": 0.995},
            {"x": 1.0, "y": 0.0},
            {"x": 1.0, "y": 0.0},
        ],
    }],
    "receivers": [{"id": "fjord-prism", "x": 4650.0, "y": 330.0, "radius": 28.0}],
    "maxBounces": 2,
    "maxSegments": 8,
}


class NornsShadeSystem:
    """Bounded, deterministic movement recorder and non-player playback actor."""

    def __init__(self, allowed_device_ids: tuple[str, ...] = SHADE_ALLOWED_INTERACTIONS) -> None:
        self.allowed_device_ids = frozenset(allowed_device_ids)
        self.frames: list[dict[str, object]] = []
        self.mode = "idle"
        self.elapsed_ms = 0.0
        self.recorded_ms = 0.0
        self.sample_accumulator_ms = 0.0
        self.interaction_count = 0
        self.pending_interaction_id: str | None = None
        self.fired_interactions: set[int] = set()
        self.actor: dict[str, object] | None = None
        self._last_player: Player | None = None

    @property
    def is_recording(self) -> bool:
        return self.mode == "recording"

    @property
    def is_playing(self) -> bool:
        return self.mode == "playing"

    @property
    def has_trace(self) -> bool:
        return len(self.frames) >= 2

    def _append(self, player: Player, interact_device_id: str | None = None, first: bool = False) -> None:
        if (len(self.frames) >= SHADE_MAX_SAMPLES or player is None
                or not _finite_shade_number(player.x)
                or not _finite_shade_number(player.y)):
            return
        timestamp = 0.0 if first else self.recorded_ms
        if self.frames and timestamp <= float(self.frames[-1]["t"]):
            timestamp = min(SHADE_MAX_DURATION_SECONDS * 1000.0, float(self.frames[-1]["t"]) + 1.0)
        if timestamp > SHADE_MAX_DURATION_SECONDS * 1000.0:
            return
        self.frames.append({
            "t": timestamp, "x": player.x, "y": player.y,
            "w": min(160.0, max(1.0, player.width)),
            "h": min(160.0, max(1.0, player.height)),
            "interactDeviceId": interact_device_id,
        })

    def start_recording(self, player: Player) -> bool:
        if (player is None or not _finite_shade_number(player.x)
                or not _finite_shade_number(player.y)):
            return False
        self.clear()
        self.mode = "recording"
        self._last_player = player
        self._append(player, first=True)
        return True

    def record_interaction(self, device_id: str) -> bool:
        if not self.is_recording or device_id not in self.allowed_device_ids:
            return False
        if self.interaction_count + (1 if self.pending_interaction_id else 0) >= SHADE_MAX_INTERACTIONS:
            return False
        self.pending_interaction_id = device_id
        return True

    def record(self, delta_time: float, player: Player) -> bool:
        if (not self.is_recording or not _finite_shade_number(delta_time) or delta_time < 0
                or player is None or not _finite_shade_number(player.x)
                or not _finite_shade_number(player.y)):
            return False
        step_ms = min(delta_time * 1000.0, 100.0)
        self.recorded_ms = min(SHADE_MAX_DURATION_SECONDS * 1000.0, self.recorded_ms + step_ms)
        self.sample_accumulator_ms += step_ms
        self._last_player = player
        if self.sample_accumulator_ms >= SHADE_SAMPLE_INTERVAL_SECONDS * 1000.0 or self.recorded_ms >= SHADE_MAX_DURATION_SECONDS * 1000.0:
            self.sample_accumulator_ms %= SHADE_SAMPLE_INTERVAL_SECONDS * 1000.0
            interaction = self.pending_interaction_id
            self._append(player, interaction)
            if interaction is not None:
                self.interaction_count += 1
            self.pending_interaction_id = None
        if self.recorded_ms >= SHADE_MAX_DURATION_SECONDS * 1000.0:
            self.stop_recording()
        return True

    def stop_recording(self) -> bool:
        if not self.is_recording:
            return False
        if self._last_player is not None and (
            len(self.frames) < 2 or float(self.frames[-1]["t"]) < self.recorded_ms
        ):
            interaction = self.pending_interaction_id
            self._append(self._last_player, interaction)
            if interaction is not None:
                self.interaction_count += 1
        self.pending_interaction_id = None
        self.mode = "ready" if self.has_trace else "idle"
        self.elapsed_ms = 0.0
        return self.has_trace

    def start_playback(self) -> bool:
        if not self.has_trace or self.is_recording:
            return False
        self.mode = "playing"
        self.elapsed_ms = 0.0
        self.fired_interactions.clear()
        self.actor = self._actor_at(0.0)
        return True

    def _actor_at(self, timestamp: float) -> dict[str, object] | None:
        if not self.has_trace:
            return None
        right = next((i for i, frame in enumerate(self.frames) if float(frame["t"]) >= timestamp), len(self.frames) - 1)
        a = self.frames[max(0, right - 1)]
        b = self.frames[right]
        span = max(1.0, float(b["t"]) - float(a["t"]))
        mix = max(0.0, min(1.0, (timestamp - float(a["t"])) / span))
        return {
            "x": float(a["x"]) + (float(b["x"]) - float(a["x"])) * mix,
            "y": float(a["y"]) + (float(b["y"]) - float(a["y"])) * mix,
            "width": float(a["w"]) + (float(b["w"]) - float(a["w"])) * mix,
            "height": float(a["h"]) + (float(b["h"]) - float(a["h"])) * mix,
            "alive": True, "shade": True,
        }

    def update(self, delta_time: float, on_interaction=None) -> dict[str, object] | None:
        if not self.is_playing or not math.isfinite(delta_time) or delta_time < 0:
            return self.actor
        duration = float(self.frames[-1]["t"])
        previous = self.elapsed_ms
        self.elapsed_ms = min(duration, self.elapsed_ms + min(delta_time * 1000.0, 100.0))
        for index, frame in enumerate(self.frames):
            device_id = frame["interactDeviceId"]
            timestamp = float(frame["t"])
            if device_id is None or timestamp <= previous or timestamp > self.elapsed_ms or index in self.fired_interactions:
                continue
            self.fired_interactions.add(index)
            if device_id in self.allowed_device_ids and on_interaction is not None:
                on_interaction(str(device_id), self._actor_at(timestamp))
        self.actor = self._actor_at(self.elapsed_ms)
        if self.elapsed_ms >= duration:
            self.mode = "ready"
        return self.actor

    def clear(self) -> None:
        self.frames.clear()
        self.mode = "idle"
        self.elapsed_ms = 0.0
        self.recorded_ms = 0.0
        self.sample_accumulator_ms = 0.0
        self.interaction_count = 0
        self.pending_interaction_id = None
        self.fired_interactions.clear()
        self.actor = None
        self._last_player = None

    def resume_state(self) -> dict[str, object] | None:
        """Return a portable trace only after a complete route was recorded."""
        if not self.has_trace:
            return None
        return {"version": 1, "frames": [dict(frame) for frame in self.frames]}

    @classmethod
    def validate_resume_state(cls, value: object) -> bool:
        if not isinstance(value, dict) or set(value) != {"version", "frames"}:
            return False
        if type(value.get("version")) is not int or value["version"] != 1:
            return False
        frames = value.get("frames")
        if not isinstance(frames, list) or not 2 <= len(frames) <= SHADE_MAX_SAMPLES:
            return False
        previous_time = -1.0
        interactions = 0
        allowed = set(SHADE_ALLOWED_INTERACTIONS)
        for frame in frames:
            if not isinstance(frame, dict) or set(frame) != {
                "t", "x", "y", "w", "h", "interactDeviceId"
            }:
                return False
            timestamp = frame.get("t")
            if (type(timestamp) not in (int, float) or not math.isfinite(timestamp)
                    or timestamp <= previous_time or timestamp > SHADE_MAX_DURATION_SECONDS * 1000):
                return False
            for key, maximum in (("x", None), ("y", None), ("w", 160.0), ("h", 160.0)):
                number = frame.get(key)
                if (type(number) not in (int, float) or not math.isfinite(number)
                        or (key in ("w", "h") and not 0 < number <= maximum)):
                    return False
            device_id = frame.get("interactDeviceId")
            if device_id is not None:
                if not isinstance(device_id, str) or device_id not in allowed:
                    return False
                interactions += 1
            previous_time = float(timestamp)
        return interactions <= SHADE_MAX_INTERACTIONS

    def restore_resume_state(self, value: object) -> None:
        if not self.validate_resume_state(value):
            raise ValueError("Invalid Norn's Shade trace.")
        self.clear()
        self.frames = [dict(frame) for frame in value["frames"]]
        self.mode = "ready"
        self.recorded_ms = float(self.frames[-1]["t"])
        self.interaction_count = sum(
            frame["interactDeviceId"] is not None for frame in self.frames
        )


class LevelNineteenPuzzle:
    """Three ordered runes, optional Norn shade cache and the fjord light path."""

    interaction_radius = 112.0
    sonar_range = 900.0
    shade_device_ids = SHADE_ALLOWED_INTERACTIONS
    # Derived renderer/occlusion geometry is rebuilt from the live world after load.
    resume_state_fields = ("light_obstacles", "beam_segments")

    def __init__(self) -> None:
        self.states: dict[str, bool | int] = {
            "shore-rune": False,
            "shade-memory-sigil": False,
            "shade-memory-plate": False,
            "shade-secret-switch": False,
            "shade-memory-cache": False,
            "tide-rune": False,
            "fjord-gravity-anchor": 0,
            "sky-rune": False,
            "fjord-gate": 0,
            "fjord-prism": False,
        }
        self.devices = (
            PuzzleDevice("shore-rune", 700, 335, "Shore rune"),
            PuzzleDevice("shade-memory-sigil", 1120, 245, "Norn memory sigil", hidden=True),
            PuzzleDevice("shade-memory-plate", 1320, 355, "Norn memory plate"),
            PuzzleDevice(SHADE_MEMORY_SWITCH, 1570, 330, "Open the Norn memory cache"),
            PuzzleDevice(SHADE_MEMORY_CACHE, 1740, 330, "Norn memory cache", hidden=True),
            PuzzleDevice("tide-rune", 2150, 335, "Tide rune"),
            PuzzleDevice("fjord-gravity-anchor", 2850, 330, "Tune the fjord gravity rune"),
            PuzzleDevice("sky-rune", 3650, 335, "Hidden sky rune", hidden=True),
            PuzzleDevice("fjord-gate", 4250, 330, "Align the fjord gate"),
            PuzzleDevice("fjord-prism", 4650, 330, "Fjord prism"),
        )
        self.revealed: set[str] = set()
        self.reveal_timers: dict[str, float] = {}
        self.revealed_surfaces: set[str] = set()
        self.last_echoes: tuple[tuple[str, str, float], ...] = ()
        self.nearby: PuzzleDevice | None = None
        self.last_hint = ""
        self.last_interaction_id: str | None = None
        self.beam_segments: list[dict[str, object]] = []
        self.light_obstacles: tuple[object, ...] | list[object] = ()
        self.light_tracer = LightPropagationSystem(LEVEL_NINETEEN_LIGHT_NETWORK)
        self.update(0.0)

    @property
    def completed(self) -> bool:
        return all(self.states[key] == expected for key, expected in LEVEL_NINETEEN_REQUIRED)

    @property
    def progress(self) -> tuple[int, int]:
        return sum(self.states[key] == value for key, value in LEVEL_NINETEEN_REQUIRED), len(LEVEL_NINETEEN_REQUIRED)

    def _requirements_met(self, device_id: str) -> bool:
        requirements = {
            "shade-memory-sigil": ("shore-rune", True),
            "shade-secret-switch": ("shade-memory-plate", True),
            SHADE_MEMORY_CACHE: (SHADE_MEMORY_SWITCH, True),
            "tide-rune": ("shore-rune", True),
            "sky-rune": ("tide-rune", True),
        }
        requirement = requirements.get(device_id)
        return requirement is None or self.states[requirement[0]] == requirement[1]

    def _device_available(self, device: PuzzleDevice) -> bool:
        if device.id in ("shade-memory-plate", "fjord-prism"):
            return False
        if device.hidden and device.id not in self.revealed:
            return False
        if device.id == SHADE_MEMORY_CACHE and not self.states[SHADE_MEMORY_SWITCH]:
            return False
        if device.id == "shade-memory-sigil" and self.states[device.id]:
            return False
        if device.id in ("shore-rune", "tide-rune", "sky-rune", SHADE_MEMORY_SWITCH, SHADE_MEMORY_CACHE) and self.states[device.id]:
            return False
        if device.id == "fjord-gate" and self.states[device.id] == 1:
            return False
        return True

    def nearest(self, player: Player) -> PuzzleDevice | None:
        best = None
        best_distance = self.interaction_radius
        for device in self.devices:
            if not self._device_available(device):
                continue
            distance = math.hypot(player.center_x - device.x, player.center_y - device.y)
            if distance <= best_distance:
                best, best_distance = device, distance
        self.nearby = best
        return best

    def interact(self, player: Player) -> str:
        self.last_interaction_id = None
        device = self.nearest(player)
        if device is None:
            self.last_hint = "Restore the shore, tide and sky runes in order, then align the fjord gate."
            return self.last_hint
        key = device.id
        if not self._requirements_met(key):
            self.last_hint = {
                "shade-memory-sigil": "Restore the shore rune before recording the Norn memory sigil.",
                "shade-secret-switch": "Replay your shade on the memory plate to open the Norn memory cache.",
                SHADE_MEMORY_CACHE: "Open the Norn memory cache switch first.",
                "tide-rune": "Restore the shore rune before activating the tide rune.",
                "sky-rune": "Restore the tide rune before activating the hidden sky rune.",
            }.get(key, "A preceding rune must be restored first.")
            return self.last_hint

        if key == "fjord-gravity-anchor":
            self.states[key] = (int(self.states[key]) + 1) % 3
            self.last_hint = ("Gravity rune idle." if self.states[key] == 0 else
                              "Fjord gravity well attracts you." if self.states[key] == 1 else
                              "Fjord gravity well repels you.")
        elif key == "fjord-gate":
            if not all(self.states[item] for item in ("shore-rune", "tide-rune", "sky-rune")):
                self.last_hint = "Restore all three fjord runes before aligning the gate."
                return self.last_hint
            self.states[key] = (int(self.states[key]) + 1) % 4
            self.last_hint = "The fjord gate aligns with the prism." if self.states[key] == 1 else f"Fjord gate orientation {self.states[key]}; align it to 1."
        elif key == SHADE_MEMORY_CACHE:
            self.states[key] = True
            self.last_hint = "Norn memory cache opened. Optional memory recovered."
        elif key == SHADE_MEMORY_SWITCH:
            if not self.states["shade-memory-plate"]:
                self.last_hint = "Replay your shade on the memory plate before opening the cache."
                return self.last_hint
            self.states[key] = True
            self.revealed.add(SHADE_MEMORY_CACHE)
            self.last_hint = "The Norn memory plate holds. The hidden cache is revealed."
        else:
            self.states[key] = True
            self.last_hint = f"{device.label} restored."
            if key == "shade-memory-sigil":
                self.last_interaction_id = key
        self.update(0.0)
        return self.last_hint

    def interact_from_shade(self, device_id: str, actor: dict[str, object] | None) -> bool:
        if self.completed or actor is None or device_id not in self.shade_device_ids or device_id != "shade-memory-sigil":
            return False
        if not self._requirements_met(device_id):
            return False
        x, y = float(actor["x"]), float(actor["y"])
        width, height = float(actor["width"]), float(actor["height"])
        device = next(item for item in self.devices if item.id == device_id)
        distance = math.hypot(x + width / 2 - device.x, y + height / 2 - device.y)
        if distance > self.interaction_radius:
            return False
        self.states[device_id] = True
        self.last_hint = "The recorded shade replays the Norn memory sigil."
        return True

    def update_shade_occupancy(
        self,
        actors: dict[str, object] | list[dict[str, object]] | tuple[dict[str, object], ...] | None,
    ) -> None:
        """The optional plate accepts either player's shade, never a live diver."""
        if actors is None:
            candidates = ()
        elif isinstance(actors, dict):
            candidates = (actors,)
        else:
            candidates = tuple(actor for actor in actors if isinstance(actor, dict))
        px, py, pw, ph = SHADE_MEMORY_PLATE
        self.states["shade-memory-plate"] = any(
            float(actor["x"]) < px + pw
            and float(actor["x"]) + float(actor["width"]) > px
            and float(actor["y"]) < py + ph
            and float(actor["y"]) + float(actor["height"]) > py
            for actor in candidates
        )

    def sonar(self, player: Player) -> tuple[str, ...]:
        origin_x, origin_y = player.center_x, player.center_y
        newly_revealed = []
        for device in self.devices:
            if not device.hidden or device.id == SHADE_MEMORY_CACHE or device.id in self.revealed:
                continue
            if math.hypot(origin_x - device.x, origin_y - device.y) <= self.sonar_range:
                self.revealed.add(device.id)
                self.reveal_timers[device.id] = 8.0
                newly_revealed.append(device.id)
        echoes = []
        for surface in LEVEL_NINETEEN_ECHO_SURFACES:
            cx, cy = surface.x + surface.width / 2, surface.y + surface.height / 2
            distance = math.hypot(origin_x - cx, origin_y - cy)
            if distance <= self.sonar_range:
                echoes.append((surface.id, surface.material, distance))
                if surface.id not in self.revealed_surfaces:
                    self.revealed_surfaces.add(surface.id)
                    newly_revealed.append(surface.id)
        self.last_echoes = tuple(echoes)
        if newly_revealed:
            self.last_hint = "Sonar reveals " + ", ".join(newly_revealed) + "."
        elif echoes:
            self.last_hint = "Sonar returns: " + ", ".join(
                f"{material} ({round(distance)}px)" for _, material, distance in echoes
            ) + "."
        else:
            self.last_hint = "Sonar sweep complete. No new rune or material return in range."
        return tuple(newly_revealed)

    def update_currents(self, player: Player) -> None:
        player.current_flow_x = 0.0
        player.current_flow_y = 0.0
        player.current_surf_multiplier = 1.0
        x, y, width, height, vx = FJORD_CURRENT
        if self.states["tide-rune"] and (
            x <= player.center_x <= x + width and y <= player.center_y <= y + height
        ):
            player.current_flow_x = vx

    def update_environment(self, player: Player | tuple[Player, ...], delta_time: float) -> None:
        if not self.states["tide-rune"]:
            return
        polarity = int(self.states["fjord-gravity-anchor"])
        if polarity not in (1, 2):
            return
        actors = player if isinstance(player, (tuple, list)) else (player,)
        x, y, radius, strength, stop_radius = FJORD_GRAVITY_FIELD
        direction = 1.0 if polarity == 1 else -1.0
        step = max(0.0, min(float(delta_time), 1.0 / 15.0))
        for actor in actors:
            dx, dy = x - actor.center_x, y - actor.center_y
            distance = math.hypot(dx, dy)
            if distance <= stop_radius or distance >= radius or distance <= 1e-9:
                continue
            falloff = 1.0 - distance / radius
            acceleration = strength * falloff * direction
            actor.vx = max(-300.0, min(300.0, actor.vx + dx / distance * acceleration * step))
            actor.vy = max(-260.0, min(260.0, actor.vy + dy / distance * acceleration * step))

    def update(self, delta_time: float) -> None:
        dt = max(0.0, float(delta_time))
        for device_id in tuple(self.reveal_timers):
            self.reveal_timers[device_id] = max(0.0, self.reveal_timers[device_id] - dt)
            if self.reveal_timers[device_id] == 0 and not self.states.get(device_id, False):
                self.revealed.discard(device_id)
                del self.reveal_timers[device_id]
        self._refresh_light_network()

    def _refresh_light_network(self) -> None:
        """Trace the lantern through the live mirror and platform geometry."""
        result = self.light_tracer.update(self.states, self.light_obstacles)
        self.beam_segments = result["segments"]
        self.states["fjord-prism"] = any(
            receiver["id"] == "fjord-prism" and receiver["active"]
            for receiver in result["receivers"]
        )

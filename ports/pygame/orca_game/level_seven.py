"""Level 7 Echo Caverns puzzle and optional acoustic-memory secret."""

from __future__ import annotations

import copy
import math

from .models import Player
from .puzzle import PuzzleDevice


LEVEL_SEVEN_REQUIRED = (
    ("mouth-beacon", True),
    ("gallery-beacon", True),
    ("vault-beacon", True),
    ("resonant-crystal", 1),
)

ECHO_SURFACES = (
    ("cavern-stone-return", 900.0, 255.0, 90.0, 150.0, "stone"),
    ("resonance-hollow-return", 1120.0, 250.0, 120.0, 160.0, "hollow"),
    ("sound-absorbing-wall", 1940.0, 270.0, 70.0, 140.0, "absorbing"),
    ("memory-west-stone", 2110.0, 245.0, 100.0, 150.0, "stone"),
    ("memory-east-hollow", 2520.0, 245.0, 120.0, 150.0, "hollow"),
)


class LevelSevenPuzzle:
    """Three-beacon objective and source-matched optional acoustic memory."""

    interaction_radius = 112.0
    sonar_range = 760.0
    chamber_bounds = (2050.0, 200.0, 660.0, 230.0)
    console = (2380.0, 370.0, 120.0)
    max_pulses = 4
    max_echoes_per_pulse = 12
    replay_interval = 0.65
    reveal_duration = 9.0
    min_origin_separation = 220.0
    material_profiles = {
        "stone": ("sharp", 0.9, 0.08, 1050.0),
        "hollow": ("ring", 1.0, 0.04, 1800.0),
        "absorbing": ("damped", 0.52, 0.92, 850.0),
    }

    def __init__(self) -> None:
        self.states: dict[str, bool | int] = {
            "mouth-beacon": False, "gallery-beacon": False,
            "vault-beacon": False, "memory-cache": False,
            "resonant-crystal": 0,
        }
        self.devices = (
            PuzzleDevice("mouth-beacon", 760, 340, "Mouth echo receiver", hidden=True),
            PuzzleDevice("gallery-beacon", 2220, 335, "Resonance gallery receiver", hidden=True),
            PuzzleDevice("vault-beacon", 3820, 330, "Beacon vault receiver", hidden=True),
            PuzzleDevice("memory-cache", 2600, 360, "Open the forgotten echo cache", hidden=True),
            PuzzleDevice("resonant-crystal", 1700, 445, "Move the resonant crystal into the relay notch"),
        )
        self.revealed: set[str] = set()
        self.recordings: list[dict[str, object]] = []
        self.playback: list[dict[str, object]] = []
        self.playback_elapsed = 0.0
        self.playback_index = 0
        self.playback_wave: dict[str, object] | None = None
        self.playback_waves: list[dict[str, object]] = []
        self.playback_echoes: list[dict[str, object]] = []
        self.echo_traces: list[dict[str, object]] = []
        self.audio_events: list[tuple[str, float]] = []
        self.cache_reveal_remaining = 0.0
        self.last_hint = ""
        self.nearby: PuzzleDevice | None = None
        self.last_replayed: dict[str, object] | None = None
        self.elapsed = 0.0

    # These fields use a dedicated JSON-safe resume payload because nested
    # tuple coordinates become lists in JSON and cannot be restored by the
    # generic same-shape puzzle-field copier.
    resume_state_fields = frozenset({
        "recordings", "playback", "playback_elapsed", "playback_index",
        "playback_wave", "playback_waves", "playback_echoes", "echo_traces",
        "cache_reveal_remaining", "revealed", "last_replayed", "elapsed",
        "last_hint", "audio_events",
    })
    max_live_traces = 256
    max_playback_waves = 4
    _surface_by_id = {
        item[0]: {
            "material": item[5],
            "center": (item[1] + item[3] / 2, item[2] + item[4] / 2),
        }
        for item in ECHO_SURFACES
    }
    _revealed_ids = frozenset({"mouth-beacon", "gallery-beacon", "vault-beacon", "memory-cache"})

    def resume_state(self) -> dict[str, object]:
        """Return the optional chamber's complete resumable state as JSON data."""
        return copy.deepcopy({
            "recordings": self.recordings,
            "playback": self.playback,
            "playback_elapsed": self.playback_elapsed,
            "playback_index": self.playback_index,
            "playback_wave": self.playback_wave,
            "playback_waves": self.playback_waves,
            "playback_echoes": self.playback_echoes,
            "echo_traces": self.echo_traces,
            "cache_reveal_remaining": self.cache_reveal_remaining,
            "revealed": sorted(self.revealed),
            "last_replayed": self.last_replayed,
            "elapsed": self.elapsed,
            "last_hint": self.last_hint,
        })

    @staticmethod
    def validate_resume_state(data: object) -> bool:
        """Validate all nested recording/replay data before mutating a live game."""
        if not isinstance(data, dict):
            return False
        expected = {
            "recordings", "playback", "playback_elapsed", "playback_index",
            "playback_wave", "playback_waves", "playback_echoes", "echo_traces",
            "cache_reveal_remaining", "revealed", "last_replayed", "elapsed",
            "last_hint",
        }
        if set(data) != expected:
            return False

        def finite_number(value: object, *, minimum: float = 0.0, maximum: float | None = None) -> bool:
            return (
                type(value) in (int, float)
                and math.isfinite(value)
                and value >= minimum
                and (maximum is None or value <= maximum)
            )

        def point(value: object, *, chamber_only: bool = False) -> bool:
            if (not isinstance(value, (list, tuple)) or len(value) != 2
                    or not all(finite_number(item, minimum=-100_000, maximum=100_000) for item in value)):
                return False
            if not chamber_only:
                return True
            left, top, width, height = LevelSevenPuzzle.chamber_bounds
            return left <= value[0] <= left + width and top <= value[1] <= top + height

        def near(a: object, b: object) -> bool:
            return (
                isinstance(a, (list, tuple)) and isinstance(b, (list, tuple))
                and len(a) == len(b) == 2
                and all(abs(float(x) - float(y)) <= 0.01 for x, y in zip(a, b))
            )

        if not all(finite_number(data[key]) for key in ("playback_elapsed", "elapsed")):
            return False

        def valid_echo(echo: object, origin: object, *, with_remaining: bool = False) -> bool:
            if not isinstance(echo, dict):
                return False
            keys = {
                "surface_id", "material", "signature", "intensity",
                "x1", "y1", "x2", "y2",
            }
            if with_remaining:
                keys.add("remaining")
            if set(echo) != keys:
                return False
            surface_id = echo.get("surface_id")
            if not isinstance(surface_id, str):
                return False
            surface = LevelSevenPuzzle._surface_by_id.get(surface_id)
            if surface is None:
                return False
            signature = LevelSevenPuzzle.material_profiles[surface["material"]][0]
            coordinates = (echo["x1"], echo["y1"], echo["x2"], echo["y2"])
            if not all(finite_number(value, minimum=-100_000, maximum=100_000) for value in coordinates):
                return False
            if (echo["material"] != surface["material"] or echo["signature"] != signature
                    or not finite_number(echo["intensity"], minimum=0.08, maximum=1.0)
                    or not near((echo["x1"], echo["y1"]), origin)
                    or not near((echo["x2"], echo["y2"]), surface["center"])):
                return False
            return not with_remaining or finite_number(echo["remaining"], minimum=0.000001, maximum=1.8)

        def valid_pulse(pulse: object) -> bool:
            if not isinstance(pulse, dict) or set(pulse) != {
                "origin", "player_index", "range", "recorded_at", "echoes",
            }:
                return False
            if not point(pulse["origin"], chamber_only=True):
                return False
            if type(pulse["player_index"]) is not int or pulse["player_index"] not in (0, 1):
                return False
            if not finite_number(pulse["range"], minimum=0.001, maximum=LevelSevenPuzzle.sonar_range):
                return False
            if not finite_number(pulse["recorded_at"]):
                return False
            echoes = pulse["echoes"]
            return (
                isinstance(echoes, (list, tuple))
                and len(echoes) <= LevelSevenPuzzle.max_echoes_per_pulse
                and all(valid_echo(echo, pulse["origin"]) for echo in echoes)
            )

        def valid_live_trace(trace: object) -> bool:
            if not isinstance(trace, dict) or set(trace) != {
                "surface_id", "material", "signature", "intensity", "origin",
                "target", "x1", "y1", "x2", "y2", "remaining",
            }:
                return False
            surface_id = trace.get("surface_id")
            if not isinstance(surface_id, str):
                return False
            surface = LevelSevenPuzzle._surface_by_id.get(surface_id)
            if surface is None:
                return False
            echo = {key: trace[key] for key in (
                "surface_id", "material", "signature", "intensity", "x1", "y1", "x2", "y2",
            )}
            return (
                point(trace["origin"], chamber_only=True)
                and point(trace["target"])
                and near(trace["target"], surface["center"])
                and valid_echo(echo, trace["origin"])
                and finite_number(trace["remaining"], minimum=0.000001, maximum=1.8)
            )

        def valid_wave(wave: object) -> bool:
            return (
                isinstance(wave, dict)
                and set(wave) == {"origin", "range", "player_index", "remaining", "duration"}
                and point(wave["origin"], chamber_only=True)
                and finite_number(wave["range"], minimum=0.001, maximum=LevelSevenPuzzle.sonar_range)
                and type(wave["player_index"]) is int and wave["player_index"] in (0, 1)
                and finite_number(wave["remaining"], minimum=0.000001, maximum=1.25)
                and finite_number(wave["duration"], minimum=1.25, maximum=1.25)
            )

        recordings, playback = data["recordings"], data["playback"]
        waves, playback_echoes, echo_traces = (
            data["playback_waves"], data["playback_echoes"], data["echo_traces"]
        )
        if (not isinstance(recordings, list) or len(recordings) > LevelSevenPuzzle.max_pulses
                or not isinstance(playback, list) or len(playback) > LevelSevenPuzzle.max_pulses
                or not isinstance(waves, list) or len(waves) > LevelSevenPuzzle.max_playback_waves
                or not isinstance(playback_echoes, list) or len(playback_echoes) > LevelSevenPuzzle.max_live_traces
                or not isinstance(echo_traces, list) or len(echo_traces) > LevelSevenPuzzle.max_live_traces):
            return False
        if not all(valid_pulse(item) for item in recordings + playback):
            return False
        if any(pulse["recorded_at"] > data["elapsed"] + 1e-6 for pulse in recordings):
            return False
        if any(not valid_wave(wave) for wave in waves):
            return False
        if any(
            not point((echo.get("x1"), echo.get("y1")), chamber_only=True)
            or not valid_echo(echo, (echo.get("x1"), echo.get("y1")), with_remaining=True)
            for echo in playback_echoes if isinstance(echo, dict)
        ) or any(not isinstance(echo, dict) for echo in playback_echoes):
            return False
        if any(not valid_live_trace(trace) for trace in echo_traces):
            return False
        if data["playback_elapsed"] > LevelSevenPuzzle.replay_interval + 1e-6:
            return False
        if not finite_number(data["cache_reveal_remaining"], maximum=LevelSevenPuzzle.reveal_duration):
            return False
        if type(data["playback_index"]) is not int or not 0 <= data["playback_index"] <= LevelSevenPuzzle.max_pulses:
            return False
        if data["playback_index"] + len(playback) > LevelSevenPuzzle.max_pulses:
            return False
        if data["playback_wave"] is not None and not valid_wave(data["playback_wave"]):
            return False
        if data["playback_wave"] is not None and (not waves or waves[-1] != data["playback_wave"]):
            return False
        if data["last_replayed"] is not None and (
            not valid_pulse(data["last_replayed"])
            or data["last_replayed"]["recorded_at"] > data["elapsed"] + 1e-6
        ):
            return False
        if data["playback_index"] > 0 and data["last_replayed"] is None:
            return False
        if (not isinstance(data["revealed"], list)
                or any(not isinstance(item, str) for item in data["revealed"])
                or len(data["revealed"]) != len(set(data["revealed"]))
                or any(item not in LevelSevenPuzzle._revealed_ids for item in data["revealed"])
                or not isinstance(data["last_hint"], str) or len(data["last_hint"]) > 512):
            return False
        if data["cache_reveal_remaining"] > 0 and "memory-cache" not in data["revealed"]:
            return False
        return True

    def restore_resume_state(self, data: dict[str, object]) -> None:
        """Restore recordings and an in-flight replay after resume validation."""
        if not self.validate_resume_state(data):
            raise ValueError("Invalid Level 7 acoustic-memory resume state.")
        restored = copy.deepcopy(data)
        self.recordings = restored["recordings"]
        self.playback = restored["playback"]
        self.playback_elapsed = float(restored["playback_elapsed"])
        self.playback_index = int(restored["playback_index"])
        self.playback_wave = restored["playback_wave"]
        self.playback_waves = restored["playback_waves"]
        self.playback_echoes = restored["playback_echoes"]
        self.echo_traces = restored["echo_traces"]
        self.cache_reveal_remaining = float(restored["cache_reveal_remaining"])
        self.revealed = set(restored["revealed"])
        self.last_replayed = restored["last_replayed"]
        self.elapsed = float(restored["elapsed"])
        self.last_hint = str(restored["last_hint"])
        # Audio cues are one-shot effects, not part of the resume contract.
        self.audio_events.clear()
        self.nearby = None

    @property
    def completed(self) -> bool:
        return all(self.states[key] == expected for key, expected in LEVEL_SEVEN_REQUIRED)

    @property
    def progress(self) -> tuple[int, int]:
        return sum(self.states[key] == expected for key, expected in LEVEL_SEVEN_REQUIRED), len(LEVEL_SEVEN_REQUIRED)

    @property
    def recording_count(self) -> int:
        return len(self.recordings)

    @property
    def playback_active(self) -> bool:
        return bool(self.playback) or bool(self.playback_waves) or self.playback_wave is not None

    def update_currents(self, player: Player) -> None:
        player.current_flow_x = 0.0
        player.current_flow_y = 0.0
        player.current_surf_multiplier = 1.0

    def update(self, delta_time: float) -> None:
        dt = max(0.0, float(delta_time))
        self.elapsed += dt
        self.cache_reveal_remaining = max(0.0, self.cache_reveal_remaining - dt)
        self.echo_traces = [
            {**trace, "remaining": float(trace["remaining"]) - dt}
            for trace in self.echo_traces if float(trace["remaining"]) > dt
        ]
        self.playback_echoes = [
            {**trace, "remaining": float(trace["remaining"]) - dt}
            for trace in self.playback_echoes if float(trace["remaining"]) > dt
        ]
        self.playback_waves = [
            {**wave, "remaining": float(wave["remaining"]) - dt}
            for wave in self.playback_waves if float(wave["remaining"]) > dt
        ]
        playback_wave_finished = False
        if self.playback_wave is not None:
            remaining = float(self.playback_wave["remaining"]) - dt
            playback_wave_finished = remaining <= 0
            self.playback_wave = (
                {**self.playback_wave, "remaining": remaining}
                if remaining > 0 else None
            )
        if self.cache_reveal_remaining == 0.0 and not self.states["memory-cache"]:
            self.revealed.discard("memory-cache")

        if not self.playback:
            if playback_wave_finished and self.playback_index > 0:
                if self._evaluate_memory_solution():
                    self.last_hint = "The stone and hollow echoes align. A memory cache has appeared."
                else:
                    self.last_hint = "The recorded echoes fade. Try two separated positions and capture both return types."
            return

        # Match the source runtime: emit at most one stored pulse per simulation
        # update. A long frame never catches the replay up by emitting several
        # simultaneous waves.
        if self.playback_index > 0:
            self.playback_elapsed += dt
            if self.playback_elapsed < self.replay_interval:
                return
        self.playback_elapsed = 0.0
        pulse = self.playback.pop(0)
        self.playback_index += 1
        self.last_replayed = pulse
        ox, oy = pulse["origin"]
        self.playback_wave = {
            "origin": (float(ox), float(oy)), "range": float(pulse["range"]),
            "player_index": int(pulse["player_index"]), "remaining": 1.25,
            "duration": 1.25,
        }
        self.playback_waves.append(dict(self.playback_wave))
        self.playback_waves = self.playback_waves[-self.max_playback_waves:]
        self.audio_events.append(("pulse", 1.0))
        for echo in pulse["echoes"]:
            trace = {**echo, "remaining": 1.8}
            self.playback_echoes.append(trace)
            self.audio_events.append((str(echo["signature"]), float(echo["intensity"])))
        self.playback_echoes = self.playback_echoes[-self.max_live_traces:]
        self.audio_events = self.audio_events[-64:]

    def sonar(self, player: Player, player_index: int = 0) -> tuple[str, ...]:
        if type(player_index) is not int or player_index not in (0, 1):
            raise ValueError("player_index must identify Player 1 or Player 2.")
        origin = (player.center_x, player.center_y)
        newly_revealed = []
        for device in self.devices:
            if not device.hidden or device.id == "memory-cache" or device.id in self.revealed:
                continue
            if math.hypot(origin[0] - device.x, origin[1] - device.y) <= self.sonar_range:
                self.revealed.add(device.id)
                newly_revealed.append(device.id)

        left, top, width, height = self.chamber_bounds
        if left <= origin[0] <= left + width and top <= origin[1] <= top + height and not self.playback_active:
            echoes = []
            surfaces = sorted(ECHO_SURFACES, key=lambda item: math.hypot(
                item[1] + item[3] / 2 - origin[0], item[2] + item[4] / 2 - origin[1]
            ))
            for surface_id, x, y, w, h, material in surfaces:
                target = (x + w / 2, y + h / 2)
                distance = math.hypot(origin[0] - target[0], origin[1] - target[1])
                if distance > self.sonar_range or self._blocked(origin, target, surface_id):
                    continue
                signature, reflectivity, attenuation, duration_ms = self.material_profiles[material]
                intensity = reflectivity * self._attenuation(origin, target, surface_id)
                if intensity < 0.08:
                    continue
                trace = {
                    "surface_id": surface_id, "material": material,
                    "signature": signature, "intensity": intensity,
                    "origin": origin, "target": target,
                    "x1": origin[0], "y1": origin[1], "x2": target[0], "y2": target[1],
                    "remaining": duration_ms * max(0.35, intensity) / 1000.0,
                }
                self.echo_traces.append(trace)
                self.echo_traces = self.echo_traces[-self.max_live_traces:]
                if (left <= target[0] <= left + width and top <= target[1] <= top + height
                        and len(echoes) < self.max_echoes_per_pulse):
                    echoes.append({
                        "surface_id": surface_id, "material": material,
                        "signature": signature, "intensity": intensity,
                        "x1": origin[0], "y1": origin[1], "x2": target[0], "y2": target[1],
                    })
                self.audio_events.append((signature, intensity))
            self.recordings.append({
                "origin": origin, "player_index": int(player_index),
                "range": self.sonar_range, "recorded_at": self.elapsed,
                "echoes": tuple(echoes),
            })
            self.recordings = self.recordings[-self.max_pulses:]
            self.last_hint = f"Echo recorded ({len(self.recordings)}/{self.max_pulses}) by diver {player_index + 1}. Return to the console to replay."
        elif newly_revealed:
            self.last_hint = "Sonar reveals an echo beacon. Swim closer and interact."
        else:
            self.last_hint = "Sonar sweep complete. No new beacon or chamber recording."
        self.audio_events.append(("pulse", 1.0))
        self.audio_events = self.audio_events[-64:]
        return tuple(newly_revealed)

    def _blocked(self, origin: tuple[float, float], target: tuple[float, float], target_id: str) -> bool:
        # The absorbing wall occludes echoes whose ray crosses its rectangle.
        if target_id == "sound-absorbing-wall":
            return False
        return self._segment_intersects_rect(origin, target, (1940.0, 270.0, 70.0, 140.0))

    @staticmethod
    def _segment_intersects_rect(a: tuple[float, float], b: tuple[float, float],
                                 rect: tuple[float, float, float, float]) -> bool:
        x, y, w, h = rect
        dx, dy = b[0] - a[0], b[1] - a[1]
        t0, t1 = 0.0, 1.0
        for p, q in ((-dx, a[0] - x), (dx, x + w - a[0]),
                     (-dy, a[1] - y), (dy, y + h - a[1])):
            if abs(p) < 1e-9:
                if q < 0:
                    return False
            else:
                ratio = q / p
                if p < 0:
                    t0 = max(t0, ratio)
                else:
                    t1 = min(t1, ratio)
                if t0 > t1:
                    return False
        return True

    def _attenuation(self, origin: tuple[float, float], target: tuple[float, float], target_id: str) -> float:
        transmission = 1.0
        for surface_id, x, y, w, h, material in ECHO_SURFACES:
            if surface_id == target_id:
                continue
            if self._segment_intersects_rect(origin, target, (x, y, w, h)):
                transmission *= 1.0 - self.material_profiles[material][2]
        return transmission

    def nearest(self, player: Player) -> PuzzleDevice | None:
        candidates = []
        for device in self.devices:
            if self.states[device.id] is True:
                continue
            if device.hidden and device.id not in self.revealed:
                continue
            if device.id == "resonant-crystal" and int(self.states[device.id]) >= 1:
                continue
            candidates.append(device)
        best = None
        best_distance = self.interaction_radius
        for device in candidates:
            distance = math.hypot(player.center_x - device.x, player.center_y - device.y)
            if distance <= best_distance:
                best, best_distance = device, distance
        self.nearby = best
        return best

    def interact(self, player: Player) -> str:
        distance_to_console = math.hypot(player.center_x - self.console[0], player.center_y - self.console[1])
        if distance_to_console <= self.console[2]:
            if self.playback_active:
                self.playback.clear()
                self.playback_elapsed = 0.0
                self.playback_index = 0
                self.last_replayed = None
                self.playback_wave = None
                self.playback_waves.clear()
                self.playback_echoes.clear()
                self.last_hint = "Acoustic memory playback cancelled. Recordings are preserved."
                return self.last_hint
            if len(self.recordings) < 2:
                self.last_hint = "Record at least two sonar pulses inside the marked chamber before replaying."
                return self.last_hint
            self.playback = [dict(pulse) for pulse in self.recordings]
            self.playback_elapsed = 0.0
            self.playback_index = 0
            self.playback_wave = None
            self.playback_waves.clear()
            self.playback_echoes.clear()
            self.last_replayed = None
            self.last_hint = f"Replaying {len(self.playback)} recorded sonar pulses."
            return self.last_hint

        device = self.nearest(player)
        if device is None:
            self.last_hint = "Swim closer to a revealed echo beacon or the resonant crystal."
            return self.last_hint
        key = device.id
        if key == "resonant-crystal":
            self.states[key] = 1
            self.states["gallery-beacon"] = True
            self.revealed.add("gallery-beacon")
            self.last_hint = "The resonant crystal locks into the relay notch. The gallery beacon answers."
        elif key == "memory-cache":
            self.states[key] = True
            self.last_hint = "Forgotten echo cache opened. Optional memory recovered."
        else:
            self.states[key] = True
            self.last_hint = f"{device.label} activated."
        return self.last_hint

    def _evaluate_memory_solution(self) -> bool:
        if self.states["memory-cache"] or len(self.recordings) < 2:
            return False
        captured = {echo["surface_id"] for pulse in self.recordings for echo in pulse["echoes"]}
        if not {"memory-west-stone", "memory-east-hollow"}.issubset(captured):
            return False
        origins = [pulse["origin"] for pulse in self.recordings]
        distinct = any(
            math.hypot(a[0] - b[0], a[1] - b[1]) >= self.min_origin_separation
            for index, a in enumerate(origins) for b in origins[index + 1:]
        )
        if not distinct:
            return False
        self.revealed.add("memory-cache")
        self.cache_reveal_remaining = self.reveal_duration
        return True

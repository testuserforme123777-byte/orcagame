"""Pygame application state and gameplay for the migrated campaign stages."""

from __future__ import annotations

import math
from dataclasses import replace

from .camera import Camera
from .config import GROUND_Y, SIMULATION_STEP, WINDOW_HEIGHT, WINDOW_WIDTH
from .controls import InputState, PLAYER_TWO_DEFAULT_ACTION_BINDINGS
from .enemies import WalkerSystem
from .bosses import BossSystem
from .models import Platform, Player, Projectile
from .physics import SwimPhysics
from .puzzle import LevelOnePuzzle, LevelTwoPuzzle, LevelThreePuzzle, LevelFourPuzzle
from .level_five import LevelFivePuzzle
from .level_six import LevelSixPuzzle
from .level_seven import LevelSevenPuzzle
from .level_eight import LevelEightPuzzle
from .level_nine import LevelNinePuzzle
from .level_ten import LevelTenPuzzle, LEVEL_TEN_FIELDS
from .level_eleven import LevelElevenPuzzle
from .level_twelve import LevelTwelvePuzzle
from .level_thirteen import LevelThirteenPuzzle
from .level_fourteen import LevelFourteenPuzzle, FLOES
from .level_fifteen import LevelFifteenPuzzle
from .level_sixteen import LevelSixteenPuzzle
from .level_seventeen import LevelSeventeenPuzzle
from .level_eighteen import LevelEighteenPuzzle, PressureDepthSystem
from .level_nineteen import LevelNineteenPuzzle, NornsShadeSystem
from .level_twenty import LevelTwentyPuzzle
from .level_twenty_one import LevelTwentyOnePuzzle
from .world import CampaignLevel, create_campaign_level
from .custom_puzzle import CustomLevelPuzzle
from .movable_objects import MagneticFieldSpec, MovableObjectSet, ObjectSpec, nearest_stop
from .moving_platforms import MovingPlatformSet
from .ecosystem_fields import FieldSpec
from .sprite_manifest import SUPPORTED_CHARACTERS
from .bonus_runtime import EchoEncounter, EchoPuzzle, create_echo_world
from .environment import (
    BreathPocket, BreathSystem, BioluminescenceSystem, TrenchLightingSystem,
    DirectionalPressureField, PressureDome, PressureEmitter, PressureRelay, PressureNetwork,
    PressureDepthSystem as GenericPressureDepthSystem, apply_pressure_fields,
)
from .surface import SurfaceSystem
from .tide_trials import TideTrialPuzzle
from .journal import nearest_species
from .sonar_radar import sonar_caption


SCORE_LIFE_THRESHOLD = 10_000


def _same_typed_state(actual, expected) -> bool:
    """Match authored puzzle states like JavaScript strict equality (===)."""
    return type(actual) is type(expected) and actual == expected



def _create_level_two_puzzle(world):
    return LevelTwoPuzzle(predator_prey=world.predator_prey)


_CAMPAIGN_PUZZLE_FACTORIES = {
    1: lambda _world: LevelOnePuzzle(),
    2: _create_level_two_puzzle,
    3: lambda _world: LevelThreePuzzle(),
    4: lambda _world: LevelFourPuzzle(),
    5: lambda _world: LevelFivePuzzle(),
    6: lambda _world: LevelSixPuzzle(),
    7: lambda _world: LevelSevenPuzzle(),
    8: lambda _world: LevelEightPuzzle(),
    9: lambda _world: LevelNinePuzzle(),
    10: lambda _world: LevelTenPuzzle(),
    11: lambda _world: LevelElevenPuzzle(),
    12: lambda _world: LevelTwelvePuzzle(),
    13: lambda _world: LevelThirteenPuzzle(),
    14: lambda _world: LevelFourteenPuzzle(),
    15: lambda _world: LevelFifteenPuzzle(),
    16: lambda _world: LevelSixteenPuzzle(),
    17: lambda _world: LevelSeventeenPuzzle(),
    18: lambda _world: LevelEighteenPuzzle(),
    19: lambda _world: LevelNineteenPuzzle(),
    20: lambda _world: LevelTwentyPuzzle(),
    21: lambda _world: LevelTwentyOnePuzzle(),
}


def _create_campaign_puzzle(world):
    factory = _CAMPAIGN_PUZZLE_FACTORIES.get(world.number)
    if factory is None:
        raise NotImplementedError(
            f"Campaign level {world.number} has no puzzle runtime."
        )
    return factory(world)


def _active_players(game):
    return (game.player, game.partner) if game.partner is not None else (game.player,)


def _update_default_puzzle(game, delta_time):
    game.puzzle.update(delta_time)


def _update_pair_puzzle(game, delta_time):
    game.puzzle.update(delta_time, game.player, game.partner)


def _update_players_puzzle(game, delta_time):
    game.puzzle.update(delta_time, _active_players(game))


def _update_bonus_puzzle(game, delta_time):
    game.puzzle.update(delta_time, _active_players(game), game.active_platforms)


def _update_level_two_puzzle(game, delta_time):
    previous_hint = game.puzzle.last_hint
    solid_rects = tuple(
        (platform.x, platform.y, platform.width, platform.height)
        for platform in game.world.platforms
    )
    game.puzzle.update(
        delta_time, game.player, game.partner, collision_rects=solid_rects,
    )
    if game.puzzle.last_hint and game.puzzle.last_hint != previous_hint:
        game._set_message(game.puzzle.last_hint)


def _update_level_five_puzzle(game, delta_time):
    game.puzzle.update(delta_time, game.player, game.partner)
    if game.puzzle.completed and not getattr(game, "_archive_announced", False):
        game._archive_announced = True
        game._set_message("The archive lift is powered. Swim to the exit.")


def _update_level_seventeen_puzzle(game, delta_time):
    game.puzzle.update(delta_time, _active_players(game))
    if getattr(game.puzzle, "thermal_warning", ""):
        game._set_message(game.puzzle.thermal_warning, 2.4)


def _update_level_twenty_one_puzzle(game, delta_time):
    previous_hint = game.puzzle.last_hint
    game.puzzle.update(delta_time, game.player, game.partner)
    if game.puzzle.last_hint and game.puzzle.last_hint != previous_hint:
        game._set_message(game.puzzle.last_hint)


_PUZZLE_UPDATE_ADAPTERS = {
    LevelOnePuzzle: _update_players_puzzle,
    LevelTwoPuzzle: _update_level_two_puzzle,
    LevelThreePuzzle: _update_players_puzzle,
    LevelFourPuzzle: _update_pair_puzzle,
    LevelFivePuzzle: _update_level_five_puzzle,
    LevelSixPuzzle: _update_players_puzzle,
    LevelNinePuzzle: _update_players_puzzle,
    LevelSixteenPuzzle: _update_pair_puzzle,
    LevelSeventeenPuzzle: _update_level_seventeen_puzzle,
    LevelEighteenPuzzle: _update_pair_puzzle,
    LevelTwentyOnePuzzle: _update_level_twenty_one_puzzle,
    EchoPuzzle: _update_bonus_puzzle,
    TideTrialPuzzle: _update_pair_puzzle,
}


def _overlaps(
    ax: float, ay: float, aw: float, ah: float,
    bx: float, by: float, bw: float, bh: float,
) -> bool:
    return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by


class Game:
    """Owns the active migrated stage, gameplay state, simulation and camera."""

    def __init__(
        self, level_number: int = 1, difficulty: str = "easy", *,
        bonus_stage: int | None = None, coop: bool = False,
        tide_trial: dict | None = None, custom_level: CampaignLevel | None = None,
        custom_objective: dict | None = None, custom_puzzle_devices: tuple[dict, ...] = (),
    ) -> None:
        self.is_tide_trial = tide_trial is not None
        self.tide_trial = dict(tide_trial) if tide_trial is not None else None
        self.is_custom = custom_level is not None
        self.custom_objective = dict(custom_objective or {"type": "reach_exit"})
        if tide_trial is not None:
            level_number = int(tide_trial["realm"]["level"])
        if self.is_custom:
            level_number = 0
        self.is_bonus = bonus_stage is not None
        self.is_convergence = bonus_stage == 8
        self.bonus_stage = bonus_stage
        if self.is_bonus:
            if bonus_stage not in (1, 2, 3, 4, 5, 6, 7, 8):
                raise NotImplementedError("Pygame supports Echo stages 1–7 and the Convergence finale")
            self.world = create_echo_world(bonus_stage)
            level_number = self.world.number
        elif self.is_custom:
            self.world = custom_level
        else:
            if level_number not in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21):
                raise NotImplementedError("The Python runtime currently plays campaign levels 1–21 only")
            self.world = create_campaign_level(level_number)
        if self.is_tide_trial:
            self.world = replace(
                self.world,
                width=1_800,
                height=840,
                start=(135.0, 420.0),
                exit_bounds=(1_687.5, 412.0, 63.75, 52.0),
                platforms=(Platform(0, GROUND_Y, 1_800, 360, False, "tide-trial-floor"),),
                hazards=(),
                decorations=(),
                enemy_spawn_points=(),
                collectibles=(),
                boss_id=None,
            )
        self.difficulty = difficulty
        self.player = Player(x=self.world.start[0], y=self.world.start[1])
        self.player.invulnerability_seconds = 0.9
        self.coop_enabled = bool(coop)
        self.partner: Player | None = None
        self.partner_input = InputState(bindings=dict(PLAYER_TWO_DEFAULT_ACTION_BINDINGS))
        self.partner_shoot_cooldown = 0.0
        self.partner_interact_was_held = False
        self.partner_sonar_was_held = False
        self.call_whistle_was_held = False
        self.call_pulse_was_held = False
        self.call_contact_was_held = False
        self.partner_call_whistle_was_held = False
        self.partner_call_pulse_was_held = False
        self.partner_call_contact_was_held = False
        if self.coop_enabled:
            self.partner = Player(x=min(self.world.width - 80, self.player.x + 82), y=self.player.y, character_type="raccoon")
            self.partner.invulnerability_seconds = 1.1
        self.input = InputState()
        self.physics = SwimPhysics()
        self.movable_objects = self._create_custom_movable_objects()
        self.ecosystem_fields = tuple(FieldSpec.from_mapping(item) for item in self.world.ecosystem_fields)
        self.current_zones = tuple(dict(item) for item in self.world.current_zones)
        self.gravity_fields = tuple(dict(item) for item in self.world.gravity_fields)
        self.kelp_fields = tuple(dict(item) for item in self.world.kelp_fields)
        self.custom_moving_platforms = (
            MovingPlatformSet(self.world.moving_platforms)
            if self.is_custom and self.world.moving_platforms else None
        )
        self.movable_object_stops: dict[str, int] = {}
        if self.is_custom:
            self.puzzle = CustomLevelPuzzle(
                self.custom_objective, self.world.collectibles,
                enemy_count=len(self.world.enemy_spawn_points),
                devices=custom_puzzle_devices or self.world.puzzle_devices,
                movable_object_ids=tuple(item["id"] for item in self.world.movable_objects),
                echo_surfaces=self.world.echo_surfaces,
                sonar_range=self.world.sonar_range,
                light_network=self.world.light_network,
                ecosystem_fields=self.ecosystem_fields,
                current_zones=self.current_zones,
                kelp_fields=self.kelp_fields,
                predator_prey=self.world.predator_prey,
            )
        elif self.is_bonus:
            self.puzzle = EchoPuzzle(bonus_stage)
        else:
            self.puzzle = _create_campaign_puzzle(self.world)
        if self.is_tide_trial:
            self.puzzle = TideTrialPuzzle(tide_trial, self.world.width, world_scale_y=GROUND_Y / 480.0)
            self.status_message = f"TIDE TRIAL · {tide_trial['title']} · {tide_trial['tier'].upper()}"
        pressure_profile = self.world.pressure_profile if self.is_custom else None
        self.custom_pressure_networks: list[tuple[str | None, PressureNetwork, float]] = []
        self.custom_water_volumes: list[dict[str, Any]] = []
        if pressure_profile is not None:
            self.custom_water_volumes = [
                {**dict(item), "surface_y": float(item.get("surface_y", item.get("y", 0.0)))}
                for item in pressure_profile.get("water_volumes", ())
            ]
        self.custom_pressure_network_active: dict[str, bool] = {}
        self.custom_pressure_network_warnings: dict[str, float] = {}
        if pressure_profile is not None:
            if "zone" in pressure_profile:
                pressure_domes = tuple(PressureDome(
                    id=str(item["id"]), x=float(item["x"]), y=float(item["y"]),
                    width=float(item["w"]), height=float(item["h"]),
                    device_id=(str(item["device_id"]) if item.get("device_id") is not None else None),
                    device_value=item.get("device_value", True),
                ) for item in pressure_profile.get("domes", ()))
                pressure_kwargs = {
                    "max_exposure": float(pressure_profile.get("max_exposure", 100.0)),
                    "exposure_per_second": float(pressure_profile.get("exposure_per_second", 16.0)),
                    "recovery_per_second": float(pressure_profile.get("recovery_per_second", 32.0)),
                    "warning_at": float(pressure_profile.get("warning_at", 60.0)),
                    "grace_seconds": float(pressure_profile.get("grace_seconds", 5.0)),
                    "damage_interval_seconds": float(pressure_profile.get("damage_interval_seconds", 2.5)),
                }
                self.pressure_depth = GenericPressureDepthSystem(
                    zone=tuple(float(value) for value in pressure_profile["zone"]),
                    domes=pressure_domes, **pressure_kwargs,
                )
                self.pressure_depth_partner = (
                    GenericPressureDepthSystem(
                        zone=tuple(float(value) for value in pressure_profile["zone"]),
                        domes=pressure_domes, **pressure_kwargs,
                    ) if self.partner is not None else None
                )
            else:
                self.pressure_depth = None
                self.pressure_depth_partner = None
            self.custom_pressure_fields = tuple(DirectionalPressureField(
                id=str(item["id"]), x=float(item["x"]), y=float(item["y"]),
                width=float(item["w"]), height=float(item["h"]),
                vx=float(item["vx"]), vy=float(item["vy"]),
                strength=float(item.get("strength", 1.0)),
                device_id=(str(item["device_id"]) if item.get("device_id") is not None else None),
                device_value=(item.get("device_value", True) if item.get("device_id") is not None else None),
            ) for item in pressure_profile.get("fields", ()))
            emitters = pressure_profile.get("emitters", ())
            relays = pressure_profile.get("relays", ())
            for emitter_data in emitters:
                emitter_id = str(emitter_data["id"])
                emitter = PressureEmitter(
                    id=emitter_id, x=float(emitter_data["x"]), y=float(emitter_data["y"]),
                    direction=tuple(float(value) for value in emitter_data["direction"]),
                    range=float(emitter_data["range"]), half_angle=float(emitter_data["half_angle"]),
                    strength=float(emitter_data["strength"]),
                    cooldown=float(emitter_data.get("cooldown", 0.0)),
                )
                linked_relays = tuple(PressureRelay(
                    id=str(item["id"]), x=float(item["x"]), y=float(item["y"]),
                    direction=tuple(float(value) for value in item["direction"]),
                    range=float(item["range"]), half_angle=float(item["half_angle"]),
                    strength_multiplier=float(item.get("strength_multiplier", 1.0)),
                ) for item in relays if item.get("emitter_id") == emitter_id)
                self.custom_pressure_networks.append((
                    str(emitter_data["device_id"]) if emitter_data.get("device_id") is not None else None,
                    PressureNetwork(emitter, linked_relays), 0.0,
                ))
        else:
            self.pressure_depth = PressureDepthSystem() if level_number == 18 else None
            self.pressure_depth_partner = PressureDepthSystem() if level_number == 18 and self.partner is not None else None
            self.custom_pressure_fields = ()
        surface_profile = self.world.surface_profile
        self.surface_system = SurfaceSystem(surface_profile) if surface_profile is not None and not self.is_tide_trial else None
        breath_profile = self.world.breath_profile if self.is_custom else None
        if breath_profile is not None:
            pocket_records = tuple(breath_profile.get("pockets", ()))
            # When a breath pocket is also an authored surface opening, use
            # the opening's stable ID in the runtime. Keep the editable
            # breath-profile records untouched for source snapshot parity.
            surface_hole_ids = {}
            if surface_profile is not None:
                surface_hole_ids = {
                    (float(x), float(y), float(width), float(height)): str(hole_id)
                    for hole_id, x, y, width, height in surface_profile.holes
                }
            # Campaign levels that also author an ice/water surface use
            # that surface's waterline as the runtime breath-zone boundary.
            # Keep the exported breath_profile zone intact as source snapshot
            # data; this adapts only the running campaign-equivalent system.
            breath_zone = tuple(float(value) for value in breath_profile["zone"])
            if surface_profile is not None:
                waterline = float(surface_profile.waterline_y)
                breath_zone = (
                    0.0, waterline, float(self.world.width),
                    max(0.0, float(self.world.height) - waterline),
                )
            # Authored openings may straddle the waterline. Expand the zone
            # upward to include their full rectangles before validating them.
            if pocket_records:
                # Include complete authored pockets without widening a custom
                # hazard zone to the entire world. Preserve its horizontal
                # bounds and lower edge while extending only its top edge.
                zone_left, zone_y, zone_width, zone_height = breath_zone
                zone_top = min(zone_y, *(float(item["y"]) for item in pocket_records))
                zone_bottom = zone_y + zone_height
                breath_zone = (
                    zone_left, zone_top, zone_width,
                    max(0.0, zone_bottom - zone_top),
                )
            self.breath_system = BreathSystem(
                zone=breath_zone,
                pockets=tuple(BreathPocket(
                    surface_hole_ids.get(
                        (float(item["x"]), float(item["y"]), float(item["w"]), float(item["h"])),
                        str(item["id"]),
                    ),
                    float(item["x"]), float(item["y"]),
                    float(item["w"]), float(item["h"]),
                ) for item in pocket_records),
                max_air=float(breath_profile.get("max_air", 100.0)),
                drain_per_second=float(breath_profile.get("drain_per_second", 4.0)),
                refill_per_second=float(breath_profile.get("refill_per_second", 40.0)),
                warning_at=float(breath_profile.get("warning_at", 30.0)),
                grace_seconds=float(breath_profile.get("grace_seconds", 5.0)),
                damage_interval_seconds=float(breath_profile.get("damage_interval_seconds", 2.5)),
            )
        else:
            surface_holes = surface_profile.holes if surface_profile is not None else ()
            if surface_holes:
                # A custom opening can overlap the waterline; include the
                # complete opening in the validated survival-zone bounds.
                surface_zone_top = min(
                    float(surface_profile.waterline_y),
                    *(float(hole[2]) for hole in surface_holes),
                )
                self.breath_system = BreathSystem(
                    zone=(
                        0.0, surface_zone_top, float(self.world.width),
                        max(0.0, float(self.world.height) - surface_zone_top),
                    ),
                    pockets=tuple(
                        BreathPocket(hole_id, x, y, width, height)
                        for hole_id, x, y, width, height in surface_holes
                    ),
                )
            else:
                self.breath_system = None
        if self.is_tide_trial:
            self.breath_system = None
        self.bioluminescence = BioluminescenceSystem.from_decorations(self.world.decorations)
        trench_lighting_profile = (
            self.world.trench_lights
            if not (self.is_bonus or self.is_custom or self.is_tide_trial)
            else ()
        )
        self.trench_lighting = TrenchLightingSystem(trench_lighting_profile)
        custom_shade = self.custom_objective.get("shade") if self.is_custom else None
        if level_number == 19:
            self.shades = [NornsShadeSystem(), NornsShadeSystem()]
        elif isinstance(custom_shade, dict) and (custom_shade.get("interactions") or custom_shade.get("plates")):
            allowed_shade_devices = tuple(
                str(item) for item in custom_shade.get("interactions", ())
                if isinstance(item, str)
            )
            self.shades = [
                NornsShadeSystem(allowed_shade_devices)
                for _ in range(2 if self.partner is not None else 1)
            ]
        else:
            self.shades = []
        # Keep the original P1 attribute for callers that only need the first trace.
        self.shade = self.shades[0] if self.shades else None
        # One shared encounter system owns all fifteen regular enemy types.
        walker_world = replace(self.world, number=min(bonus_stage, 7) * 3) if self.is_bonus else self.world
        self.walkers = WalkerSystem(walker_world, difficulty=difficulty)
        self.bosses = BossSystem()
        self.bonus_encounter: EchoEncounter | None = None
        self.boss_started = False
        self.boss_arena: tuple[float, float, float, float] | None = None
        if self.world.boss_id or self.is_bonus:
            boss_floor = next(
                platform for platform in reversed(self.world.platforms)
                if not platform.one_way
            )
            self.boss_arena = (boss_floor.x, boss_floor.y, boss_floor.width, 210.0)
        self.camera = Camera(
            viewport_width=WINDOW_WIDTH,
            viewport_height=WINDOW_HEIGHT,
            world_width=self.world.width,
            world_height=self.world.height,
        )
        self.camera.follow(
            self.player, self.partner,
            look_ahead_y=self.surface_system.camera_lookahead() if self.surface_system else 0.0,
            allow_above_world=self.surface_system is not None,
        )

        self.elapsed_seconds = 0.0
        # Presentation-only audio events are transient and intentionally not saved.
        self.audio_events: list[tuple[str, dict[str, object]]] = []
        self.sonar_markers: list[dict[str, object]] = []
        self.accessibility = {"sound_radar_enabled": True, "sonar_captions_enabled": True}
        self.running = True
        self.level_complete = False

        self.lives = 3
        self.score = 0
        self.deaths = 0
        self.badges: set[int] = set()
        self.collected_ids: set[str] = set()
        self.checkpoint: tuple[float, float] | None = None

        self.status_message = (
            f"TIDE TRIAL · {self.tide_trial['title']} · {self.tide_trial['tier'].upper()}"
            if self.is_tide_trial
            else f"{self.puzzle.definition.get('title', 'Restore the Echo devices.')}. Use Q to reveal hidden devices and E to interact."
            if self.is_bonus
            else "Awaken all six reef devices to open the exit."
            if level_number == 1
            else "Follow the anemone sequence and move the pearl shell onto its plate. Optional: whistle with C to call the glowfish/crystal; use V for a harmony pulse."
            if level_number == 2
            else "Restore the Tide Heart and Glow Heart. Use Q to reveal the hidden echo shell."
            if level_number == 3
            else "Move the iron relic into its cradle, then align all three guardian mirrors."
            if level_number == 4
            else "Open the reservoir and west-current valves, repel the relic, then power the archive lift."
            if level_number == 5
            else "Seat the magnetic core in both cradles, focus the mirror, then open both pressure valves."
            if level_number == 6
            else "Use sonar to read the absorbing, hollow and stone returns; align both baffles, activate the regulator and set the final deflector."
            if level_number == 8
            else "Stabilize the three rift anchors. Use sonar to reveal the hidden current anchor and expose the Abyss Emperor core."
            if level_number == 9
            else "Wake the seedling bud, align the kelp fan, activate the side-root switch, then command the kelp sprite to open the heart root gate. Hold E at a root anchor and release to launch."
            if level_number == 10
            else "Ring the amber, teal and violet spore bells in order, align the crosswind fan, fold the mooncap frond, then command the spore sprite to wake the central bloom. Activate the garden lure to attract the glowfish; hold and release E at the spore anchor."
            if level_number == 11
            else "Open the tide valve and align its light beam, restore the three spore pillars in order, then seat the seed stone. Command the kelp sprite to open the eastern current; hold and release E at either root anchor."
            if level_number == 12
            else "Align the shore mirror to split cyan and amber light, route the blue beam to the frost receiver, then activate it to unlock the aurora mirror. Watch your air and surface at the five under-ice breathing holes."
            if level_number == 13
            else "Restore the low, vault and crown aurora beacons in order. Use sonar to reveal the hidden archive receiver, align the prism wheel and expose the Ice Leviathan heart." if level_number == 15
            else "Open the north station valve, carry its pressure core into the cradle, align the deflector, then use sonar to find the sponge gallery relay and open the lower transit lock." if level_number == 16
            else "Reveal the smoker receiver, align both basalt baffles, fire the pressure burst to seat the core, then stabilize the regulator." if level_number == 17
            else "Open the engine intake valve, align its deflector to route light into the intake prism, then use sonar to reveal and activate the hidden echo coil. Open the pressure coil, focus the engine light coil to the engine prism, and restart the engine heart. At the throne, activate the Pressure Core Station during the Hadal Sovereign recovery window." if level_number == 18
            else "Restore the shore, tide and sky runes in order; align the fjord gate with the prism. Optional: record and replay Norn's Shade to hold the memory plate." if level_number == 19
            else "Reconnect both World Tree roots, open the current, restore the hidden runes, tune the polarity anchors and focus the mirror into the prism." if level_number == 20
            else "Restore the three fjord runes, open the World Root current, attract the root into its cradle, align the sanctum wheel and awaken the aurora seal. Use Q near the Frost Jötunn rune station to expose its heart. Optional co-op cache: Player 1 holds Dawn while Player 2 holds Dusk; the solo release works when only one diver is active." if level_number == 21
            else "Moor the western, middle and eastern ice floes in sequence, opening each crossing current."
        )
        self.status_remaining = 0.0
        self.interact_was_held = False
        self.sonar_was_held = False
        self.journal_events: list[dict[str, str]] = []
        self.journal_discovered: set[str] = set()
        self.shoot_cooldown = 0.0
        self.projectiles: list[Projectile] = []
        self.freeze_seconds = 0.0
        self.fall_recovery_seconds = 0.0
        self.partner_fall_recovery_seconds = 0.0

        self._closed_gate = Platform(1240, 48, 52, 432, False, "upper-reef-seal")
        self._seedshot_shelf = Platform(680, 418, 430, 18, True, "seedshot-reef-shelf")
        self._norns_gate = Platform(1660, 170, 52, 185, False, "norns-shade-cache-gate")
        self.active_platforms = list(self.world.platforms)
        self._custom_kelp_gate_platforms = {
            str(field["id"]): Platform(
                float(field["gate"][0]), float(field["gate"][1]),
                float(field["gate"][2]), float(field["gate"][3]),
                False, f"custom-kelp-gate-{field['id']}",
            )
            for field in self.kelp_fields if field.get("gate") is not None
        } if self.is_custom else {}
        self._custom_moving_platform_platforms: dict[str, Platform] = {}
        if self.custom_moving_platforms is not None:
            definitions = self.custom_moving_platforms.definitions
            for definition, platform in zip(definitions, self.custom_moving_platforms.platforms()):
                object_id = str(definition["id"])
                self.active_platforms.append(platform)
                self._custom_moving_platform_platforms[object_id] = platform
        if self.is_bonus or level_number == 19:
            self.puzzle.light_obstacles = self.active_platforms
        self._kelp_gate_platforms = {
            field.id: Platform(*field.gate, False, f"kelp-gate-{field.id}")
            for field in LEVEL_TEN_FIELDS if field.gate is not None
        } if level_number == 10 else {}
        self._ice_floe_platforms = {floe.id: Platform(floe.start_x - floe.width / 2, floe.y + floe.height / 2, floe.width, 16, True, "platform-" + floe.id) for floe in FLOES} if level_number == 14 else {}
        self._sync_puzzle_geometry()

    def transition_environment(
        self,
        *,
        waterline_y: float | None = None,
        breath_zone: tuple[float, float, float, float] | None = None,
        breath_pockets: tuple[BreathPocket, ...] | None = None,
        pressure_zone: tuple[float, float, float, float] | None = None,
        pressure_domes: tuple[PressureDome, ...] | None = None,
    ) -> None:
        """Atomically move authored environmental boundaries without resetting divers.

        Campaign triggers can use this when a sluice, floodgate or water-level
        objective changes the playable environment. Geometry is validated before
        any system is mutated. Existing per-diver air, exposure, grace and damage
        timers are deliberately retained.
        """
        def valid_rect(rect: object, label: str) -> tuple[float, float, float, float]:
            if not isinstance(rect, (tuple, list)) or len(rect) != 4 or any(
                type(value) not in (int, float) or not math.isfinite(value) for value in rect
            ):
                raise ValueError(f"{label} must contain four finite numbers")
            normalized = tuple(float(value) for value in rect)
            if normalized[2] <= 0 or normalized[3] <= 0:
                raise ValueError(f"{label} must have positive dimensions")
            return normalized

        next_surface_profile = None
        next_breath_zone = None
        next_breath_pockets = None
        next_pressure_zone = None
        next_pressure_domes = None

        if waterline_y is not None:
            if type(waterline_y) not in (int, float) or not math.isfinite(waterline_y):
                raise ValueError("Waterline must be a finite number")
            if self.surface_system is None:
                raise ValueError("This level has no authored water surface")
            if not 0 < waterline_y < self.world.height:
                raise ValueError("Waterline must be inside the world bounds")
            old_y = self.surface_system.surface_y
            delta_y = float(waterline_y) - old_y
            next_surface_profile = replace(
                self.surface_system.profile,
                waterline_y=float(waterline_y),
                holes=tuple(
                    (hole_id, x, y + delta_y, width, height)
                    for hole_id, x, y, width, height in self.surface_system.profile.holes
                ),
            )
            # The campaign Arctic breath zone and its air shafts are authored
            # directly from the surface profile. Keep those linked by default.
            if self.breath_system is not None and breath_zone is None and breath_pockets is None:
                expected_zone = (0.0, old_y, float(self.world.width),
                                 float(self.world.height - old_y))
                if all(abs(a - b) <= 1e-6 for a, b in zip(self.breath_system.zone, expected_zone)):
                    next_breath_zone = (0.0, float(waterline_y), float(self.world.width),
                                        float(self.world.height - float(waterline_y)))
                    next_breath_pockets = tuple(
                        BreathPocket(item.id, item.x, item.y + delta_y, item.width, item.height)
                        for item in self.breath_system.pockets
                    )

        if breath_zone is not None:
            if self.breath_system is None:
                raise ValueError("This level has no breath system")
            next_breath_zone = valid_rect(breath_zone, "Breath zone")
        if breath_pockets is not None:
            if self.breath_system is None:
                raise ValueError("This level has no breath system")
            if not isinstance(breath_pockets, (tuple, list)) or not 1 <= len(breath_pockets) <= 32:
                raise ValueError("Breath system requires between 1 and 32 pockets")
            pocket_ids: set[str] = set()
            for item in breath_pockets:
                if not isinstance(item, BreathPocket) or not isinstance(item.id, str) or not item.id or item.id in pocket_ids:
                    raise ValueError("Invalid breathing-pocket definition")
                valid_rect((item.x, item.y, item.width, item.height), "Breath pocket")
                pocket_ids.add(item.id)
            next_breath_pockets = tuple(breath_pockets)

        pressure_systems = tuple(
            system for system in (self.pressure_depth, self.pressure_depth_partner)
            if system is not None
        )
        if pressure_zone is not None:
            # Validate caller geometry before checking whether this level has a
            # pressure system, preserving the transition's atomic error contract.
            next_pressure_zone = valid_rect(pressure_zone, "Pressure zone")
            if not pressure_systems:
                raise ValueError("This level has no pressure-depth system")
        if pressure_domes is not None:
            if not pressure_systems:
                raise ValueError("This level has no pressure-depth system")
            if not isinstance(pressure_domes, (tuple, list)) or not 1 <= len(pressure_domes) <= 12:
                raise ValueError("Pressure system requires between 1 and 12 domes")
            dome_ids: set[str] = set()
            for item in pressure_domes:
                if (
                    not isinstance(item, PressureDome)
                    or not isinstance(item.id, str) or not item.id or item.id in dome_ids
                    or (item.device_id is not None and (
                        not isinstance(item.device_id, str) or not item.device_id
                        or type(item.device_value) not in (bool, int, str)
                    ))
                ):
                    raise ValueError("Invalid pressure dome definition")
                valid_rect((item.x, item.y, item.width, item.height), "Pressure dome")
                dome_ids.add(item.id)
            next_pressure_domes = tuple(pressure_domes)

        # Validate the complete candidate profiles, including unchanged geometry.
        # Shrinking a zone without supplying replacement pockets/domes must not
        # leave the live system with invalid authored geometry.
        if self.breath_system is not None and (
            next_breath_zone is not None or next_breath_pockets is not None
        ):
            candidate_zone = (
                next_breath_zone if next_breath_zone is not None else self.breath_system.zone
            )
            candidate_pockets = (
                next_breath_pockets if next_breath_pockets is not None else self.breath_system.pockets
            )
            if not 1 <= len(candidate_pockets) <= 32:
                raise ValueError("Breath system requires between 1 and 32 pockets")
            zx, zy, zw, zh = candidate_zone
            for item in candidate_pockets:
                if (
                    not isinstance(item, BreathPocket)
                    or not isinstance(item.id, str) or not item.id
                    or not all(type(value) in (int, float) and math.isfinite(value)
                               for value in (item.x, item.y, item.width, item.height))
                    or item.width <= 0 or item.height <= 0
                    or item.x < zx or item.y < zy
                    or item.x + item.width > zx + zw
                    or item.y + item.height > zy + zh
                ):
                    raise ValueError("Invalid breathing-pocket definition")

        if pressure_systems and (
            next_pressure_zone is not None or next_pressure_domes is not None
        ):
            for system in pressure_systems:
                candidate_zone = (
                    next_pressure_zone if next_pressure_zone is not None else system.zone
                )
                candidate_domes = (
                    next_pressure_domes if next_pressure_domes is not None else system.domes
                )
                if not 1 <= len(candidate_domes) <= 12:
                    raise ValueError("Pressure system requires between 1 and 12 domes")
                zx, zy, zw, zh = candidate_zone
                for item in candidate_domes:
                    if (
                        not isinstance(item, PressureDome)
                        or not isinstance(item.id, str) or not item.id
                        or not all(type(value) in (int, float) and math.isfinite(value)
                                   for value in (item.x, item.y, item.width, item.height))
                        or item.width <= 0 or item.height <= 0
                        or item.x < zx or item.y < zy
                        or item.x + item.width > zx + zw
                        or item.y + item.height > zy + zh
                        or (item.device_id is not None and (
                            not isinstance(item.device_id, str) or not item.device_id
                            or type(item.device_value) not in (bool, int, str)
                        ))
                    ):
                        raise ValueError("Invalid pressure dome definition")

        # Commit only after every requested geometry change has validated.
        if next_surface_profile is not None:
            self.surface_system.profile = next_surface_profile
            self.surface_system.surface_y = next_surface_profile.waterline_y
        if self.breath_system is not None:
            if next_breath_zone is not None:
                self.breath_system.zone = next_breath_zone
            if next_breath_pockets is not None:
                self.breath_system.pockets = next_breath_pockets
        for system in pressure_systems:
            if next_pressure_zone is not None:
                system.zone = next_pressure_zone
            if next_pressure_domes is not None:
                system.domes = next_pressure_domes

    def _create_custom_movable_objects(self) -> MovableObjectSet | None:
        """Build the generic pushable-object simulation for custom-level data."""
        if not self.is_custom or not self.world.movable_objects:
            return None
        specs = []
        for item in self.world.movable_objects:
            stops = tuple((float(stop[0]), float(stop[1])) for stop in item.get("stops", ()))
            specs.append(ObjectSpec(
                id=str(item["id"]),
                w=float(item["w"]),
                h=float(item["h"]),
                bounds=tuple(float(value) for value in item["bounds"]),
                stops=stops,
                snap_radius=float(item.get("snap_radius", 34.0)),
                field_response_tags=frozenset(str(tag) for tag in item.get("field_response_tags", ())),
                initial_position=(float(item["x"]), float(item["y"])),
                requires=tuple(
                    (str(requirement["id"]), requirement.get("state", True))
                    for requirement in item.get("requires", ())
                ),
            ))
        fields = tuple(MagneticFieldSpec(
            id=str(item["id"]), controller_id=str(item["controller_id"]),
            x=float(item["x"]), y=float(item["y"]),
            radius=float(item["radius"]), strength=float(item["strength"]),
            object_ids=tuple(str(object_id) for object_id in item["object_ids"]),
            stop_radius=float(item.get("stop_radius", 18.0)),
            requires=tuple(
                (str(requirement["id"]), requirement.get("state", True))
                for requirement in item.get("requires", ())
            ),
        ) for item in self.world.movable_fields)
        return MovableObjectSet(specs, fields)

    def _update_custom_light_network(self) -> None:
        """Trace custom light rays against current movable-object positions."""
        if not isinstance(self.puzzle, CustomLevelPuzzle) or self.world.light_network is None:
            return
        obstacles = []
        for obstacle in self.world.light_network.get("obstacles", ()):
            object_id = str(obstacle.get("object_id", ""))
            if self.movable_objects is not None and object_id in self.movable_objects.specs:
                spec = self.movable_objects.specs[object_id]
                position = self.movable_objects.positions[object_id]
                obstacles.append({
                    "id": object_id,
                    "x": float(position["x"]) - spec.w / 2,
                    "y": float(position["y"]) - spec.h / 2,
                    "w": spec.w,
                    "h": spec.h,
                    "blocksLight": obstacle.get("blocksLight", True),
                })
            elif all(key in obstacle for key in ("x", "y", "w", "h")):
                obstacles.append(dict(obstacle))
        self.puzzle.update_light_network(obstacles)

    def _apply_custom_water_volumes(self, dt: float) -> None:
        """Advance authored custom basin surfaces and apply buoyancy/drag."""
        if not self.custom_water_volumes:
            return
        step = max(0.0, min(float(dt), 0.1))
        actors = (self.player, self.partner) if self.partner is not None else (self.player,)
        for volume in self.custom_water_volumes:
            x, y = float(volume["x"]), float(volume["y"])
            width, height = float(volume["w"]), float(volume["h"])
            held = (
                volume.get("hold_device_id") is not None
                and self.puzzle.states.get(str(volume["hold_device_id"])) is True
            )
            target = (
                float(volume.get("surface_y", y + height))
                if held else (
                    float(volume["target_y"])
                    if volume.get("device_id") is None
                    or self.puzzle.states.get(str(volume["device_id"])) is True
                    else float(volume.get("closed_target_y", y + height))
                )
            )
            surface = float(volume.get("surface_y", y + height))
            speed = max(0.0, float(volume.get("transition_speed", 0.0)))
            difference = target - surface
            if abs(difference) > 1e-9:
                surface += math.copysign(min(abs(difference), speed * step), difference)
            volume["surface_y"] = surface
            buoyancy = max(0.0, float(volume.get("buoyancy", 0.0)))
            drag = max(0.0, float(volume.get("drag", 0.0)))
            for actor in actors:
                if (actor is None or actor.x + actor.width <= x or actor.x >= x + width
                        or actor.y + actor.height <= surface or actor.y >= y + height):
                    continue
                submerged = max(0.0, min(1.0,
                    (actor.y + actor.height - max(actor.y, surface)) / actor.height))
                if submerged <= 0.0:
                    continue
                actor.vy = max(-260.0, min(260.0,
                    actor.vy - buoyancy * submerged * step))
                damping = math.exp(-drag * submerged * step)
                actor.vx *= damping
                actor.vy *= damping

    def _apply_custom_pressure_fields(self, dt: float) -> None:
        """Apply authored pressure fields and edge-triggered emitter bursts."""
        if not self.custom_pressure_fields and not self.custom_pressure_networks:
            return
        actors = (self.player, self.partner) if self.partner is not None else (self.player,)
        if self.custom_pressure_fields:
            apply_pressure_fields(self.custom_pressure_fields, self.puzzle.states, actors, dt)
        step = max(0.0, float(dt))
        updated_networks = []
        for device_id, network, cooldown in self.custom_pressure_networks:
            cooldown = max(0.0, cooldown - step)
            if device_id is None:
                if cooldown <= 0.0:
                    network.fire(actors)
                    cooldown = network.emitter.cooldown
            else:
                active = self.puzzle.states.get(device_id) is True
                was_active = self.custom_pressure_network_active.get(device_id, False)
                if active and not was_active and cooldown <= 0.0:
                    self.custom_pressure_network_warnings[device_id] = 0.35
                if not active:
                    self.custom_pressure_network_warnings.pop(device_id, None)
                warning = self.custom_pressure_network_warnings.get(device_id, 0.0)
                if active and warning > 0.0:
                    warning = max(0.0, warning - step)
                    if warning <= 1e-9:
                        self.custom_pressure_network_warnings.pop(device_id, None)
                        network.fire(actors)
                        cooldown = network.emitter.cooldown
                    else:
                        self.custom_pressure_network_warnings[device_id] = warning
                self.custom_pressure_network_active[device_id] = active
            updated_networks.append((device_id, network, cooldown))
        self.custom_pressure_networks = updated_networks

    def _update_custom_currents(self, player: Player) -> None:
        """Apply authored custom current zones using the campaign's centre/overlap semantics."""
        if not self.is_custom:
            return
        player.current_flow_x = 0.0
        player.current_flow_y = 0.0
        player.current_surf_multiplier = 1.0
        cx, cy = player.center_x, player.center_y
        px, py = float(player.x), float(player.y)
        pw, ph = float(player.width), float(player.height)
        for zone in self.current_zones:
            x, y = float(zone["x"]), float(zone["y"])
            width, height = float(zone["w"]), float(zone["h"])
            if zone.get("mode", "center") == "overlap":
                inside = _overlaps(px, py, pw, ph, x, y, width, height)
            else:
                inside = x <= cx <= x + width and y <= cy <= y + height
            if not inside:
                continue
            # Campaign current exclusions are point tests against the diver's
            # centre, not whole-body overlap tests. Keep the custom adapter's
            # semantics aligned so a diver can skim an exclusion boundary.
            if any(
                float(exclusion[0]) <= cx <= float(exclusion[0]) + float(exclusion[2])
                and float(exclusion[1]) <= cy <= float(exclusion[1]) + float(exclusion[3])
                for exclusion in zone.get("exclusions", ())
            ):
                continue
            if any(not _same_typed_state(
                self.puzzle.states.get(str(req["id"])), req.get("state", True),
            ) for req in zone.get("requires", ())):
                continue
            player.current_flow_x = float(zone["flow_x"])
            player.current_flow_y = float(zone["flow_y"])
            player.current_surf_multiplier = float(zone.get("surf_multiplier", 1.0))
            return
    def _step_custom_moving_platforms(self, delta_time: float) -> None:
        """Advance generic moving platforms and carry grounded divers with them."""
        moving = self.custom_moving_platforms
        if moving is None:
            return
        actors = (self.player, self.partner) if self.partner is not None else (self.player,)
        riders: dict[int, tuple[str, tuple[float, float, float]]] = {}
        for actor in actors:
            for definition in moving.definitions:
                object_id = str(definition["id"])
                if moving.is_riding(actor, object_id):
                    riders[id(actor)] = (object_id, moving.transform_with_angle(object_id))
                    break

        moving.update(delta_time, actors, self.puzzle.states)
        new_platforms = moving.platforms()
        for definition, platform in zip(moving.definitions, new_platforms):
            object_id = str(definition["id"])
            previous_platform = self._custom_moving_platform_platforms.get(object_id)
            if previous_platform is not None:
                try:
                    self.active_platforms.remove(previous_platform)
                except ValueError:
                    pass
            self.active_platforms.append(platform)
            self._custom_moving_platform_platforms[object_id] = platform

        for actor in actors:
            ride = riders.get(id(actor))
            if ride is not None:
                object_id, previous = ride
                moving.carry(actor, object_id, previous)
        refresh = getattr(self.puzzle, "_refresh_completion", None)
        if callable(refresh):
            refresh()

    def _apply_custom_gravity_fields(self, delta_time: float) -> None:
        """Apply data-driven attract/repel fields to each custom-level diver."""
        if not self.is_custom or not self.gravity_fields:
            return
        actors = (self.player, self.partner) if self.partner is not None else (self.player,)
        states = self.puzzle.states
        for field in self.gravity_fields:
            gate_id = field.get("gate_device")
            if gate_id is not None and not _same_typed_state(
                states.get(str(gate_id)), field.get("gate_state", True),
            ):
                continue
            polarity_id = field.get("polarity_device")
            if polarity_id is None:
                direction = 1.0
            else:
                polarity = states.get(str(polarity_id))
                if _same_typed_state(polarity, field.get("attract_state", 1)):
                    direction = 1.0
                elif _same_typed_state(polarity, field.get("repel_state", 2)):
                    direction = -1.0
                else:
                    continue
            x, y = float(field["x"]), float(field["y"])
            radius = float(field["radius"])
            strength = float(field["strength"])
            stop_radius = float(field.get("stop_radius", 0.0))
            dt = min(max(0.0, float(delta_time)), float(field.get("max_delta_time", 0.1)))
            for actor in actors:
                dx, dy = x - actor.center_x, y - actor.center_y
                distance = math.hypot(dx, dy)
                if distance <= stop_radius or distance >= radius or distance <= 1e-9:
                    continue
                acceleration = strength * (1.0 - distance / radius) * direction
                actor.vx = max(
                    -float(field.get("max_vx", 500.0)),
                    min(float(field.get("max_vx", 500.0)),
                        actor.vx + dx / distance * acceleration * dt),
                )
                actor.vy = max(
                    -float(field.get("max_vy", 500.0)),
                    min(float(field.get("max_vy", 500.0)),
                        actor.vy + dy / distance * acceleration * dt),
                )

    def _step_custom_movable_objects(self, dt: float) -> None:
        """Advance custom pushable objects and refresh their authored stop indices."""
        if self.movable_objects is None:
            return
        actors = (self.player, self.partner) if self.partner is not None else (self.player,)
        solids = tuple(
            (platform.x, platform.y, platform.width, platform.height, platform.one_way)
            for platform in self.active_platforms
        )
        locked = frozenset(
            object_id for object_id, spec in self.movable_objects.specs.items()
            if any(not _same_typed_state(self.puzzle.states.get(device_id), expected)
                   for device_id, expected in spec.requires)
        )
        self.movable_object_stops = self.movable_objects.step(
            dt, actors, self.puzzle.states, solids=solids, locked=locked,
            field_active=lambda field: all(
                _same_typed_state(self.puzzle.states.get(device_id), expected)
                for device_id, expected in field.requires
            ),
            ecosystem_fields=self.ecosystem_fields,
            source_states=self.puzzle.states,
        )
        if isinstance(self.puzzle, CustomLevelPuzzle):
            self.puzzle.set_movable_object_stops(
                self.movable_object_stops, positions=self.movable_objects.positions,
            )

    def _resolve_movable_object_collisions(
        self, previous_positions: dict[int, tuple[float, float]],
    ) -> None:
        """Resolve post-swim contact against campaign and custom pushable objects."""
        object_sets: list[MovableObjectSet] = []
        for candidate in (
            self.movable_objects,
            getattr(self.puzzle, "objects", None),
            getattr(self.puzzle, "shell_objects", None),
            getattr(self.puzzle, "core_objects", None),
            getattr(self.puzzle, "crystal_objects", None),
            getattr(self.puzzle, "movable_objects", None),
        ):
            if isinstance(candidate, MovableObjectSet) and all(
                candidate is not found for found in object_sets
            ):
                object_sets.append(candidate)
        if not object_sets:
            return

        actors = (self.player, self.partner) if self.partner is not None else (self.player,)
        solids = tuple(
            (platform.x, platform.y, platform.width, platform.height, platform.one_way)
            for platform in self.active_platforms
        )
        states = getattr(self.puzzle, "states", {})
        current_stops = dict(self.movable_object_stops)
        for object_set in object_sets:
            locked = frozenset(
                object_id for object_id, spec in object_set.specs.items()
                if any(not _same_typed_state(states.get(device_id), expected)
                       for device_id, expected in spec.requires)
            )
            stops = object_set.resolve_player_collisions(
                actors, previous_positions, solids=solids, locked=locked,
            )
            current_stops.update(stops)
            if isinstance(self.puzzle, CustomLevelPuzzle) and object_set is self.movable_objects:
                self.puzzle.set_movable_object_stops(stops, positions=object_set.positions)
            elif isinstance(states, dict):
                # Keep discrete stop-state objectives in sync with the continuous
                # object position; derived plate occupancy is refreshed next tick.
                for object_id, stop in stops.items():
                    if object_id in states:
                        states[object_id] = stop
        self.movable_object_stops = current_stops

    def handle_shade_key(self, key_name: str) -> bool:
        """Dispatch the JavaScript default Norn's Shade keys for either diver."""
        if not self.shades:
            return False
        key = str(key_name).strip().lower()
        if key == "r":
            self.toggle_shade_recording(0)
            return True
        if key == "t":
            self.play_shade(0)
            return True
        if key in ("keypad /", "keypad divide", "kp /"):
            if self.partner is not None:
                self.toggle_shade_recording(1)
            return True
        if key in ("keypad 5", "kp 5"):
            if self.partner is not None:
                self.play_shade(1)
            return True
        return False

    def toggle_shade_recording(self, player_index: int = 0) -> bool:
        """Start or stop the selected player's independent Level 19 shade trace."""
        if not self.shades or type(player_index) is not int or player_index not in (0, 1):
            return False
        if player_index == 1 and self.partner is None:
            return False
        actor = self.player if player_index == 0 else self.partner
        shade = self.shades[player_index]
        if actor is None:
            return False
        if shade.is_recording:
            recorded = shade.stop_recording()
            self._set_message(
                f"Norn's Shade {player_index + 1} trace saved. "
                f"Press {'T' if player_index == 0 else 'Keypad 5'} to replay."
                if recorded else "Trace too short — record a longer route."
            )
            return recorded
        started = shade.start_recording(actor)
        if started:
            control = "R" if player_index == 0 else "Keypad /"
            self._set_message(
                f"Recording Norn's Shade {player_index + 1}. Press {control} again to stop; "
                "interact with the memory sigil during the route."
            )
        return started

    def play_shade(self, player_index: int = 0) -> bool:
        """Replay the selected player's latest bounded Norn shade trace."""
        if not self.shades or type(player_index) is not int or player_index not in (0, 1):
            return False
        if player_index == 1 and self.partner is None:
            return False
        started = self.shades[player_index].start_playback()
        control = "T" if player_index == 0 else "Keypad 5"
        self._set_message(
            f"Norn's Shade {player_index + 1} is replaying."
            if started else f"Record and stop a route before replaying Norn's Shade {player_index + 1} ({control})."
        )
        return started

    def select_character(self, character_type: str) -> None:
        """Switch the current player to an existing authored character sheet."""
        if character_type not in SUPPORTED_CHARACTERS:
            raise ValueError(f"Unknown character type: {character_type}")
        self.player.character_type = character_type
        self._set_message(f"{character_type.title()} selected.")

    def update(self, delta_time: float) -> None:
        """Advance the world with fixed 1/60-second simulation steps."""
        if not self.running or self.level_complete:
            return

        dt = max(0.0, min(float(delta_time), 1.0 / 15.0))
        self.elapsed_seconds += dt
        self.sonar_markers = [
            {**marker, "remaining": float(marker["remaining"]) - dt}
            for marker in self.sonar_markers if float(marker["remaining"]) > dt
        ]
        self.status_remaining = max(0.0, self.status_remaining - dt)
        self.shoot_cooldown = max(0.0, self.shoot_cooldown - dt)
        self.freeze_seconds = max(0.0, self.freeze_seconds - dt)
        self.fall_recovery_seconds = max(0.0, self.fall_recovery_seconds - dt)
        self.partner_fall_recovery_seconds = max(0.0, self.partner_fall_recovery_seconds - dt)

        remaining = dt
        while remaining > 1e-9 and not self.level_complete:
            step = min(remaining, SIMULATION_STEP)
            self._step(step)
            remaining -= step

        self.camera.follow(
            self.player, self.partner,
            look_ahead_y=self.surface_system.camera_lookahead() if self.surface_system else 0.0,
            allow_above_world=self.surface_system is not None,
        )

    def snapshot_custom_ecosystem_state(self):
        """Return a save-ready checkpoint for custom school/companion/hunt state."""
        if not self.is_custom or not hasattr(self.puzzle, "snapshot_ecosystem_state"):
            raise ValueError("ecosystem checkpoints are available only for custom levels")
        players = tuple(player for player in (self.player, self.partner) if player is not None)
        if self.movable_objects is not None and isinstance(self.puzzle, CustomLevelPuzzle):
            stops = {
                object_id: nearest_stop(spec, self.movable_objects.positions[object_id])
                for object_id, spec in self.movable_objects.specs.items()
            }
            self.movable_object_stops = stops
            self.puzzle.set_movable_object_stops(
                stops, positions=self.movable_objects.positions,
            )
        return self.puzzle.snapshot_ecosystem_state(players)

    def restore_custom_ecosystem_state(self, snapshot):
        """Restore a custom ecosystem checkpoint against the current player roster."""
        if not self.is_custom or not hasattr(self.puzzle, "restore_ecosystem_state"):
            raise ValueError("ecosystem checkpoints are available only for custom levels")
        players = tuple(player for player in (self.player, self.partner) if player is not None)
        self.puzzle.restore_ecosystem_state(snapshot, players)
        if self.movable_objects is not None:
            saved_positions = getattr(self.puzzle, "campaign_object_positions", {})
            for object_id, position in saved_positions.items():
                if object_id in self.movable_objects.positions:
                    self.movable_objects.positions[object_id] = {
                        "x": float(position[0]), "y": float(position[1]),
                    }
            # Magnet and ecosystem forces are transient; only authored object
            # positions and puzzle states survive a checkpoint restore.
            self.movable_objects.ecosystem_velocities.clear()
            self.movable_object_stops = {
                object_id: nearest_stop(spec, self.movable_objects.positions[object_id])
                for object_id, spec in self.movable_objects.specs.items()
            }
            self.puzzle.set_movable_object_stops(
                self.movable_object_stops, positions=self.movable_objects.positions,
            )

    def _step(self, dt: float) -> None:
        self.player.invulnerability_seconds = max(0.0, self.player.invulnerability_seconds - dt)
        self.partner_shoot_cooldown = max(0.0, self.partner_shoot_cooldown - dt)
        if self.partner is not None:
            self.partner.invulnerability_seconds = max(0.0, self.partner.invulnerability_seconds - dt)
        pressure_was_active = float(getattr(self.puzzle, "pressure_pulse_seconds", 0.0)) > 0
        update_adapter = _PUZZLE_UPDATE_ADAPTERS.get(
            type(self.puzzle), _update_default_puzzle,
        )
        update_adapter(self, dt)
        if self.world.number == 18 or self.is_custom:
            self.puzzle.update_boss_station(dt, self.bosses.boss)
        pressure_is_active = float(getattr(self.puzzle, "pressure_pulse_seconds", 0.0)) > 0
        if not pressure_was_active and pressure_is_active:
            burst = getattr(self.puzzle, "enemy_pressure_burst", None)
            if burst is not None:
                self.walkers.apply_pressure_burst(
                    float(burst["x"]), float(burst["y"]), float(burst["radius"]),
                    tuple(burst["direction"]),
                    half_angle=float(burst["half_angle"]),
                    strength=float(burst["strength"]),
                )
        if self.shades:
            shade_actors = []
            for shade in self.shades:
                shade.update(dt, self.puzzle.interact_from_shade)
                if shade.actor is not None:
                    shade_actors.append(shade.actor)
            self.puzzle.update_shade_occupancy(shade_actors)
        if hasattr(self.puzzle, "update_diver_occupancy"):
            active_players = (self.player, self.partner) if self.partner is not None else (self.player,)
            self.puzzle.update_diver_occupancy(active_players, dt)
        if self.breath_system is not None:
            actors = (self.player, self.partner) if self.partner is not None else (self.player,)
            for player_index, actor in enumerate(actors):
                breath = self.breath_system.update(actor, dt, player_index)
                if player_index == 0:
                    # Keep the existing HUD contract while simulation is owned by
                    # the reusable environmental system.
                    state = self.breath_system.state_for(0)
                    self.puzzle.air = breath["air"]
                    self.puzzle.air_grace_remaining = state.grace_remaining
                    self.puzzle.air_damage_remaining = state.damage_remaining
                    self.puzzle.air_warning_shown = state.warning_shown
                if breath["warning_started"]:
                    self._set_message(f"DIVER {player_index + 1} AIR LOW — Find a marked breathing hole.")
                if breath["damage"]:
                    self._take_damage("under-ice air depletion", actor)
        if hasattr(self.puzzle, "update_companion"):
            previous_progress = self.puzzle.progress
            previous_hint = self.puzzle.last_hint
            # The diver who last commanded the companion owns its follow target.
            # Either local player can issue commands; the companion is simulated once.
            self.puzzle.update_companion(dt, self.player)
            if (self.is_custom or self.world.number == 12) and self.puzzle.last_hint != previous_hint:
                self._set_message(self.puzzle.last_hint)
            if self.puzzle.progress != previous_progress and self.puzzle.completed:
                message = (
                    "The custom objective is complete. Swim to the exit." if self.is_custom
                    else "All three root gates are open. Swim to the exit." if self.world.number == 10
                    else "The Mooncap Bloom is awake. Swim to the exit." if self.world.number == 11
                    else "The Kelp Cathedral is restored. Swim to the Kelp Guardian."
                )
                self._set_message(message, 5.0)
        if self.is_custom and hasattr(self.puzzle, "update_entities_current"):
            solid_occluders = tuple(
                (float(platform.x), float(platform.y), float(platform.width), float(platform.height))
                for platform in self.active_platforms if not platform.one_way
            )
            actors = (self.player, self.partner) if self.partner is not None else (self.player,)
            self.puzzle.update_entities_current(dt, actors, occluders=solid_occluders)
            self.puzzle.update_predator_prey(dt, occluders=solid_occluders)
        elif self.world.number == 11 and hasattr(self.puzzle, "update_entities_current"):
            self.puzzle.update_entities_current(dt)
        if self.world.number == 14:
            old_floe_transforms = {
                floe.id: self.puzzle.floe_transform(floe.id) for floe in FLOES
            }
            riders = [self.player] + ([self.partner] if self.partner is not None else [])
            riding: dict[int, tuple[str, tuple[float, float, float]]] = {}
            for actor in riders:
                for floe in FLOES:
                    if self.puzzle.player_is_riding_floe(actor, floe.id):
                        riding[id(actor)] = (floe.id, old_floe_transforms[floe.id])
                        break
            self.puzzle.update_floes(dt, tuple(riders))
            for actor in riders:
                ride = riding.get(id(actor))
                if ride is not None:
                    floe_id, old_transform = ride
                    self.puzzle.carry_player_with_floe(actor, floe_id, old_transform)
        if self.custom_moving_platforms is not None:
            self._step_custom_moving_platforms(dt)
        self._sync_puzzle_geometry()
        update_currents = getattr(self.puzzle, "update_currents", None)
        if callable(update_currents):
            update_currents(self.player)
        self._update_custom_currents(self.player)
        self._apply_custom_water_volumes(dt)
        self._apply_custom_pressure_fields(dt)
        self._apply_custom_gravity_fields(dt)

        collision_actors = (
            (self.player, self.partner) if self.partner is not None else (self.player,)
        )
        previous_actor_positions = {
            id(actor): (actor.x, actor.y) for actor in collision_actors
        }
        if self.freeze_seconds <= 0:
            was_surfing = self.player.is_surfing_current
            player_airborne = bool(self.surface_system and self.surface_system.state_for(0).airborne)
            if player_airborne:
                self.surface_system.update_airborne(self.player, dt, 0)
            else:
                previous_top = self.player.y
                previous_bottom = self.player.y + self.player.height
                self.physics.update(self.player, dt, self.input, self.active_platforms)
                if self.surface_system:
                    self.surface_system.update_after_swim(
                        self.player, self.input, dt, 0, previous_bottom, previous_top=previous_top
                    )
            if not was_surfing and self.player.is_surfing_current:
                self._emit_audio_event("currentSurf")
            if self.partner is not None:
                partner_was_surfing = self.partner.is_surfing_current
                if callable(update_currents):
                    update_currents(self.partner)
                self._update_custom_currents(self.partner)
                partner_airborne = bool(self.surface_system and self.surface_system.state_for(1).airborne)
                if partner_airborne:
                    self.surface_system.update_airborne(self.partner, dt, 1)
                else:
                    previous_partner_top = self.partner.y
                    previous_partner_bottom = self.partner.y + self.partner.height
                    self.physics.update(self.partner, dt, self.partner_input, self.active_platforms)
                    if self.surface_system:
                        self.surface_system.update_after_swim(
                            self.partner, self.partner_input, dt, 1, previous_partner_bottom,
                            previous_top=previous_partner_top,
                        )
                if not partner_was_surfing and self.partner.is_surfing_current:
                    self._emit_audio_event("currentSurf")
        else:
            self.player.vx = 0.0
            self.player.vy = 0.0
            if self.partner is not None:
                self.partner.vx = self.partner.vy = 0.0
        self._step_custom_movable_objects(dt)
        self._resolve_movable_object_collisions(previous_actor_positions)
        self._update_custom_light_network()
        if self.partner is not None:
            partner_ceiling = 0.0 if self.surface_system is not None else 48.0
            self.partner.y = max(partner_ceiling, self.partner.y)
            if self.partner.vy < 0 and self.partner.y <= partner_ceiling:
                self.partner.vy = 0.0
            self.partner.x = max(0.0, min(self.world.width - self.partner.width, self.partner.x))
        if hasattr(self.puzzle, "update_environment"):
            active_players = (self.player, self.partner) if self.partner is not None else (self.player,)
            environmental_damage = self.puzzle.update_environment(active_players, dt)
            if isinstance(environmental_damage, (tuple, list)):
                for actor in environmental_damage:
                    self._take_damage("aurora frost exposure", actor)
            elif environmental_damage:
                self._take_damage("aurora frost exposure", self.player)
        self.player.kelp_anchor_launch_impulse = False

        # Match the source runtime's authored vertical ceiling and level bounds.
        player_ceiling = 0.0 if self.surface_system is not None else 48.0
        self.player.y = max(player_ceiling, self.player.y)
        if self.player.vy < 0 and self.player.y <= player_ceiling:
            self.player.vy = 0.0
        self.player.x = max(0.0, min(self.world.width - self.player.width, self.player.x))

        if self.pressure_depth is not None:
            pressure = self.pressure_depth.update(self.player, dt, self.puzzle.states)
            if pressure["warning_started"]:
                self._set_message("HADAL CRUSH DEPTH — Find a powered pressure dome.")
            if pressure["damage"]:
                self._take_damage("depth pressure", self.player)
            if self.pressure_depth_partner is not None and self.partner is not None:
                partner_pressure = self.pressure_depth_partner.update(self.partner, dt, self.puzzle.states)
                if partner_pressure["warning_started"]:
                    self._set_message("PLAYER 2 — HADAL CRUSH DEPTH. Find a powered pressure dome.")
                if partner_pressure["damage"]:
                    self._take_damage("depth pressure", self.partner)

        active_players = (self.player, self.partner) if self.partner is not None else (self.player,)
        for event in self.walkers.update(dt, active_players, self.active_platforms):
            if event.kind == "stomp":
                self._emit_audio_event("enemyDefeat")
                awards = self.add_score(250)
                message = f"{event.enemy.type.title()} defeated by a stomp. +250 points."
                if awards:
                    message += " Extra life earned at " + ", ".join(f"{mark:,}" for mark in awards) + " points."
                self._set_message(message)
            elif event.kind == "contact":
                self._take_damage(event.enemy.type, event.player, amount=event.damage)
            elif event.kind == "projectile":
                self._take_damage("enemy projectile", event.player, amount=event.damage)

        self._update_shooting(dt)
        if self.partner is not None:
            self._update_partner_shooting(dt)
        self._update_projectiles(dt)
        self._try_sonar()
        self._try_calls()
        self._try_interact()
        if self.partner is not None:
            self._try_partner_sonar()
            self._try_calls(self.partner, self.partner_input, actor_index=1)
            self._try_interact(self.partner, self.partner_input, self.partner_interact_was_held)
            self.partner_interact_was_held = self.partner_input.is_down("interact")
        if self.shades:
            self.shades[0].record(dt, self.player)
            if self.partner is not None:
                self.shades[1].record(dt, self.partner)
        self._start_boss_if_ready()
        if self.is_bonus:
            if self.bonus_encounter is not None:
                previous_health = self.bonus_encounter.boss.health
                previous_defeated = self.bonus_encounter.boss.defeated
                active_players = (self.player, self.partner) if self.partner is not None else (self.player,)
                for hit, actor in self.bonus_encounter.update(
                    dt, active_players, self.projectiles, self.world.width, self.world.height,
                    window_open=self.puzzle.is_boss_vulnerable(),
                ):
                    self._take_damage(hit, actor)
                if self.bonus_encounter.boss.health < previous_health:
                    self._emit_audio_event("bossDamage")
                if self.bonus_encounter.boss.defeated and not previous_defeated:
                    self._emit_audio_event("bossDefeated")
            boss_events = []
        else:
            active_players = [self.player] + ([self.partner] if self.partner is not None else [])
            boss_events = self.bosses.update(
                dt, active_players, self.projectiles,
                world_width=self.world.width, world_height=self.world.height,
                spawn_minion=self._spawn_boss_minion,
                boss_vulnerable=(self.puzzle.is_boss_vulnerable() if hasattr(self.puzzle, "is_boss_vulnerable") else True),
            )
        for boss_event in boss_events:
            event, boss = boss_event
            if event == "projectile":
                self._take_damage(
                    f"{boss.name} attack",
                    boss_event.player,
                    amount=boss_event.damage,
                )
            elif event == "damaged":
                self._emit_audio_event("bossDamage")
            elif event == "defeating":
                self._set_message(f"{boss.name} defeated. Guardian is falling.", 3.0)
            elif event == "defeated":
                self._emit_audio_event("bossDefeated")
                self._set_message(f"{boss.name} defeated. Swim to the exit.", 5.0)
        self.projectiles = [item for item in self.projectiles if item.alive]
        self._apply_hazards()
        self._apply_light_hazards()
        self._check_void_fall(self.player)
        if self.partner is not None:
            self._check_void_fall(self.partner)
        self._collect_items()
        self._check_exit()

    def _emit_audio_event(self, name: str, **details: object) -> None:
        self.audio_events.append((name, details))

    def _set_message(self, message: str, duration: float = 2.4) -> None:
        self.status_message = message
        self.status_remaining = duration

    def add_score(self, points: int | float) -> tuple[int, ...]:
        """Add shared run score and grant one life per crossed 10,000-point mark.

        The next milestone is derived from the current score rather than saved
        separately. Restored pre-feature snapshots therefore never replay a
        milestone that lies at or below their saved score.
        """
        try:
            amount = float(points)
        except (TypeError, ValueError, OverflowError) as error:
            raise ValueError("Score must be a finite non-negative number.") from error
        if isinstance(points, bool) or not math.isfinite(amount) or amount < 0:
            raise ValueError("Score must be a finite non-negative number.")

        added = math.floor(amount)
        previous_score = self.score
        self.score += added
        milestone = (previous_score // SCORE_LIFE_THRESHOLD + 1) * SCORE_LIFE_THRESHOLD
        awards: list[int] = []
        while milestone <= self.score:
            self.lives = min(99, self.lives + 1)
            awards.append(milestone)
            self._emit_audio_event("bonusLife", source="score-milestone", threshold=milestone)
            milestone += SCORE_LIFE_THRESHOLD
        return tuple(awards)

    def _sync_puzzle_geometry(self) -> None:
        if self.is_bonus:
            return
        if self.is_custom:
            for field_id, platform in self._custom_kelp_gate_platforms.items():
                blocked = self.puzzle.kelp_gate_blocked(field_id)
                present = platform in self.active_platforms
                if blocked and not present:
                    self.active_platforms.append(platform)
                elif not blocked and present:
                    self.active_platforms.remove(platform)
            return
        if self.world.number == 14:
            for floe in FLOES:
                old_platform = self._ice_floe_platforms[floe.id]
                if old_platform in self.active_platforms:
                    self.active_platforms.remove(old_platform)
                x, y, angle = self.puzzle.floe_transform(floe.id)
                surface_x = x - math.sin(angle) * floe.height / 2
                surface_y = y + math.cos(angle) * floe.height / 2
                platform = Platform(
                    surface_x - floe.width / 2,
                    surface_y,
                    floe.width,
                    16,
                    True,
                    "platform-" + floe.id,
                    angle=angle,
                )
                self._ice_floe_platforms[floe.id] = platform
                self.active_platforms.append(platform)
            return
        if self.world.number == 19:
            gate_present = self._norns_gate in self.active_platforms
            gate_blocked = not self.puzzle.states["shade-memory-plate"]
            if gate_blocked and not gate_present:
                self.active_platforms.append(self._norns_gate)
            elif not gate_blocked and gate_present:
                self.active_platforms.remove(self._norns_gate)
            return
        if self.world.number == 10:
            for field_id, platform in self._kelp_gate_platforms.items():
                blocked = self.puzzle.gate_blocked(field_id)
                present = platform in self.active_platforms
                if blocked and not present:
                    self.active_platforms.append(platform)
                elif not blocked and present:
                    self.active_platforms.remove(platform)
            return
        if self.world.number != 1:
            return
        has_gate = self._closed_gate in self.active_platforms
        if self.puzzle.states["bubble-vent"] and has_gate:
            self.active_platforms.remove(self._closed_gate)
        elif not self.puzzle.states["bubble-vent"] and not has_gate:
            self.active_platforms.append(self._closed_gate)

        has_shelf = self._seedshot_shelf in self.active_platforms
        if self.puzzle.states["seedshot-bud"] and not has_shelf:
            self.active_platforms.append(self._seedshot_shelf)
        elif not self.puzzle.states["seedshot-bud"] and has_shelf:
            self.active_platforms.remove(self._seedshot_shelf)

    def _try_calls(self, player: Player | None = None, controls: InputState | None = None, *, actor_index: int = 0) -> None:
        if self.is_tide_trial or (self.world.number != 2 and not self.is_custom):
            return
        player = player or self.player
        controls = controls or self.input
        is_partner = actor_index == 1
        whistle_held = controls.is_down("call_whistle")
        pulse_held = controls.is_down("call_pulse")
        contact_held = controls.is_down("call_contact")
        whistle_previous = self.partner_call_whistle_was_held if is_partner else self.call_whistle_was_held
        pulse_previous = self.partner_call_pulse_was_held if is_partner else self.call_pulse_was_held
        contact_previous = self.partner_call_contact_was_held if is_partner else self.call_contact_was_held
        if whistle_held and not whistle_previous:
            previous_hint = self.puzzle.last_hint
            if self.puzzle.emit_call(player, "whistle", actor_index):
                self._emit_audio_event("call", call="whistle")
                self._set_message(
                    self.puzzle.last_hint if self.puzzle.last_hint != previous_hint else "Whistle call sent."
                )
        if pulse_held and not pulse_previous:
            previous_hint = self.puzzle.last_hint
            if self.puzzle.emit_call(player, "pulse", actor_index):
                self.walkers.apply_call_pulse(player.center_x, player.center_y)
                self._emit_audio_event("call", call="pulse")
                self._set_message(
                    self.puzzle.last_hint if self.puzzle.last_hint != previous_hint else "Harmony pulse sent."
                )
        if contact_held and not contact_previous:
            previous_hint = self.puzzle.last_hint
            if self.puzzle.emit_call(player, "contact", actor_index):
                self._emit_audio_event(
                    "call", call="contact",
                    source_x=player.center_x, listener_x=player.center_x, pan_range=900.0,
                )
                other_player = self.player if is_partner else self.partner
                if other_player is not None and math.hypot(
                    other_player.center_x - player.center_x,
                    other_player.center_y - player.center_y,
                ) <= 900.0:
                    record_response = getattr(self.puzzle, "record_contact_response", None)
                    if callable(record_response):
                        record_response(other_player, 1 - actor_index)
                    self._emit_audio_event(
                        "call", call="contact", pitch=0.92,
                        source_x=player.center_x, listener_x=other_player.center_x,
                        pan_range=900.0,
                    )
                self._set_message(
                    self.puzzle.last_hint if self.puzzle.last_hint != previous_hint else "Contact call sent."
                )
        if is_partner:
            self.partner_call_whistle_was_held = whistle_held
            self.partner_call_pulse_was_held = pulse_held
            self.partner_call_contact_was_held = contact_held
        else:
            self.call_whistle_was_held = whistle_held
            self.call_pulse_was_held = pulse_held
            self.call_contact_was_held = contact_held

    def _try_sonar(self) -> None:
        held = self.input.is_down("sonar")
        if held and not self.sonar_was_held:
            self._emit_audio_event("sonar")
            hint = "Sonar pulse emitted."
            if hasattr(self.puzzle, "sonar"):
                if isinstance(self.puzzle, (LevelSevenPuzzle, LevelFifteenPuzzle)):
                    self.puzzle.sonar(self.player, player_index=0)
                else:
                    self.puzzle.sonar(self.player)
                hint = self.puzzle.last_hint or hint
            returns = self._capture_sonar_returns(self.player)
            captions_enabled = self.accessibility.get("sonar_captions_enabled", True)
            self._record_journal_scan(self.player)
            if captions_enabled and returns:
                captions = [
                    sonar_caption(str(item["label"]), float(item["dx"]), float(item["dy"]), float(item["distance"]))
                    for item in returns[:3]
                ]
                if len(returns) > 3:
                    captions.append(f"{len(returns) - 3} more sonar returns")
                self._set_message("   ·   ".join(captions), 3.2)
            else:
                self._set_message(hint if self.accessibility.get("sonar_hints", True) else "Sonar pulse emitted.")
        self.sonar_was_held = held

    def _capture_sonar_returns(self, actor: Player) -> list[dict[str, object]]:
        """Collect revealed authored devices for captions, positional ticks and edge markers."""
        devices = getattr(self.puzzle, "devices", ())
        revealed = getattr(self.puzzle, "revealed", set())
        sonar_range = max(1.0, float(getattr(self.puzzle, "sonar_range", 800.0)))
        origin_x, origin_y = actor.center_x, actor.center_y
        returns: list[dict[str, object]] = []
        markers: list[dict[str, object]] = []
        for device in devices:
            device_id = str(getattr(device, "id", ""))
            if not getattr(device, "hidden", False) or device_id not in revealed:
                continue
            if getattr(self.puzzle, "states", {}).get(device_id) is True:
                continue
            x, y = float(device.x), float(device.y)
            dx, dy = x - origin_x, y - origin_y
            distance = math.hypot(dx, dy)
            if distance > sonar_range:
                continue
            label = str(getattr(device, "label", device_id.replace("-", " ").title()))
            item = {"id": device_id, "label": label, "x": x, "y": y,
                    "dx": dx, "dy": dy, "distance": distance}
            returns.append(item)
            markers.append({"id": device_id, "label": label, "x": x, "y": y,
                            "distance": distance, "remaining": 3.2})
            if self.accessibility.get("sound_radar_enabled", True):
                self._emit_audio_event(
                    "sonarReturn", source_x=x, listener_x=origin_x,
                    pan_range=max(260.0, sonar_range), distance=distance,
                    intensity=max(0.18, 1.0 - distance / sonar_range),
                )
        if markers:
            existing = {str(marker["id"]): marker for marker in self.sonar_markers}
            existing.update({str(marker["id"]): marker for marker in markers})
            self.sonar_markers = list(existing.values())
        returns.sort(key=lambda item: float(item["distance"]))
        return returns

    def _record_journal_scan(self, actor: Player) -> None:
        """Record the nearest undiscovered catalogue target inside one sonar pulse."""
        if self.is_tide_trial:
            return
        active_boss = self.bonus_encounter.boss if self.is_bonus and self.bonus_encounter is not None else self.bosses.boss
        guardians = (active_boss,) if active_boss is not None else ()
        origin = (actor.x + actor.width / 2, actor.y + actor.height / 2)
        result = nearest_species(self.walkers.enemies, guardians, origin, self.journal_discovered, radius=680.0, ambient=self.world.decorations)
        if result is None:
            return
        species, _distance = result
        if species[0] not in self.journal_discovered:
            self.journal_discovered.add(species[0])
            self.journal_events.append({"id": species[0], "name": species[1], "kind": species[3]})
            self._set_message(f"Journal entry recorded: {species[1]}.")


    def _start_boss_if_ready(self) -> None:
        if self.boss_arena is None or self.boss_started:
            return
        if not self.puzzle.completed and not (self.is_custom and self.custom_objective.get("type") == "defeat_boss"):
            return
        arena_x, _, _, _ = self.boss_arena
        if self.player.x + self.player.width < arena_x:
            return
        if self.is_bonus:
            self.bonus_encounter = EchoEncounter(self.bonus_stage, self.boss_arena, self.difficulty)
            name = self.bonus_encounter.name
        else:
            self.bosses.spawn(self.world.boss_id, self.difficulty, self.boss_arena)
            name = self.bosses.boss.name
        self.boss_started = True
        if self.world.number == 18:
            self.puzzle.update_boss_station(0.0, self.bosses.boss)
        active_boss_id = self.bonus_encounter.boss.id if self.is_bonus else self.bosses.boss.id
        self._emit_audio_event("bossStarted", boss_id=active_boss_id)
        self._set_message(f"{name} has entered the arena.", 4.0)

    def _spawn_boss_minion(self, enemy_type: str, x: float, y: float):
        if self.boss_arena is None:
            return None
        arena_x, _, arena_width, _ = self.boss_arena
        return self.walkers.spawn_minion(
            enemy_type, x, y, (arena_x + 8, arena_x + arena_width - 8)
        )

    def _try_interact(self, player: Player | None = None, controls: InputState | None = None, was_held: bool | None = None) -> None:
        player = player or self.player
        controls = controls or self.input
        is_partner = player is not self.player
        previous = self.partner_interact_was_held if is_partner else self.interact_was_held
        if was_held is not None:
            previous = was_held
        held = controls.is_down("interact")
        if hasattr(self.puzzle, "update_anchor") and self.puzzle.update_anchor(player, held):
            if not is_partner:
                self.interact_was_held = held
            if self.puzzle.last_hint:
                self._set_message(self.puzzle.last_hint)
            return
        self.puzzle.nearest(player)
        if held and not previous:
            before = self.puzzle.progress
            message = self.puzzle.interact(player)
            after = self.puzzle.progress
            interaction_id = getattr(self.puzzle, "last_interaction_id", None)
            if self.shades and interaction_id:
                player_index = 1 if is_partner else 0
                self.shades[player_index].record_interaction(interaction_id)
            self._set_message(message)
            if after != before and self.puzzle.completed:
                message = (
                    f"Echo {self.bonus_stage} route restored. Enter the empowered guardian arena."
                    if self.is_bonus
                    else "The reef gate is awake. Swim to the exit."
                    if self.world.number == 1
                    else "The garden lantern is lit. Swim to the exit."
                    if self.world.number == 2
                    else "The three reef hearts are restored. Enter the Coral Warden arena."
                    if self.world.number == 3
                    else "The three guardian mirrors are aligned. Swim to the vault exit."
                    if self.world.number == 4
                    else "The archive lift is powered. Swim to the exit."
                    if self.world.number == 5
                    else "The Colossus Sanctuary is powered. Swim to the guardian arena."
                    if self.world.number == 6
                    else "The rift gate is stabilized. Swim to the exit."
                    if self.world.number == 8
                    else "The rift anchors are stabilized. Enter the Abyss Emperor arena."
                    if self.world.number == 9
                    else "All three root gates are open. Swim to the exit."
                    if self.world.number == 10
                    else "The Mooncap Bloom is awake. Swim to the exit."
                    if self.world.number == 11
                    else "The Kelp Cathedral is restored. Swim to the Kelp Guardian." if self.world.number == 12
                    else "The Frozen Labyrinth's aurora route is lit. Swim to the exit." if self.world.number == 13
                    else "The Aurora Vault is restored. Use sonar near the Ice Leviathan to expose its heart." if self.world.number == 15
                    else "The Hadal transit network is equalized. Swim to the exit." if self.world.number == 16
                    else "The Black Smoker Fields are stabilized. Swim to the exit." if self.world.number == 17
                    else "The Abyssal Engine is restarted. Enter the Pressure Throne and expose the Hadal Sovereign." if self.world.number == 18
                    else "The Rune Fjords are restored. Swim to the exit." if self.world.number == 19
                    else "The World Tree roots are reconnected. Swim to the exit." if self.world.number == 20
                    else "All three ice floes are moored and their crossing currents are open. Swim to the exit." if self.world.number == 14
                    else "The custom objective is complete. Swim to the exit."
                    if self.is_custom
                    else "All three echo beacons are active. Swim to the exit; the memory cache is optional."
                )
                self._set_message(message, 5.0)
        if not is_partner:
            self.interact_was_held = held

    def _try_partner_sonar(self) -> None:
        if self.partner is None:
            return
        held = self.partner_input.is_down("sonar")
        if held and not self.partner_sonar_was_held:
            self._emit_audio_event("sonar", intensity=0.72)
            hint = "Partner sonar pulse emitted."
            if hasattr(self.puzzle, "sonar"):
                if isinstance(self.puzzle, (LevelSevenPuzzle, LevelFifteenPuzzle)):
                    self.puzzle.sonar(self.partner, player_index=1)
                else:
                    self.puzzle.sonar(self.partner)
                hint = self.puzzle.last_hint or hint
            self._set_message(hint if getattr(self, "accessibility", {}).get("sonar_hints", True) else "Partner sonar pulse emitted.")
            self._record_journal_scan(self.partner)
        self.partner_sonar_was_held = held

    def _fire(self, player: Player) -> None:
        """Create the shared single- or double-seedshot pattern for one diver."""
        self._emit_audio_event("shoot")
        x = player.x + player.width + 2 if player.facing > 0 else player.x - 10
        y = player.y + player.height * 0.48
        velocity_x = 560 * player.facing
        if player.double_shot:
            self.projectiles.append(Projectile(x, y - 3, velocity_x, -65))
            self.projectiles.append(Projectile(x, y + 3, velocity_x, 65))
        else:
            self.projectiles.append(Projectile(x, y, velocity_x))

    def _update_player_shooting(
        self, player: Player, controls: InputState, cooldown_attribute: str,
    ) -> None:
        """Apply the same input edge, cooldown and firing path to either diver."""
        if not controls.is_down("shoot") or getattr(self, cooldown_attribute) > 0:
            return
        setattr(self, cooldown_attribute, 0.22)
        self._fire(player)

    def _update_partner_shooting(self, dt: float) -> None:
        if self.partner is None:
            return
        self._update_player_shooting(
            self.partner, self.partner_input, "partner_shoot_cooldown",
        )

    def _update_shooting(self, dt: float) -> None:
        self._update_player_shooting(
            self.player, self.input, "shoot_cooldown",
        )

    def _update_projectiles(self, dt: float) -> None:
        for projectile in self.projectiles:
            projectile.x += projectile.vx * dt
            projectile.y += projectile.vy * dt
            if projectile.x < 0 or projectile.x > self.world.width:
                self._emit_audio_event("seedshotRetract")
                projectile.alive = False
                continue

            if self.is_bonus and self.puzzle.activate_projectile(projectile.x, projectile.y):
                self._emit_audio_event("seedshotGrow")
                projectile.alive = False
                self._set_message(self.puzzle.last_hint)
                continue

            device = next(
                (
                    item for item in self.puzzle.devices
                    if item.shootable
                    and math.hypot(projectile.x - item.x, projectile.y - item.y) <= 32
                ),
                None,
            )
            if device:
                self._emit_audio_event("seedshotGrow")
                if self.puzzle.activate_seedshot_bud():
                    self._set_message(self.puzzle.last_hint)
                elif self.puzzle.last_hint:
                    self._set_message(self.puzzle.last_hint)
                projectile.alive = False
                continue

            hit, defeated = self.walkers.hit_by_projectile(
                projectile.x, projectile.y, projectile.radius
            )
            if hit:
                projectile.alive = False
                if defeated:
                    self._emit_audio_event("enemyDefeat")
                    awards = self.add_score(250)
                    message = "Enemy defeated. +250 points."
                    if awards:
                        message += " Extra life earned at " + ", ".join(f"{mark:,}" for mark in awards) + " points."
                    self._set_message(message)

        self.projectiles = [item for item in self.projectiles if item.alive]

    def _collect_items(self) -> None:
        players = [self.player] + ([self.partner] if self.partner is not None else [])
        for item in self.world.collectibles:
            if item.id in self.collected_ids:
                continue
            collector = next((
                player for player in players
                if _overlaps(player.x, player.y, player.width, player.height, item.x, item.y, 30, 30)
            ), None)
            if collector is None:
                continue
            self.collected_ids.add(item.id)
            if self.is_custom:
                self.puzzle.collect(item)
            if item.kind == "powerup":
                self._emit_audio_event("powerUp")
                self._apply_power_up(item.power_up or "", collector)
            elif item.kind == "life":
                self._emit_audio_event("bonusLife")
                self.lives = min(99, self.lives + 1)
                self._set_message("Bonus life collected.")
            elif item.kind == "checkpoint":
                self._emit_audio_event("checkpoint")
                self.checkpoint = (item.x, item.y - collector.height)
                self._set_message("Checkpoint activated.")
            elif item.kind == "badge":
                self.badges.add(self.world.number)
                self._set_message(f"{self.world.world_name} badge collected.")
            elif item.kind == "pearl":
                self.add_score(500)
                self._set_message("Pearl clam collected. +500 points!")

    def _set_size(self, scale: float) -> None:
        player = self.player
        feet = player.y + player.height
        player.size_scale = max(0.65, min(2.25, float(scale)))
        player.y = feet - player.height

    def _apply_power_up(self, power_up: str, player: Player | None = None) -> None:
        player = player or self.player
        current = player.active_power_up

        if power_up == "sea-berry":
            if current != "golden-krill":
                feet = player.y + player.height
                player.size_scale = 1.4
                player.y = feet - player.height
                player.jump_scale = 1.0
                player.active_power_up = "sea-berry"
            player.double_shot = False
        elif power_up == "golden-krill":
            feet = player.y + player.height
            player.size_scale = 1.8
            player.y = feet - player.height
            player.jump_scale = 1.35
            player.active_power_up = "golden-krill"
            player.double_shot = False
        elif power_up == "bubble-shell":
            if current not in ("sea-berry", "golden-krill", "double-shot"):
                player.active_power_up = "bubble-shell"
        elif power_up == "double-shot":
            player.double_shot = True
            player.active_power_up = "double-shot"
        else:
            return

        # Every power-up grants or refreshes one independent protection hit.
        player.protection_hits = 1
        self._set_message(f"{power_up.replace('-', ' ').title()} collected.")

    def _take_damage(self, source: str, player: Player | None = None, *, amount: int = 1) -> bool:
        if self.difficulty == "explorer":
            return False
        player = player or self.player
        if player.invulnerability_seconds > 0:
            return False

        if player.protection_hits > 0:
            player.protection_hits -= 1
            player.invulnerability_seconds = 0.65
            if player.protection_hits == 0 and player.active_power_up == "bubble-shell":
                player.active_power_up = None
            self._set_message("Bubble protection absorbed the hit.")
            return False

        player.invulnerability_seconds = 1.1
        player.vy = -230.0
        player.vx = -player.facing * 110.0
        damage = max(1, int(amount))
        self.lives = max(0, self.lives - damage)
        self._emit_audio_event("playerDamage")
        self._set_message(f"Hit by {source} ({damage}). Lives remaining: {self.lives}.")
        if self.lives <= 0:
            self._recover_at_checkpoint()
        return True

    def _apply_light_hazards(self) -> None:
        """Apply damage from active harmful light-beam segments to both divers."""
        players = [self.player] + ([self.partner] if self.partner is not None else [])
        for player in players:
            if player.invulnerability_seconds > 0:
                continue
            for segment in getattr(self.puzzle, "beam_segments", ()):
                if not segment.get("harmful"):
                    continue
                x1, y1 = segment["from"]
                x2, y2 = segment["to"]
                padding = max(0.0, float(segment.get("width", 0.0))) / 2
                left = min(x1, x2) - padding
                top = min(y1, y2) - padding
                width = abs(x2 - x1) + padding * 2
                height = abs(y2 - y1) + padding * 2
                if _overlaps(player.x, player.y, player.width, player.height, left, top, width, height):
                    self._take_damage(f"{segment.get('source', 'light beam')} hazard", player)
                    break

    def _apply_hazards(self) -> None:
        players = [self.player] + ([self.partner] if self.partner is not None else [])
        for player in players:
            if player.invulnerability_seconds > 0:
                continue
            for hazard in self.world.hazards:
                if _overlaps(player.x, player.y, player.width, player.height, hazard.x, hazard.y, hazard.width, hazard.height):
                    self._take_damage(hazard.id, player)
                    break

    def _clear_power_up(self) -> None:
        self._set_size(1.0)
        self.player.jump_scale = 1.0
        self.player.protection_hits = 0
        self.player.active_power_up = None
        self.player.double_shot = False
        if self.partner is not None:
            self.partner.size_scale = 1.0
            self.partner.jump_scale = 1.0
            self.partner.protection_hits = 0
            self.partner.active_power_up = None
            self.partner.double_shot = False

    def _place_at_supported_spawn(
        self, actor: Player, position: tuple[float, float],
    ) -> None:
        """Place one diver on the nearest supporting platform at a saved spawn."""
        x, saved_y = position
        # Match WorldSystem.#respawnAtStart: choose the first supporting platform
        # under the saved checkpoint/start position, then settle the diver on it.
        feet = saved_y + actor.height - 2
        supports = [
            platform for platform in self.world.platforms
            if x + actor.width > platform.x
            and x < platform.x + platform.width
            and platform.y >= feet
        ]
        support = min(supports, key=lambda platform: platform.y, default=None)
        if support is None:
            support = next(
                (
                    platform for platform in self.world.platforms
                    if not platform.one_way
                    and x + actor.width > platform.x
                    and x < platform.x + platform.width
                ),
                None,
            )
        actor.x = x
        actor.y = support.y - actor.height if support else saved_y
        actor.vx = actor.vy = 0.0
        actor.grounded = support is not None

    def _respawn(self, position: tuple[float, float], *, invulnerability: float, freeze: float) -> None:
        self._place_at_supported_spawn(self.player, position)
        self.player.invulnerability_seconds = invulnerability
        if self.breath_system is not None:
            self.breath_system.reset(0)
        if self.surface_system is not None:
            self.surface_system.reset(0)
        if self.pressure_depth is not None:
            self.pressure_depth.reset()
        self.freeze_seconds = freeze

    def _recover_at_checkpoint(self) -> None:
        self.deaths += 1
        self.lives = 3
        self._clear_power_up()
        destination = self.checkpoint or self.world.start
        self._respawn(destination, invulnerability=1.5, freeze=0.75)
        if self.partner is not None:
            partner_x = min(self.world.width - self.partner.width, destination[0] + 82)
            self._place_at_supported_spawn(
                self.partner, (partner_x, destination[1]),
            )
            self.partner.invulnerability_seconds = 1.5
            self.partner.protection_hits = 0
            self.partner.active_power_up = None
            self.partner.size_scale = 1.0
            self.partner.jump_scale = 1.0
            self.partner.double_shot = False
            if self.breath_system is not None:
                self.breath_system.reset(1)
            if self.surface_system is not None:
                self.surface_system.reset(1)
            if self.pressure_depth_partner is not None:
                self.pressure_depth_partner.reset()
        if self.is_custom and hasattr(self.puzzle, "reset_runtime"):
            self.puzzle.reset_runtime()
        if self.movable_objects is not None:
            self.movable_objects.reset()
        self.movable_object_stops.clear()
        self.projectiles.clear()
        self._set_message("Pod recovered at the checkpoint. Three lives restored.", 4.0)

    def _check_void_fall(self, player: Player | None = None) -> None:
        """Apply the shared fall penalty and respawn the diver who fell."""
        if self.difficulty == "explorer":
            return
        player = player or self.player
        is_partner = player is self.partner
        cooldown = self.partner_fall_recovery_seconds if is_partner else self.fall_recovery_seconds
        if player.y <= GROUND_Y + 120 or cooldown > 0:
            return

        if self.surface_system is not None:
            self.surface_system.reset(1 if is_partner else 0)
        if self.breath_system is not None:
            self.breath_system.reset(1 if is_partner else 0)
        if is_partner and self.pressure_depth_partner is not None:
            self.pressure_depth_partner.reset()
        elif not is_partner and self.pressure_depth is not None:
            self.pressure_depth.reset()
        self.lives = max(0, self.lives - 1)
        self._emit_audio_event("playerDamage")
        if is_partner:
            self.partner_fall_recovery_seconds = 0.6
        else:
            self.fall_recovery_seconds = 0.6
        if self.lives <= 0:
            self._recover_at_checkpoint()
            return

        other_player = self.player if is_partner else self.partner
        other_cooldown = (
            self.fall_recovery_seconds if is_partner
            else self.partner_fall_recovery_seconds
        )
        if other_player is not None and other_player.grounded and other_cooldown <= 0:
            # Match the source co-op rule: a diver rejoins the other diver
            # when they are standing safely; otherwise use the level start.
            player.x, player.y = other_player.x, other_player.y
            player.vx = player.vy = 0.0
            player.grounded = True
            player.invulnerability_seconds = 1.1
            self.freeze_seconds = max(self.freeze_seconds, 0.6)
        elif not is_partner:
            self._respawn(self.world.start, invulnerability=1.1, freeze=0.6)
        else:
            self._place_at_supported_spawn(player, self.world.start)
            player.invulnerability_seconds = 1.1
            self.freeze_seconds = max(self.freeze_seconds, 0.6)
        self._set_message(
            f"Player {2 if is_partner else 1} fell into the deep. Lives remaining: {self.lives}."
        )

    def _check_exit(self) -> None:
        if self.is_custom:
            self.puzzle.set_enemies_remaining(len(self.walkers.enemies))
            if self.world.boss_id and self.bosses.defeated:
                self.puzzle.boss_defeated()
        x, y, width, height = self.world.exit_bounds
        players = [self.player] + ([self.partner] if self.partner is not None else [])
        inside = [_overlaps(player.x, player.y, player.width, player.height, x, y, width, height) for player in players]
        if not all(inside):
            if any(inside):
                self._set_message("Both divers must reach the exit to finish together.")
            return
        if not self.puzzle.completed:
            solved, total = self.puzzle.progress
            self._set_message(f"The route is still sealed. Complete the puzzle objectives ({solved}/{total}).")
            return
        if self.is_bonus:
            if self.bonus_encounter is None or not self.bonus_encounter.defeated:
                self._set_message("The Echo guardian must be defeated before leaving the arena.")
                return
        elif self.world.boss_id and not self.bosses.defeated:
            self._set_message("The guardian must be defeated before leaving the arena.")
            return
        self.level_complete = True
        if self.is_bonus:
            completion = (
                "The Primordial Convergence is defeated — all seven realms are harmonized."
                if self.is_convergence
                else f"Echo {self.bonus_stage} complete — its empowered guardian has fallen."
            )
            self._set_message(completion, 60.0)
        else:
            self._set_message(f"{self.world.world_name} — Dive {self.world.number} complete.", 60.0)

    def stop(self) -> None:
        self.running = False
        self.input.release_all()
        self.partner_input.release_all()

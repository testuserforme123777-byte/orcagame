"""Validated checkpoint-independent mid-level resume snapshots.

Snapshots deliberately contain JSON primitives only. Dynamic puzzle fields are
captured when safely serializable; transient enemy/boss AI and Norn shade traces
are restarted rather than deserialized from executable objects.
"""
from __future__ import annotations

import json
import math
import os
import tempfile
import sys
from dataclasses import asdict, fields, replace
from pathlib import Path
from typing import Any

from .models import Player, Projectile
from .save_data import default_save_path

RESUME_VERSION = 1
BROWSER_RESUME_KEY = "orca-adventure:pygame:resume:v1"
PLAYER_FIELDS = {item.name for item in fields(Player)}
CHARACTERS = {"orca", "raccoon", "octopus", "fox"}


def _safe(value: Any, depth: int = 0) -> Any:
    if depth > 12:
        raise ValueError("Snapshot nesting is too deep.")
    if value is None or type(value) in (bool, int, str):
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("Snapshot contains a non-finite number.")
        return value
    if isinstance(value, dict) and all(isinstance(k, str) for k in value):
        if len(value) > 2000:
            raise ValueError("Snapshot mapping is too large.")
        return {k: _safe(v, depth + 1) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        if len(value) > 4000:
            raise ValueError("Snapshot sequence is too large.")
        values = [_safe(v, depth + 1) for v in value]
        return sorted(values) if isinstance(value, set) else values
    raise TypeError("Snapshot field is not JSON-safe.")


def _player_state(player: Player) -> dict[str, Any]:
    return _safe(asdict(player))



_COMPANION_RESUME = {
    10: ("kelp-sprite", "heart-root-gate"),
    11: ("spore-sprite", "central-bloom"),
    12: ("cathedral-sprite", "root-current-switch"),
}


def _companion_resume_state(game: Any) -> dict[str, Any] | None:
    definition = _COMPANION_RESUME.get(getattr(game.world, "number", None))
    puzzle = game.puzzle
    if definition is None or not hasattr(puzzle, "companion_x"):
        return None
    owner = getattr(puzzle, "companion_owner", None)
    owner_index = 1 if owner is not None and owner is game.partner else 0
    wait = getattr(puzzle, "companion_wait_position", (puzzle.companion_x, puzzle.companion_y))
    return {
        "id": definition[0],
        "x": float(puzzle.companion_x),
        "y": float(puzzle.companion_y),
        "mode": puzzle.companion_mode,
        "task_index": int(getattr(puzzle, "companion_task_index", 0)),
        "owner_index": owner_index,
        "wait_x": float(wait[0]),
        "wait_y": float(wait[1]),
    }


def snapshot_game(game: Any) -> dict[str, Any]:
    """Build a bounded snapshot of the active campaign/Echo run."""
    puzzle_state: dict[str, Any] = {}
    for key, value in vars(game.puzzle).items():
        if key.startswith("_") or key in {"nearby", "devices"} or key in getattr(game.puzzle, "resume_state_fields", ()):
            continue
        try:
            puzzle_state[key] = _safe(value)
        except (TypeError, ValueError):
            continue
    return {
        "version": RESUME_VERSION,
        "bonus_stage": game.bonus_stage,
        "level": game.world.number,
        "difficulty": game.difficulty,
        "coop": game.partner is not None,
        "player": _player_state(game.player),
        "partner": _player_state(game.partner) if game.partner else None,
        "elapsed_seconds": float(game.elapsed_seconds),
        "lives": int(game.lives),
        "score": int(game.score),
        "deaths": int(game.deaths),
        "badges": sorted(game.badges),
        "collected_ids": sorted(game.collected_ids),
        "checkpoint": list(game.checkpoint) if game.checkpoint else None,
        "projectiles": [_safe(asdict(item)) for item in game.projectiles],
        "puzzle_state": puzzle_state,
        **({"companion_state": _safe(_companion_resume_state(game))}
           if _companion_resume_state(game) is not None else {}),
        **({"authored_school_state": _safe(game.puzzle.school_actor.resume_state())}
           if getattr(game.puzzle, "school_actor", None) is not None else {}),
        **({"surface_state": _safe(game.surface_system.resume_state())} if getattr(game, "surface_system", None) is not None else {}),
        **({"breath_state": _safe(game.breath_system.resume_state())} if getattr(game, "breath_system", None) is not None else {}),
        **({"puzzle_resume": _safe(game.puzzle.resume_state())} if callable(getattr(game.puzzle, "resume_state", None)) else {}),
        **({"shade_traces": [
            _safe(shade.resume_state()) for shade in game.shades
        ]} if getattr(game, "shades", None) else {}),
        **({"encounters": _safe({
            "walkers": game.walkers.resume_state(),
            "bosses": game.bosses.resume_state(),
            "boss_started": bool(game.boss_started),
        })} if not game.is_bonus else {}),
        **({"echo_walkers": _safe(game.walkers.resume_state())} if game.is_bonus else {}),
        **({"ecosystem_resume": _safe({
            "version": 1,
            "school": game.puzzle.school_runtime.snapshot(),
            "field_sources": {
                key: bool(game.puzzle.states[key])
                for key in ("shell-plate", "garden-flee-lamp")
            },
            "school_control": {
                "follow_seconds": float(game.puzzle.school_follow_seconds),
                "owner_index": game.puzzle.school_owner_index,
                "plate_seconds": float(game.puzzle.school_plate_seconds),
            },
            "movable_objects": {
                object_id: dict(position)
                for object_id, position in game.puzzle.shell_positions.items()
            },
            **({"predator_prey": game.puzzle.predator_prey_runtime.snapshot_state()}
               if getattr(game.puzzle, "predator_prey_runtime", None) is not None else {}),
        })} if game.world.number == 2 and hasattr(game.puzzle, "school_runtime") else {}),
        **({"echo_encounter": _safe(game.bonus_encounter.resume_state())}
           if game.is_bonus and game.bonus_encounter is not None else {}),
        **({"pressure_state": {
            "player": _pressure_depth_state(game.pressure_depth),
            "partner": _pressure_depth_state(game.pressure_depth_partner),
        }} if getattr(game, "pressure_depth", None) is not None else {}),
    }


def validate_resume(data: Any) -> tuple[bool, str]:
    if not isinstance(data, dict) or data.get("version") != RESUME_VERSION:
        return False, "Unsupported or malformed resume snapshot."
    bonus = data.get("bonus_stage")
    level = data.get("level")
    if bonus is not None:
        if type(bonus) is not int or bonus not in range(1, 9):
            return False, "Invalid bonus stage."
    elif type(level) is not int or level not in range(1, 22):
        return False, "Invalid campaign level."
    if data.get("difficulty") not in ("easy", "hard", "explorer") or type(data.get("coop")) is not bool:
        return False, "Invalid run settings."
    for key in ("player", "partner"):
        player = data.get(key)
        if key == "partner" and player is None:
            continue
        if not isinstance(player, dict) or set(player) != PLAYER_FIELDS:
            return False, "Invalid player snapshot."
        if player.get("character_type") not in CHARACTERS:
            return False, "Invalid player character."
        numeric_fields = ("x", "y", "base_width", "base_height", "vx", "vy", "size_scale", "jump_scale", "current_flow_x", "current_flow_y", "current_surf_multiplier", "animation_time", "invulnerability_seconds")
        boolean_fields = ("grounded", "is_surfing_current", "double_shot", "kelp_anchor_launch_impulse")
        for field in numeric_fields:
            value = player.get(field)
            if type(value) not in (int, float) or not math.isfinite(value):
                return False, "Invalid player coordinates or motion."
        if any(type(player.get(field)) is not bool for field in boolean_fields):
            return False, "Invalid player flags."
        if type(player.get("facing")) is not int or player["facing"] not in (-1, 1):
            return False, "Invalid player facing."
        if type(player.get("protection_hits")) is not int or player["protection_hits"] < 0:
            return False, "Invalid player protection state."
        if player.get("active_power_up") is not None and not isinstance(player.get("active_power_up"), str):
            return False, "Invalid player power-up."
        if player.get("kelp_anchor_id") is not None and not isinstance(player.get("kelp_anchor_id"), str):
            return False, "Invalid player anchor."
        if not isinstance(player.get("animation_state"), str):
            return False, "Invalid player animation state."
    if data["coop"]:
        partner = data.get("partner")
        if not isinstance(partner, dict) or set(partner) != PLAYER_FIELDS:
            return False, "Missing co-op partner snapshot."
    elif data.get("partner") is not None:
        return False, "Unexpected co-op partner."
    for key in ("elapsed_seconds",):
        if type(data.get(key)) not in (int, float) or not math.isfinite(data[key]) or data[key] < 0:
            return False, "Invalid elapsed time."
    for key, maximum in (("lives", 99), ("score", 2_000_000_000), ("deaths", 2_000_000_000)):
        if type(data.get(key)) is not int or not 0 <= data[key] <= maximum:
            return False, "Invalid run counters."
    if not isinstance(data.get("puzzle_state"), dict) or not isinstance(data.get("projectiles"), list):
        return False, "Invalid puzzle or projectile state."
    if "companion_state" in data:
        companion = data["companion_state"]
        expected = _COMPANION_RESUME.get(level)
        if expected is None or not isinstance(companion, dict) or set(companion) != {
            "id", "x", "y", "mode", "task_index", "owner_index", "wait_x", "wait_y"
        } or companion.get("id") != expected[0]:
            return False, "Companion resume state does not match the saved campaign level."
        bounds = {
            10: (280.0, 4550.0, 190.0, 470.0),
            11: (240.0, 4580.0, 180.0, 470.0),
            12: (240.0, 4580.0, 180.0, 470.0),
        }[level]
        numeric = ("x", "y", "wait_x", "wait_y")
        if (any(type(companion.get(key)) not in (int, float)
                or not math.isfinite(companion[key]) for key in numeric)
                or not bounds[0] <= companion["x"] <= bounds[1]
                or not bounds[2] <= companion["y"] <= bounds[3]
                or not bounds[0] <= companion["wait_x"] <= bounds[1]
                or not bounds[2] <= companion["wait_y"] <= bounds[3]
                or companion.get("mode") not in ("follow", "wait", "assist")
                or type(companion.get("task_index")) is not int
                or companion["task_index"] not in (0, 1)
                or type(companion.get("owner_index")) is not int
                or companion["owner_index"] not in (0, 1)
                or (companion["owner_index"] == 1 and not data["coop"])):
            return False, "Invalid campaign companion checkpoint."
        puzzle_state = data["puzzle_state"]
        wait_position = puzzle_state.get("companion_wait_position")
        if (puzzle_state.get("companion_x") != companion["x"]
                or puzzle_state.get("companion_y") != companion["y"]
                or puzzle_state.get("companion_mode") != companion["mode"]
                or puzzle_state.get("companion_task_index") != companion["task_index"]
                or wait_position != [companion["wait_x"], companion["wait_y"]]):
            return False, "Companion resume state conflicts with puzzle state."
        if companion["task_index"] == 1 and puzzle_state.get("states", {}).get(expected[1]) is not True:
            return False, "Companion task progress conflicts with puzzle state."
    if "surface_state" in data:
        if level not in (13, 14, 15) or not isinstance(data["surface_state"], dict):
            return False, "Arctic surface state does not match the saved campaign level."
        from .surface import SurfaceSystem, arctic_surface_profile
        probe = SurfaceSystem(arctic_surface_profile())
        if not probe.validate_resume_state(data["surface_state"], coop=data["coop"]):
            return False, "Invalid Arctic surface resume state."
    if "pressure_state" in data:
        pressure = data["pressure_state"]
        if level != 18 or not isinstance(pressure, dict) or set(pressure) != {"player", "partner"}:
            return False, "Pressure-depth state does not match the saved campaign level."
        from .level_eighteen import PressureDepthSystem
        for key in ("player", "partner"):
            saved = pressure[key]
            if saved is None:
                if key == "player" or data["coop"]:
                    continue
                continue
            probe = PressureDepthSystem()
            try:
                _validate_pressure_depth_state(saved, probe)
            except ValueError:
                return False, "Invalid campaign pressure-depth state."
            if key == "partner" and not data["coop"]:
                return False, "Solo campaign resume contains partner pressure state."
    if "breath_state" in data:
        if level not in (13, 14, 15) or not isinstance(data["breath_state"], dict):
            return False, "Arctic breath state does not match the saved campaign level."
        from .environment import BreathPocket, BreathSystem
        from .surface import arctic_surface_profile
        profile = arctic_surface_profile()
        breath_probe = BreathSystem(
            zone=(0.0, profile.waterline_y, 4_800.0, 840.0 - profile.waterline_y),
            pockets=tuple(BreathPocket(hole_id, x, y, width, height)
                          for hole_id, x, y, width, height in profile.holes),
        )
        if not breath_probe.validate_resume_state(data["breath_state"], coop=data["coop"]):
            return False, "Invalid Arctic breath resume state."
    if "puzzle_resume" in data:
        if not isinstance(data["puzzle_resume"], dict):
            return False, "Invalid specialized puzzle resume state."
        if data.get("level") == 7:
            from .level_seven import LevelSevenPuzzle
            if not LevelSevenPuzzle.validate_resume_state(data["puzzle_resume"]):
                return False, "Invalid Level 7 acoustic-memory resume state."
        elif data.get("level") == 16:
            from .level_sixteen import LevelSixteenPuzzle
            if not LevelSixteenPuzzle.validate_resume_state(data["puzzle_resume"]):
                return False, "Invalid Level 16 pressure-core resume state."
        else:
            return False, "This campaign level does not support specialized puzzle resume state."
    if "ecosystem_resume" in data:
        ecosystem = data["ecosystem_resume"]
        if (data.get("level") != 2 or not isinstance(ecosystem, dict)
                or set(ecosystem) - {
                    "version", "school", "field_sources", "school_control",
                    "movable_objects", "predator_prey"
                }
                or not {
                    "version", "school", "field_sources", "school_control",
                    "movable_objects"
                }.issubset(ecosystem)
                or ecosystem.get("version") != 1):
            return False, "Ecosystem resume state does not match campaign Level 2."
        if (not isinstance(ecosystem["field_sources"], dict)
                or set(ecosystem["field_sources"]) != {"shell-plate", "garden-flee-lamp"}
                or any(type(value) is not bool for value in ecosystem["field_sources"].values())):
            return False, "Invalid ecosystem field controller IDs or states."
        saved_states = data["puzzle_state"].get("states")
        if (not isinstance(saved_states, dict)
                or any(saved_states.get(key) is not value
                       for key, value in ecosystem["field_sources"].items())):
            return False, "Ecosystem field controllers do not match puzzle state."
        control = ecosystem["school_control"]
        if (not isinstance(control, dict)
                or set(control) != {"follow_seconds", "owner_index", "plate_seconds"}
                or type(control["follow_seconds"]) not in (int, float)
                or not math.isfinite(control["follow_seconds"])
                or not 0 <= control["follow_seconds"] <= 8
                or (control["owner_index"] is not None
                    and (type(control["owner_index"]) is not int
                         or control["owner_index"] not in (0, 1)))
                or type(control["plate_seconds"]) not in (int, float)
                or not math.isfinite(control["plate_seconds"])
                or not 0 <= control["plate_seconds"] <= 1e9
                or (control["owner_index"] == 1 and not data["coop"])
                or data["puzzle_state"].get("school_follow_seconds") != control["follow_seconds"]
                or data["puzzle_state"].get("school_owner_index") != control["owner_index"]
                or data["puzzle_state"].get("school_plate_seconds") != control["plate_seconds"]):
            return False, "Invalid ecosystem school control state."
        objects = ecosystem["movable_objects"]
        if not isinstance(objects, dict) or set(objects) != {"garden-shell-weight"}:
            return False, "Invalid ecosystem movable-object IDs."
        shell = objects["garden-shell-weight"]
        if (not isinstance(shell, dict) or set(shell) != {"x", "y"}
                or any(type(shell[key]) not in (int, float) or not math.isfinite(shell[key])
                       for key in ("x", "y"))
                or not 2850 <= shell["x"] <= 3090 or not 400 <= shell["y"] <= 455):
            return False, "Invalid ecosystem movable-object position."
        saved_positions = data["puzzle_state"].get("shell_positions")
        if (not isinstance(saved_positions, dict)
                or set(saved_positions) != {"garden-shell-weight"}
                or saved_positions["garden-shell-weight"] != shell):
            return False, "Ecosystem movable-object state does not match puzzle state."
        from .puzzle import LevelTwoPuzzle
        school_probe = LevelTwoPuzzle().school_runtime
        try:
            school_probe.restore(ecosystem["school"])
        except (TypeError, ValueError, KeyError):
            return False, "Invalid ecosystem school resume state."
        if "predator_prey" in ecosystem:
            predator_state = ecosystem["predator_prey"]
            if (not isinstance(predator_state, dict)
                    or set(predator_state) != {
                        "schema_version", "roster", "assignments", "hunt_states",
                        "processed_event_ids", "tick_id"
                    }
                    or predator_state.get("schema_version") != 1
                    or not isinstance(predator_state.get("roster"), list)
                    or not isinstance(predator_state.get("assignments"), list)
                    or not isinstance(predator_state.get("hunt_states"), dict)
                    or not isinstance(predator_state.get("processed_event_ids"), list)
                    or type(predator_state.get("tick_id")) is not int
                    or predator_state["tick_id"] < 0):
                return False, "Invalid predator-prey resume checkpoint."
            # Validate the complete nested checkpoint against the authored
            # Level 2 runtime before restore_game mutates any live game state.
            # The shallow shape checks above are not enough: actor ownership,
            # relationship IDs and hunt-ledger entries are cross-referenced.
            from .game import Game
            predator_probe = Game(level_number=2).puzzle.predator_prey_runtime
            if predator_probe is None:
                return False, "Level 2 has no predator-prey runtime for this checkpoint."
            try:
                predator_probe.restore_state(predator_state)
            except (TypeError, ValueError, KeyError):
                return False, "Invalid predator-prey resume checkpoint.";
    if "shade_traces" in data:
        if data.get("level") != 19 or not isinstance(data["shade_traces"], list) or len(data["shade_traces"]) != 2:
            return False, "Norn's Shade traces do not match the saved campaign level."
        if not data["coop"] and data["shade_traces"][1] is not None:
            return False, "A solo run cannot contain a Player 2 shade trace."
        from .level_nineteen import NornsShadeSystem
        for trace in data["shade_traces"]:
            if trace is not None and not NornsShadeSystem.validate_resume_state(trace):
                return False, "Invalid Norn's Shade trace."
    if "echo_encounter" in data:
        if bonus is None:
            return False, "An Echo guardian snapshot cannot be attached to a campaign level."
        from .bonus_runtime import EchoEncounter
        if not EchoEncounter.validate_stage_snapshot(bonus, data["difficulty"], data["echo_encounter"]):
            return False, "Invalid Echo guardian resume state."
    if "authored_school_state" in data:
        from .school_runtime import AuthoredSchoolRuntime
        school_probe = (
            AuthoredSchoolRuntime.for_echo_stage(bonus)
            if bonus is not None else AuthoredSchoolRuntime.for_campaign_level(level)
        )
        if school_probe is None or not school_probe.validate_resume_state(data["authored_school_state"]):
            return False, "Invalid authored school resume state."
    if "echo_walkers" in data:
        if bonus is None:
            return False, "Echo enemy snapshots cannot be attached to a campaign level."
        from .enemies import WalkerSystem
        from .bonus_runtime import create_echo_world
        source_level = replace(create_echo_world(bonus), number=min(bonus, 7) * 3)
        walker_probe = WalkerSystem.__new__(WalkerSystem)
        walker_probe.level = source_level
        walker_probe.difficulty = data["difficulty"]
        if not walker_probe.validate_resume_state(data["echo_walkers"]):
            return False, "Invalid Echo regular-enemy resume state."
    if "encounters" in data:
        if bonus is not None:
            return False, "Campaign encounter snapshots cannot be attached to an Echo stage."
        encounters = data["encounters"]
        if (not isinstance(encounters, dict) or set(encounters) != {"walkers", "bosses", "boss_started"}
                or type(encounters["boss_started"]) is not bool):
            return False, "Invalid enemy or boss resume state."
        from .enemies import WalkerSystem
        from .bosses import BossSystem
        # Validate against a fresh system for the exact saved stage/difficulty;
        # constructors are deterministic and validation does not touch the live game.
        from .world import create_campaign_level
        campaign_level = create_campaign_level(level)
        walker_probe = WalkerSystem.__new__(WalkerSystem)
        walker_probe.level = campaign_level
        walker_probe.difficulty = data["difficulty"]
        boss_probe = BossSystem()
        if not walker_probe.validate_resume_state(encounters["walkers"]):
            return False, "Invalid regular-enemy resume state."
        saved_boss = encounters["bosses"].get("boss") if isinstance(encounters["bosses"], dict) else None
        if isinstance(saved_boss, dict) and saved_boss.get("id") != campaign_level.boss_id:
            return False, "Guardian resume state does not match the saved campaign level."
        if not boss_probe.validate_resume_state(encounters["bosses"]):
            return False, "Invalid guardian resume state."
        if saved_boss is not None and not encounters["boss_started"]:
            return False, "Guardian resume state does not match the saved campaign level."
        if encounters["boss_started"] and campaign_level.boss_id is None:
            return False, "A guardian cannot be active on a level without one."
    if (not isinstance(data.get("badges"), list) or any(type(v) is not int or not 1 <= v <= 21 for v in data["badges"])
            or not isinstance(data.get("collected_ids"), list) or any(not isinstance(v, str) or len(v) > 128 for v in data["collected_ids"])):
        return False, "Invalid collectible or badge state."
    checkpoint = data.get("checkpoint")
    if checkpoint is not None and (not isinstance(checkpoint, list) or len(checkpoint) != 2
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in checkpoint)):
        return False, "Invalid checkpoint."
    for projectile in data["projectiles"]:
        if not isinstance(projectile, dict) or set(projectile) != {"x", "y", "vx", "vy", "radius", "alive", "damage"}:
            return False, "Invalid projectile snapshot."
        if any(type(projectile[k]) not in (int, float) or not math.isfinite(projectile[k]) for k in ("x", "y", "vx", "vy", "radius")):
            return False, "Invalid projectile motion."
        if type(projectile["alive"]) is not bool or type(projectile["damage"]) is not int:
            return False, "Invalid projectile flags."
    try:
        _safe(data)
    except (TypeError, ValueError):
        return False, "Snapshot contains unsupported values."
    return True, ""


def _compatible(current: Any, saved: Any, depth: int = 0) -> bool:
    if depth > 12:
        return False
    # JSON round-trips preserve numbers but not necessarily whether an
    # authored coordinate was written as an int or a float. Accept either
    # finite numeric representation for numeric state fields.
    if type(current) in (int, float) and type(saved) in (int, float):
        return math.isfinite(saved) if type(saved) is float else True
    if type(current) is not type(saved):
        return False
    if isinstance(current, dict):
        return current.keys() == saved.keys() and all(_compatible(current[k], saved[k], depth + 1) for k in current)
    if isinstance(current, list):
        return len(current) == len(saved) and all(_compatible(a, b, depth + 1) for a, b in zip(current, saved))
    if type(current) is float:
        return math.isfinite(saved)
    if type(current) in (bool, int, str) or current is None:
        return True
    return False


def restore_game(game: Any, data: dict[str, Any]) -> None:
    valid, reason = validate_resume(data)
    if not valid:
        raise ValueError(reason)
    for player, saved in ((game.player, data["player"]), (game.partner, data["partner"])):
        if player is None or saved is None:
            continue
        for key, value in saved.items():
            setattr(player, key, value)
    game.elapsed_seconds = float(data["elapsed_seconds"])
    game.lives, game.score, game.deaths = data["lives"], data["score"], data["deaths"]
    game.badges = set(data["badges"])
    game.collected_ids = set(data["collected_ids"])
    checkpoint = data.get("checkpoint")
    if checkpoint is not None and len(checkpoint) == 2 and all(type(v) in (int, float) and math.isfinite(v) for v in checkpoint):
        game.checkpoint = (float(checkpoint[0]), float(checkpoint[1]))
    game.projectiles = [Projectile(**item) for item in data["projectiles"]]
    if "pressure_state" in data:
        from .resume_data import _validate_pressure_depth_state
        for key, system in (("player", getattr(game, "pressure_depth", None)),
                            ("partner", getattr(game, "pressure_depth_partner", None))):
            saved = data["pressure_state"][key]
            if saved is not None:
                _validate_pressure_depth_state(saved, system)
                system.exposure = float(saved["exposure"])
                system.grace_remaining = float(saved["grace_remaining"])
                system.damage_cooldown = float(saved["damage_cooldown"])
                system.warning = saved["warning"]
    if "breath_state" in data:
        if game.breath_system is None:
            raise ValueError("This level cannot restore Arctic breath state.")
        game.breath_system.restore_resume_state(data["breath_state"], coop=game.partner is not None)
    if "surface_state" in data:
        if game.surface_system is None:
            raise ValueError("This level cannot restore Arctic surface state.")
        game.surface_system.restore_resume_state(data["surface_state"])
    for key, value in data["puzzle_state"].items():
        if key not in vars(game.puzzle) or key.startswith("_") or key in {"nearby", "devices"}:
            continue
        current = vars(game.puzzle)[key]
        if _compatible(current, value):
            setattr(game.puzzle, key, value)
    if "authored_school_state" in data:
        school = getattr(game.puzzle, "school_actor", None)
        if school is None:
            raise ValueError("This level has no authored school actor to restore.")
        school.restore_resume_state(data["authored_school_state"])
    if "companion_state" in data:
        companion = data["companion_state"]
        game.puzzle.companion_x = float(companion["x"])
        game.puzzle.companion_y = float(companion["y"])
        game.puzzle.companion_mode = companion["mode"]
        game.puzzle.companion_task_index = companion["task_index"]
        game.puzzle.companion_wait_position = (
            float(companion["wait_x"]), float(companion["wait_y"])
        )
        game.puzzle.companion_owner = (
            game.partner if companion["owner_index"] == 1 else game.player
        )
        if hasattr(game.puzzle, "companion_task_complete"):
            game.puzzle.companion_task_complete = companion["task_index"] == 1
    if "ecosystem_resume" in data:
        predator_state = data["ecosystem_resume"].get("predator_prey")
        if predator_state is not None:
            runtime = getattr(game.puzzle, "predator_prey_runtime", None)
            if runtime is None:
                raise ValueError("This level has no authored predator-prey runtime to restore.")
            runtime.restore_state(predator_state)
        # Field acceleration is intentionally transient: the evaluator
        # recomputes it from restored controllers and geometry on the next step.
        game.puzzle.school_runtime.restore(data["ecosystem_resume"]["school"])
        control = data["ecosystem_resume"]["school_control"]
        game.puzzle.school_follow_seconds = float(control["follow_seconds"])
        game.puzzle.school_owner_index = control["owner_index"]
        game.puzzle.school_plate_seconds = float(control["plate_seconds"])
        game.puzzle.shell_objects.positions = game.puzzle.shell_positions
    if "encounters" in data:
        game.walkers.restore_resume_state(data["encounters"]["walkers"])
        game.bosses.restore_resume_state(data["encounters"]["bosses"])
        game.boss_started = data["encounters"]["boss_started"]
    if game.is_bonus:
        if "echo_walkers" in data:
            game.walkers.restore_resume_state(data["echo_walkers"])
        if "echo_encounter" in data:
            if game.bonus_encounter is None:
                if game.boss_arena is None:
                    raise ValueError("This Echo stage has no guardian arena to restore.")
                from .bonus_runtime import EchoEncounter
                game.bonus_encounter = EchoEncounter(game.bonus_stage, game.boss_arena, game.difficulty)
            game.bonus_encounter.restore_resume_state(data["echo_encounter"])
            game.boss_started = True
        else:
            game.bonus_encounter = None
            game.boss_started = False
    if "puzzle_resume" in data:
        restore_puzzle = getattr(game.puzzle, "restore_resume_state", None)
        if not callable(restore_puzzle):
            raise ValueError("This level cannot restore its specialized puzzle state.")
        restore_puzzle(data["puzzle_resume"])
    if "shade_traces" in data:
        for index, trace in enumerate(data["shade_traces"]):
            if trace is not None:
                game.shades[index].restore_resume_state(trace)
                game.shades[index].start_playback()
        game.puzzle.update_shade_occupancy([
            shade.actor for shade in game.shades if shade.actor is not None
        ])
    reset_occupancy = getattr(game.puzzle, "reset_transient_occupancy", None)
    if callable(reset_occupancy):
        reset_occupancy()
    if game.world.number == 19:
        # Beam segments and their platform occluders are derived world geometry.
        # Rebuild them from the restored gate orientation and current platform set.
        game.puzzle.update(0.0)
    game._sync_puzzle_geometry()
    game.camera.follow(
        game.player, game.partner,
        look_ahead_y=game.surface_system.camera_lookahead() if game.surface_system else 0.0,
    )




CUSTOM_RESUME_VERSION = 1
CUSTOM_BROWSER_RESUME_PREFIX = "orca-adventure:pygame:custom-resume:v1:"


def snapshot_custom_game(game: Any, level_id: str) -> dict[str, Any]:
    """Build an isolated checkpoint for one exact custom-level document."""
    if not getattr(game, "is_custom", False):
        raise ValueError("Custom resume snapshots require a custom-level game.")
    if not isinstance(level_id, str) or len(level_id) != 64 or any(
        char not in "0123456789abcdef" for char in level_id
    ):
        raise ValueError("Custom resume requires a SHA-256 level identity.")
    puzzle_state = {}
    for key, value in vars(game.puzzle).items():
        if key.startswith("_") or key in {"nearby", "devices"} or key in getattr(
            game.puzzle, "resume_state_fields", ()
        ):
            continue
        try:
            puzzle_state[key] = _safe(value)
        except (TypeError, ValueError):
            continue
    shade_state = {}
    if game.shades:
        allowed_device_ids = game.shades[0].allowed_device_ids
        if any(shade.allowed_device_ids != allowed_device_ids for shade in game.shades[1:]):
            raise ValueError("Custom shade slots must share one authored interaction allowlist.")
        shade_state = {
            "shade_allowed_device_ids": sorted(allowed_device_ids),
            "shade_traces": [shade.resume_state() for shade in game.shades],
        }
    return _safe({
        "kind": "custom-level",
        "version": CUSTOM_RESUME_VERSION,
        "level_id": level_id,
        "difficulty": game.difficulty,
        "coop": game.partner is not None,
        "player": _player_state(game.player),
        "partner": _player_state(game.partner) if game.partner else None,
        "elapsed_seconds": float(game.elapsed_seconds),
        "lives": int(game.lives),
        "score": int(game.score),
        "deaths": int(game.deaths),
        "collected_ids": sorted(game.collected_ids),
        "checkpoint": list(game.checkpoint) if game.checkpoint else None,
        "projectiles": [_safe(asdict(item)) for item in game.projectiles],
        "puzzle_state": puzzle_state,
        **shade_state,
        "water_volumes": [{
            "id": str(volume["id"]),
            "surface_y": float(volume.get("surface_y", float(volume["y"]) + float(volume["h"]))),
        } for volume in game.custom_water_volumes],
        "pressure_depth": {
            "player": _pressure_depth_state(game.pressure_depth),
            "partner": _pressure_depth_state(game.pressure_depth_partner),
        } if game.pressure_depth is not None or game.pressure_depth_partner is not None else None,
        "pressure_networks": [{
            "emitter_id": str(network.emitter.id),
            "device_id": device_id,
            "cooldown": float(cooldown),
            "active": bool(game.custom_pressure_network_active.get(device_id, False))
                if device_id is not None else False,
            "warning_seconds": float(game.custom_pressure_network_warnings.get(device_id, 0.0))
                if device_id is not None else 0.0,
        } for device_id, network, cooldown in game.custom_pressure_networks],
        "ecosystem_state": game.snapshot_custom_ecosystem_state(),
    })



def _pressure_depth_state(system: Any) -> dict[str, Any] | None:
    if system is None:
        return None
    return {
        "exposure": float(system.exposure),
        "grace_remaining": float(system.grace_remaining),
        "damage_cooldown": float(system.damage_cooldown),
        "warning": bool(system.warning),
    }


def _validate_pressure_depth_state(saved: Any, system: Any) -> None:
    if saved is None:
        if system is not None:
            raise ValueError("Custom pressure-depth state is missing a diver.")
        return
    if system is None:
        raise ValueError("Custom pressure-depth state does not match this level.")
    if (not isinstance(saved, dict)
            or set(saved) != {"exposure", "grace_remaining", "damage_cooldown", "warning"}
            or any(type(saved[key]) not in (int, float) or not math.isfinite(saved[key])
                   for key in ("exposure", "grace_remaining", "damage_cooldown"))
            or type(saved["warning"]) is not bool):
        raise ValueError("Invalid custom pressure-depth state.")
    if not 0 <= saved["exposure"] <= float(system.max_exposure):
        raise ValueError("Custom pressure exposure exceeds its authored limit.")
    if not 0 <= saved["grace_remaining"] <= float(system.grace_seconds):
        raise ValueError("Custom pressure grace exceeds its authored limit.")
    if not 0 <= saved["damage_cooldown"] <= float(system.damage_interval_seconds):
        raise ValueError("Custom pressure damage cooldown exceeds its authored limit.")
    if saved["warning"] != (saved["exposure"] >= float(system.warning_at)):
        raise ValueError("Custom pressure warning does not match its exposure.")

def validate_custom_resume(data: Any, level_id: str) -> tuple[bool, str]:
    if (not isinstance(data, dict) or data.get("kind") != "custom-level"
            or type(data.get("version")) is not int
            or data.get("version") != CUSTOM_RESUME_VERSION
            or data.get("level_id") != level_id):
        return False, "Custom resume snapshot does not match this level."
    if not isinstance(data.get("puzzle_state"), dict) or not isinstance(
        data.get("ecosystem_state"), dict
    ):
        return False, "Invalid custom puzzle or ecosystem state."
    shade_fields = {"shade_allowed_device_ids", "shade_traces"}
    if shade_fields.intersection(data) and not shade_fields.issubset(data):
        return False, "Custom shade resume state is incomplete."
    if shade_fields.issubset(data):
        allowed_ids = data["shade_allowed_device_ids"]
        traces = data["shade_traces"]
        expected_count = 2 if data.get("coop") is True else 1
        if (not isinstance(allowed_ids, list) or len(allowed_ids) > 1024
                or any(not isinstance(item, str) or not item.strip() or len(item) > 128
                       for item in allowed_ids)
                or len(set(allowed_ids)) != len(allowed_ids)
                or not isinstance(traces, list) or len(traces) != expected_count):
            return False, "Invalid custom shade resume configuration."
        from .level_nineteen import NornsShadeSystem
        for trace in traces:
            if trace is not None and not NornsShadeSystem.validate_resume_state(
                trace, tuple(allowed_ids),
            ):
                return False, "Invalid custom shade trace."
    if "water_volumes" in data:
        volumes = data["water_volumes"]
        if not isinstance(volumes, list) or len(volumes) > 64:
            return False, "Invalid custom water-volume state."
        volume_ids = set()
        for volume in volumes:
            if (not isinstance(volume, dict) or set(volume) != {"id", "surface_y"}
                    or not isinstance(volume["id"], str) or not volume["id"]
                    or len(volume["id"]) > 128 or volume["id"] in volume_ids
                    or type(volume["surface_y"]) not in (int, float)
                    or not math.isfinite(volume["surface_y"])):
                return False, "Invalid custom water-volume state."
            volume_ids.add(volume["id"])
    if "pressure_depth" in data and data["pressure_depth"] is not None:
        pressure_depth = data["pressure_depth"]
        if not isinstance(pressure_depth, dict) or set(pressure_depth) != {"player", "partner"}:
            return False, "Invalid custom pressure-depth state."
        for diver in ("player", "partner"):
            saved = pressure_depth[diver]
            if saved is not None and (
                not isinstance(saved, dict)
                or set(saved) != {"exposure", "grace_remaining", "damage_cooldown", "warning"}
                or any(type(saved[key]) not in (int, float) or not math.isfinite(saved[key])
                       for key in ("exposure", "grace_remaining", "damage_cooldown"))
                or type(saved["warning"]) is not bool
                or min(saved["exposure"], saved["grace_remaining"], saved["damage_cooldown"]) < 0
            ):
                return False, "Invalid custom pressure-depth state."
    if "pressure_networks" in data:
        networks = data["pressure_networks"]
        if not isinstance(networks, list) or len(networks) > 64:
            return False, "Invalid custom pressure-network state."
        emitter_ids = set()
        for network in networks:
            if (not isinstance(network, dict)
                    or set(network) != {"emitter_id", "device_id", "cooldown", "active", "warning_seconds"}
                    or not isinstance(network["emitter_id"], str) or not network["emitter_id"]
                    or len(network["emitter_id"]) > 128 or network["emitter_id"] in emitter_ids
                    or (network["device_id"] is not None and
                        (not isinstance(network["device_id"], str) or not network["device_id"]))
                    or type(network["cooldown"]) not in (int, float)
                    or not math.isfinite(network["cooldown"]) or network["cooldown"] < 0
                    or type(network["active"]) is not bool
                    or type(network["warning_seconds"]) not in (int, float)
                    or not math.isfinite(network["warning_seconds"])
                    or not 0 <= network["warning_seconds"] <= 3600):
                return False, "Invalid custom pressure-network state."
            emitter_ids.add(network["emitter_id"])
    # Reuse the full player, motion, counter and projectile validation contract
    # without admitting a custom run into the campaign resume schema.
    campaign_shape = {
        "version": RESUME_VERSION, "bonus_stage": None, "level": 1,
        "difficulty": data.get("difficulty"), "coop": data.get("coop"),
        "player": data.get("player"), "partner": data.get("partner"),
        "elapsed_seconds": data.get("elapsed_seconds"), "lives": data.get("lives"),
        "score": data.get("score"), "deaths": data.get("deaths"),
        "badges": [], "collected_ids": data.get("collected_ids"),
        "checkpoint": data.get("checkpoint"), "projectiles": data.get("projectiles"),
        "puzzle_state": data.get("puzzle_state"),
    }
    valid, reason = validate_resume(campaign_shape)
    if not valid:
        return False, "Invalid custom resume snapshot: " + reason
    try:
        _safe(data)
    except (TypeError, ValueError):
        return False, "Custom resume snapshot contains unsupported values."
    return True, ""


def restore_custom_game(game: Any, data: dict[str, Any], level_id: str) -> None:
    valid, reason = validate_custom_resume(data, level_id)
    if not valid:
        raise ValueError(reason)
    if not getattr(game, "is_custom", False):
        raise ValueError("Custom resume snapshots cannot be restored into campaign games.")
    # Validate the nested ecosystem checkpoint against a fresh runtime before
    # mutating the live game, preserving all-or-nothing restore semantics.
    from .game import Game
    probe = Game(
        custom_level=game.world, custom_objective=game.custom_objective,
        difficulty=game.difficulty, coop=game.partner is not None,
    )
    probe.restore_custom_ecosystem_state(data["ecosystem_state"])
    if "shade_traces" in data:
        saved_allowlist = frozenset(data["shade_allowed_device_ids"])
        for runtime in (probe, game):
            if len(runtime.shades) != len(data["shade_traces"]):
                raise ValueError("Custom shade slots do not match this level and co-op mode.")
            for shade, trace in zip(runtime.shades, data["shade_traces"]):
                if shade.allowed_device_ids != saved_allowlist:
                    raise ValueError("Custom shade interaction allowlist does not match this level.")
                if trace is not None and not shade.validate_resume_state(
                    trace, shade.allowed_device_ids,
                ):
                    raise ValueError("Custom shade trace does not match its authored interaction allowlist.")
    saved_water_volumes = data.get("water_volumes")
    if saved_water_volumes is not None:
        current_volumes = {str(item["id"]): item for item in game.custom_water_volumes}
        if len(saved_water_volumes) != len(current_volumes) or {
            item["id"] for item in saved_water_volumes
        } != set(current_volumes):
            raise ValueError("Custom water-volume state does not match this level.")
        for item in saved_water_volumes:
            current = current_volumes[item["id"]]
            lower = float(current["y"])
            upper = lower + float(current["h"])
            surface = float(item["surface_y"])
            if not lower <= surface <= upper:
                raise ValueError("Custom waterline is outside its authored basin.")
    saved_pressure_depth = data.get("pressure_depth")
    if "pressure_depth" in data:
        if saved_pressure_depth is None:
            if game.pressure_depth is not None or game.pressure_depth_partner is not None:
                raise ValueError("Custom pressure-depth state does not match this level.")
        else:
            _validate_pressure_depth_state(saved_pressure_depth["player"], game.pressure_depth)
            _validate_pressure_depth_state(saved_pressure_depth["partner"], game.pressure_depth_partner)
    saved_pressure_networks = data.get("pressure_networks")
    if saved_pressure_networks is not None:
        current_networks = {
            str(network.emitter.id): (device_id, network, cooldown)
            for device_id, network, cooldown in game.custom_pressure_networks
        }
        if len(current_networks) != len(game.custom_pressure_networks) or {
            item["emitter_id"] for item in saved_pressure_networks
        } != set(current_networks) or len(saved_pressure_networks) != len(current_networks):
            raise ValueError("Custom pressure-network state does not match this level.")
        for item in saved_pressure_networks:
            device_id, network, _ = current_networks[item["emitter_id"]]
            if item["device_id"] != device_id:
                raise ValueError("Custom pressure-network controller does not match this level.")
            if item["cooldown"] > float(network.emitter.cooldown) + 1e-9:
                raise ValueError("Custom pressure-network cooldown exceeds its authored limit.")
            if item["warning_seconds"] > 0.35 + 1e-9:
                raise ValueError("Custom pressure-network warning exceeds its authored limit.")
    for player, saved in ((game.player, data["player"]), (game.partner, data["partner"])):
        if player is None or saved is None:
            continue
        for key, value in saved.items():
            setattr(player, key, value)
    game.elapsed_seconds = float(data["elapsed_seconds"])
    game.lives, game.score, game.deaths = data["lives"], data["score"], data["deaths"]
    game.collected_ids = set(data["collected_ids"])
    checkpoint = data.get("checkpoint")
    game.checkpoint = tuple(float(value) for value in checkpoint) if checkpoint else None
    game.projectiles = [Projectile(**item) for item in data["projectiles"]]
    for key, value in data["puzzle_state"].items():
        if key not in vars(game.puzzle) or key.startswith("_") or key in {"nearby", "devices"}:
            continue
        current = vars(game.puzzle)[key]
        if _compatible(current, value):
            setattr(game.puzzle, key, value)
    game.restore_custom_ecosystem_state(data["ecosystem_state"])
    if saved_pressure_depth is not None:
        for system, saved in (
            (game.pressure_depth, saved_pressure_depth["player"]),
            (game.pressure_depth_partner, saved_pressure_depth["partner"]),
        ):
            if system is not None and saved is not None:
                system.exposure = float(saved["exposure"])
                system.grace_remaining = float(saved["grace_remaining"])
                system.damage_cooldown = float(saved["damage_cooldown"])
                system.warning = bool(saved["warning"])
                system.dome_id = None
    if saved_water_volumes is not None:
        current_volumes = {str(item["id"]): item for item in game.custom_water_volumes}
        for item in saved_water_volumes:
            current_volumes[item["id"]]["surface_y"] = float(item["surface_y"])
    if saved_pressure_networks is not None:
        current_networks = {
            str(network.emitter.id): (device_id, network, index)
            for index, (device_id, network, _) in enumerate(game.custom_pressure_networks)
        }
        updated = list(game.custom_pressure_networks)
        for item in saved_pressure_networks:
            device_id, network, index = current_networks[item["emitter_id"]]
            updated[index] = (device_id, network, float(item["cooldown"]))
            if device_id is not None:
                if item["active"]:
                    game.custom_pressure_network_active[device_id] = True
                else:
                    game.custom_pressure_network_active.pop(device_id, None)
                if item["warning_seconds"] > 0.0:
                    game.custom_pressure_network_warnings[device_id] = float(item["warning_seconds"])
                else:
                    game.custom_pressure_network_warnings.pop(device_id, None)
        game.custom_pressure_networks = updated
    reset_occupancy = getattr(game.puzzle, "reset_transient_occupancy", None)
    if callable(reset_occupancy):
        reset_occupancy()
    if "shade_traces" in data:
        for shade, trace in zip(game.shades, data["shade_traces"]):
            if trace is not None:
                shade.restore_resume_state(trace)
                shade.start_playback()
        game.puzzle.update_shade_occupancy([
            shade.actor for shade in game.shades if shade.actor is not None
        ])
    game._sync_puzzle_geometry()
    game.camera.follow(game.player, game.partner)


class CustomResumeDataStore:
    """Atomic per-document checkpoint store, separate from campaign resume data."""
    def __init__(self, path: str | Path, level_id: str, *, browser_storage=None) -> None:
        self.path = Path(path)
        self.level_id = level_id
        self._storage = browser_storage
        self._browser = browser_storage is not None or sys.platform == "emscripten"
        self.enabled = True
        self.last_error: str | None = None
        self._last = None

    def _local_storage(self):
        if self._storage is not None:
            return self._storage
        from platform import window
        return window.localStorage

    def load(self) -> dict[str, Any] | None:
        try:
            if self._browser:
                raw = self._local_storage().getItem(CUSTOM_BROWSER_RESUME_PREFIX + self.level_id)
                if raw is None:
                    return None
            else:
                if not self.path.exists():
                    return None
                raw = self.path.read_text(encoding="utf-8")
            if len(raw.encode("utf-8")) > 1_000_000:
                raise ValueError("Custom resume file exceeds 1 MB.")
            data = json.loads(raw)
            valid, reason = validate_custom_resume(data, self.level_id)
            if not valid:
                raise ValueError(reason)
            self._last = json.dumps(data, sort_keys=True, separators=(",", ":"))
            self.last_error = None
            return data
        except Exception as error:
            self.last_error = str(error)
            return None

    def save_if_changed(self, data: dict[str, Any]) -> bool:
        if not self.enabled:
            return False
        valid, reason = validate_custom_resume(data, self.level_id)
        if not valid:
            self.last_error = reason
            return False
        serialized = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if len(serialized.encode("utf-8")) > 1_000_000:
            self.last_error = "Custom resume file exceeds 1 MB."
            return False
        canonical = json.dumps(data, sort_keys=True, separators=(",", ":"))
        if canonical == self._last:
            return False
        try:
            if self._browser:
                self._local_storage().setItem(
                    CUSTOM_BROWSER_RESUME_PREFIX + self.level_id, serialized
                )
            else:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                fd, temporary = tempfile.mkstemp(
                    prefix=self.path.name + ".", suffix=".tmp", dir=self.path.parent
                )
                try:
                    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                        stream.write(serialized)
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(temporary, self.path)
                except Exception:
                    try:
                        os.unlink(temporary)
                    except OSError:
                        pass
                    raise
        except Exception as error:
            self.last_error = str(error)
            return False
        self._last = canonical
        self.last_error = None
        return True

    def clear(self) -> None:
        if not self.enabled:
            return
        try:
            if self._browser:
                self._local_storage().removeItem(
                    CUSTOM_BROWSER_RESUME_PREFIX + self.level_id
                )
            else:
                self.path.unlink(missing_ok=True)
            self._last = None
            self.last_error = None
        except Exception as error:
            self.last_error = str(error)


class ResumeDataStore:
    """Atomic sidecar store for an in-progress run."""
    def __init__(self, path: str | Path | None = None, *, browser_storage=None) -> None:
        self._storage = browser_storage
        self._browser = browser_storage is not None or (sys.platform == "emscripten" and path is None)
        if path is not None:
            self.path = Path(path)
        elif self._browser:
            self.path = Path("resume.json")
        else:
            self.path = default_save_path().with_name("resume.json")
        self.enabled = True
        self.last_error: str | None = None
        self._last = None

    def _local_storage(self):
        if self._storage is not None:
            return self._storage
        from platform import window
        return window.localStorage

    def load(self) -> dict[str, Any] | None:
        try:
            if self._browser:
                raw = self._local_storage().getItem(BROWSER_RESUME_KEY)
                if raw is None:
                    return None
            else:
                if not self.path.exists():
                    return None
                raw = self.path.read_text(encoding="utf-8")
            if len(raw.encode("utf-8")) > 1_000_000:
                raise ValueError("Resume file exceeds 1 MB.")
            data = json.loads(raw)
            valid, reason = validate_resume(data)
            if not valid:
                raise ValueError(reason)
            self._last = json.dumps(data, sort_keys=True, separators=(",", ":"))
            self.last_error = None
            return data
        except Exception as error:
            self.last_error = str(error)
            return None

    def save_if_changed(self, data: dict[str, Any]) -> bool:
        if not self.enabled:
            return False
        valid, reason = validate_resume(data)
        if not valid:
            self.last_error = reason
            return False
        serialized = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        if len(serialized.encode("utf-8")) > 1_000_000:
            self.last_error = "Resume file exceeds 1 MB."
            return False
        canonical = json.dumps(data, sort_keys=True, separators=(",", ":"))
        if canonical == self._last:
            return False
        try:
            if self._browser:
                self._local_storage().setItem(BROWSER_RESUME_KEY, serialized)
            else:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                fd, temporary = tempfile.mkstemp(prefix=self.path.name + ".", suffix=".tmp", dir=self.path.parent)
                try:
                    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                        stream.write(serialized)
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(temporary, self.path)
                except Exception:
                    try:
                        os.unlink(temporary)
                    except OSError:
                        pass
                    raise
        except Exception as error:
            self.last_error = str(error)
            return False
        self._last = canonical
        self.last_error = None
        return True

    def clear(self) -> None:
        if not self.enabled:
            return
        try:
            if self._browser:
                self._local_storage().removeItem(BROWSER_RESUME_KEY)
            else:
                self.path.unlink(missing_ok=True)
            self._last = None
            self.last_error = None
        except Exception as error:
            self.last_error = str(error)

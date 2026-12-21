from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from orca_game.enemies import WalkerSystem
from orca_game.game import Game
from orca_game.models import Player
from orca_game.world import create_campaign_level
from orca_game.custom_puzzle import CustomLevelPuzzle
from orca_game.save_data import default_save
from orca_game.editor.app import Editor
from orca_game.custom_level import (
    CAMPAIGN_MECHANIC_COVERAGE,
    CAMPAIGN_MECHANIC_SNAPSHOT_ONLY,
    LevelFileError,
    dumps_level,
    load_level,
    normalize_document,
    from_campaign_level,
    loads_level,
    to_campaign_level,
    validate_level,
)


def sample_level() -> dict:
    return {
        "format": "orca-level",
        "version": 1,
        "name": "Test Reef",
        "realm": "coral-coast",
        "width": 4800,
        "height": 840,
        "start": {"x": 80, "y": 432},
        "exit": {"x": 4690, "y": 390, "w": 70, "h": 90},
        "background": {"top": "#0b7189", "bottom": "#43c6ac"},
        "theme": {
            "terrain": "#a94f54", "trim": "#ffb36b", "accent": "#ff6f91",
            "detail": "#ffe0a8", "style": "coral",
        },
        "objective": {"type": "reach_exit"},
        "boss": None,
        "platforms": [
            {"id": "start-floor", "x": 0, "y": 480, "w": 760, "h": 80,
             "one_way": False, "angle": 0.0},
            {"id": "exit-floor", "x": 4500, "y": 480, "w": 300, "h": 80,
             "one_way": False, "angle": 0.0},
        ],
        "hazards": [{"id": "h1", "kind": "spikes", "x": 600, "y": 458, "w": 60, "h": 22}],
        "decorations": [{"kind": "coral", "x": 350, "y": 470, "scale": 1.2}],
        "enemies": [{"id": "e1", "type": "lionfish", "x": 300, "y": 360, "platform": "start-floor"}],
        "collectibles": [{"id": "c1", "kind": "powerup", "power_up": "sea-berry", "x": 520, "y": 350}],
    }


def test_json_round_trip_preserves_unknown_top_level_keys() -> None:
    data = sample_level()
    data["future_extension"] = {"enabled": True, "values": [1, 2, 3]}
    loaded = loads_level(dumps_level(data))
    assert loaded == data


def test_loader_converts_platform_references_and_explicit_enemy_type() -> None:
    level = to_campaign_level(sample_level())
    assert level.number == 0
    assert level.platforms[0].id == "start-floor"
    assert level.enemy_spawn_points[0].platform_index == 0
    assert level.enemy_spawn_points[0].enemy_type == "lionfish"
    assert level.exit_bounds == (4690.0, 390.0, 70.0, 90.0)


def test_validation_reports_missing_enemy_platform() -> None:
    data = sample_level()
    data["enemies"][0]["platform"] = "deleted-floor"
    assert any("references missing platform" in issue.message
               for issue in validate_level(data))


def test_validation_rejects_missing_device_state_machine_effect_targets() -> None:
    data = sample_level()
    data["puzzle_devices"] = [
        {"id": "source-valve", "label": "Source valve", "x": 200, "y": 250,
         "initial_state": False},
    ]
    data["objective"] = {
        "type": "reach_exit",
        "campaign_runtime": {
            "kind": "custom_campaign",
            "device_state_machines": [{
                "id": "valve-route",
                "mode": "ordered",
                "steps": [{
                    "device_id": "source-valve",
                    "state": True,
                    "effects": [{"device_id": "misspelled-receiver", "state": True}],
                }],
            }],
        },
    }

    issues = validate_level(data)

    assert any(
        issue.severity == "error"
        and "device state machine effect references missing device 'misspelled-receiver'"
        in issue.message
        for issue in issues
    )


def test_validation_accepts_device_state_machine_effects_to_real_devices() -> None:
    data = sample_level()
    data["puzzle_devices"] = [
        {"id": "source-valve", "label": "Source valve", "x": 200, "y": 250,
         "initial_state": False},
        {"id": "receiver-device", "label": "Receiver", "x": 300, "y": 250,
         "initial_state": False},
    ]
    data["objective"] = {
        "type": "reach_exit",
        "campaign_runtime": {
            "kind": "custom_campaign",
            "device_state_machines": [{
                "id": "valve-route",
                "mode": "ordered",
                "requires": [{"id": "source-valve", "state": False}],
                "steps": [{
                    "device_id": "source-valve",
                    "state": True,
                    "effects": [{"device_id": "receiver-device", "state": True}],
                }],
            }],
        },
    }

    issues = validate_level(data)

    assert not any(
        issue.severity == "error" and "device state machine" in issue.message
        for issue in issues
    )


def test_validation_accepts_state_machine_effects_to_light_receivers() -> None:
    data = sample_level()
    data["puzzle_devices"] = [
        {"id": "source-valve", "label": "Source valve", "x": 200, "y": 250,
         "initial_state": False},
    ]
    data["light_network"] = {
        "maxBounces": 2,
        "maxSegments": 8,
        "sources": [],
        "mirrors": [],
        "receivers": [{"id": "light-receiver", "x": 320, "y": 250, "radius": 16}],
        "obstacles": [],
    }
    data["objective"] = {
        "type": "reach_exit",
        "campaign_runtime": {
            "kind": "custom_campaign",
            "device_state_machines": [{
                "id": "valve-route",
                "mode": "ordered",
                "steps": [{
                    "device_id": "source-valve",
                    "state": True,
                    "effects": [{"device_id": "light-receiver", "state": True}],
                }],
            }],
        },
    }

    issues = validate_level(data)

    assert not any(
        issue.severity == "error" and "device state machine" in issue.message
        for issue in issues
    )



def test_validation_warns_when_checkpoint_has_no_supporting_platform() -> None:
    data = sample_level()
    data["collectibles"] = [{"id": "unsupported-checkpoint", "kind": "checkpoint",
                             "x": 1200, "y": 350}]
    issues = validate_level(data)
    warning = next(issue for issue in issues
                   if issue.object_id == "unsupported-checkpoint"
                   and "checkpoint has no supporting platform" in issue.message)
    assert warning.severity == "warning"


def test_validation_accepts_checkpoint_above_solid_or_one_way_platform() -> None:
    data = sample_level()
    data["platforms"] = [
        {"id": "solid", "x": 100, "y": 480, "w": 300, "h": 80,
         "one_way": False, "angle": 0.0},
        {"id": "one-way", "x": 900, "y": 460, "w": 300, "h": 20,
         "one_way": True, "angle": 0.0},
    ]
    data["collectibles"] = [
        {"id": "solid-checkpoint", "kind": "checkpoint", "x": 200, "y": 450},
        {"id": "one-way-checkpoint", "kind": "checkpoint", "x": 1000, "y": 420},
    ]
    issues = validate_level(data)
    assert not [issue for issue in issues
                if "checkpoint has no supporting platform" in issue.message]


def test_checkpoint_support_warning_navigates_to_collectible(make_editor) -> None:
    editor = make_editor()
    data = sample_level()
    data["collectibles"] = [{"id": "floating-checkpoint", "kind": "checkpoint",
                             "x": 1200, "y": 350}]
    editor.doc = data
    warning = next(issue for issue in validate_level(data)
                   if issue.object_id == "floating-checkpoint"
                   and "checkpoint has no supporting platform" in issue.message)
    assert editor._selection_for_issue(warning.object_id) == ("collectibles", 0)


def test_platform_gap_warning_is_actionable_and_threshold_is_respected() -> None:
    data = sample_level()
    issues = validate_level(data)
    warning = next(issue for issue in issues
                   if "platform gap between" in issue.message)
    assert warning.severity == "warning"
    assert warning.object_id == "exit-floor"

    data["platforms"][1]["x"] = 1100
    issues = validate_level(data)
    assert not [issue for issue in issues if "platform gap between" in issue.message]


def test_platform_gap_warning_uses_configurable_travel_time() -> None:
    data = sample_level()
    # Set a 500 px gap: beyond one second of baseline travel but below three.
    data["platforms"][1]["x"] = 1260
    strict = validate_level(data, platform_gap_seconds=1.0)
    relaxed = validate_level(data, platform_gap_seconds=3.0)
    assert any("platform gap between" in issue.message for issue in strict)
    assert not any("platform gap between" in issue.message for issue in relaxed)


def test_platform_gap_warning_rejects_invalid_configuration_without_raising() -> None:
    data = sample_level()
    issues = validate_level(data, platform_gap_seconds=float("nan"))
    assert any(
        issue.severity == "error" and "platform_gap_seconds" in issue.message
        for issue in issues
    )


def test_invalid_level_cannot_be_converted() -> None:
    data = sample_level()
    data["platforms"][0]["w"] = 0
    with pytest.raises(LevelFileError):
        to_campaign_level(data)


def test_malformed_json_has_readable_error() -> None:
    with pytest.raises(LevelFileError, match="Invalid level JSON"):
        loads_level("{not json")



def test_custom_enemy_placements_are_exact_and_keep_declared_types() -> None:
    level = to_campaign_level(sample_level())
    walkers = WalkerSystem(level)
    assert len(walkers.enemies) == 1
    enemy = walkers.enemies[0]
    assert enemy.type == "lionfish"
    assert (enemy.x, enemy.y) == (300.0, 360.0)


def test_game_accepts_custom_level_without_campaign_puzzle() -> None:
    level = to_campaign_level(sample_level())
    game = Game(custom_level=level, custom_objective={"type": "reach_exit"})
    assert game.is_custom is True
    assert game.world.number == 0
    assert game.puzzle.completed is True


def test_custom_puzzle_collect_n_objective() -> None:
    level = to_campaign_level(sample_level())
    game = Game(custom_level=level, custom_objective={"type": "collect_n", "count": 1})
    game.puzzle.collect(level.collectibles[0])
    assert game.puzzle.completed is True



@pytest.mark.parametrize("number", range(1, 22))
def test_authored_campaign_level_simple_fields_can_be_imported(number: int) -> None:
    authored = create_campaign_level(number)
    document = from_campaign_level(authored)
    imported = to_campaign_level(document)
    assert imported.width == authored.width
    assert imported.height == authored.height
    assert imported.start == authored.start
    assert imported.exit_bounds == authored.exit_bounds
    assert imported.platforms == authored.platforms
    assert imported.hazards == authored.hazards
    assert imported.collectibles == authored.collectibles
    assert imported.surface_profile == authored.surface_profile
    provenance = document["campaign_provenance"]
    assert provenance["schema_version"] == 1
    assert provenance["campaign_level"] == number
    assert len(provenance["level_module_sha256"]) == 64
    assert set(provenance) == {"schema_version", "campaign_level", "level_module_sha256"}
    assert "campaign_mechanics" not in document
    assert number in CAMPAIGN_MECHANIC_COVERAGE
    serialized = dumps_level(document)
    assert "source_modules" not in serialized
    assert "inert-python-source-snapshot" not in serialized
    authored_puzzle = document["authored_puzzle"]
    assert authored_puzzle["campaign_level"] == number
    assert authored_puzzle["source_kind"] == "instantiated-authored-puzzle-inventory"
    assert authored_puzzle["puzzle_class"]
    assert isinstance(authored_puzzle["devices"], list)
    assert isinstance(authored_puzzle["initial_states"], dict)
    assert isinstance(authored_puzzle["required_states"], list)
    restored = loads_level(serialized)
    assert restored["campaign_provenance"] == provenance
    assert "campaign_mechanics" not in restored
    assert restored["authored_puzzle"] == authored_puzzle
    assert not [
        issue for issue in validate_level(restored)
        if issue.severity == "error"
    ]



@pytest.mark.parametrize("number", [13, 16, 18])
def test_campaign_import_extracts_breath_and_pressure_profiles(number: int) -> None:
    document = from_campaign_level(create_campaign_level(number))
    if number == 13:
        profile = document["breath_profile"]
        assert profile["zone"] == [0.0, 0.0, 4800.0, 540.0]
        assert len(profile["pockets"]) == 5
        assert profile["pockets"][0] == {
            "id": "ice-air-pocket-1", "x": 385.0, "y": 70.0, "w": 190.0, "h": 180.0,
        }
        assert profile["max_air"] == 100.0
        assert "pressure_profile" not in document
    elif number == 16:
        profile = document["pressure_profile"]
        assert "zone" not in profile
        assert profile["fields"] == [{
            "id": "sponge-gallery-pressure", "x": 1900.0, "y": 280.0,
            "w": 820.0, "h": 180.0, "vx": 92.0, "vy": -12.0,
            "strength": 1.0, "device_id": "hidden-sponge-receiver",
            "device_value": True,
        }]
        assert "breath_profile" not in document
    else:
        profile = document["pressure_profile"]
        assert profile["zone"] == [0.0, 70.0, 4800.0, 410.0]
        assert [dome["id"] for dome in profile["domes"]] == [
            "hadal-18-entry-dome", "hadal-18-intake-dome",
            "hadal-18-coil-dome", "hadal-18-engine-dome",
        ]
        assert [field["id"] for field in profile["fields"]] == [
            "engine-lift-pressure", "engine-crossflow-pressure",
        ]
        assert profile["emitters"][0]["id"] == "engine-pressure-coil"
        assert profile["emitters"][0]["device_id"] == "pressure-coil"
        assert profile["relays"][0]["id"] == "engine-crossflow-relay"
        assert profile["relays"][0]["emitter_id"] == "engine-pressure-coil"
    assert not [issue for issue in validate_level(document) if issue.severity == "error"]
    restored = loads_level(dumps_level(document))
    imported = to_campaign_level(restored)
    assert imported.breath_profile == document.get("breath_profile")
    assert imported.pressure_profile == document.get("pressure_profile")
    game = Game(custom_level=imported)
    if number == 13:
        assert game.breath_system is not None
        assert len(game.breath_system.pockets) == 5
        game.player.x, game.player.y = 100.0, 100.0
        air_before = game.breath_system.state_for(0).air
        game.breath_system.update(game.player, 1.0, 0)
        assert game.breath_system.state_for(0).air < air_before
        game.player.x, game.player.y = 400.0, 100.0
        game.breath_system.update(game.player, 1.0, 0)
        assert game.breath_system.state_for(0).air == pytest.approx(100.0)
    elif number == 16:
        assert len(game.custom_pressure_fields) == 1
        assert game.pressure_depth is None
        game.puzzle.states["hidden-sponge-receiver"] = True
        game.player.x, game.player.y = 1900.0, 280.0
        game._apply_custom_pressure_fields(0.05)
        assert game.player.vx > 0.0
    else:
        assert game.pressure_depth is not None
        assert len(game.custom_pressure_fields) == 2
        assert len(game.custom_pressure_networks) == 1
        game.puzzle.states["pressure-coil"] = True
        game.player.x, game.player.y = 2300.0, 300.0
        game._apply_custom_pressure_fields(0.05)
        assert game.player.vy < 0.0
        game.puzzle.states["light-coil"] = 3
        game.player.x, game.player.y = 3300.0, 300.0
        game._apply_custom_pressure_fields(0.05)
        assert game.player.vx > 0.0


def test_custom_pressure_profile_executes_gated_fields_and_emitter_relay() -> None:
    document = sample_level()
    document["puzzle_devices"] = [{
        "id": "pressure-coil", "label": "Pressure coil", "x": 240, "y": 200,
        "initial_state": True,
    }]
    document["pressure_profile"] = {
        "emitters": [{
            "id": "test-emitter", "device_id": "pressure-coil", "x": 80.0, "y": 200.0,
            "direction": [1.0, 0.0], "range": 500.0, "half_angle": 1.0,
            "strength": 100.0, "cooldown": 1.0,
        }],
        "relays": [{
            "id": "test-relay", "emitter_id": "test-emitter", "x": 200.0, "y": 200.0,
            "direction": [0.0, 1.0], "range": 300.0, "half_angle": 1.0,
            "strength_multiplier": 0.5,
        }],
        "fields": [{
            "id": "test-field", "x": 60.0, "y": 180.0, "w": 300.0, "h": 100.0,
            "vx": 50.0, "vy": 0.0, "device_id": "pressure-coil", "device_value": True,
        }],
    }
    game = Game(custom_level=to_campaign_level(document))
    # Keep the diver inside the relay's downward-facing cone as well as
    # the emitter's forward cone.
    game.player.x, game.player.y = 220.0, 240.0
    for _ in range(7):
        game._apply_custom_pressure_fields(0.05)
    assert game.player.vx > 0.0
    assert game.player.vy > 0.0
    assert game.custom_pressure_networks[0][2] == pytest.approx(1.0)
    assert not [issue for issue in validate_level(document) if issue.severity == "error"]


def test_level_three_campaign_import_requires_all_four_hearts() -> None:
    document = from_campaign_level(create_campaign_level(3))
    expected = [
        {"id": "tide-heart", "state": True},
        {"id": "glow-heart", "state": True},
        {"id": "deep-echo-shell", "state": True},
        {"id": "root-heart", "state": True},
    ]

    assert document["objective"] == {
        "type": "complete_devices",
        "required_states": expected,
        "boss_station": {
            "trigger": "sonar", "requires_complete": True,
            "window_seconds": 2.2, "cooldown_seconds": 0.0,
            "hint": "CORAL WARDEN CORE EXPOSED — FIRE!",
        },
    }

    game = Game(
        custom_level=to_campaign_level(document),
        custom_objective=document["objective"],
    )
    assert game.puzzle.completed is False
    for requirement in expected:
        game.puzzle.states[requirement["id"]] = requirement["state"]
    assert game.puzzle.completed is True


def test_surface_profile_is_editable_and_round_trips() -> None:
    authored = create_campaign_level(13)
    document = from_campaign_level(authored)
    assert document["surface_profile"]["waterline_y"] == authored.surface_profile.waterline_y
    assert len(document["surface_profile"]["holes"]) == len(authored.surface_profile.holes)

    restored = loads_level(dumps_level(document))
    imported = to_campaign_level(restored)
    assert imported.surface_profile == authored.surface_profile


def test_surface_profile_validation_rejects_duplicate_opening_ids() -> None:
    document = from_campaign_level(create_campaign_level(13))
    holes = document["surface_profile"]["holes"]
    holes[1]["id"] = holes[0]["id"]
    assert any(
        issue.severity == "error" and "duplicate surface opening id" in issue.message
        for issue in validate_level(document)
    )


def test_legacy_campaign_mechanics_snapshot_is_preserved_and_checksum_checked() -> None:
    document = sample_level()
    source_text = "# legacy source snapshot; must remain inert\\n"
    document["campaign_mechanics"] = {
        "schema_version": 1,
        "source_kind": "inert-python-source-snapshot",
        "campaign_level": 1,
        "editable": False,
        "notice": "Legacy data is preserved, never executed.",
        "source_modules": [{
            "path": "puzzle.py",
            "sha256": hashlib.sha256(source_text.encode("utf-8")).hexdigest(),
            "source": source_text,
        }],
    }
    restored = loads_level(dumps_level(document))
    assert restored["campaign_mechanics"] == document["campaign_mechanics"]
    assert any(
        issue.severity == "warning" and "never executed" in issue.message
        for issue in validate_level(restored)
    )
    restored["campaign_mechanics"]["source_modules"][0]["source"] += "# altered\\n"
    issues = validate_level(restored)
    assert any(
        issue.severity == "error" and "checksum mismatch" in issue.message
        for issue in issues
    )


def test_campaign_validator_warns_for_behaviour_marked_snapshot_only(monkeypatch) -> None:
    monkeypatch.setitem(CAMPAIGN_MECHANIC_SNAPSHOT_ONLY, 1, ("unported authored callback",))
    document = from_campaign_level(create_campaign_level(1))
    warnings = [
        issue.message for issue in validate_level(document)
        if issue.severity == "warning" and "no typed section" in issue.message
    ]
    assert warnings == [
        "Campaign level 1 has source-authored behaviour with no typed section: unported authored callback. The legacy source snapshot is not included in new imports."
    ]


def test_campaign_validator_does_not_warn_for_fully_mapped_imports() -> None:
    document = from_campaign_level(create_campaign_level(1))
    assert not [
        issue for issue in validate_level(document)
        if issue.severity == "warning" and "no typed section" in issue.message
    ]


@pytest.mark.parametrize(
    ("dash_state", "attack_timer", "defeated", "expected_ready"),
    [
        ("dash", 1.0, False, False),
        (None, 0.2, False, False),
        (None, 1.0, True, False),
        (None, 1.0, False, True),
    ],
)
def test_boss_station_recovery_gate_requires_a_live_non_attacking_guardian(
    dash_state: str | None,
    attack_timer: float,
    defeated: bool,
    expected_ready: bool,
) -> None:
    puzzle = CustomLevelPuzzle({
        "type": "defeat_boss",
        "boss_station": {
            "trigger": "device",
            "device_id": "pressure-core",
            "active_state": True,
            "window_seconds": 2.4,
            "cooldown_seconds": 3.6,
            "requires_boss_recovery": True,
            "min_boss_recovery_seconds": 0.5,
        },
    })
    boss_state = type("BossState", (), {
        "dash_state": dash_state,
        "attack_timer": attack_timer,
        "defeated": defeated,
    })()

    puzzle.update_boss_station(0.0, boss_state)

    assert puzzle.boss_station_ready is expected_ready
    assert puzzle._open_boss_station() is expected_ready
    assert (puzzle.is_boss_vulnerable()) is expected_ready


def test_custom_puzzle_objectives_cover_badges_enemies_and_boss() -> None:
    data = sample_level()
    data["collectibles"].append({"id": "badge-1", "kind": "badge", "x": 540, "y": 350})
    level = to_campaign_level(data)
    badge_puzzle = CustomLevelPuzzle({"type": "collect_all_badges"}, level.collectibles)
    badge = next(item for item in level.collectibles if item.kind == "badge")
    badge_puzzle.collect(badge)
    assert badge_puzzle.completed is True
    assert badge_puzzle.progress == (1, 1)

    enemy_puzzle = CustomLevelPuzzle({"type": "defeat_all_enemies"}, enemy_count=1)
    assert enemy_puzzle.completed is False
    enemy_puzzle.set_enemies_remaining(0)
    assert enemy_puzzle.completed is True

    boss_puzzle = CustomLevelPuzzle({"type": "defeat_boss"})
    assert boss_puzzle.completed is False
    boss_puzzle.boss_defeated()
    assert boss_puzzle.completed is True


def test_custom_boss_uses_arena_and_waits_for_boss_defeat() -> None:
    data = sample_level()
    data["boss"] = {"id": "coral-warden"}
    data["objective"] = {"type": "defeat_boss"}
    game = Game(custom_level=to_campaign_level(data), custom_objective=data["objective"])
    assert game.boss_arena == (4500.0, 480.0, 300.0, 210.0)
    game.player.x = game.boss_arena[0]
    game._start_boss_if_ready()
    assert game.boss_started is True
    assert game.bosses.boss is not None
    assert game.puzzle.completed is False
    game.puzzle.boss_defeated()
    assert game.puzzle.completed is True


def test_custom_completion_does_not_mutate_campaign_save_defaults() -> None:
    before = default_save()
    data = sample_level()
    game = Game(custom_level=to_campaign_level(data), custom_objective={"type": "reach_exit"})
    game.player.x, game.player.y = data["exit"]["x"], data["exit"]["y"]
    game._check_exit()
    assert game.level_complete is True
    assert game.badges == set()
    assert game.journal_events == []
    assert default_save() == before


def test_boss_arena_validation_uses_selected_boss_width() -> None:
    data = sample_level()
    data["boss"] = {"id": "hadal-sovereign"}
    data["platforms"][-1]["w"] = 100
    issues = validate_level(data)
    assert any("Hadal Sovereign" in issue.message and issue.severity == "error" for issue in issues)



def test_bundled_custom_level_examples_are_structurally_valid() -> None:
    examples = Path(__file__).resolve().parents[1] / "examples"
    for filename in (
        "tutorial_reef.orcalevel.json",
        "guardian_arena.orcalevel.json",
        "enemy_showcase.orcalevel.json",
    ):
        data = loads_level((examples / filename).read_text(encoding="utf-8"))
        assert not [issue for issue in validate_level(data) if issue.severity == "error"], filename


def test_every_editor_palette_item_has_a_procedural_icon() -> None:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame
    pygame.init()
    from orca_game.editor.app import PALETTE
    from orca_game.editor.icons import make_icon

    for _, tool in PALETTE:
        icon = make_icon(tool)
        assert icon.get_size() == (40, 40)
        assert icon.get_bounding_rect().width > 0
    pygame.quit()



def test_enemy_showcase_spawns_exactly_the_fifteen_authored_types() -> None:
    path = Path(__file__).resolve().parents[1] / "examples" / "enemy_showcase.orcalevel.json"
    document = loads_level(path.read_text(encoding="utf-8"))
    level = to_campaign_level(document)
    walkers = WalkerSystem(level)
    expected = [entry["type"] for entry in document["enemies"]]
    assert [enemy.type for enemy in walkers.enemies] == expected
    assert [(enemy.x, enemy.y) for enemy in walkers.enemies] == [
        (entry["x"], entry["y"]) for entry in document["enemies"]
    ]


def test_authored_campaign_spawn_points_keep_implicit_enemy_type() -> None:
    for number in range(1, 22):
        level = create_campaign_level(number)
        assert all(point.enemy_type is None for point in level.enemy_spawn_points)
        first = WalkerSystem(level)
        second = WalkerSystem(level)
        snapshot = lambda system: [
            (enemy.type, enemy.x, enemy.y, enemy.patrol_min, enemy.patrol_max)
            for enemy in system.enemies
        ]
        assert snapshot(first) == snapshot(second)



def test_editor_keyboard_selection_nudge_copy_paste_and_delete() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.selected = None
    editor.selected_items = set()
    editor.clipboard = []
    editor.grid = 20
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""
    editor.select_all()
    assert len(editor.selected_items) == 8

    old_platform_x = editor.doc["platforms"][0]["x"]
    editor.nudge_selection(10, 0)
    assert editor.doc["platforms"][0]["x"] == old_platform_x + 10
    editor.copy_selection()
    assert len(editor.clipboard) == 6
    editor.paste_selection()
    assert len(editor.selected_items) == 6
    assert len(editor.doc["platforms"]) == 4
    editor.delete_selection()
    assert len(editor.doc["platforms"]) == 2



def test_editor_palette_groups_and_search_filter_are_composable() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.palette_group = 3
    editor.palette_search = "lion"
    entries = editor.filtered_palette()
    assert entries == [("Enemy: lionfish", "lionfish")]
    editor.palette_search = ""
    assert len(editor.filtered_palette()) == 15
    editor.palette_group = 5
    entries = editor.filtered_palette()
    assert entries and all(tool.startswith("decoration:") for _, tool in entries)
    editor.palette_group = 7
    entries = editor.filtered_palette()
    assert any(tool.startswith("boss:") for _, tool in entries)
    assert any(tool == "puzzle_device" for _, tool in entries)
    assert any(tool == "magnetic_field" for _, tool in entries)


def test_editor_multi_selection_aligns_and_distributes() -> None:
    from orca_game.editor.app import Editor

    pygame = pytest.importorskip("pygame")
    pygame.init()
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.selected = ("platforms", 0)
    editor.selected_items = {("platforms", 0), ("hazards", 0), ("collectibles", 0)}
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""
    editor.align_selection("left")
    xs = [editor.doc["platforms"][0]["x"], editor.doc["hazards"][0]["x"], editor.doc["collectibles"][0]["x"]]
    assert xs == [0, 0, 0]
    editor.doc["platforms"][0]["x"] = 0
    editor.doc["hazards"][0]["x"] = 300
    editor.doc["collectibles"][0]["x"] = 900
    editor.distribute_selection("x")
    centres = [editor.object_bounds(*target).centerx for target in sorted(editor.selected_items, key=lambda target: editor.object_bounds(*target).centerx)]
    assert centres[1] == pytest.approx((centres[0] + centres[2]) / 2, abs=1)
    pygame.quit()


def test_editor_drag_rectangle_placement_creates_authored_dimensions() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.tool = "platform"
    editor.grid = 20
    editor.selected = None
    editor.selected_items = set()
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.place_rectangle((100, 120), (360, 220))
    placed = editor.doc["platforms"][-1]
    assert (placed["x"], placed["y"], placed["w"], placed["h"]) == (100, 120, 260, 100)
    assert placed["id"] not in {"start-floor", "exit-floor"}


def test_editor_level_inspector_edits_theme_and_collect_objective() -> None:
    from orca_game.editor.app import Editor

    pygame = pytest.importorskip("pygame")
    pygame.init()
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""
    editor._apply_level_property("theme.accent=#123456")
    assert editor.doc["theme"]["accent"] == "#123456"
    editor._apply_level_property("objective=collect_n:3:badge")
    assert editor.doc["objective"] == {"type": "collect_n", "count": 3, "target": "badge"}
    editor.doc["puzzle_devices"] = [
        {"id": "switch-a", "label": "Switch A", "x": 100, "y": 100},
        {"id": "switch-b", "label": "Switch B", "x": 200, "y": 100},
    ]
    editor._apply_level_property("objective=complete_devices:switch-a=true,switch-b=2")
    assert editor.doc["objective"] == {
        "type": "complete_devices",
        "required_states": [
            {"id": "switch-a", "state": True},
            {"id": "switch-b", "state": 2},
        ],
    }
    pygame.quit()



def test_editor_canvas_box_selection_and_resize_handles() -> None:
    pygame = pytest.importorskip("pygame")
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    from orca_game.editor.app import Editor

    pygame.init()
    editor = Editor()
    editor.doc = sample_level()
    editor.selected = None
    editor.selected_items = set()
    editor.tool = "select"
    editor.camera_x = editor.camera_y = 0.0
    editor.zoom = 1.0

    editor.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": (190, 462)}))
    editor.handle(pygame.event.Event(pygame.MOUSEMOTION, {"pos": (950, 582), "rel": (760, 120), "buttons": (1, 0, 0)}))
    editor.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, {"button": 1, "pos": (950, 582)}))
    assert ("platforms", 0) in editor.selected_items

    editor.selected = ("platforms", 0)
    assert editor.resize_handle_at((190, 522)) == "nw"
    editor.resize_state = (("platforms", 0), "se", pygame.Rect(0, 480, 760, 80), (760, 560))
    editor.resize_snapshotted = False
    editor._apply_resize((860, 660))
    assert (editor.doc["platforms"][0]["w"], editor.doc["platforms"][0]["h"]) == (860, 180)
    pygame.quit()



def test_editor_dirty_prompt_supports_discard_and_cancel() -> None:
    from orca_game.editor.app import Editor, new_document

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.path = None
    editor.recovery_path = Path("/tmp/orca-editor-test-autosave.json")
    editor.dirty = True
    editor.pending_action = None
    editor.dialog = ""
    editor.dialog_text = ""
    editor.selected_items = set()
    editor.selected = None
    editor.undo = []
    editor.redo = []
    editor.running = True
    editor._request_action("new")
    assert editor.dialog == "unsaved"
    editor._resolve_unsaved("c")
    assert editor.doc["name"] == "Test Reef"
    assert editor.dialog == ""
    editor._request_action("new")
    editor._resolve_unsaved("d")
    assert editor.doc == new_document()
    assert editor.dirty is False


def test_editor_sprite_previews_fall_back_without_svg_assets(tmp_path) -> None:
    pygame = pytest.importorskip("pygame")
    from orca_game.boss_sprites import BossSpriteSheets
    from orca_game.enemy_sprites import EnemySpriteSheets
    from orca_game.editor.app import Editor

    pygame.init()
    editor = Editor(create_window=False)
    editor.icon_cache = {}
    editor.ui_scale = 1.0
    editor.enemy_sprite_loader = EnemySpriteSheets(tmp_path / "missing-enemies")
    editor.boss_sprite_loader = BossSpriteSheets(tmp_path / "missing-bosses")
    assert editor.palette_icon("lionfish").get_size() == (40, 40)
    assert editor.palette_icon("boss:coral-warden").get_size() == (40, 40)
    pygame.quit()



def test_editor_minimap_click_navigates_world_camera() -> None:
    pygame = pytest.importorskip("pygame")
    from orca_game.editor.app import Editor

    pygame.init()
    editor = Editor()
    editor.doc = sample_level()
    editor.show_minimap = True
    editor.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {
        "button": 1, "pos": (950, 659),
    }))
    assert editor.camera_x == pytest.approx(2400, abs=40)
    assert editor.camera_y == pytest.approx(420, abs=20)
    pygame.quit()


def test_editor_right_click_context_menu_can_delete_selection() -> None:
    pygame = pytest.importorskip("pygame")
    from orca_game.editor.app import Editor

    pygame.init()
    editor = Editor()
    editor.doc = sample_level()
    editor.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {
        "button": 3, "pos": (290, 542),
    }))
    assert editor.context_open is True
    editor.handle(pygame.event.Event(pygame.KEYDOWN, {
        "key": pygame.K_DOWN, "mod": 0, "unicode": "",
    }))
    editor.handle(pygame.event.Event(pygame.KEYDOWN, {
        "key": pygame.K_RETURN, "mod": 0, "unicode": "",
    }))
    assert editor.context_open is False
    if editor.dialog == "delete_references":
        editor.handle(pygame.event.Event(pygame.KEYDOWN, {
            "key": pygame.K_d, "mod": 0, "unicode": "",
        }))
    assert len(editor.doc["platforms"]) == 1
    pygame.quit()



def test_editor_dirty_prompt_saves_before_discarding_to_new(tmp_path) -> None:
    from orca_game.editor.app import Editor, new_document

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.path = tmp_path / "draft.orcalevel.json"
    editor.recovery_path = tmp_path / ".autosave.json"
    editor.recovery_path.write_text("recovery", encoding="utf-8")
    editor.dirty = True
    editor.pending_action = None
    editor.save_then_continue = False
    editor.dialog = ""
    editor.dialog_text = ""
    editor.selected_items = set()
    editor.selected = None
    editor.undo = []
    editor.redo = []
    editor.running = True
    editor._request_action("new")
    editor._resolve_unsaved("s")
    assert editor.path is None
    assert editor.doc == new_document()
    assert editor.dirty is False
    assert (tmp_path / "draft.orcalevel.json").is_file()
    assert not editor.recovery_path.exists()



def test_editor_boss_arena_quick_fix_widens_last_solid_platform() -> None:
    from orca_game.bosses import BOSS_DEFINITIONS
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["boss"] = {"id": "hadal-sovereign"}
    editor.selected = None
    editor.selected_items = set()
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""
    definition = BOSS_DEFINITIONS["hadal-sovereign"]
    original_width = editor.doc["platforms"][-1]["w"]

    # The sample's 300 px arena already satisfies this boss's width.
    assert original_width > definition.width
    assert editor.fix_boss_arena() is False
    assert editor.doc["platforms"][-1]["w"] == original_width
    assert editor.undo == []
    assert not [
        issue for issue in validate_level(editor.doc)
        if issue.severity == "error" and "boss arena" in issue.message
    ]


def test_editor_boss_arena_quick_fix_creates_missing_solid_platform() -> None:
    from orca_game.bosses import BOSS_DEFINITIONS
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["boss"] = {"id": "coral-warden"}
    editor.doc["platforms"] = [
        {"id": "one-way-only", "x": 0, "y": 400, "w": 300, "h": 20,
         "one_way": True, "angle": 0.0}
    ]
    editor.selected = None
    editor.selected_items = set()
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""

    assert editor.fix_boss_arena() is True
    arena = next(platform for platform in reversed(editor.doc["platforms"])
                 if not platform.get("one_way", False))
    assert arena["w"] > BOSS_DEFINITIONS["coral-warden"].width
    assert arena["x"] + arena["w"] <= editor.doc["width"]



def test_editor_autosave_paths_are_unique_per_document(tmp_path, monkeypatch) -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.recovery_session_id = "session-a"
    monkeypatch.setattr(Editor, "_recovery_directory", lambda self: tmp_path)
    first = editor._recovery_path_for(tmp_path / "reef-a.orcalevel.json")
    second = editor._recovery_path_for(tmp_path / "reef-b.orcalevel.json")
    untitled = editor._recovery_path_for(None)
    assert first != second
    assert first != untitled
    assert first.name.endswith(".autosave.json")
    editor.recovery_session_id = "session-b"
    assert editor._recovery_path_for(None) != untitled


def test_editor_recovery_copy_restores_its_source_document(tmp_path, monkeypatch) -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    source = tmp_path / "reef.orcalevel.json"
    source.write_text(json.dumps(sample_level()), encoding="utf-8")
    editor.path = source
    editor.recovery_session_id = "session-a"
    editor.dirty = True
    editor.message = ""
    monkeypatch.setattr(Editor, "_recovery_directory", lambda self: tmp_path)
    editor.recovery_path = editor._recovery_path_for(source)
    editor._write_recovery_copy()

    editor.recovery_candidates = editor._find_recovery_files()
    editor.recovery_index = 0
    editor.path = None
    editor.dirty = False
    assert editor.recover_selected() is True
    assert editor.path == source
    assert editor.doc == sample_level()
    assert editor.dirty is True
    assert editor.recovery_path.is_file()
    assert "__editor_recovery__" not in editor.doc



def test_editor_recovery_preserves_optional_mechanics_key_presence(tmp_path, monkeypatch) -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["puzzle_devices"] = [
        {"id": "mooring-a", "label": "Mooring", "x": 40, "y": 50, "initial_state": False},
        {"id": "kelp-controller", "label": "Kelp controller", "x": 60, "y": 70, "initial_state": False},
    ]
    editor.doc["gravity_fields"] = [
        {"id": "gravity-a", "x": 10, "y": 20, "radius": 30, "strength": 1.0}
    ]
    editor.doc["moving_platforms"] = [{
        "id": "platform-a", "x": 40, "y": 50, "w": 80, "h": 20,
        "min_x": 40, "max_x": 120, "target_x": 120, "mooring_device": "mooring-a",
    }]
    editor.doc["kelp_fields"] = [{
        "id": "kelp-a", "x": 60, "y": 70, "w": 80, "h": 120,
        "device_id": "kelp-controller", "gate": None,
    }]
    editor.path = None
    editor.recovery_session_id = "mechanics-session"
    monkeypatch.setattr(Editor, "_recovery_directory", lambda self: tmp_path)
    editor.recovery_path = editor._recovery_path_for(None)

    editor._write_recovery_copy()
    editor.recovery_candidates = editor._find_recovery_files()
    editor.recovery_index = 0

    assert editor.recover_selected() is True
    assert editor.doc["gravity_fields"] == [{
        "id": "gravity-a", "x": 10, "y": 20, "radius": 30, "strength": 1.0,
    }]
    assert editor.doc["moving_platforms"] == [{
        "id": "platform-a", "x": 40, "y": 50, "w": 80, "h": 20,
        "min_x": 40, "max_x": 120, "target_x": 120, "mooring_device": "mooring-a",
    }]
    assert editor.doc["kelp_fields"] == [{
        "id": "kelp-a", "x": 60, "y": 70, "w": 80, "h": 120,
        "device_id": "kelp-controller", "gate": None,
    }]
    # Keys absent from the source document must not be introduced by load normalization.
    assert "current_zones" not in editor.doc


def test_editor_recovery_prompt_selects_between_multiple_documents(tmp_path, monkeypatch) -> None:
    from orca_game.editor import app as editor_module
    from orca_game.editor.app import Editor

    monkeypatch.setattr(Editor, "_recovery_directory", lambda self: tmp_path)
    editor = Editor(create_window=False)
    editor.recovery_session_id = "session-a"
    editor.recovery_path = tmp_path / ".one.autosave.json"
    editor.recovery_candidates = []
    editor.recovery_index = 1
    editor.doc = sample_level()
    editor.path = None
    editor.dirty = False
    editor.message = ""

    first = tmp_path / ".first.autosave.json"
    second = tmp_path / ".second.autosave.json"
    first_doc = sample_level()
    first_doc["name"] = "First recovery"
    second_doc = sample_level()
    second_doc["name"] = "Second recovery"
    editor_module.save_level(first, first_doc)
    editor_module.save_level(second, second_doc)
    monkeypatch.setattr(Editor, "_find_recovery_files", lambda self: [first, second])
    editor.recovery_candidates = [first, second]
    editor.recovery_index = 1

    assert editor.recover_selected() is True
    assert editor.doc["name"] == "Second recovery"



def test_native_inspector_supports_boolean_numeric_and_enum_values() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.selected = ("platforms", 0)
    editor.selected_items = {editor.selected}
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""
    specs = {field: kind for field, _, _, kind, _ in editor._inspector_specs()}
    assert specs["one_way"] == "bool"
    assert specs["angle"] == "number"
    editor._apply_inspector_value("one_way", True)
    editor._apply_inspector_value("angle", 0.5)
    assert editor.doc["platforms"][0]["one_way"] is True
    assert editor.doc["platforms"][0]["angle"] == pytest.approx(0.5)
    editor.selected = None
    editor._apply_inspector_value("objective", "collect_n")
    editor._apply_inspector_value("objective.count", 3)
    editor._apply_inspector_value("objective.target", "badge")
    assert editor.doc["objective"] == {"type": "collect_n", "count": 3, "target": "badge"}


def test_editor_inspector_numeric_scrub_and_keyboard_enum_popup() -> None:
    pygame = pytest.importorskip("pygame")
    from orca_game.editor.app import Editor

    pygame.init()
    editor = Editor()
    editor.doc = sample_level()
    editor.draw()
    width_row = next(row for row in editor.inspector_rows if row["field"] == "width")
    old_width = editor.doc["width"]
    editor._handle_inspector_click(width_row["control"].center)
    editor.handle(pygame.event.Event(pygame.MOUSEMOTION, {
        "pos": (width_row["control"].centerx+10, width_row["control"].centery),
        "rel": (10, 0), "buttons": (1, 0, 0),
    }))
    editor.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, {"button": 1, "pos": width_row["control"].center}))
    assert editor.doc["width"] == old_width + 20

    editor.draw()
    objective_row = next(row for row in editor.inspector_rows if row["field"] == "objective")
    editor._handle_inspector_click(objective_row["rect"].center)
    assert editor.inspector_popup is not None
    editor.handle(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_DOWN, "mod": 0, "unicode": ""}))
    editor.handle(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RETURN, "mod": 0, "unicode": ""}))
    assert editor.doc["objective"]["type"] == "collect_all_badges"
    pygame.quit()


def test_editor_ui_scale_is_persisted_and_clamped(tmp_path) -> None:
    pygame = pytest.importorskip("pygame")
    from orca_game.editor.app import Editor

    pygame.init()
    editor = Editor(create_window=False)
    editor.settings_path = tmp_path / "settings.json"
    editor.icon_cache = {}
    editor.message = ""
    editor.set_ui_scale(2.0)
    assert editor.ui_scale == 1.25
    assert json.loads(editor.settings_path.read_text(encoding="utf-8"))["ui_scale"] == 1.25
    assert editor._load_ui_scale() == 1.25
    pygame.quit()



def test_file_browser_thumbnail_renders_and_caches_preview(tmp_path) -> None:
    pygame = pytest.importorskip("pygame")
    from orca_game.editor.app import Editor
    from orca_game.custom_level import save_level

    pygame.init()
    editor = Editor()
    directory = Path(__file__).resolve().parents[1] / "custom_levels"
    directory.mkdir(parents=True, exist_ok=True)
    filename = "test-thumbnail-preview.orcalevel.json"
    path = directory / filename
    try:
        save_level(path, sample_level())
        editor._draw_level_thumbnail(filename, pygame.Rect(10, 10, 200, 120))
        assert filename in editor.browser_thumbnail_cache
        assert editor.browser_thumbnail_cache[filename][0].get_size() == (200, 120)
    finally:
        path.unlink(missing_ok=True)
        editor.browser_thumbnail_cache.pop(filename, None)
        pygame.quit()


def test_recovery_browser_can_delete_selected_copy(tmp_path) -> None:
    from orca_game.editor.app import Editor

    candidate = tmp_path / "draft.autosave.json"
    candidate.write_text("recovery", encoding="utf-8")
    editor = Editor(create_window=False)
    editor.recovery_candidates = [candidate]
    editor.recovery_index = 0
    editor.dialog = "recovery_delete_confirm"
    editor.dialog_text = "yes"
    editor.message = ""
    editor._find_recovery_files = lambda: []
    editor.finish_dialog()
    assert not candidate.exists()
    assert editor.recovery_candidates == []
    assert editor.dialog == ""


def test_recovery_cleanup_removes_only_copies_older_than_threshold(tmp_path) -> None:
    from orca_game.editor.app import Editor

    old = tmp_path / "old.autosave.json"
    recent = tmp_path / "recent.autosave.json"
    old.write_text("old", encoding="utf-8")
    recent.write_text("recent", encoding="utf-8")
    os.utime(old, (1, 1))
    editor = Editor(create_window=False)
    editor.recovery_candidates = [old, recent]
    editor.recovery_index = 0
    editor.message = ""
    editor._find_recovery_files = lambda: [path for path in (old, recent) if path.exists()]
    removed = editor.cleanup_recovery_files(30)
    assert removed == [old]
    assert not old.exists()
    assert recent.exists()
    assert editor.recovery_candidates == [recent]


def test_editor_draw_order_drag_reorders_objects_within_category() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["platforms"].append({
        "id": "platform-extra", "x": 900, "y": 400, "w": 120, "h": 20,
        "one_way": False, "angle": 0,
    })
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.selected = ("platforms", 0)
    editor.selected_items = {editor.selected}
    editor.message = ""
    editor.reorder_draw_order("platforms", 0, 2)
    assert [item["id"] for item in editor.doc["platforms"]] == [
        "exit-floor", "start-floor", "platform-extra"
    ]
    assert editor.selected == ("platforms", 1)
    assert editor.dirty is True



def test_editor_draw_order_moves_multi_selection_as_a_stable_block() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["platforms"] = [
        {"id": f"platform-{index}", "x": index * 100, "y": 400, "w": 80, "h": 20,
         "one_way": False, "angle": 0.0}
        for index in range(4)
    ]
    editor.selected = ("platforms", 0)
    editor.selected_items = {("platforms", 0), ("platforms", 2)}
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""

    assert editor.reorder_selection("forward") is True
    assert [item["id"] for item in editor.doc["platforms"]] == [
        "platform-1", "platform-0", "platform-3", "platform-2"
    ]
    assert editor.selected_items == {("platforms", 1), ("platforms", 3)}

    editor.reorder_selection("backward")
    assert [item["id"] for item in editor.doc["platforms"]] == [
        "platform-0", "platform-1", "platform-2", "platform-3"
    ]
    editor.reorder_selection("front")
    assert [item["id"] for item in editor.doc["platforms"]] == [
        "platform-1", "platform-3", "platform-0", "platform-2"
    ]
    editor.reorder_selection("back")
    assert [item["id"] for item in editor.doc["platforms"]] == [
        "platform-0", "platform-2", "platform-1", "platform-3"
    ]


def test_editor_context_menu_exposes_all_draw_order_actions() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    assert editor._context_actions() == (
        ("Duplicate", "duplicate"), ("Delete", "delete"),
        ("Bring to front", "front"), ("Send to back", "back"),
        ("Move forward", "forward"), ("Move backward", "backward"),
        ("Properties…", "properties"),
    )



def test_editor_draw_order_boundary_move_is_a_noop() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["platforms"] = [
        {"id": "platform-0", "x": 0, "y": 400, "w": 80, "h": 20, "one_way": False, "angle": 0.0},
        {"id": "platform-1", "x": 100, "y": 400, "w": 80, "h": 20, "one_way": False, "angle": 0.0},
    ]
    editor.selected = ("platforms", 1)
    editor.selected_items = {editor.selected}
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""

    assert editor.reorder_selection("forward") is False
    assert [item["id"] for item in editor.doc["platforms"]] == ["platform-0", "platform-1"]
    assert editor.undo == []
    assert editor.dirty is False


def test_editor_keyboard_cycles_palette_items_and_wraps_with_focus() -> None:
    pygame = pytest.importorskip("pygame")
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.screen = pygame.Surface((1280, 720))
    editor.palette_group = 1
    editor.palette_search = ""
    editor.palette_scroll = 0
    editor.tool = "platform"
    editor.palette_focus_tool = None

    assert editor._cycle_palette_tool(1) is True
    assert editor.tool == "one_way"
    assert editor.palette_focus_tool == "one_way"
    assert editor._cycle_palette_tool(1) is True
    assert editor.tool == "slope"
    assert editor._cycle_palette_tool(1) is True
    assert editor.tool == "platform"
    assert editor._cycle_palette_tool(-1) is True
    assert editor.tool == "slope"


def test_editor_keyboard_palette_navigation_handles_empty_filter() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.palette_group = 1
    editor.palette_search = "no matching palette item"
    editor.tool = "platform"
    editor.palette_focus_tool = "platform"

    assert editor._cycle_palette_tool(1) is False
    assert editor.palette_focus_tool is None
    assert editor.tool == "platform"



def test_editor_draw_order_panel_keyboard_focus_wraps_and_activates() -> None:
    pygame = pytest.importorskip("pygame")
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["platforms"] = [
        {"id": "p0", "x": 0, "y": 400, "w": 80, "h": 20},
        {"id": "p1", "x": 100, "y": 400, "w": 80, "h": 20},
    ]
    editor.doc["hazards"] = [{"id": "h0", "kind": "spikes", "x": 200, "y": 400, "w": 20, "h": 20}]
    editor.screen = pygame.Surface((1280, 720))
    editor.layer_focus_index = None
    editor.layer_scroll = 0
    editor.selected = None
    editor.selected_items = set()
    editor.message = ""

    assert editor._move_layer_focus(1) is True
    assert editor.layer_focus_index == 0
    assert editor._move_layer_focus(-1) is True
    # Wrap to the final entry in the complete canvas-object layer list.
    assert editor.layer_focus_index == len(editor._layer_items()) - 1
    assert editor._move_layer_focus(1) is True
    assert editor.layer_focus_index == 0
    assert editor._activate_layer_focus() is True
    assert editor.selected == ("platforms", 0)
    assert editor.selected_items == {("platforms", 0)}


def test_editor_draw_order_panel_keyboard_focus_handles_empty_layers() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = {key: [] for key in ("platforms", "hazards", "decorations", "enemies", "collectibles")}
    editor.layer_focus_index = 0
    editor.layer_scroll = 4

    assert editor._move_layer_focus(1) is False
    assert editor.layer_focus_index is None
    assert editor.layer_scroll == 0
    assert editor._activate_layer_focus() is False



def test_typed_puzzle_device_graph_validates_and_round_trips() -> None:
    document = sample_level()
    document["puzzle_devices"] = [
        {"id": "reef-bud", "label": "Wake reef bud", "x": 620, "y": 385,
         "initial_state": False, "required": True, "interaction_radius": 112},
        {"id": "bubble-gate", "label": "Open bubble gate", "x": 850, "y": 430,
         "initial_state": False, "required": True,
         "requires": [{"id": "reef-bud", "state": True}]},
    ]
    assert not [issue for issue in validate_level(document) if issue.severity == "error"]
    assert loads_level(dumps_level(document))["puzzle_devices"] == document["puzzle_devices"]


@pytest.mark.parametrize("mutate, message", [
    (lambda devices: devices.append(dict(devices[0])), "duplicate puzzle device id"),
    (lambda devices: devices[1].update(requires=[{"id": "missing"}]), "references missing puzzle device"),
    (lambda devices: devices[0].update(requires=[{"id": "reef-bud"}]), "cannot depend on itself"),
    (lambda devices: devices[1].update(requires=[{"id": "reef-bud"}, {"id": "reef-bud"}]), "repeats dependency"),
    (lambda devices: devices[0].update(initial_state="awake"), "initial_state must be"),
])
def test_typed_puzzle_device_graph_rejects_invalid_records(mutate, message: str) -> None:
    document = sample_level()
    document["puzzle_devices"] = [
        {"id": "reef-bud", "label": "Wake reef bud", "x": 620, "y": 385},
        {"id": "bubble-gate", "label": "Open bubble gate", "x": 850, "y": 430},
    ]
    mutate(document["puzzle_devices"])
    assert any(issue.severity == "error" and message in issue.message
               for issue in validate_level(document))


def test_custom_puzzle_devices_are_editable_and_execute_dependencies() -> None:
    from types import SimpleNamespace
    from orca_game.custom_puzzle import CustomLevelPuzzle

    document = sample_level()
    document["puzzle_devices"] = [
        {"id": "reef-switch", "label": "Reef switch", "x": 300, "y": 360,
         "initial_state": False, "interaction_radius": 120},
        {"id": "gate", "label": "Gate", "x": 350, "y": 360,
         "initial_state": False, "requires": [{"id": "reef-switch", "state": True}]},
    ]
    level = to_campaign_level(document)
    game = Game(custom_level=level, custom_objective={"type": "reach_exit"})
    puzzle = game.puzzle
    actor = SimpleNamespace(x=300.0, y=360.0)

    assert [device.id for device in puzzle.devices] == ["reef-switch", "gate"]
    puzzle.nearest(actor)
    assert puzzle.interact(actor) == "Reef switch activated"
    assert puzzle.states["reef-switch"] is True

    actor.x = 350.0
    puzzle.nearest(actor)
    assert puzzle.interact(actor) == "Gate activated"
    assert puzzle.states["gate"] is True


def test_custom_puzzle_device_dependency_blocks_interaction_until_ready() -> None:
    from types import SimpleNamespace
    from orca_game.custom_puzzle import CustomLevelPuzzle

    puzzle = CustomLevelPuzzle(
        {"type": "reach_exit"},
        devices=[
            {"id": "first", "label": "First", "x": 100, "y": 100},
            {"id": "second", "label": "Second", "x": 110, "y": 100,
             "requires": [{"id": "first", "state": True}]},
        ],
    )
    actor = SimpleNamespace(x=100.0, y=100.0)
    puzzle.nearest(actor)
    assert puzzle.interact(actor) == "First activated"
    actor.x = 110.0
    puzzle.nearest(actor)
    assert puzzle.interact(actor) == "Second activated"
    puzzle.states["first"] = False
    puzzle.nearest(actor)
    assert puzzle.interact(actor) == "This device is still locked by another puzzle mechanism."


def test_editor_selects_and_edits_imported_authored_puzzle_devices() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["puzzle_devices"] = [{"id": "reef-gate", "label": "Reef gate", "x": 180.0, "y": 140.0, "initial_state": False}]
    editor.doc["authored_puzzle"] = {
        "schema_version": 1,
        "campaign_level": 1,
        "puzzle_class": "LevelOnePuzzle",
        "devices": [{
            "id": "reef-switch", "label": "Reef switch", "x": 120.0, "y": 140.0,
            "initial_state": False, "hidden": False, "shootable": True,
            "external": False, "requires": [],
        }],
    }
    editor.selected = None
    editor.selected_items = set()
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""
    editor.inspector_focus_index = None
    editor.inspector_scroll = 0

    assert editor.hit_test((120.0, 140.0)) == ("authored_puzzle_devices", 0)
    editor.selected = ("authored_puzzle_devices", 0)
    editor.selected_items = {editor.selected}
    specs = {field: value for field, _, value, _, _ in editor._inspector_specs()}
    assert specs["shootable"] is True
    requires = next(row for row in editor._inspector_specs() if row[0] == "ep7:refs|selected|requires")
    assert requires[3] == "refs" and "reef-gate" in requires[4]

    editor._apply_inspector_value("label", "Hidden tide relay")
    editor._apply_inspector_value("hidden", True)
    editor._toggle_reference_option("ep7:refs|selected|requires", "reef-gate")
    device = editor.doc["authored_puzzle"]["devices"][0]
    assert device["label"] == "Hidden tide relay"
    assert device["hidden"] is True
    assert device["requires"] == [{"id": "reef-gate", "state": True}]


def test_editor_exposes_and_edits_imported_authored_mechanic_settings() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["authored_puzzle"] = {
        "settings": {
            "interaction_radius": 128.0,
            "phase_period_seconds": 4.2,
            "enabled": True,
            "water_volume": {"x": 20, "y": 30, "w": 400, "h": 120},
        },
        "module_constants": {"MAX_BOUNCES": 3},
    }
    editor.selected = None
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""

    specs = {field: (value, kind) for field, _, value, kind, _ in editor._inspector_specs()}
    assert specs["authored_puzzle.settings.interaction_radius"] == (128.0, "number")
    assert specs["authored_puzzle.settings.enabled"] == (True, "bool")
    assert specs["authored_puzzle.settings.water_volume"][1] == "readonly"
    assert specs["authored_puzzle.module_constants.MAX_BOUNCES"] == (3, "number")

    editor._apply_inspector_value("authored_puzzle.settings.interaction_radius", 144.0)
    assert editor.doc["authored_puzzle"]["settings"]["interaction_radius"] == 144.0
    assert editor.doc["authored_puzzle"]["settings"]["water_volume"] == {
        "x": 20, "y": 30, "w": 400, "h": 120,
    }
    editor._apply_level_property("authored_puzzle.settings.enabled=false")
    assert editor.doc["authored_puzzle"]["settings"]["enabled"] is False


def test_editor_places_and_inspects_puzzle_device_records() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["puzzle_devices"] = []
    editor.tool = "puzzle_device"
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.selected = None
    editor.selected_items = set()
    editor.message = ""

    editor.place((700.0, 360.0))
    assert editor.selected == ("puzzle_devices", 0)
    device = editor.doc["puzzle_devices"][0]
    assert device["x"] == 700.0 and device["y"] == 360.0
    assert device["required"] is True

    editor._apply_inspector_value("label", "Open reef gate")
    editor._apply_inspector_value("requires", '[{"id":"switch-1","state":true}]')
    assert device["label"] == "Open reef gate"
    assert device["requires"] == [{"id": "switch-1", "state": True}]


@pytest.mark.parametrize("number", range(1, 22))
def test_campaign_import_extracts_authored_puzzle_inventory(number: int) -> None:
    authored = create_campaign_level(number)
    document = from_campaign_level(authored)
    inventory = document["authored_puzzle"]

    assert inventory["campaign_level"] == number
    assert inventory["schema_version"] == 1
    assert inventory["editable"] is False
    assert inventory["source_kind"] == "instantiated-authored-puzzle-inventory"
    assert inventory["puzzle_class"].endswith("Puzzle")
    assert inventory["devices"]
    assert inventory["module_constants"]
    assert isinstance(inventory["settings"], dict)
    assert len({device["id"] for device in inventory["devices"]}) == len(inventory["devices"])
    assert all(
        {"id", "label", "x", "y", "initial_state", "hidden", "shootable", "requires"} <= device.keys()
        for device in inventory["devices"]
    )
    restored = loads_level(dumps_level(document))
    assert restored["authored_puzzle"] == inventory
    assert not [
        issue for issue in validate_level(restored)
        if issue.severity == "error"
    ]



def test_custom_movable_object_schema_round_trips_into_level_model() -> None:
    document = sample_level()
    document["movable_objects"] = [{
        "id": "iron-relic",
        "x": 420.0,
        "y": 360.0,
        "w": 64.0,
        "h": 52.0,
        "bounds": [300.0, 620.0, 300.0, 430.0],
        "stops": [[420.0, 360.0], [560.0, 360.0]],
        "snap_radius": 28.0,
        "field_response_tags": ["magnetic", "pushable"],
    }]

    assert not [issue for issue in validate_level(document) if issue.severity == "error"]
    level = to_campaign_level(document)
    assert level.movable_objects == tuple(document["movable_objects"])
    restored = loads_level(dumps_level(document))
    assert restored["movable_objects"] == document["movable_objects"]


def test_custom_movable_object_schema_rejects_invalid_bounds_and_stops() -> None:
    document = sample_level()
    document["movable_objects"] = [{
        "id": "relic", "x": 500, "y": 360, "w": 40, "h": 40,
        "bounds": [600, 400, 300, 420],
        "stops": [[900, 360]],
    }]
    errors = [issue.message for issue in validate_level(document) if issue.severity == "error"]
    assert any("minimums must not exceed maximums" in message for message in errors)
    assert any("outside object bounds" in message for message in errors)




def test_custom_movable_objects_run_push_physics_and_track_authored_stops() -> None:
    document = sample_level()
    document["movable_objects"] = [{
        "id": "iron-relic",
        "x": 420.0,
        "y": 360.0,
        "w": 64.0,
        "h": 52.0,
        "bounds": [300.0, 620.0, 300.0, 430.0],
        "stops": [[420.0, 360.0], [560.0, 360.0]],
        "snap_radius": 28.0,
        "field_response_tags": ["magnetic", "pushable"],
    }]
    game = Game(custom_level=to_campaign_level(document))
    assert game.movable_objects is not None
    assert game.movable_objects.x("iron-relic") == 420.0
    assert game.movable_object_stops == {}

    game.player.x = 400.0
    game.player.y = 340.0
    game.player.vx = 100.0
    game.player.vy = 0.0
    game._step_custom_movable_objects(0.05)

    assert game.movable_objects.x("iron-relic") == pytest.approx(422.75)
    assert game.movable_objects.y("iron-relic") == pytest.approx(360.0)
    assert game.movable_object_stops == {"iron-relic": 0}


def test_custom_movable_object_requirements_use_exact_state_types_for_step_and_collision():
    document = sample_level()
    document["puzzle_devices"] = [{
        "id": "relic-release", "label": "Relic release", "x": 300.0,
        "y": 200.0, "initial_state": True,
    }]
    document["movable_objects"] = [{
        "id": "iron-relic", "x": 420.0, "y": 360.0, "w": 64.0, "h": 52.0,
        "bounds": [300.0, 620.0, 300.0, 430.0],
        "stops": [[420.0, 360.0], [560.0, 360.0]],
        "requires": [{"id": "relic-release", "state": 1}],
    }]
    game = Game(custom_level=to_campaign_level(document))

    # Boolean True must not unlock an object requiring integer state 1.
    game.player.x, game.player.y = 400.0, 340.0
    game.player.vx, game.player.vy = 100.0, 0.0
    game._step_custom_movable_objects(0.05)
    assert game.movable_objects.x("iron-relic") == 420.0

    # The post-physics collision path uses the same typed requirement.
    game.player.x, game.player.y = 330.0, 340.0
    game.player.vx, game.player.vy = 100.0, 0.0
    game._resolve_movable_object_collisions({id(game.player): (300.0, 340.0)})
    assert game.movable_objects.x("iron-relic") == 420.0

    game.puzzle.states["relic-release"] = 1
    game.player.x, game.player.y = 400.0, 340.0
    game.player.vx, game.player.vy = 100.0, 0.0
    game._step_custom_movable_objects(0.05)
    assert game.movable_objects.x("iron-relic") > 420.0

    game.player.x, game.player.y = 330.0, 340.0
    game.player.vx, game.player.vy = 100.0, 0.0
    previous_x = game.movable_objects.x("iron-relic")
    game._resolve_movable_object_collisions({id(game.player): (300.0, 340.0)})
    assert game.movable_objects.x("iron-relic") > previous_x


def test_custom_magnetic_field_requirements_use_exact_state_types():
    data = sample_level()
    data["puzzle_devices"] = [{
        "id": "north-polarity", "label": "North polarity",
        "x": 300.0, "y": 200.0, "initial_state": True,
    }]
    data["movable_objects"] = [{
        "id": "iron-core", "x": 200.0, "y": 200.0, "w": 40.0, "h": 40.0,
        "bounds": [100.0, 500.0, 100.0, 400.0],
        "stops": [[200.0, 200.0], [300.0, 200.0]],
    }]
    data["movable_fields"] = [{
        "id": "north-magnet", "controller_id": "north-polarity",
        "x": 400.0, "y": 200.0, "radius": 400.0, "strength": 120.0,
        "object_ids": ["iron-core"],
        "requires": [{"id": "north-polarity", "state": 1}],
    }]
    game = Game(custom_level=to_campaign_level(data))
    before = game.movable_objects.x("iron-core")

    # The controller state is truthy but has the wrong type for the field gate.
    game._step_custom_movable_objects(0.05)
    assert game.movable_objects.x("iron-core") == before

    game.puzzle.states["north-polarity"] = 1
    game._step_custom_movable_objects(0.05)
    assert game.movable_objects.x("iron-core") > before


def test_custom_movable_objects_are_absent_when_level_has_none() -> None:
    game = Game(custom_level=to_campaign_level(sample_level()))
    assert game.movable_objects is None
    game._step_custom_movable_objects(1.0 / 60.0)
    assert game.movable_object_stops == {}


def test_custom_movable_object_push_respects_solid_platforms() -> None:
    document = sample_level()
    document["platforms"].append({
        "id": "relic-blocker", "x": 454, "y": 300, "w": 40, "h": 120,
        "one_way": False, "angle": 0.0,
    })
    document["movable_objects"] = [{
        "id": "iron-relic", "x": 420, "y": 360, "w": 64, "h": 52,
        "bounds": [300, 620, 300, 430], "stops": [[420, 360], [560, 360]],
        "snap_radius": 28,
    }]
    game = Game(custom_level=to_campaign_level(document))
    game.player.x, game.player.y = 400, 340
    game.player.vx, game.player.vy = 100, 0
    game._step_custom_movable_objects(0.05)
    assert game.movable_objects.x("iron-relic") == 420


def test_custom_magnetic_fields_validate_references_and_drive_movable_objects() -> None:
    data = sample_level()
    data["puzzle_devices"] = [{
        "id": "north-polarity", "label": "North polarity", "x": 300,
        "y": 200, "initial_state": 1,
    }]
    data["movable_objects"] = [{
        "id": "iron-core", "x": 200, "y": 200, "w": 40, "h": 40,
        "bounds": [100, 500, 100, 400], "stops": [[200, 200], [300, 200]],
    }]
    data["movable_fields"] = [{
        "id": "north-magnet", "controller_id": "north-polarity",
        "x": 400, "y": 200, "radius": 400, "strength": 120,
        "object_ids": ["iron-core"], "requires": [],
    }]
    level = to_campaign_level(data)
    game = Game(custom_level=level, custom_objective={"type": "reach_exit"})
    before = game.movable_objects.x("iron-core")
    game._step_custom_movable_objects(0.05)
    assert game.movable_objects.x("iron-core") > before


def test_campaign_import_extracts_radial_magnetic_fields_and_targets() -> None:
    forecourt = from_campaign_level(create_campaign_level(4))
    assert forecourt["movable_fields"] == [{
        "id": "forecourt-relic-field",
        "controller_id": "forecourt-magnet",
        "x": 1650.0, "y": 420.0, "radius": 700.0, "strength": 220.0,
        "object_ids": ["forecourt-iron-relic"], "stop_radius": 18.0, "requires": [],
    }]
    relic = forecourt["movable_objects"][0]
    assert relic["id"] == "forecourt-iron-relic"
    assert relic["x"] == 2050.0 and relic["y"] == 420.0
    assert relic["bounds"] == [1500.0, 2100.0, 380.0, 445.0]
    imported_device_ids = {device["id"] for device in forecourt["puzzle_devices"]}
    assert "forecourt-magnet" in imported_device_ids
    assert {"forecourt-mirror", "forecourt-prism"} <= imported_device_ids

    archive = from_campaign_level(create_campaign_level(5))
    field = archive["movable_fields"][0]
    assert field["id"] == "archive-relic-field"
    assert field["controller_id"] == "archive-polarity-control"
    assert field["requires"] == [{"id": "west-current-gate", "state": True}]
    assert {"archive-polarity-control", "west-current-gate"} <= {
        device["id"] for device in archive["puzzle_devices"]
    }
    restored = loads_level(dumps_level(archive))
    assert restored["movable_fields"] == archive["movable_fields"]
    assert not [issue for issue in validate_level(restored) if issue.severity == "error"]


def test_imported_archive_field_obeys_campaign_activation_gate() -> None:
    document = from_campaign_level(create_campaign_level(5))
    game = Game(custom_level=to_campaign_level(document))
    field = game.movable_objects.fields[0]
    assert field.requires == (("west-current-gate", True),)
    game.puzzle.states["archive-polarity-control"] = 1
    before = game.movable_objects.x("archive-iron-relic")
    game._step_custom_movable_objects(0.05)
    assert game.movable_objects.x("archive-iron-relic") == before
    game.puzzle.states["west-current-gate"] = True
    game._step_custom_movable_objects(0.05)
    assert game.movable_objects.x("archive-iron-relic") > before


def test_magnetic_field_activation_dependencies_are_validated() -> None:
    data = sample_level()
    data["puzzle_devices"] = [{
        "id": "polarity", "label": "Polarity", "x": 300, "y": 200,
        "initial_state": 1,
    }]
    data["movable_objects"] = [{
        "id": "iron", "x": 200, "y": 200, "w": 40, "h": 40,
        "bounds": [100, 500, 100, 400], "stops": [[200, 200]],
    }]
    data["movable_fields"] = [{
        "id": "magnet", "controller_id": "polarity", "x": 400, "y": 200,
        "radius": 400, "strength": 120, "object_ids": ["iron"],
        "requires": [{"id": "missing-gate", "state": True}],
    }]
    errors = [issue.message for issue in validate_level(data) if issue.severity == "error"]
    assert any("activation dependency references missing device" in message for message in errors)


def test_custom_magnetic_field_rejects_missing_controller_and_object() -> None:
    data = sample_level()
    data["movable_objects"] = [{
        "id": "iron-core", "x": 200, "y": 200, "w": 40, "h": 40,
        "bounds": [100, 500, 100, 400],
    }]
    data["movable_fields"] = [{
        "id": "north-magnet", "controller_id": "missing-switch",
        "x": 400, "y": 200, "radius": 400, "strength": 120,
        "object_ids": ["missing-core"],
    }]
    messages = [issue.message for issue in validate_level(data) if issue.severity == "error"]
    assert any("missing controller" in message for message in messages)
    assert any("missing movable object" in message for message in messages)


def test_editor_places_selects_and_edits_magnetic_fields() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["puzzle_devices"] = [{"id": "switch-a", "label": "Switch", "x": 100, "y": 100, "initial_state": 1}]
    editor.doc["movable_objects"] = [{"id": "core-a", "x": 200, "y": 100, "w": 30, "h": 30, "bounds": [100, 400, 50, 300]}]
    editor.doc["movable_fields"] = []
    editor.undo, editor.redo = [], []
    editor.dirty, editor.message = False, ""
    editor.selected = None
    editor.selected_items = set()
    editor.tool = "magnetic_field"
    editor.place((250, 120))
    assert editor.selected == ("movable_fields", 0)
    field = editor.doc["movable_fields"][0]
    assert field["controller_id"] == "switch-a"
    assert field["object_ids"] == ["core-a"]
    assert editor.hit_test((field["x"], field["y"])) == ("movable_fields", 0)
    assert editor.hit_test((200, 100)) == ("movable_objects", 0)
    specs = {spec[0]: spec for spec in editor._inspector_specs()}
    assert specs["controller_id"][3] == "enum"
    assert specs["controller_id"][4] == ("switch-a",)
    assert specs["ep7:refs|selected|object_ids"][3] == "refs"
    assert specs["ep7:refs|selected|object_ids"][4] == ("core-a",)
    assert specs["ep7:refs|selected|requires"][3] == "refs"
    editor._toggle_reference_option("ep7:refs|selected|requires", "switch-a")
    assert field["object_ids"] == ["core-a"]
    assert field["requires"] == [{"id": "switch-a", "state": True}]


def test_editor_requires_controller_and_object_before_field_placement() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["puzzle_devices"] = []
    editor.doc["movable_objects"] = []
    editor.doc["movable_fields"] = []
    editor.tool = "magnetic_field"
    editor.message = ""
    editor.place((250, 120))
    assert editor.doc["movable_fields"] == []
    assert "Add a puzzle device" in editor.message


def test_custom_puzzle_device_can_require_a_movable_object_stop() -> None:
    from types import SimpleNamespace

    document = sample_level()
    document["movable_objects"] = [{
        "id": "iron-relic", "x": 420, "y": 360, "w": 64, "h": 52,
        "bounds": [300, 620, 300, 430], "stops": [[420, 360], [560, 360]],
    }]
    document["puzzle_devices"] = [{
        "id": "relic-gate", "label": "Relic gate", "x": 700, "y": 360,
        "requires": [{"id": "object:iron-relic", "state": 1}],
    }]
    assert not [issue for issue in validate_level(document) if issue.severity == "error"]
    level = to_campaign_level(document)
    puzzle = CustomLevelPuzzle(
        {"type": "reach_exit"}, devices=level.puzzle_devices,
        movable_object_ids=[item["id"] for item in level.movable_objects],
    )
    actor = SimpleNamespace(x=700.0, y=360.0)
    puzzle.nearest(actor)
    assert puzzle.interact(actor) == "This device is still locked by another puzzle mechanism."

    puzzle.set_movable_object_stops({"iron-relic": 1})
    puzzle.nearest(actor)
    assert puzzle.interact(actor) == "Relic gate activated"


def test_custom_puzzle_validation_rejects_missing_movable_object_dependency() -> None:
    document = sample_level()
    document["puzzle_devices"] = [{
        "id": "relic-gate", "label": "Relic gate", "x": 700, "y": 360,
        "requires": [{"id": "object:missing-relic", "state": 0}],
    }]
    errors = [issue.message for issue in validate_level(document) if issue.severity == "error"]
    assert any("references missing movable object" in message for message in errors)


def test_renderer_draws_custom_movable_objects_and_authored_routes() -> None:
    import pygame
    from orca_game.renderer import Renderer

    pygame.font.init()
    document = sample_level()
    document["movable_objects"] = [{
        "id": "iron-relic", "x": 420, "y": 360, "w": 64, "h": 52,
        "bounds": [300, 620, 300, 430], "stops": [[420, 360], [560, 360]],
    }]
    game = Game(custom_level=to_campaign_level(document))
    renderer = Renderer.__new__(Renderer)
    renderer.width = 960
    renderer.height = 540
    renderer.small_font = pygame.font.Font(None, 20)
    screen = pygame.Surface((960, 540))
    renderer._draw_custom_movable_objects(screen, game)
    centre_x, centre_y = game.camera.world_to_screen(420, 360)
    assert screen.get_at((round(centre_x), round(centre_y)))[:3] == (157, 145, 190)


def test_level_six_ecosystem_fields_import_and_run_in_custom_runtime() -> None:
    authored = create_campaign_level(6)
    document = from_campaign_level(authored)
    assert len(document["ecosystem_fields"]) == 2
    assert {field["id"] for field in document["ecosystem_fields"]} == {
        "colossus-west-attractor", "colossus-east-repeller",
    }
    west = next(field for field in document["ecosystem_fields"] if field["id"] == "colossus-west-attractor")
    east = next(field for field in document["ecosystem_fields"] if field["id"] == "colossus-east-repeller")
    assert (west["source_id"], west["source_value"]) == ("colossus-attractor", 1)
    assert (east["source_id"], east["source_value"]) == ("colossus-repeller", 2)
    core = next(item for item in document["movable_objects"] if item["id"] == "colossus-magnetic-core")
    assert set(core["field_response_tags"]) == {"attractible", "repellible"}
    restored = loads_level(dumps_level(document))
    assert restored["ecosystem_fields"] == document["ecosystem_fields"]
    imported = to_campaign_level(restored)
    assert imported.ecosystem_fields == tuple(document["ecosystem_fields"])

    game = Game(custom_level=imported, custom_objective={"type": "reach_exit"})
    game.puzzle.states["colossus-attractor"] = 1
    before = game.movable_objects.x("colossus-magnetic-core")
    game._step_custom_movable_objects(0.05)
    after = game.movable_objects.x("colossus-magnetic-core")
    assert after < before


def test_ecosystem_field_validation_rejects_unknown_response_tags() -> None:
    document = from_campaign_level(create_campaign_level(6))
    document["ecosystem_fields"][0]["targets"] = ["not-a-response-tag"]
    issues = validate_level(document)
    assert any(issue.severity == "error" and "ecosystem_fields" in (issue.object_id or "") for issue in issues)



def test_ecosystem_field_validation_rejects_missing_sources_and_unmatched_targets() -> None:
    document = from_campaign_level(create_campaign_level(6))
    document["ecosystem_fields"][0]["source_id"] = "missing-coil"
    document["ecosystem_fields"][1]["targets"] = ["lureable"]
    errors = [issue.message for issue in validate_level(document) if issue.severity == "error"]
    assert any("missing source device" in message for message in errors)
    assert any("compatible response tags" in message for message in errors)


def test_level_six_current_zones_are_extracted_and_state_gated() -> None:
    authored = create_campaign_level(6)
    document = from_campaign_level(authored)
    zones = {zone["id"]: zone for zone in document["current_zones"]}
    assert set(zones) == {"colossus-upper-current", "colossus-lower-current"}
    assert zones["colossus-upper-current"]["requires"] == [{"id": "engine-valve-a", "state": True}]
    assert zones["colossus-lower-current"]["requires"] == [{"id": "engine-valve-b", "state": True}]
    level = to_campaign_level(loads_level(dumps_level(document)))
    assert level.current_zones == tuple(document["current_zones"])
    game = Game(custom_level=level, custom_objective={"type": "reach_exit"})
    game.player.x, game.player.y = 5600, 330
    game.puzzle.states["engine-valve-a"] = False
    game._update_custom_currents(game.player)
    assert (game.player.current_flow_x, game.player.current_flow_y) == (0.0, 0.0)
    game.puzzle.states["engine-valve-a"] = True
    game._update_custom_currents(game.player)
    assert (game.player.current_flow_x, game.player.current_flow_y) == (90.0, -12.0)
    game.player.x, game.player.y = 6000, 330
    game.puzzle.states["engine-valve-a"] = True
    game.puzzle.states["engine-valve-b"] = True
    game._update_custom_currents(game.player)
    assert (game.player.current_flow_x, game.player.current_flow_y) == (105.0, 12.0)


def test_current_zone_validation_rejects_missing_valve_device() -> None:
    document = from_campaign_level(create_campaign_level(6))
    document["current_zones"][0]["requires"][0]["id"] = "missing-valve"
    issues = validate_level(document)
    assert any(issue.severity == "error" and "missing puzzle device" in issue.message for issue in issues)

def test_puzzle_device_validation_rejects_dependency_cycles() -> None:
    data = sample_level()
    data["puzzle_devices"] = [
        {"id": "switch-a", "label": "Switch A", "x": 400, "y": 350,
         "initial_state": False, "requires": [{"id": "switch-b", "state": True}]},
        {"id": "switch-b", "label": "Switch B", "x": 600, "y": 350,
         "initial_state": False, "requires": [{"id": "switch-a", "state": True}]},
    ]
    assert any(
        issue.severity == "error" and "dependency cycle" in issue.message
        for issue in validate_level(data)
    )


def test_puzzle_device_validation_accepts_acyclic_dependency_chain() -> None:
    data = sample_level()
    data["puzzle_devices"] = [
        {"id": "switch-a", "label": "Switch A", "x": 400, "y": 350,
         "initial_state": True},
        {"id": "switch-b", "label": "Switch B", "x": 600, "y": 350,
         "initial_state": False, "requires": [{"id": "switch-a", "state": True}]},
        {"id": "switch-c", "label": "Switch C", "x": 800, "y": 350,
         "initial_state": False, "requires": [{"id": "switch-b", "state": True}]},
    ]
    assert not [
        issue for issue in validate_level(data)
        if issue.severity == "error"
    ]


def test_puzzle_device_validation_rejects_negative_movable_stop_index() -> None:
    data = sample_level()
    data["movable_objects"] = [{
        "id": "relic", "x": 500, "y": 350, "w": 40, "h": 40,
        "bounds": [400, 700, 300, 500], "stops": [[450, 350], [650, 350]],
        "snap_radius": 30, "field_response_tags": [],
    }]
    data["puzzle_devices"] = [{
        "id": "gate", "label": "Gate", "x": 900, "y": 350,
        "initial_state": False,
        "requires": [{"id": "object:relic", "state": -1}],
    }]
    assert any(
        issue.severity == "error" and "non-negative integer stop index" in issue.message
        for issue in validate_level(data)
    )

def test_puzzle_device_validation_rejects_out_of_range_movable_stop_index() -> None:
    data = sample_level()
    data["movable_objects"] = [{
        "id": "relic", "x": 500, "y": 350, "w": 40, "h": 40,
        "bounds": [400, 700, 300, 500], "stops": [[450, 350], [650, 350]],
        "snap_radius": 30, "field_response_tags": [],
    }]
    data["puzzle_devices"] = [{
        "id": "gate", "label": "Gate", "x": 900, "y": 350,
        "initial_state": False,
        "requires": [{"id": "object:relic", "state": 2}],
    }]
    assert any(
        issue.severity == "error" and "outside movable object" in issue.message
        for issue in validate_level(data)
    )

def test_current_zone_validation_rejects_non_device_state_types() -> None:
    document = from_campaign_level(create_campaign_level(6))
    document["current_zones"][0]["requires"][0]["state"] = "true"
    issues = validate_level(document)
    assert any(
        issue.severity == "error" and "required state must be boolean or integer" in issue.message
        for issue in issues
    )


def test_current_zone_validation_rejects_duplicate_requirements() -> None:
    document = from_campaign_level(create_campaign_level(6))
    requirement = {"id": "engine-valve-a", "state": True}
    document["current_zones"][0]["requires"] = [requirement, dict(requirement)]
    issues = validate_level(document)
    assert any(
        issue.severity == "error" and "repeats activation dependency" in issue.message
        for issue in issues
    )


def test_ecosystem_field_validation_rejects_float_device_state_references() -> None:
    document = from_campaign_level(create_campaign_level(6))
    document["ecosystem_fields"][0]["source_value"] = 1.5
    issues = validate_level(document)
    assert any(
        issue.severity == "error" and "source_value must match" in issue.message
        for issue in issues
    )


def test_level_seven_echo_surfaces_import_and_custom_sonar_reveal() -> None:
    document = from_campaign_level(create_campaign_level(7))
    assert len(document["echo_surfaces"]) == 5
    assert document["sonar_range"] == 760.0
    assert {surface["material"] for surface in document["echo_surfaces"]} == {"stone", "hollow", "absorbing"}
    level = to_campaign_level(loads_level(dumps_level(document)))
    game = Game(custom_level=level)
    game.player.x, game.player.y = 2100, 250
    game.puzzle.sonar(game.player)
    assert "memory-west-stone" in game.puzzle.revealed_surfaces
    assert any(device.id in game.puzzle.revealed for device in game.puzzle.devices if device.hidden)


def test_level_eight_echo_surfaces_and_current_corridors_import() -> None:
    document = from_campaign_level(create_campaign_level(8))
    assert len(document["echo_surfaces"]) == 3
    assert document["sonar_range"] == 820.0
    assert len(document["current_zones"]) == 3
    assert document["current_zones"][0]["requires"] == [{"id": "basalt-baffle-a", "state": 1}]
    level = to_campaign_level(loads_level(dumps_level(document)))
    game = Game(custom_level=level)
    game.player.x, game.player.y = 600, 300
    game.puzzle.states["basalt-baffle-a"] = 0
    game._update_custom_currents(game.player)
    assert (game.player.current_flow_x, game.player.current_flow_y) == (0.0, 0.0)
    game.puzzle.states["basalt-baffle-a"] = 1
    game._update_custom_currents(game.player)
    assert (game.player.current_flow_x, game.player.current_flow_y) == (110.0, 0.0)


def test_echo_surface_validation_rejects_unknown_material_and_duplicate_ids() -> None:
    document = from_campaign_level(create_campaign_level(7))
    document["echo_surfaces"][0]["material"] = "metal"
    document["echo_surfaces"][1]["id"] = document["echo_surfaces"][0]["id"]
    errors = [issue.message for issue in validate_level(document) if issue.severity == "error"]
    assert any("unsupported echo material" in message for message in errors)
    assert any("duplicate echo surface id" in message for message in errors)

def test_editor_exposes_draggable_state_indexed_mirror_normal_handle() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["puzzle_devices"] = [{
        "id": "test-mirror", "label": "Mirror", "x": 200.0, "y": 100.0,
        "initial_state": 1,
    }]
    editor.doc["light_network"] = {
        "sources": [], "receivers": [], "obstacles": [], "prisms": [],
        "mirrors": [{
            "deviceId": "test-mirror", "x": 200.0, "y": 100.0,
            "radius": 26.0, "normals": [[1.0, 0.0], [1.0, 0.0]],
        }],
    }
    editor.selected = ("light_mirrors", 0)
    editor.zoom = 1.0
    editor.camera_x = editor.camera_y = 0.0
    editor.snap = False

    handle = (190 + 200 + 47, 42 + 100)
    assert editor.light_normal_handle_at(handle) == (0, 1)
    editor.light_normal_drag = (0, 1)
    editor._apply_light_normal_drag((190 + 200, 42 + 150))
    assert editor.doc["light_network"]["mirrors"][0]["normals"][1] == pytest.approx(
        [0.0, 1.0], abs=0.02,
    )


def test_levels_thirteen_and_nineteen_extract_authored_light_networks() -> None:
    from orca_game.world import create_campaign_level

    level_thirteen = from_campaign_level(create_campaign_level(13))
    network_thirteen = level_thirteen["light_network"]
    assert {item["deviceId"] for item in network_thirteen["mirrors"]} == {
        "shore-mirror", "blue-mirror", "aurora-mirror",
    }
    assert {item["id"] for item in network_thirteen["receivers"]} == {
        "shore-prism", "shore-ice-prism", "frost-prism", "aurora-prism",
    }
    assert len(network_thirteen["prisms"]) == 1
    assert network_thirteen["obstacles"] == []
    assert network_thirteen["sources"][0]["direction"] == [520.0, 115.0]
    assert not [issue for issue in validate_level(level_thirteen) if issue.severity == "error"]

    level_nineteen = from_campaign_level(create_campaign_level(19))
    network_nineteen = level_nineteen["light_network"]
    assert network_nineteen["sources"][0]["id"] == "fjord-lantern"
    assert network_nineteen["mirrors"][0]["deviceId"] == "fjord-gate"
    assert network_nineteen["receivers"][0]["id"] == "fjord-prism"
    assert network_nineteen["sources"][0]["direction"] == [600.0, 125.0]
    assert network_nineteen["obstacles"] == []
    assert not [issue for issue in validate_level(level_nineteen) if issue.severity == "error"]


def test_level_four_light_network_is_extracted_as_editable_typed_data() -> None:
    document = from_campaign_level(create_campaign_level(4))
    network = document["light_network"]
    assert len(network["sources"]) == 5
    assert len(network["mirrors"]) == 4
    assert len(network["receivers"]) == 4
    assert network["maxBounces"] == 2
    assert {source["id"] for source in network["sources"]} >= {
        "forecourt-lantern", "gallery-lantern", "court-lantern", "statue-eye-beam",
    }
    assert {mirror["deviceId"] for mirror in network["mirrors"]} >= {
        "forecourt-mirror", "gallery-mirror", "court-mirror", "sentinel-deflector",
    }
    assert any(item["id"] == "sentinel-shield" for item in document["movable_objects"])
    assert "sentinel-shield" in {item["object_id"] for item in network["obstacles"]}
    assert not [issue for issue in validate_level(document) if issue.severity == "error"]

    level = to_campaign_level(loads_level(dumps_level(document)))
    assert level.light_network == network
    assert loads_level(dumps_level(document))["light_network"] == network


def test_custom_light_network_updates_receivers_and_respects_movable_obstacles() -> None:
    network = {
        "maxBounces": 2,
        "maxSegments": 16,
        "sources": [{
            "id": "test-lantern", "x": 20.0, "y": 50.0,
            "direction": [1.0, 0.0], "maxDistance": 300.0,
            "color": "#9feaff", "harmful": True, "hazardWidth": 14.0,
        }],
        "mirrors": [],
        "receivers": [{"id": "test-receiver", "x": 200.0, "y": 50.0, "radius": 12.0}],
        "obstacles": [],
    }
    puzzle = CustomLevelPuzzle(
        {"type": "complete_devices", "required_states": [{"id": "test-receiver", "state": True}]},
        devices=[{"id": "test-receiver", "x": 200.0, "y": 50.0, "initial_state": False}],
        light_network=network,
    )

    puzzle.update_light_network()
    assert puzzle.states["test-receiver"] is True
    assert puzzle.completed is True
    assert puzzle.beam_segments
    assert puzzle.beam_segments[0]["harmful"] is True

    puzzle.update_light_network([{
        "id": "movable-shield", "x": 90.0, "y": 35.0,
        "w": 20.0, "h": 30.0, "blocksLight": True,
    }])
    assert puzzle.states["test-receiver"] is False
    assert puzzle.completed is False
    assert puzzle.beam_segments[-1]["hit_type"] == "obstacle"


def test_game_executes_custom_light_network_against_live_movable_objects() -> None:
    document = sample_level()
    document["objective"] = {
        "type": "complete_devices",
        "required_states": [{"id": "test-receiver", "state": True}],
    }
    document["puzzle_devices"] = [{
        "id": "test-receiver", "label": "Test receiver",
        "x": 200.0, "y": 50.0, "initial_state": False,
    }]
    document["movable_objects"] = [{
        "id": "movable-shield", "x": 150.0, "y": 50.0,
        "w": 20.0, "h": 30.0, "bounds": [150.0, 300.0, 50.0, 50.0],
        "stops": [[150.0, 50.0], [300.0, 50.0]], "snap_radius": 18.0,
    }]
    document["light_network"] = {
        "maxBounces": 2, "maxSegments": 16,
        "sources": [{
            "id": "test-lantern", "x": 20.0, "y": 50.0,
            "direction": [1.0, 0.0], "maxDistance": 300.0,
            "color": "#9feaff", "harmful": True, "hazardWidth": 14.0,
        }],
        "mirrors": [],
        "receivers": [{"id": "test-receiver", "x": 200.0, "y": 50.0, "radius": 12.0}],
        "obstacles": [{"object_id": "movable-shield", "blocksLight": True}],
    }
    game = Game(
        custom_level=to_campaign_level(document),
        custom_objective=document["objective"],
        custom_puzzle_devices=tuple(document["puzzle_devices"]),
    )

    game._update_custom_light_network()
    assert game.puzzle.states["test-receiver"] is False
    assert game.puzzle.beam_segments[-1]["hit_type"] == "obstacle"

    game.movable_objects.positions["movable-shield"]["x"] = 300.0
    game._update_custom_light_network()
    assert game.puzzle.states["test-receiver"] is True
    assert game.puzzle.completed is True
    assert any(segment["harmful"] for segment in game.puzzle.beam_segments)


def test_light_network_validation_rejects_broken_device_and_object_references() -> None:
    document = from_campaign_level(create_campaign_level(4))
    document["light_network"]["mirrors"][0]["deviceId"] = "missing-mirror"
    document["light_network"]["obstacles"][0]["object_id"] = "missing-shield"
    issues = [issue.message for issue in validate_level(document) if issue.severity == "error"]
    assert any("missing puzzle device" in message for message in issues)
    assert any("missing movable object" in message for message in issues)

    document = from_campaign_level(create_campaign_level(4))
    document["light_network"]["maxSegments"] = 129
    assert any(
        issue.severity == "error" and "maxSegments" in issue.message
        for issue in validate_level(document)
    )


def test_editor_exposes_light_network_controls_without_json_object_editing() -> None:
    document = from_campaign_level(create_campaign_level(4))
    editor = Editor(create_window=False)
    editor.doc = document
    editor.selected = None
    specs = {item[0]: item for item in editor._inspector_specs()}
    assert specs["light_network.maxBounces"][3] == "number"
    assert specs["light_network.maxSegments"][3] == "number"
    for section in ("sources", "mirrors", "receivers"):
        assert specs[f"ep7:readonly:light_network.{section}"][3] == "readonly"
    assert specs["ep7:add|network|obstacles"][3] == "sequence_add"
    editor._apply_inspector_value("light_network.maxBounces", 1)
    assert editor.doc["light_network"]["maxBounces"] == 1
    editor._apply_inspector_value("light_network.maxSegments", 129)
    assert editor.doc["light_network"]["maxSegments"] == 64
    assert "from 1 to 128" in editor.message
    editor.selected = ("light_sources", 0)
    source_rows = {row[0]: row for row in editor._inspector_specs()}
    assert "ep7:value|selected|direction.0" in source_rows
    assert not any(row[3] == "text" and row[0].startswith("light_network.") for row in editor._inspector_specs())



def test_load_level_normalizes_optional_collections_and_preserves_extensions(tmp_path) -> None:
    document = sample_level()
    document["future_extension"] = {"enabled": True}
    source = tmp_path / "legacy.orcalevel.json"
    source.write_text(dumps_level(document), encoding="utf-8")

    loaded = load_level(source)
    for key in (
        "puzzle_devices", "movable_objects", "movable_fields", "ecosystem_fields",
        "current_zones", "echo_surfaces", "hazards", "decorations", "enemies",
        "collectibles",
    ):
        assert loaded[key] == document.get(key, [])
    assert loaded["future_extension"] == {"enabled": True}
    assert "puzzle_devices" not in document
    assert normalize_document(document)["future_extension"] == document["future_extension"]


def test_validation_warns_about_gaps_spawn_proximity_embedded_and_bounds() -> None:
    data = sample_level()
    data["enemies"][0]["x"] = 90
    data["enemies"][0]["y"] = 430
    data["hazards"][0].update({"x": 4700, "y": 410})
    data["collectibles"][0].update({"x": 120, "y": 500})
    data["movable_objects"] = [{
        "id": "off-map-crate", "x": 4900, "y": 350, "w": 40, "h": 40,
        "bounds": [4800, 5000, 300, 400], "stops": [],
    }]
    messages = [issue.message for issue in validate_level(data) if issue.severity == "warning"]
    assert any("platform gap" in message for message in messages)
    assert any("close to the player start" in message for message in messages)
    assert any("close to the exit" in message for message in messages)
    assert any("embedded inside solid platform" in message for message in messages)
    assert any("off-map-crate extends outside the world" in message for message in messages)


def test_validation_warning_click_selects_the_referenced_object(make_editor) -> None:
    import pygame
    from orca_game.editor.app import INSPECTOR

    data = sample_level()
    data["enemies"][0].update({"x": 90, "y": 430})
    editor = make_editor()
    try:
        editor.doc = data
        editor.draw()
        panel_y = max(450, editor.screen.get_height() - 270)
        issue_index = next(
            index for index, issue in enumerate(validate_level(data)[:8])
            if issue.object_id == "e1" and issue.severity == "warning"
        )
        editor.handle(pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {"pos": (editor.screen.get_width() - INSPECTOR + 20, panel_y + 25 + issue_index * 18), "button": 1},
        ))
        assert editor.selected == ("enemies", 0)
    finally:
        editor.running = False


def test_validation_quick_fixes_place_start_and_attach_enemy(make_editor) -> None:
    data = sample_level()
    data["start"] = {"x": 1800, "y": 120}
    data["enemies"][0]["platform"] = "missing-platform"
    editor = make_editor()
    try:
        editor.doc = data
        assert editor.fix_start_onto_platform()
        start_floor = editor.doc["platforms"][0]
        assert start_floor["x"] <= editor.doc["start"]["x"] <= start_floor["x"] + start_floor["w"]
        assert editor.doc["start"]["y"] == start_floor["y"] - 48

        editor.selected = ("enemies", 0)
        assert editor.fix_enemy_platform()
        assert editor.doc["enemies"][0]["platform"] in {
            platform["id"] for platform in editor.doc["platforms"]
        }
    finally:
        editor.running = False



def test_validation_warns_for_unknown_decoration_kind() -> None:
    data = sample_level()
    data["decorations"] = [{
        "id": "mystery-prop", "kind": "not-a-supported-decoration",
        "x": 900, "y": 360, "scale": 1.0,
    }]
    issues = validate_level(data)
    warning = next(
        issue for issue in issues
        if issue.severity == "warning" and issue.object_id == "mystery-prop"
    )
    assert "unknown decoration kind" in warning.message


def test_validation_bounds_warnings_cover_mechanic_and_surface_objects() -> None:
    data = sample_level()
    data["puzzle_devices"] = [{
        "id": "off-map-switch", "label": "Off map", "x": 4900, "y": 300,
        "initial_state": False, "required": True, "interaction_radius": 100,
        "requires": [],
    }]
    data["current_zones"] = [{
        "id": "off-map-current", "x": 4700, "y": 300, "w": 200, "h": 80,
        "flow_x": 20, "flow_y": 0, "requires": [],
    }]
    data["movable_fields"] = [{
        "id": "off-map-field", "controller_id": "off-map-switch",
        "x": 4790, "y": 300, "radius": 100, "strength": 20,
        "object_ids": ["crate"], "requires": [],
    }]
    data["movable_objects"] = [{
        "id": "crate", "x": 200, "y": 300, "w": 32, "h": 32,
        "bounds": [100, 300, 200, 400], "stops": [], "snap_radius": 24,
        "field_response_tags": ["attractible"],
    }]
    data["ecosystem_fields"] = [{
        "id": "off-map-ecosystem", "center": [4800, 300], "radius": 100,
        "strength": 1, "targets": ["attractible"],
    }]
    data["echo_surfaces"] = [{
        "id": "off-map-echo", "x": 4700, "y": 300, "w": 200, "h": 40,
        "material": "stone",
    }]
    data["surface_profile"] = {
        "waterline_y": 300,
        "holes": [{
            "id": "off-map-opening", "x": 4700, "y": 300, "w": 200, "h": 40,
        }],
    }
    messages = [issue.message for issue in validate_level(data) if issue.severity == "warning"]
    for object_id in (
        "off-map-switch", "off-map-current", "off-map-field",
        "off-map-ecosystem", "off-map-echo", "off-map-opening",
    ):
        assert any(object_id in message and "outside the world" in message for message in messages), (object_id, messages)


def test_checkpoint_collectibles_are_supported_by_custom_runtime() -> None:
    data = sample_level()
    data["collectibles"] = [{
        "id": "checkpoint-a", "kind": "checkpoint", "x": 300, "y": 400,
    }]
    issues = validate_level(data)
    assert not any("checkpoint" in issue.message.lower() for issue in issues)
    level = to_campaign_level(loads_level(dumps_level(data)))
    assert [(item.id, item.kind) for item in level.collectibles] == [("checkpoint-a", "checkpoint")]



def test_unknown_decoration_validation_issue_selects_decoration(make_editor) -> None:
    data = sample_level()
    data["decorations"] = [{
        "kind": "not-a-supported-decoration", "x": 900, "y": 360, "scale": 1.0,
    }]
    editor = make_editor()
    try:
        editor.doc = data
        issues = validate_level(data)
        warning = next(issue for issue in issues if "unknown decoration kind" in issue.message)
        assert editor._selection_for_issue(warning.object_id) == ("decorations", 0)
    finally:
        editor.running = False



def test_custom_puzzle_complete_devices_requires_every_declared_state() -> None:
    from orca_game.custom_puzzle import CustomLevelPuzzle

    puzzle = CustomLevelPuzzle(
        {"type": "complete_devices", "required_states": [
            {"id": "switch-a", "state": True},
            {"id": "switch-b", "state": 2},
        ]},
        devices=[
            {"id": "switch-a", "x": 100, "y": 100},
            {"id": "switch-b", "x": 200, "y": 100, "initial_state": 1},
        ],
    )
    assert puzzle.completed is False
    assert puzzle.progress == (0, 2)
    puzzle.states["switch-a"] = True
    assert puzzle.progress == (1, 2)
    puzzle.states["switch-b"] = 2
    puzzle._refresh_completion()
    assert puzzle.completed is True
    assert puzzle.progress == (2, 2)


def test_campaign_import_uses_required_puzzle_states_as_completion_rule() -> None:
    document = from_campaign_level(create_campaign_level(1))
    required = document["authored_puzzle"]["required_states"]
    if required:
        assert document["objective"]["type"] == "complete_devices"
        assert document["objective"]["required_states"] == required
        assert not [issue for issue in validate_level(document) if issue.severity == "error"]



def test_complete_devices_objective_rejects_missing_or_duplicate_references() -> None:
    data = sample_level()
    data["puzzle_devices"] = [
        {"id": "switch-a", "label": "Switch A", "x": 100, "y": 100},
    ]
    data["objective"] = {
        "type": "complete_devices",
        "required_states": [
            {"id": "switch-a", "state": True},
            {"id": "missing-switch", "state": True},
            {"id": "switch-a", "state": False},
        ],
    }
    messages = [issue.message for issue in validate_level(data) if issue.severity == "error"]
    assert any("references missing puzzle device" in message for message in messages)
    assert any("duplicate required puzzle device" in message for message in messages)


def test_complete_devices_objective_completes_after_interaction() -> None:
    from types import SimpleNamespace
    from orca_game.custom_puzzle import CustomLevelPuzzle

    puzzle = CustomLevelPuzzle(
        {"type": "complete_devices", "required_states": [{"id": "switch-a", "state": True}]},
        devices=[{"id": "switch-a", "label": "Switch A", "x": 100, "y": 100}],
    )
    assert puzzle.completed is False
    puzzle.nearest(SimpleNamespace(x=100.0, y=100.0))
    puzzle.interact()
    assert puzzle.completed is True
    assert puzzle.progress == (1, 1)


@pytest.mark.parametrize(
    "filename",
    [
        "tutorial_reef.orcalevel.json",
        "guardian_arena.orcalevel.json",
        "ruin_colossus_arena.orcalevel.json",
        "enemy_showcase.orcalevel.json",
        "switchgate_reef.orcalevel.json",
    ],
)
def test_documented_example_levels_load_validate_and_convert(filename: str) -> None:
    examples = Path(__file__).resolve().parents[1] / "examples"
    document = load_level(examples / filename)
    errors = [issue for issue in validate_level(document) if issue.severity == "error"]
    assert errors == []
    campaign_level = to_campaign_level(document)
    assert campaign_level.number == 0


def test_switchgate_example_starts_with_incomplete_required_device_objective() -> None:
    examples = Path(__file__).resolve().parents[1] / "examples"
    document = load_level(examples / "switchgate_reef.orcalevel.json")
    level = to_campaign_level(document)
    game = Game(custom_level=level, custom_objective=document["objective"])
    assert game.puzzle.kind == "complete_devices"
    assert game.puzzle.completed is False
    assert game.puzzle.progress == (0, 1)


def test_custom_sequence_objective_requires_order_and_completes_in_order() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "sequence_devices", "steps": [
            {"id": "switch-a", "state": True},
            {"id": "switch-b", "state": True},
        ]},
        devices=[
            {"id": "switch-a", "x": 100, "y": 100},
            {"id": "switch-b", "x": 200, "y": 100},
        ],
    )
    actor_a = type("Actor", (), {"x": 100, "y": 100})()
    actor_b = type("Actor", (), {"x": 200, "y": 100})()
    puzzle.nearest(actor_a)
    puzzle.interact(actor_a)
    assert puzzle.progress == (1, 2)
    puzzle.nearest(actor_b)
    puzzle.interact(actor_b)
    assert puzzle.completed is True
    assert puzzle.progress == (2, 2)


def test_custom_sequence_wrong_step_restarts_and_timeout_resets_progress() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "sequence_devices", "timeout_seconds": 0.5, "steps": [
            {"id": "switch-a", "state": True},
            {"id": "switch-b", "state": True},
        ]},
        devices=[
            {"id": "switch-a", "x": 100, "y": 100},
            {"id": "switch-b", "x": 200, "y": 100},
        ],
    )
    actor_a = type("Actor", (), {"x": 100, "y": 100})()
    actor_b = type("Actor", (), {"x": 200, "y": 100})()
    puzzle.nearest(actor_a)
    puzzle.interact(actor_a)
    assert puzzle.progress == (1, 2)
    puzzle.update(0.6)
    assert puzzle.progress == (0, 2)
    assert puzzle.sequence_failed is True
    puzzle.nearest(actor_a)
    puzzle.interact(actor_a)
    puzzle.nearest(actor_b)
    puzzle.interact(actor_b)
    assert puzzle.completed is True


def test_custom_sequence_can_restart_from_first_step_after_wrong_order() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "sequence_devices", "steps": [
            {"id": "switch-a", "state": True},
            {"id": "switch-b", "state": True},
        ]},
        devices=[
            {"id": "switch-a", "x": 100, "y": 100},
            {"id": "switch-b", "x": 200, "y": 100},
        ],
    )
    actor_a = type("Actor", (), {"x": 100, "y": 100})()
    actor_b = type("Actor", (), {"x": 200, "y": 100})()
    puzzle.nearest(actor_a)
    puzzle.interact(actor_a)
    puzzle.nearest(actor_a)
    puzzle.interact(actor_a)  # second interaction is out of order
    assert puzzle.progress == (0, 2)
    puzzle.nearest(actor_a)
    puzzle.interact(actor_a)
    assert puzzle.progress == (1, 2)
    assert puzzle.states["switch-a"] is True


def test_custom_sequence_wrong_device_resets_all_sequence_states() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "sequence_devices", "steps": [
            {"id": "switch-a", "state": True},
            {"id": "switch-b", "state": True},
        ]},
        devices=[
            {"id": "switch-a", "x": 100, "y": 100},
            {"id": "switch-b", "x": 200, "y": 100},
        ],
    )
    actor_a = type("Actor", (), {"x": 100, "y": 100})()
    actor_b = type("Actor", (), {"x": 200, "y": 100})()
    puzzle.nearest(actor_b)
    puzzle.interact(actor_b)
    assert puzzle.progress == (0, 2)
    assert puzzle.states == {"switch-a": False, "switch-b": False}


def test_sequence_objective_validation_rejects_empty_missing_and_invalid_steps() -> None:
    data = sample_level()
    data["puzzle_devices"] = [{"id": "switch-a", "x": 100, "y": 100}]
    data["objective"] = {"type": "sequence_devices", "steps": [
        {"id": "switch-a", "state": True},
        {"id": "missing", "state": "yes"},
    ], "timeout_seconds": 900}
    errors = [issue.message for issue in validate_level(data) if issue.severity == "error"]
    assert any("missing puzzle device" in message for message in errors)
    assert any("must be bool or int" in message for message in errors)
    assert any("timeout_seconds" in message for message in errors)


def test_sequence_objective_validation_rejects_empty_and_oversized_sequences() -> None:
    data = sample_level()
    data["objective"] = {"type": "sequence_devices", "steps": []}
    assert any("non-empty steps" in issue.message for issue in validate_level(data))
    data["puzzle_devices"] = [{"id": f"switch-{i}", "x": 100, "y": 100} for i in range(65)]
    data["objective"] = {
        "type": "sequence_devices",
        "steps": [{"id": f"switch-{i}", "state": True} for i in range(65)],
    }
    assert any("at most 64 steps" in issue.message for issue in validate_level(data))


def test_editor_can_author_ordered_sequence_and_timeout() -> None:
    from orca_game.editor.app import Editor
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""
    editor._apply_level_property("objective=sequence_devices:switch-a=true,switch-b=2:12")
    assert editor.doc["objective"] == {
        "type": "sequence_devices",
        "steps": [
            {"id": "switch-a", "state": True},
            {"id": "switch-b", "state": 2},
        ],
        "timeout_seconds": 12.0,
    }



def test_puzzle_device_timed_transition_changes_state_after_delay() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "complete_devices", "required_states": [{"id": "gate", "state": True}]},
        devices=[{
            "id": "gate", "label": "Gate", "x": 100, "y": 100,
            "transitions": [{"from_state": True, "to_state": False, "after_seconds": 2.0}],
        }],
    )
    actor = type("Actor", (), {"x": 100, "y": 100})()
    puzzle.nearest(actor)
    puzzle.interact(actor)
    assert puzzle.states["gate"] is True
    assert puzzle.completed is True
    puzzle.update(1.9)
    assert puzzle.states["gate"] is True
    puzzle.update(0.1)
    assert puzzle.states["gate"] is False
    assert puzzle.completed is False


def test_puzzle_device_timed_transition_can_chain_and_rearm() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "reach_exit"},
        devices=[{
            "id": "lamp", "label": "Lamp", "x": 100, "y": 100,
            "transitions": [
                {"from_state": True, "to_state": False, "after_seconds": 1.0},
                {"from_state": False, "to_state": True, "after_seconds": 3.0},
            ],
        }],
    )
    actor = type("Actor", (), {"x": 100, "y": 100})()
    puzzle.nearest(actor)
    puzzle.interact(actor)
    puzzle.update(1.0)
    assert puzzle.states["lamp"] is False
    puzzle.update(2.9)
    assert puzzle.states["lamp"] is False
    puzzle.update(0.1)
    assert puzzle.states["lamp"] is True


def test_puzzle_device_transition_validation_rejects_bad_edges_and_delays() -> None:
    data = sample_level()
    data["puzzle_devices"] = [{
        "id": "gate", "label": "Gate", "x": 100, "y": 100,
        "transitions": [
            {"from_state": True, "to_state": True, "after_seconds": 0.1},
            {"from_state": False, "to_state": 1, "after_seconds": 700},
            {"from_state": False, "to_state": True, "after_seconds": 2},
        ],
    }]
    messages = [issue.message for issue in validate_level(data) if issue.severity == "error"]
    assert any("must change state" in message for message in messages)
    assert any("delay cannot exceed 600" in message for message in messages)
    assert any("multiple transitions from the same state" in message for message in messages)


def test_editor_can_edit_and_validate_timed_puzzle_devices_json() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""
    devices = [{
        "id": "gate", "label": "Gate", "x": 100, "y": 100,
        "transitions": [{"from_state": True, "to_state": False, "after_seconds": 4.0}],
    }]
    editor._apply_level_property("puzzle_devices=" + json.dumps(devices))
    assert editor.doc["puzzle_devices"] == devices
    with pytest.raises(ValueError, match="delay cannot exceed"):
        editor._apply_level_property(
            "puzzle_devices=" + json.dumps([{
                "id": "bad", "label": "Bad", "x": 100, "y": 100,
                "transitions": [{"from_state": True, "to_state": False, "after_seconds": 999}],
            }])
        )


def test_complete_sequence_alias_uses_ordered_states_and_deadline() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "complete_sequence", "timeout_seconds": 0.5, "steps": [
            {"id": "first", "state": True}, {"id": "second", "state": True},
        ]},
        devices=[
            {"id": "first", "x": 100, "y": 100},
            {"id": "second", "x": 200, "y": 100},
        ],
    )
    first = type("Actor", (), {"x": 100, "y": 100})()
    second = type("Actor", (), {"x": 200, "y": 100})()
    puzzle.nearest(first)
    puzzle.interact()
    assert puzzle.progress == (1, 2)
    puzzle.update(0.6)
    assert puzzle.progress == (0, 2)
    assert "timed out" in puzzle.last_hint.lower()
    puzzle.nearest(first)
    puzzle.interact()
    puzzle.nearest(second)
    puzzle.interact()
    assert puzzle.completed is True
    assert puzzle.progress == (2, 2)


def test_timed_device_transition_can_complete_the_next_sequence_step() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "complete_sequence", "steps": [
            {"id": "gate", "state": True}, {"id": "gate", "state": False},
        ]},
        devices=[{
            "id": "gate", "x": 100, "y": 100, "initial_state": False,
            "transitions": [{"from_state": True, "to_state": False, "after_seconds": 0.5}],
        }],
    )
    actor = type("Actor", (), {"x": 100, "y": 100})()
    puzzle.nearest(actor)
    puzzle.interact()
    assert puzzle.progress == (1, 2)
    puzzle.update(0.5)
    assert puzzle.states["gate"] is False
    assert puzzle.completed is True
    assert puzzle.progress == (2, 2)


def test_custom_boss_station_limits_vulnerability_to_window_and_cooldown() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "defeat_boss", "boss_station": {
            "device_id": "station", "active_state": True,
            "window_seconds": 2.0, "cooldown_seconds": 3.0,
        }},
        devices=[{"id": "station", "x": 100, "y": 100}],
    )
    actor = type("Actor", (), {"x": 100, "y": 100})()
    assert puzzle.is_boss_vulnerable() is False
    puzzle.nearest(actor)
    puzzle.interact()
    assert puzzle.is_boss_vulnerable() is True
    puzzle.update_boss_station(2.0)
    assert puzzle.is_boss_vulnerable() is False
    assert puzzle.boss_station_cooldown_remaining == pytest.approx(3.0)
    puzzle.nearest(actor)
    puzzle.interact()  # deactivate while cooling down
    puzzle.update_boss_station(3.0)
    puzzle.nearest(actor)
    puzzle.interact()  # reactivate after cooldown
    assert puzzle.is_boss_vulnerable() is True


def test_boss_station_validation_and_editor_inspector_round_trip() -> None:
    data = sample_level()
    data["boss"] = {"id": "coral-warden"}
    data["objective"] = {"type": "defeat_boss", "boss_station": {
        "device_id": "station", "active_state": True,
        "window_seconds": 4.0, "cooldown_seconds": 5.0,
    }}
    data["puzzle_devices"] = [{
        "id": "station", "label": "Boss station", "x": 4200, "y": 350,
        "transitions": [{"from_state": True, "to_state": False, "after_seconds": 2.0}],
    }]
    assert not [issue for issue in validate_level(data) if issue.severity == "error"]
    data["objective"]["boss_station"]["device_id"] = "missing"
    assert any("boss station references missing puzzle device" in issue.message
               for issue in validate_level(data))

    editor = Editor.__new__(Editor)
    editor.doc = sample_level()
    editor.doc["objective"] = {"type": "defeat_boss"}
    editor.selected = None
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""
    station_specs = {row[0]: row for row in editor._inspector_specs()}
    assert "objective.boss_station" not in station_specs
    assert {
        "objective.boss_station.device_id",
        "objective.boss_station.active_state",
        "objective.boss_station.window_seconds",
        "objective.boss_station.cooldown_seconds",
        "objective.boss_station.x",
        "objective.boss_station.y",
        "objective.boss_station.radius",
    }.issubset(station_specs)
    editor.doc["puzzle_devices"] = [{
        "id": "station", "label": "Boss station", "x": 4200, "y": 350,
        "transitions": [],
    }]
    editor._apply_inspector_value("objective.boss_station.device_id", "station")
    editor._apply_inspector_value("objective.boss_station.active_state", True)
    editor._apply_inspector_value("objective.boss_station.window_seconds", 4.0)
    editor._apply_inspector_value("objective.boss_station.cooldown_seconds", 5.0)
    assert editor.doc["objective"]["boss_station"]["device_id"] == "station"

    editor.doc["puzzle_devices"] = [{
        "id": "station", "label": "Boss station", "x": 4200, "y": 350,
        "transitions": [],
    }]
    editor.selected = ("puzzle_devices", 0)
    editor._apply_inspector_value("transitions", '[{"from_state":true,"to_state":false,"after_seconds":2}]')
    assert editor.doc["puzzle_devices"][0]["transitions"][0]["after_seconds"] == 2


def test_custom_shade_replay_only_activates_configured_nearby_devices() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "complete_devices", "required_states": [{"id": "sigil", "state": True}],
         "shade": {"interactions": ["sigil"]}},
        devices=[{"id": "sigil", "label": "Memory sigil", "x": 120, "y": 120}],
    )
    actor = {"x": 80.0, "y": 80.0, "width": 40.0, "height": 40.0}
    assert puzzle.interact_from_shade("unconfigured", actor) is False
    assert puzzle.states["sigil"] is False
    assert puzzle.interact_from_shade("sigil", actor) is True
    assert puzzle.states["sigil"] is True
    assert puzzle.completed is True


def test_custom_shade_replay_checks_device_requirements_and_range() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "reach_exit", "shade": {"interactions": ["cache"]}},
        devices=[
            {"id": "switch", "label": "Switch", "x": 100, "y": 100},
            {"id": "cache", "label": "Cache", "x": 400, "y": 100,
             "requires": [{"id": "switch", "state": True}]},
        ],
    )
    actor = {"x": 380.0, "y": 80.0, "width": 40.0, "height": 40.0}
    assert puzzle.interact_from_shade("cache", actor) is False
    puzzle.states["switch"] = True
    assert puzzle.interact_from_shade("cache", actor) is True
    assert puzzle.states["cache"] is True
    assert puzzle.interact_from_shade(
        "cache", {"x": 2000.0, "y": 2000.0, "width": 40.0, "height": 40.0}
    ) is False


def test_custom_shade_plate_occupancy_uses_only_playback_actors() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "reach_exit", "shade": {"plates": [{
            "device_id": "plate", "x": 100, "y": 100, "w": 80, "h": 40,
        }]}},
        devices=[{"id": "plate", "label": "Memory plate", "x": 140, "y": 120}],
    )
    puzzle.update_shade_occupancy([])
    assert puzzle.states["plate"] is False
    puzzle.update_shade_occupancy([{
        "x": 120.0, "y": 105.0, "width": 30.0, "height": 30.0,
        "alive": True, "shade": True,
    }])
    assert puzzle.states["plate"] is True
    puzzle.update_shade_occupancy([])
    assert puzzle.states["plate"] is False


def test_editor_places_selects_moves_and_deletes_light_sources() -> None:
    editor = Editor(create_window=False)
    editor.doc = normalize_document(sample_level())
    editor.tool = "light_source"
    editor.place((240, 180))
    sources = editor.doc["light_network"]["sources"]
    assert len(sources) == 1
    source = sources[0]
    assert source["x"] == 240 and source["y"] == 180
    assert editor.selected == ("light_sources", 0)
    assert editor.hit_test((240, 180)) == ("light_sources", 0)
    bounds = editor.object_bounds("light_sources", 0)
    assert bounds is not None and bounds.center == (240, 180)
    editor.nudge_selection(20, -10)
    assert (source["x"], source["y"]) == (260, 170)
    editor.selected_items = {("light_sources", 0)}
    editor.delete_selection()
    assert editor.doc["light_network"]["sources"] == []


def test_editor_places_moves_and_deletes_light_mirrors_and_receivers() -> None:
    editor = Editor(create_window=False)
    editor.doc = normalize_document(sample_level())
    editor.tool = "light_mirror"
    editor.place((320, 220))
    mirror = editor.doc["light_network"]["mirrors"][0]
    mirror_device_id = mirror["deviceId"]
    assert mirror["normals"] == [[1.0, 0.0]]
    assert any(device["id"] == mirror_device_id for device in editor.doc["puzzle_devices"])
    assert editor.selected == ("light_mirrors", 0)
    assert editor.hit_test((320, 220)) == ("light_mirrors", 0)
    editor.nudge_selection(20, -10)
    assert (mirror["x"], mirror["y"]) == (340, 210)
    mirror_device = next(device for device in editor.doc["puzzle_devices"] if device["id"] == mirror_device_id)
    assert (mirror_device["x"], mirror_device["y"]) == (340, 210)

    editor.tool = "light_receiver"
    editor.place((520, 260))
    receiver = editor.doc["light_network"]["receivers"][0]
    receiver_device_id = receiver["id"]
    assert editor.selected == ("light_receivers", 0)
    assert editor.hit_test((520, 260)) == ("light_receivers", 0)
    assert not [issue for issue in validate_level(editor.doc) if issue.severity == "error"]

    editor.selected = ("light_receivers", 0)
    editor.selected_items = {editor.selected}
    editor.delete_selection()
    assert editor.doc["light_network"]["receivers"] == []
    assert all(device["id"] != receiver_device_id for device in editor.doc["puzzle_devices"])
    editor.selected = ("light_mirrors", 0)
    editor.selected_items = {editor.selected}
    editor.delete_selection()
    assert editor.doc["light_network"]["mirrors"] == []
    assert all(device["id"] != mirror_device_id for device in editor.doc["puzzle_devices"])


def test_custom_companion_cycles_modes_and_holds_its_wait_position() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "reach_exit", "companion": {
            "enabled": True, "start": {"x": 100, "y": 100},
            "bounds": [0, 500, 0, 300], "command_radius": 80,
        }},
    )
    actor = type("Actor", (), {
        "x": 90.0, "y": 90.0, "center_x": 100.0, "center_y": 100.0,
        "facing": 1,
    })()
    assert puzzle.interact(actor) == "Companion: hold position."
    wait_position = (puzzle.companion_x, puzzle.companion_y)
    actor.center_x = 350.0
    puzzle.update_companion(0.1, actor)
    assert (puzzle.companion_x, puzzle.companion_y) == wait_position
    actor.center_x = 100.0
    assert puzzle.interact(actor) == "Companion: assist by completing the assigned task."
    assert puzzle.interact(actor) == "Companion: follow."


def test_custom_companion_assist_completes_its_configured_device_task() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "complete_devices",
         "required_states": [{"id": "root-gate", "state": True}],
         "companion": {
             "enabled": True, "start": {"x": 100, "y": 100},
             "bounds": [0, 500, 0, 300], "command_radius": 80,
             "speed": 200, "task_range": 12,
             "task": {"x": 200, "y": 100, "device_id": "root-gate",
                      "state": True, "hint": "The companion opens the root gate."},
         }},
        devices=[{"id": "root-gate", "x": 200, "y": 100}],
    )
    actor = type("Actor", (), {
        "x": 90.0, "y": 90.0, "center_x": 100.0, "center_y": 100.0,
        "facing": 1,
    })()
    puzzle.interact(actor)  # wait
    puzzle.interact(actor)  # assist
    for _ in range(8):
        puzzle.update_companion(0.1, actor)
    assert puzzle.states["root-gate"] is True
    assert puzzle.completed is True
    assert puzzle.companion_mode == "follow"
    assert puzzle.last_hint == "The companion opens the root gate."


def test_custom_companion_is_opt_in_and_does_not_change_default_puzzles() -> None:
    puzzle = CustomLevelPuzzle({"type": "reach_exit"})
    assert puzzle.companion_enabled is False
    assert puzzle.companion_mode == "follow"
    assert puzzle.interact(type("Actor", (), {
        "x": 100.0, "y": 100.0, "center_x": 100.0, "center_y": 100.0,
        "facing": 1,
    })()) == "There is no puzzle device within reach."


def test_custom_companion_task_respects_device_prerequisites() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "complete_devices",
         "required_states": [{"id": "root-gate", "state": True}],
         "companion": {
             "enabled": True, "start": {"x": 100, "y": 100},
             "bounds": [0, 500, 0, 300], "command_radius": 118,
             "speed": 200, "task_range": 12,
             "task": {"x": 200, "y": 100, "device_id": "root-gate",
                      "state": True},
         }},
        devices=[
            {"id": "root-key", "x": 50, "y": 100},
            {"id": "root-gate", "x": 200, "y": 100,
             "requires": [{"id": "root-key", "state": True}]},
        ],
    )
    actor = type("Actor", (), {
        "x": 90.0, "y": 90.0, "center_x": 100.0, "center_y": 100.0,
        "facing": 1,
    })()

    puzzle.interact(actor)  # wait
    puzzle.interact(actor)  # assist
    for _ in range(8):
        puzzle.update_companion(0.1, actor)

    assert puzzle.states["root-gate"] is False
    assert puzzle.completed is False
    assert puzzle.companion_mode == "follow"
    assert "prerequisite" in puzzle.last_hint

    puzzle.states["root-key"] = True
    puzzle.interact(actor)  # wait
    puzzle.interact(actor)  # assist
    for _ in range(8):
        puzzle.update_companion(0.1, actor)

    assert puzzle.states["root-gate"] is True
    assert puzzle.completed is True


def test_custom_companion_follows_the_diver_who_issued_the_command() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "reach_exit", "companion": {
            "enabled": True, "start": {"x": 200, "y": 100},
            "bounds": [0, 1000, 0, 300], "command_radius": 118,
            "speed": 200, "follow_distance": 98,
        }},
    )
    player_one = type("Actor", (), {
        "x": 800.0, "y": 100.0, "center_x": 810.0, "center_y": 110.0,
        "facing": 1,
    })()
    partner = type("Actor", (), {
        "x": 290.0, "y": 90.0, "center_x": 300.0, "center_y": 100.0,
        "facing": 1,
    })()

    puzzle.interact(partner)  # wait
    puzzle.interact(partner)  # assist
    puzzle.interact(partner)  # follow, retaining partner ownership
    puzzle.update_companion(0.1, player_one)

    assert puzzle.companion_owner is partner
    assert puzzle.companion_x == pytest.approx(202.0)
    assert puzzle.companion_y == pytest.approx(82.0)



def test_custom_companion_occupancy_plate_activates_and_releases() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "complete_devices",
         "required_states": [{"id": "companion-plate", "state": True}],
         "companion": {
             "enabled": True, "start": {"x": 100, "y": 100},
             "bounds": [0, 500, 0, 300],
             "plates": [{
                 "device_id": "companion-plate",
                 "x": 80, "y": 85, "w": 40, "h": 30,
                 "active_state": True, "inactive_state": False,
             }],
         }},
        devices=[{"id": "companion-plate", "x": 100, "y": 100}],
    )
    diver = type("Actor", (), {
        "x": 400.0, "y": 200.0, "center_x": 410.0, "center_y": 210.0,
        "facing": 1,
    })()
    puzzle.companion_mode = "wait"
    puzzle.companion_wait_position = (100.0, 100.0)

    puzzle.update_companion(0.1, diver)

    assert puzzle.states["companion-plate"] is True
    assert puzzle.completed is True

    puzzle.companion_wait_position = (300.0, 200.0)
    for _ in range(30):  # the companion walks at a bounded speed
        puzzle.update_companion(0.1, diver)

    assert puzzle.states["companion-plate"] is False
    assert puzzle.completed is False


def test_custom_companion_occupancy_plate_ignores_unknown_devices() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "reach_exit", "companion": {
            "enabled": True, "start": {"x": 100, "y": 100},
            "plates": [{"device_id": "missing", "x": 80, "y": 80, "w": 40, "h": 40}],
        }},
    )
    diver = type("Actor", (), {
        "x": 100.0, "y": 100.0, "center_x": 110.0, "center_y": 110.0,
        "facing": 1,
    })()
    puzzle.update_companion(0.1, diver)
    assert puzzle.states == {}


def test_custom_companion_configuration_validation_accepts_valid_task_and_plates() -> None:
    data = sample_level()
    data["puzzle_devices"] = [
        {"id": "root-gate", "label": "Root gate", "x": 200, "y": 100},
        {"id": "pressure-plate", "label": "Pressure plate", "x": 300, "y": 100},
    ]
    data["objective"] = {
        "type": "complete_devices",
        "required_states": [{"id": "root-gate", "state": True}],
        "companion": {
            "enabled": True, "start": {"x": 100, "y": 100},
            "bounds": [0, 1000, 0, 500], "command_radius": 90,
            "follow_distance": 80, "speed": 180, "recover_distance": 1200,
            "task_range": 20,
            "task": {"x": 200, "y": 100, "device_id": "root-gate", "state": True},
            "plates": [{
                "device_id": "pressure-plate", "x": 280, "y": 80,
                "w": 40, "h": 40, "active_state": True, "inactive_state": False,
            }],
        },
    }
    assert not [issue for issue in validate_level(data) if issue.severity == "error"]


def test_custom_companion_configuration_validation_rejects_malformed_runtime_values() -> None:
    data = sample_level()
    data["puzzle_devices"] = [{"id": "root-gate", "label": "Root gate", "x": 200, "y": 100}]
    data["objective"] = {
        "type": "reach_exit",
        "companion": {
            "enabled": "yes", "start": {"x": float("inf"), "y": "north"},
            "bounds": [0, 0, 10], "speed": float("nan"), "command_radius": -1,
            "task": {"x": 200, "y": 100, "device_id": "missing", "state": "open"},
            "plates": [{
                "device_id": "unknown-plate", "x": 0, "y": 0, "w": -4, "h": 20,
                "active_state": "occupied",
            }],
        },
    }
    messages = [issue.message for issue in validate_level(data) if issue.severity == "error"]
    assert any("enabled must be boolean" in message for message in messages)
    assert any("start x must be a finite number" in message for message in messages)
    assert any("bounds must be four finite values" in message for message in messages)
    assert any("speed must be between" in message for message in messages)
    assert any("command_radius must be between" in message for message in messages)
    assert any("companion task references missing" in message for message in messages)
    assert any("task state must be boolean or integer" in message for message in messages)
    assert any("companion plate references missing" in message for message in messages)
    assert any("plate width and height must be positive" in message for message in messages)
    assert any("plate active_state must be boolean or integer" in message for message in messages)


def test_custom_companion_configuration_validation_rejects_non_object_and_oversized_plates() -> None:
    data = sample_level()
    data["objective"] = {"type": "reach_exit", "companion": []}
    assert any("objective.companion must be an object" in issue.message for issue in validate_level(data))

    data["objective"] = {
        "type": "reach_exit",
        "companion": {"plates": [{} for _ in range(33)]},
    }
    assert any("at most 32 entries" in issue.message for issue in validate_level(data))


def _custom_companion_game(objective: dict, *, coop: bool = False) -> Game:
    data = sample_level()
    data["start"] = {"x": 100, "y": 100}
    data["platforms"].append({"id": "start-support", "x": 40, "y": 150, "w": 160, "h": 30, "one_way": False, "angle": 0.0})
    data["puzzle_devices"] = [{
        "id": "companion-signal", "label": "Companion signal",
        "x": 100, "y": 100, "initial_state": False,
    }]
    data["objective"] = objective
    return Game(custom_level=to_campaign_level(data), custom_objective=objective, coop=coop)


def test_custom_companion_task_feedback_is_shown_in_game_loop() -> None:
    objective = {
        "type": "reach_exit",
        "companion": {
            "enabled": True, "start": {"x": 100, "y": 100},
            "bounds": [0, 1000, 0, 500], "task_range": 20,
            "task": {
                "x": 100, "y": 100, "device_id": "companion-signal",
                "state": True, "hint": "The companion has opened the signal gate.",
            },
        },
    }
    game = _custom_companion_game(objective)
    game.puzzle.interact(game.player)  # wait
    game.puzzle.interact(game.player)  # assist

    game._step(1 / 60)

    assert game.puzzle.states["companion-signal"] is True
    assert game.status_message == "The companion has opened the signal gate."


def test_custom_companion_completion_uses_custom_objective_message() -> None:
    objective = {
        "type": "complete_devices",
        "required_states": [{"id": "companion-signal", "state": True}],
        "companion": {
            "enabled": True, "start": {"x": 100, "y": 100},
            "bounds": [0, 1000, 0, 500], "task_range": 20,
            "task": {
                "x": 100, "y": 100, "device_id": "companion-signal",
                "state": True,
            },
        },
    }
    game = _custom_companion_game(objective)
    game.puzzle.interact(game.player)  # wait
    game.puzzle.interact(game.player)  # assist

    game._step(1 / 60)

    assert game.puzzle.completed is True
    assert game.status_message == "The custom objective is complete. Swim to the exit."



def test_coop_partner_completes_shared_custom_devices_with_custom_feedback() -> None:
    objective = {
        "type": "complete_devices",
        "required_states": [{"id": "companion-signal", "state": True}],
    }
    game = _custom_companion_game(objective, coop=True)
    assert game.partner is not None
    game.partner.x = 100.0
    game.partner.y = 100.0
    game.partner_input.press_key("e")

    game._try_interact(game.partner, game.partner_input)

    assert game.puzzle.states["companion-signal"] is True
    assert game.puzzle.completed is True
    assert game.status_message == "The custom objective is complete. Swim to the exit."



def test_coop_game_loop_recovers_companion_beside_partner_owner() -> None:
    objective = {
        "type": "reach_exit",
        "companion": {
            "enabled": True,
            "start": {"x": 100, "y": 100},
            "bounds": [0, 4700, 0, 500],
            "command_radius": 118,
            "follow_distance": 98,
            "recover_distance": 200,
            "speed": 195,
        },
    }
    game = _custom_companion_game(objective, coop=True)
    assert game.partner is not None
    game.player.x = 700.0
    game.partner.x = 120.0
    game.partner.y = 100.0

    # The partner takes ownership through the same interaction path as play.
    game.partner_input.press_key("e")
    for _ in range(3):
        game._try_interact(game.partner, game.partner_input, was_held=False)
    assert game.puzzle.companion_owner is game.partner
    assert game.puzzle.companion_mode == "follow"

    # A long separation should recover the companion beside P2, not at the
    # authored start where it could remain stranded for the rest of the level.
    game.partner.x = 3000.0
    game._step(1 / 60)

    assert game.puzzle.companion_x > 2500.0


def test_custom_diver_plates_use_either_live_diver_and_release_when_empty() -> None:
    puzzle = CustomLevelPuzzle(
        {"type": "complete_devices",
         "required_states": [{"id": "p1-plate", "state": True}, {"id": "p2-plate", "state": True}],
         "diver_plates": [
             {"device_id": "p1-plate", "x": 80, "y": 80, "w": 60, "h": 60},
             {"device_id": "p2-plate", "x": 380, "y": 80, "w": 60, "h": 60},
         ]},
        devices=[
            {"id": "p1-plate", "x": 110, "y": 110},
            {"id": "p2-plate", "x": 410, "y": 110},
        ],
    )
    player_one = type("Actor", (), {"x": 100.0, "y": 100.0, "width": 36.0, "height": 28.0})()
    partner = type("Actor", (), {"x": 400.0, "y": 100.0, "width": 36.0, "height": 28.0})()

    puzzle.update_diver_occupancy((player_one, partner))
    assert puzzle.states == {"p1-plate": True, "p2-plate": True}
    assert puzzle.completed is True

    player_one.x = 700.0
    puzzle.update_diver_occupancy((player_one, partner))
    assert puzzle.states["p1-plate"] is False
    assert puzzle.states["p2-plate"] is True
    assert puzzle.completed is False


def test_custom_coop_game_loop_updates_live_diver_occupancy_plates() -> None:
    objective = {
        "type": "complete_devices",
        "required_states": [{"id": "companion-signal", "state": True}],
        "diver_plates": [{
            "device_id": "companion-signal", "x": 80, "y": 80, "w": 60, "h": 60,
        }],
    }
    game = _custom_companion_game(objective, coop=True)
    assert game.partner is not None
    game.player.x = 700.0
    game.partner.x = 100.0
    game.partner.y = 100.0

    game._step(1 / 60)

    assert game.puzzle.states["companion-signal"] is True
    assert game.puzzle.completed is True

    game.partner.x = 700.0
    game._step(1 / 60)
    assert game.puzzle.states["companion-signal"] is False
    assert game.puzzle.completed is False


def test_custom_diver_plate_configuration_validation() -> None:
    data = sample_level()
    data["puzzle_devices"] = [{"id": "co-op-plate", "label": "Co-op plate", "x": 100, "y": 100}]
    data["objective"] = {
        "type": "complete_devices",
        "required_states": [{"id": "co-op-plate", "state": True}],
        "diver_plates": [{
            "device_id": "co-op-plate", "x": 80, "y": 80, "w": 60, "h": 60,
            "active_state": True, "inactive_state": False,
        }],
    }
    assert not [issue for issue in validate_level(data) if issue.severity == "error"]

    data["objective"]["diver_plates"] = [{
        "device_id": "missing", "x": float("inf"), "y": 0, "w": -1, "h": 20,
        "active_state": "occupied",
    }]
    messages = [issue.message for issue in validate_level(data) if issue.severity == "error"]
    assert any("diver plate references missing puzzle device" in message for message in messages)
    assert any("diver plate x must be a finite number" in message for message in messages)
    assert any("diver plate width and height must be positive" in message for message in messages)
    assert any("diver plate active_state must be boolean or integer" in message for message in messages)



def test_custom_coop_puzzle_reset_restores_shared_runtime_state() -> None:
    objective = {
        "type": "complete_devices",
        "required_states": [{"id": "gate", "state": True}],
        "companion": {"enabled": True, "start": {"x": 210, "y": 260}},
        "diver_plates": [{
            "device_id": "plate", "x": 100, "y": 100, "w": 60, "h": 40,
            "active_state": True, "inactive_state": False,
        }],
    }
    devices = (
        {"id": "gate", "x": 300, "y": 200, "initial_state": False,
         "transitions": [{"from_state": True, "to_state": False, "after_seconds": 4}]},
        {"id": "plate", "x": 130, "y": 120, "initial_state": False},
    )
    puzzle = CustomLevelPuzzle(objective, devices=devices, enemy_count=2)
    puzzle.states["gate"] = True
    puzzle.states["plate"] = True
    puzzle._schedule_device_transitions("gate", True)
    puzzle.progress_count = 3
    puzzle.enemy_remaining = 0
    puzzle.sequence_index = 1
    puzzle.sequence_remaining = 2.5
    puzzle.sequence_failed = True
    puzzle.boss_vulnerability_remaining = 2.0
    puzzle.boss_station_cooldown_remaining = 5.0
    puzzle.companion_x, puzzle.companion_y = 900, 700
    puzzle.companion_mode = "wait"
    puzzle.companion_wait_position = (900, 700)
    puzzle.companion_owner = object()
    puzzle.revealed.add("hidden")
    puzzle.revealed_surfaces.add("echo")
    puzzle.last_echoes = (("echo", "stone", 12.0),)
    puzzle.last_hint = "stale"
    puzzle.completed = True

    puzzle.reset_runtime()

    assert puzzle.states == {"gate": False, "plate": False}
    assert puzzle.device_transition_timers == {}
    assert puzzle.progress_count == 0
    assert puzzle.enemy_remaining == 2
    assert (puzzle.sequence_index, puzzle.sequence_remaining, puzzle.sequence_failed) == (0, 0.0, False)
    assert (puzzle.boss_vulnerability_remaining, puzzle.boss_station_cooldown_remaining) == (0.0, 0.0)
    assert puzzle.completed is False
    assert (puzzle.companion_x, puzzle.companion_y) == (210.0, 260.0)
    assert puzzle.companion_mode == "follow"
    assert puzzle.companion_wait_position == (210.0, 260.0)
    assert puzzle.companion_owner is None
    assert puzzle.revealed == set()
    assert puzzle.revealed_surfaces == set()
    assert puzzle.last_echoes == ()
    assert puzzle.last_hint == ""


def test_custom_coop_checkpoint_recovery_resets_shared_puzzle_and_companion() -> None:
    objective = {
        "type": "complete_devices",
        "required_states": [{"id": "companion-signal", "state": True}],
        "companion": {"enabled": True, "start": {"x": 180, "y": 220}},
        "diver_plates": [{
            "device_id": "companion-signal", "x": 80, "y": 80, "w": 60, "h": 60,
            "active_state": True, "inactive_state": False,
        }],
    }
    game = _custom_companion_game(objective, coop=True)
    assert game.partner is not None
    puzzle = game.puzzle
    puzzle.states["companion-signal"] = True
    puzzle.device_transition_timers[("companion-signal", 0)] = 2.0
    puzzle.companion_x, puzzle.companion_y = 900.0, 700.0
    puzzle.companion_mode = "wait"
    puzzle.companion_wait_position = (900.0, 700.0)
    puzzle.companion_owner = game.partner
    puzzle.last_hint = "stale command"
    game.player.x, game.player.y = 1200.0, 400.0
    game.partner.x, game.partner.y = 1500.0, 400.0
    destination = game.checkpoint or game.world.start

    game._recover_at_checkpoint()

    assert puzzle.states["companion-signal"] is False
    assert puzzle.device_transition_timers == {}
    assert puzzle.companion_mode == "follow"
    assert (puzzle.companion_x, puzzle.companion_y) == (180.0, 220.0)
    assert puzzle.companion_wait_position == (180.0, 220.0)
    assert puzzle.companion_owner is None
    assert puzzle.last_hint == ""
    assert game.player.x == min(game.world.width - game.player.width, destination[0])
    assert game.partner.x == min(game.world.width - game.partner.width, destination[0] + 82)


def test_custom_ecosystem_restore_restarts_movable_objects_at_rest() -> None:
    data = sample_level()
    data["movable_objects"] = [{
        "id": "magnetic-stone", "x": 420, "y": 360, "w": 64, "h": 52,
        "bounds": [300, 620, 300, 430], "stops": [[420, 360], [560, 360]],
        "field_response_tags": ["magnetic"],
    }]
    data["objective"] = {"type": "reach_exit"}
    level = to_campaign_level(data)
    source = Game(custom_level=level, custom_objective=data["objective"])
    restored = None
    try:
        assert source.movable_objects is not None
        source.movable_objects.positions["magnetic-stone"] = {"x": 510.0, "y": 380.0}
        source.movable_objects.ecosystem_velocities["magnetic-stone"] = [125.0, -45.0]

        snapshot = source.snapshot_custom_ecosystem_state()
        assert "ecosystem_velocities" not in snapshot
        restored = Game(custom_level=level, custom_objective=data["objective"])
        assert restored.movable_objects is not None
        restored.movable_objects.ecosystem_velocities["magnetic-stone"] = [-30.0, 15.0]

        restored.restore_custom_ecosystem_state(snapshot)

        assert restored.movable_objects.positions["magnetic-stone"] == {
            "x": 510.0, "y": 380.0,
        }
        assert restored.movable_objects.ecosystem_velocities == {}
    finally:
        source.stop()
        if restored is not None:
            restored.stop()


def test_custom_coop_checkpoint_recovery_resets_movable_objects() -> None:
    data = sample_level()
    data["movable_objects"] = [{
        "id": "iron-relic", "x": 420, "y": 360, "w": 64, "h": 52,
        "bounds": [300, 620, 300, 430], "stops": [[420, 360], [560, 360]],
        "field_response_tags": ["magnetic"],
    }]
    data["objective"] = {"type": "reach_exit"}
    game = Game(custom_level=to_campaign_level(data), custom_objective=data["objective"], coop=True)
    assert game.partner is not None
    assert game.movable_objects is not None
    game.movable_objects.positions["iron-relic"]["x"] = 560.0
    game.movable_objects.positions["iron-relic"]["y"] = 390.0
    game.movable_objects.ecosystem_velocities["iron-relic"] = [125.0, -45.0]
    game.movable_object_stops["iron-relic"] = 1

    game._recover_at_checkpoint()

    assert game.movable_objects.positions["iron-relic"] == {"x": 420.0, "y": 360.0}
    assert game.movable_objects.ecosystem_velocities == {}
    assert game.movable_object_stops == {}


@pytest.mark.parametrize("number", [13, 18])
def test_rw4_imported_environment_profiles_match_campaign_system(number: int) -> None:
    """Imported breath/pressure profiles preserve campaign geometry and responses."""
    authored = Game(level_number=number)
    document = from_campaign_level(create_campaign_level(number))
    restored = loads_level(dumps_level(document))
    custom = Game(
        custom_level=to_campaign_level(restored),
        custom_objective=restored["objective"],
        custom_puzzle_devices=tuple(restored["puzzle_devices"]),
    )

    if number == 13:
        campaign_system = authored.breath_system
        custom_system = custom.breath_system
        assert campaign_system is not None and custom_system is not None
        assert custom_system.zone == campaign_system.zone
        assert [
            (item.id, item.x, item.y, item.width, item.height)
            for item in custom_system.pockets
        ] == [
            (item.id, item.x, item.y, item.width, item.height)
            for item in campaign_system.pockets
        ]
        for x, y in ((100.0, 100.0), (420.0, 100.0), (1800.0, 300.0)):
            authored.player.x = custom.player.x = x
            authored.player.y = custom.player.y = y
            campaign_result = campaign_system.update(authored.player, 0.5, 0)
            custom_result = custom_system.update(custom.player, 0.5, 0)
            assert custom_result == campaign_result
    else:
        campaign_system = authored.pressure_depth
        custom_system = custom.pressure_depth
        assert campaign_system is not None and custom_system is not None
        assert custom_system.zone == campaign_system.zone
        assert [
            (item.id, item.x, item.y, item.width, item.height,
             item.device_id, item.device_value)
            for item in custom_system.domes
        ] == [
            (item.id, item.x, item.y, item.width, item.height,
             item.device_id, item.device_value)
            for item in campaign_system.domes
        ]
        for x, y, states in (
            (300.0, 100.0, {}),
            (300.0, 100.0, {item.device_id: item.device_value for item in campaign_system.domes if item.device_id}),
            (3000.0, 260.0, {}),
        ):
            authored.player.x = custom.player.x = x
            authored.player.y = custom.player.y = y
            campaign_result = campaign_system.update(authored.player, 0.5, states)
            custom_result = custom_system.update(custom.player, 0.5, states)
            assert custom_result == campaign_result


def test_custom_surface_profile_drives_surface_and_breath_runtime() -> None:
    from orca_game.controls import InputState
    from orca_game.models import Player

    document = sample_level()
    document["surface_profile"] = {
        "waterline_y": 220.0,
        "holes": [{
            "id": "custom-air-opening",
            "x": 100.0, "y": 220.0, "w": 190.0, "h": 180.0,
        }],
    }
    restored = loads_level(dumps_level(document))
    game = Game(custom_level=to_campaign_level(restored))

    assert game.surface_system is not None
    assert game.surface_system.profile.waterline_y == 220.0
    assert game.breath_system is not None
    assert game.breath_system.zone == (
        0.0, 220.0, float(game.world.width), float(game.world.height - 220.0),
    )
    assert len(game.breath_system.pockets) == 1
    assert game.breath_system.pockets[0].id == "custom-air-opening"

    diver = Player(x=130.0, y=230.0)
    breath = game.breath_system.state_for(0)
    breath.air = 50.0
    game.breath_system.update(diver, 1.0, 0)
    assert breath.air == pytest.approx(90.0)

    diver.x = 500.0
    game.breath_system.update(diver, 1.0, 0)
    assert breath.air == pytest.approx(86.0)

    controls = InputState()
    diver = Player(x=130.0, y=170.0, vy=-190.0)
    result = game.surface_system.update_after_swim(
        diver, controls, 1 / 60, 0, previous_bottom=225.0, previous_top=170.0,
    )
    assert result["airborne"] is True
    assert result["breached"] is True

    blocked = Player(x=500.0, y=170.0, vy=-190.0)
    result = game.surface_system.update_after_swim(
        blocked, controls, 1 / 60, 0, previous_bottom=225.0, previous_top=170.0,
    )
    assert result["airborne"] is False
    assert blocked.vy == 0.0


def test_editor_places_and_inspects_surface_profile_and_openings() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.history.clear()
    editor.dirty = False
    editor.message = ""

    editor.tool = "surface_profile"
    editor.place((700.0, 240.0))
    assert editor.selected == ("surface_profile", 0)
    assert editor.doc["surface_profile"] == {
        "schema_version": 1, "waterline_y": 240.0, "holes": [],
    }

    editor.tool = "surface_opening"
    editor.place((900.0, 240.0))
    profile = editor.doc["surface_profile"]
    assert profile["holes"] == [{
        "id": "opening-1", "x": 876.0, "y": 232.0, "w": 48.0, "h": 16.0,
    }]
    assert editor.selected == ("surface_openings", 0)
    assert editor.hit_test((900.0, 240.0)) == ("surface_openings", 0)

    specs = {field: (value, kind) for field, _, value, kind, _ in editor._inspector_specs()}
    assert {name: specs[name] for name in ("x", "y", "w", "h")} == {
        "x": (876.0, "number"), "y": (232.0, "number"),
        "w": (48.0, "number"), "h": (16.0, "number"),
    }

    original_bounds = editor.object_bounds("surface_openings", 0)
    assert original_bounds is not None
    editor.resize_state = (
        ("surface_openings", 0), "e", original_bounds.copy(),
        (float(original_bounds.right), float(original_bounds.centery)),
    )
    editor.resize_snapshotted = False
    editor._apply_resize((float(original_bounds.right + 32), float(original_bounds.centery)))
    assert profile["holes"][0]["w"] == 80.0
    assert profile["holes"][0]["h"] == 16.0

    editor.nudge_selection(10.0, 20.0)
    assert profile["holes"][0]["x"] == 886.0
    assert profile["holes"][0]["y"] == 252.0

    editor.selected = ("surface_profile", 0)
    editor.selected_items = {editor.selected}
    profile_specs = {
        field: (value, kind) for field, _, value, kind, _ in editor._inspector_specs()
    }
    assert profile_specs["waterline_y"] == (240.0, "number")
    assert "holes" not in profile_specs
    editor._apply_inspector_value("waterline_y", 260.0)
    assert profile["waterline_y"] == 260.0

    restored = loads_level(dumps_level(editor.doc))
    assert restored["surface_profile"] == profile
    assert not [item for item in validate_level(restored) if item.severity == "error"]

    editor.selected = ("surface_openings", 0)
    editor.selected_items = {editor.selected}
    editor.delete_selection()
    assert editor.doc["surface_profile"]["holes"] == []
    undo = editor.history.undo_document(editor.doc)
    assert undo is not None
    editor.doc = undo
    assert len(editor.doc["surface_profile"]["holes"]) == 1
    redo = editor.history.redo_document(editor.doc)
    assert redo is not None
    editor.doc = redo
    assert editor.doc["surface_profile"]["holes"] == []



def test_editor_copy_paste_duplicates_nested_surface_openings_and_predator_prey_objects() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["surface_profile"] = {
        "schema_version": 1, "waterline_y": 240.0,
        "holes": [{"id": "opening-1", "x": 100.0, "y": 120.0, "w": 48.0, "h": 16.0}],
    }
    editor.selected = ("surface_openings", 0)
    editor.selected_items = {editor.selected}
    editor.copy_selection()
    assert len(editor.clipboard) == 1
    editor.paste_selection()
    holes = editor.doc["surface_profile"]["holes"]
    assert len(holes) == 2
    assert holes[1]["id"] != holes[0]["id"]
    assert (holes[1]["x"], holes[1]["y"]) == (100.0 + editor.grid, 120.0 + editor.grid)
    assert editor.selected == ("surface_openings", 1)

    editor.doc["predator_prey"] = {
        "schema_version": 1, "bounds": [0.0, 0.0, 4800.0, 840.0],
        "species": [], "relationships": [],
        "roster": [{"id": "prey-1", "species_id": "reef-minnow", "x": 300.0, "y": 200.0}],
        "refuges": [{"id": "refuge-1", "x": 400.0, "y": 250.0, "w": 120.0, "h": 80.0}],
        "occluders": [], "puzzle_tags": [], "recovery_targets": {},
        "recovery_speed": 90.0,
    }
    editor.selected = ("predator_prey_roster", 0)
    editor.selected_items = {editor.selected}
    editor.copy_selection()
    editor.paste_selection()
    roster = editor.doc["predator_prey"]["roster"]
    assert len(roster) == 2
    assert roster[1]["id"] == "prey-2"
    assert roster[1]["species_id"] == roster[0]["species_id"]

    editor.selected = ("predator_prey_refuges", 0)
    editor.selected_items = {editor.selected}
    editor.copy_selection()
    editor.paste_selection()
    refuges = editor.doc["predator_prey"]["refuges"]
    assert len(refuges) == 2
    assert refuges[1]["id"] == "refuge-2"
    assert (refuges[1]["x"], refuges[1]["y"]) == (
        refuges[0]["x"] + editor.grid, refuges[0]["y"] + editor.grid,
    )


def test_editor_copy_paste_duplicates_light_network_objects_and_linked_devices() -> None:
    editor = Editor(create_window=False)
    editor.doc = normalize_document(sample_level())

    editor.tool = "light_source"
    editor.place((240, 180))
    editor.copy_selection()
    editor.paste_selection()
    sources = editor.doc["light_network"]["sources"]
    assert len(sources) == 2
    assert sources[1]["id"] != sources[0]["id"]
    assert (sources[1]["x"], sources[1]["y"]) == (240 + editor.grid, 180 + editor.grid)

    editor.tool = "light_mirror"
    editor.place((320, 220))
    editor.copy_selection()
    editor.paste_selection()
    mirrors = editor.doc["light_network"]["mirrors"]
    assert len(mirrors) == 2
    assert mirrors[1]["deviceId"] != mirrors[0]["deviceId"]
    mirror_device = next(device for device in editor.doc["puzzle_devices"] if device["id"] == mirrors[1]["deviceId"])
    assert (mirror_device["x"], mirror_device["y"]) == (320 + editor.grid, 220 + editor.grid)

    editor.tool = "light_receiver"
    editor.place((520, 260))
    editor.copy_selection()
    editor.paste_selection()
    receivers = editor.doc["light_network"]["receivers"]
    assert len(receivers) == 2
    assert receivers[1]["id"] != receivers[0]["id"]
    receiver_device = next(device for device in editor.doc["puzzle_devices"] if device["id"] == receivers[1]["id"])
    assert (receiver_device["x"], receiver_device["y"]) == (520 + editor.grid, 260 + editor.grid)
    assert not [issue for issue in validate_level(editor.doc) if issue.severity == "error"]


def test_surface_profile_schema_v1_accepts_legacy_documents_and_rejects_unknown_versions() -> None:
    legacy = sample_level()
    legacy["surface_profile"] = {"waterline_y": 220.0, "holes": []}
    assert not [item for item in validate_level(legacy) if item.severity == "error"]

    versioned = dict(legacy)
    versioned["surface_profile"] = {**legacy["surface_profile"], "schema_version": 1}
    assert not [item for item in validate_level(versioned) if item.severity == "error"]

    unsupported = dict(versioned)
    unsupported["surface_profile"] = {**versioned["surface_profile"], "schema_version": 2}
    errors = [item.message for item in validate_level(unsupported) if item.severity == "error"]
    assert any("unsupported surface_profile schema_version" in message for message in errors)


def test_rw6_campaign_surface_profile_matches_imported_custom_runtime() -> None:
    from orca_game.controls import InputState
    from orca_game.models import Player

    campaign = Game(level_number=13)
    document = from_campaign_level(create_campaign_level(13))
    restored = loads_level(dumps_level(document))
    custom = Game(
        custom_level=to_campaign_level(restored),
        custom_objective=restored["objective"],
        custom_puzzle_devices=tuple(restored["puzzle_devices"]),
    )
    assert campaign.surface_system is not None
    assert custom.surface_system is not None
    assert campaign.surface_system.profile == custom.surface_system.profile
    assert restored["surface_profile"]["schema_version"] == 1

    scenarios = (
        (430.0, 10.0, -210.0, 75.0, 10.0),
        (650.0, 10.0, -210.0, 75.0, 10.0),
        (430.0, 92.0, -35.0, None, None),
    )
    for x, y, vy, previous_bottom, previous_top in scenarios:
        campaign_diver = Player(x=x, y=y, vy=vy)
        custom_diver = Player(x=x, y=y, vy=vy)
        campaign_result = campaign.surface_system.update_after_swim(
            campaign_diver, InputState(), 1 / 60, 0,
            previous_bottom=previous_bottom, previous_top=previous_top,
        )
        custom_result = custom.surface_system.update_after_swim(
            custom_diver, InputState(), 1 / 60, 0,
            previous_bottom=previous_bottom, previous_top=previous_top,
        )
        assert custom_result == campaign_result
        assert (custom_diver.x, custom_diver.y, custom_diver.vx, custom_diver.vy) == (
            campaign_diver.x, campaign_diver.y, campaign_diver.vx, campaign_diver.vy,
        )
        campaign_state = campaign.surface_system.state_for(0)
        custom_state = custom.surface_system.state_for(0)
        assert (
            custom_state.airborne, custom_state.airtime, custom_state.spyhop_seconds,
            custom_state.spyhop_active, custom_state.breached,
        ) == (
            campaign_state.airborne, campaign_state.airtime, campaign_state.spyhop_seconds,
            campaign_state.spyhop_active, campaign_state.breached,
        )
        campaign.surface_system.reset(0)
        custom.surface_system.reset(0)


@pytest.mark.parametrize(
    ("number", "expected_count"),
    [(1, 4), (2, 1), (3, 1), (5, 4), (6, 2), (8, 3), (10, 3),
     (11, 1), (12, 2), (14, 3), (19, 1), (20, 2), (21, 1)],
)
def test_campaign_current_zones_are_imported_and_validate(number: int, expected_count: int) -> None:
    document = from_campaign_level(create_campaign_level(number))
    assert len(document["current_zones"]) == expected_count
    restored = loads_level(dumps_level(document))
    assert restored["current_zones"] == document["current_zones"]
    assert not [
        issue for issue in validate_level(restored)
        if issue.severity == "error"
    ], (number, validate_level(restored))


def test_level_five_archive_current_lanes_match_campaign_after_import_round_trip() -> None:
    document = from_campaign_level(create_campaign_level(5))
    assert [zone["id"] for zone in document["current_zones"]] == [
        "archive-reservoir-current",
        "archive-west-sluice-current",
        "archive-east-waterwheel-current",
        "archive-east-exit-current",
    ]
    restored = loads_level(dumps_level(document))
    assert not [
        issue for issue in validate_level(restored)
        if issue.severity == "error"
    ]

    campaign = Game(level_number=5)
    custom = Game(
        custom_level=to_campaign_level(restored),
        custom_objective=restored["objective"],
    )
    expected = (
        ("reservoir-gate", 1050.0, 285.0, 760.0, 170.0, 115.0),
        ("west-current-gate", 1950.0, 285.0, 760.0, 170.0, -130.0),
        ("east-waterwheel-gate", 2850.0, 285.0, 720.0, 170.0, 145.0),
        ("east-waterwheel-gate", 4000.0, 280.0, 280.0, 175.0, 130.0),
    )
    for device_id, x, y, width, height, flow_x in expected:
        campaign.puzzle.states[device_id] = True
        custom.puzzle.states[device_id] = True
        px = x + width / 2 - campaign.player.width / 2
        py = y + height / 2 - campaign.player.height / 2
        campaign.player.x = custom.player.x = px
        campaign.player.y = custom.player.y = py

        campaign.puzzle.update_currents(campaign.player)
        custom._update_custom_currents(custom.player)
        assert custom.player.current_flow_x == pytest.approx(flow_x)
        assert custom.player.current_flow_x == pytest.approx(campaign.player.current_flow_x)
        assert custom.player.current_flow_y == pytest.approx(campaign.player.current_flow_y)
        assert custom.player.current_surf_multiplier == pytest.approx(
            campaign.player.current_surf_multiplier
        )


def test_custom_current_zones_support_campaign_overlap_exclusions_and_gates() -> None:
    document = sample_level()
    document["puzzle_devices"] = [
        {"id": "current-switch", "label": "Current switch", "x": 400, "y": 250,
         "initial_state": True},
    ]
    document["current_zones"] = [
        {
            "id": "overlap-current", "x": 200, "y": 180, "w": 180, "h": 120,
            "flow_x": 125.0, "flow_y": -8.0, "mode": "overlap",
            "surf_multiplier": 1.3, "requires": [{"id": "current-switch", "state": True}],
            "exclusions": [[260, 210, 45, 50]],
        },
    ]
    game = Game(custom_level=to_campaign_level(document))
    game.player.x, game.player.y = 220.0, 205.0
    game._update_custom_currents(game.player)
    assert game.player.current_flow_x == pytest.approx(125.0)
    assert game.player.current_flow_y == pytest.approx(-8.0)
    assert game.player.current_surf_multiplier == pytest.approx(1.3)

    game.player.x, game.player.y = 270.0, 215.0
    game._update_custom_currents(game.player)
    assert game.player.current_flow_x == 0.0
    assert game.player.current_surf_multiplier == 1.0

    game.player.x, game.player.y = 220.0, 205.0
    game.puzzle.states["current-switch"] = False
    game._update_custom_currents(game.player)
    assert game.player.current_flow_x == 0.0


@pytest.mark.parametrize(
    ("number", "expected_count"),
    [(7, 5), (8, 3), (9, 3), (19, 4)],
)
def test_campaign_echo_surface_families_import_and_execute_sonar(
    number: int, expected_count: int,
) -> None:
    document = from_campaign_level(create_campaign_level(number))
    assert len(document["echo_surfaces"]) == expected_count
    assert not [
        issue for issue in validate_level(document)
        if issue.severity == "error"
    ]
    game = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    for surface in document["echo_surfaces"]:
        game.player.x = float(surface["x"]) + float(surface["w"]) / 2 - game.player.width / 2
        game.player.y = float(surface["y"]) + float(surface["h"]) / 2 - game.player.height / 2
        game.puzzle.sonar(game.player)
        assert surface["id"] in {item[0] for item in game.puzzle.last_echoes}
        assert surface["material"] in {"stone", "hollow", "absorbing", "crystal", "soft"}


def test_editor_places_resizes_and_inspects_echo_surface_material() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.tool = "echo_surface"
    editor.place((720.0, 260.0))
    assert editor.selected == ("echo_surfaces", 0)
    surface = editor.doc["echo_surfaces"][0]
    assert surface == {
        "id": "echo-1", "x": 675.0, "y": 235.0,
        "w": 90.0, "h": 50.0, "material": "stone",
    }

    specs = {item[0]: item for item in editor._inspector_specs()}
    assert specs["material"][3] == "enum"
    assert specs["material"][4] == ("stone", "hollow", "absorbing", "crystal", "soft")
    editor._apply_inspector_value("material", "crystal")
    assert surface["material"] == "crystal"
    bounds = editor.object_bounds("echo_surfaces", 0)
    assert bounds is not None and (bounds.width, bounds.height) == (90, 50)

    restored = loads_level(dumps_level(editor.doc))
    assert restored["echo_surfaces"] == [surface]


@pytest.mark.parametrize("number", [1, 3, 9, 21])
def test_campaign_sonar_boss_station_imports_and_opens_custom_weakness_window(number: int) -> None:
    document = from_campaign_level(create_campaign_level(number))
    station = document["objective"]["boss_station"]
    assert station["trigger"] == "sonar"
    campaign = Game(level_number=number)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    if station.get("requires_complete"):
        for requirement in document["objective"].get("required_states", []):
            campaign.puzzle.states[requirement["id"]] = requirement["state"]
            custom.puzzle.states[requirement["id"]] = requirement["state"]
        if hasattr(custom.puzzle, "_refresh_completion"):
            custom.puzzle._refresh_completion()
        assert campaign.puzzle.completed is True
        assert custom.puzzle.completed is True
    if "x" in station:
        for game in (campaign, custom):
            game.player.x = float(station["x"]) - game.player.width / 2
            game.player.y = float(station["y"]) - game.player.height / 2
    campaign.puzzle.sonar(campaign.player)
    custom.puzzle.sonar(custom.player)
    assert campaign.puzzle.is_boss_vulnerable() is True
    assert custom.puzzle.is_boss_vulnerable() is True
    assert custom.puzzle.boss_vulnerability_remaining == pytest.approx(station["window_seconds"])
    custom.puzzle.update_boss_station(float(station["window_seconds"]) + 0.01)
    assert custom.puzzle.is_boss_vulnerable() is False


def test_level_nineteen_shade_configuration_imports_into_custom_runtime() -> None:
    document = from_campaign_level(create_campaign_level(19))
    shade = document["objective"]["shade"]
    assert shade["interactions"] == ["shade-memory-sigil"]
    assert shade["plates"] == [{
        "device_id": "shade-memory-plate",
        "x": 1320.0, "y": 355.0, "w": 116.0, "h": 48.0,
        "active_state": True, "inactive_state": False,
    }]
    game = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    assert len(game.shades) == 1
    assert game.shades[0].allowed_device_ids == {"shade-memory-sigil"}
    assert game.puzzle.shade_plates[0]["device_id"] == "shade-memory-plate"


@pytest.mark.parametrize(
    ("number", "field_id"),
    [(19, "fjord-gravity-field"), (20, "world-tree-gravity-field"), (21, "ragnarok-gravity-field")],
)
def test_campaign_gravity_fields_import_and_obey_gate_and_polarity(
    number: int, field_id: str,
) -> None:
    document = from_campaign_level(create_campaign_level(number))
    assert len(document["gravity_fields"]) == 1
    field = document["gravity_fields"][0]
    assert field["id"] == field_id
    assert not [
        issue for issue in validate_level(loads_level(dumps_level(document)))
        if issue.severity == "error"
    ]

    game = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    field = game.gravity_fields[0]
    gate_id = field["gate_device"]
    polarity_id = field["polarity_device"]
    game.player.x = float(field["x"]) - float(field["radius"]) * 0.55
    game.player.y = float(field["y"]) - game.player.height / 2

    game.puzzle.states[gate_id] = field["gate_state"]
    game.puzzle.states[polarity_id] = field["attract_state"]
    game._apply_custom_gravity_fields(0.1)
    assert game.player.vx > 0.0

    game.player.vx = 0.0
    game.puzzle.states[polarity_id] = field["repel_state"]
    game._apply_custom_gravity_fields(0.1)
    assert game.player.vx < 0.0

    game.player.vx = 0.0
    game.puzzle.states[gate_id] = not bool(field["gate_state"])
    game._apply_custom_gravity_fields(0.1)
    assert game.player.vx == 0.0





def test_custom_current_zone_requires_exact_puzzle_state_type():
    document = sample_level()
    document["puzzle_devices"] = [{
        "id": "current-switch", "label": "Current switch", "x": 400, "y": 250,
        "initial_state": True,
    }]
    document["current_zones"] = [{
        "id": "typed-current", "x": 200, "y": 180, "w": 180, "h": 120,
        "flow_x": 125.0, "flow_y": -8.0,
        "requires": [{"id": "current-switch", "state": 1}],
    }]
    game = Game(custom_level=to_campaign_level(document))
    game.player.x, game.player.y = 220.0, 205.0

    # Python considers True == 1, but the authored gate is an integer state.
    game._update_custom_currents(game.player)
    assert (game.player.current_flow_x, game.player.current_flow_y) == (0.0, 0.0)

    game.puzzle.states["current-switch"] = 1
    game._update_custom_currents(game.player)
    assert (game.player.current_flow_x, game.player.current_flow_y) == (125.0, -8.0)


def test_custom_gravity_gate_and_polarity_require_exact_puzzle_state_types():
    document = sample_level()
    document["puzzle_devices"] = [
        {"id": "gravity-gate", "label": "Gravity gate", "x": 300, "y": 250,
         "initial_state": True},
        {"id": "gravity-polarity", "label": "Gravity polarity", "x": 400, "y": 250,
         "initial_state": 1},
    ]
    document["gravity_fields"] = [{
        "id": "typed-gravity", "x": 600.0, "y": 260.0,
        "radius": 400.0, "strength": 500.0,
        "gate_device": "gravity-gate", "gate_state": 1,
        "polarity_device": "gravity-polarity",
        "attract_state": 1, "repel_state": 2,
    }]
    game = Game(custom_level=to_campaign_level(document))
    field = game.gravity_fields[0]
    game.player.x = float(field["x"]) - float(field["radius"]) * 0.55
    game.player.y = float(field["y"]) - game.player.height / 2

    # A boolean True must not open an integer-valued gate of 1.
    game._apply_custom_gravity_fields(0.1)
    assert game.player.vx == 0.0
    assert game.player.vy == 0.0

    game.puzzle.states["gravity-gate"] = 1
    game._apply_custom_gravity_fields(0.1)
    assert game.player.vx > 0.0

    # A boolean True must not be interpreted as the integer attract polarity 1.
    game.player.vx = game.player.vy = 0.0
    game.puzzle.states["gravity-polarity"] = True
    game._apply_custom_gravity_fields(0.1)
    assert game.player.vx == 0.0
    assert game.player.vy == 0.0


def test_campaign_level_fourteen_floe_bounds_include_start_and_target_in_order() -> None:
    document = from_campaign_level(create_campaign_level(14))
    moving_platforms = document["moving_platforms"]

    assert len(moving_platforms) == 3
    for floe in moving_platforms:
        assert floe["min_x"] <= floe["x"] <= floe["target_x"] <= floe["max_x"], floe["id"]
        assert floe["min_y"] <= floe["y"] <= floe["max_y"], floe["id"]

    errors = [
        issue.message for issue in validate_level(document)
        if issue.severity == "error"
    ]
    assert not errors, errors

def test_campaign_level_fourteen_floes_import_as_live_custom_platforms() -> None:
    document = from_campaign_level(create_campaign_level(14))
    assert [item["id"] for item in document["moving_platforms"]] == [
        "west-floe", "middle-floe", "east-floe",
    ]
    west = document["moving_platforms"][0]
    assert west["x"] == pytest.approx(900.0)
    assert west["target_x"] == pytest.approx(1220.0)
    assert west["mooring_device"] == "west-mooring"
    assert west["water"]["valve_device"] == "west-current-valve"
    assert west["current"]["device_id"] == "west-current-valve"

    restored = loads_level(dumps_level(document))
    assert restored["moving_platforms"] == document["moving_platforms"]
    assert not [
        issue for issue in validate_level(restored)
        if issue.severity == "error"
    ]
    game = Game(
        custom_level=to_campaign_level(restored),
        custom_objective=document["objective"],
    )
    moving = game.custom_moving_platforms
    assert moving is not None
    assert len(moving.definitions) == 3
    assert any(platform.id == "moving-platform-west-floe" for platform in game.active_platforms)

    states = game.puzzle.states
    motion = moving.motion["west-floe"]
    motion["x"], motion["y"], motion["vx"], motion["vy"] = 1285.0, 345.0, 0.0, 0.0
    states["west-current-valve"] = True
    moving.update(1.0 / 30.0, (), states)
    assert moving.motion["west-floe"]["x"] > 1285.0
    assert moving.motion["west-floe"]["vx"] > 0.0

    motion["x"], motion["y"], motion["vx"], motion["vy"] = 1220.0, 345.0, 0.0, 0.0
    moving.update(0.0, (), states)
    assert states["west-floe"] == 1
    assert states["west-mooring"] is True


def test_level_two_ecosystem_fields_pearl_shell_and_glowfish_school_import() -> None:
    document = from_campaign_level(create_campaign_level(2))
    assert {field["id"] for field in document["ecosystem_fields"]} == {
        "garden-cache-school-attractor", "garden-flee-lamp-field",
    }
    shell = next(item for item in document["movable_objects"] if item["id"] == "garden-shell-weight")
    assert shell["stops"] == [[2870, 430], [2970, 430], [3070, 430]]
    assert document["objective"]["school"]["route"][0] == {
        "id": "school-waypoint-1",
        "x": 700.0, "y": 390.0, "device_id": "blue-anemone", "state": True,
    }
    assert not [
        issue for issue in validate_level(loads_level(dumps_level(document)))
        if issue.severity == "error"
    ]

    game = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    school = game.puzzle
    assert school.school_config["id"] == "level-two-glowfish-school"
    assert school.emit_call(game.player, "whistle") is True
    before = (school.school_x, school.school_y)
    school.update_entities_current(0.1, (game.player,))
    assert (school.school_x, school.school_y) != before

    # The source-linked attractor acts only after its shell-plate controller is active.
    school.school_config["route"] = []
    school.school_owner = None
    school.school_follow_remaining = 0.0
    school.school_x, school.school_y = 3400.0, 420.0
    game.puzzle.states["shell-plate"] = True
    school.update_entities_current(0.1, (game.player,))
    assert school.school_x > 3400.0


def test_level_eleven_school_and_companion_share_gated_obstacle_aware_current() -> None:
    document = from_campaign_level(create_campaign_level(11))
    school = document["objective"]["school"]
    assert school["entity_current"]["device_id"] == "crosswind-fan"
    assert len(school["entity_current"]["members"]) == 2
    assert document["objective"]["companion"]["task"]["prerequisites"]
    assert not [
        issue for issue in validate_level(loads_level(dumps_level(document)))
        if issue.severity == "error"
    ]

    game = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    puzzle = game.puzzle
    puzzle.school_config["route"] = []
    puzzle.school_config["lure"] = None
    puzzle.school_x, puzzle.school_y = 2000.0, 350.0
    puzzle.companion_x, puzzle.companion_y = 2000.0, 350.0
    puzzle.states["crosswind-fan"] = 1
    school_before = puzzle.school_x
    companion_before = puzzle.companion_x
    puzzle.update_entities_current(0.05, (game.player,))
    assert puzzle.school_x > school_before
    assert puzzle.companion_x > companion_before

    puzzle.companion_mode = "assist"
    puzzle.companion_x, puzzle.companion_y = 4200.0, 320.0
    puzzle.states["amber-spore-bell"] = True
    puzzle.states["teal-spore-bell"] = True
    puzzle.states["violet-spore-bell"] = True
    puzzle.states["crosswind-fan"] = 1
    puzzle.states["mooncap-frond"] = False
    puzzle.update_companion(0.1, game.player)
    assert puzzle.states["central-bloom"] is False
    assert "waiting" in puzzle.last_hint.lower()


def test_level_twelve_companion_import_targets_authored_root_switch() -> None:
    document = from_campaign_level(create_campaign_level(12))
    companion = document["objective"]["companion"]
    assert companion["task"] == {
        "x": 3040.0, "y": 330.0, "device_id": "root-current-switch", "state": True,
    }
    game = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    puzzle = game.puzzle
    puzzle.companion_mode = "assist"
    puzzle.companion_x, puzzle.companion_y = 3040.0, 330.0
    puzzle.update_companion(0.05, game.player)
    assert puzzle.states["root-current-switch"] is True


def test_editor_places_and_inspects_gravity_and_moving_platforms() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""

    editor.tool = "gravity_field"
    editor.place((700.0, 250.0))
    assert editor.selected == ("gravity_fields", 0)
    gravity = editor.doc["gravity_fields"][0]
    editor._apply_inspector_value("radius", 240.0)
    assert gravity["radius"] == 240.0
    assert editor.object_bounds("gravity_fields", 0) is not None

    editor.tool = "moving_platform"
    editor.place((900.0, 300.0))
    assert editor.selected == ("moving_platforms", 0)
    moving = editor.doc["moving_platforms"][0]
    assert moving["mooring_device"] in {
        item["id"] for item in editor.doc["puzzle_devices"]
    }
    assert editor.object_bounds("moving_platforms", 0) is not None
    specs = {item[0]: item for item in editor._inspector_specs()}
    assert specs["ep7:flag|selected|water.enabled"][2] is False
    assert specs["ep7:flag|selected|current.enabled"][2] is False
    assert specs["mooring_device"][3] == "enum"

    editor._apply_inspector_value("ep7:flag|selected|water.enabled", True)
    editor._apply_inspector_value("ep7:value|selected|water.surface_y", "320")
    assert moving["water"]["surface_y"] == 320.0


def test_level_ten_kelp_fields_import_growth_entangle_and_gate_geometry() -> None:
    document = from_campaign_level(create_campaign_level(10))
    assert {field["id"] for field in document["kelp_fields"]} == {
        "fan-root-gate", "side-root-tangle",
    }
    gate = next(field for field in document["kelp_fields"] if field["id"] == "fan-root-gate")
    assert gate["gate"] == [1640.0, 190.0, 28.0, 270.0]
    assert gate["gate_threshold"] == pytest.approx(0.94)
    assert not [
        issue for issue in validate_level(loads_level(dumps_level(document)))
        if issue.severity == "error"
    ]

    restored = loads_level(dumps_level(document))
    game = Game(
        custom_level=to_campaign_level(restored),
        custom_objective=document["objective"],
    )
    puzzle = game.puzzle
    assert puzzle.kelp_gate_blocked("fan-root-gate") is True
    assert any(platform.id == "custom-kelp-gate-fan-root-gate" for platform in game.active_platforms)

    puzzle.states["kelp-fan"] = 1
    puzzle.update_environment((game.player,), 0.1)
    assert puzzle.kelp_growth["fan-root-gate"] < 1.0
    assert puzzle.kelp_gate_blocked("fan-root-gate") is False
    game._sync_puzzle_geometry()
    assert not any(platform.id == "custom-kelp-gate-fan-root-gate" for platform in game.active_platforms)

    tangle = next(field for field in puzzle.kelp_fields if field["id"] == "side-root-tangle")
    puzzle.kelp_growth["side-root-tangle"] = 1.0
    game.player.x = float(tangle["x"]) + 25.0
    game.player.y = float(tangle["y"]) + 30.0
    game.player.vx, game.player.vy = 120.0, 80.0
    puzzle.states["side-root-switch"] = True
    puzzle.update_environment((game.player,), 0.1)
    assert "side-root-tangle" in puzzle.kelp_contacts
    assert 0.0 < game.player.vx < 120.0
    assert 0.0 < game.player.vy < 80.0


def test_level_ten_companion_import_waits_for_authored_root_sequence() -> None:
    document = from_campaign_level(create_campaign_level(10))
    companion = document["objective"]["companion"]
    assert companion["task"]["device_id"] == "heart-root-gate"
    assert companion["task"]["prerequisites"] == [
        {"id": "seedling-bud", "state": True},
        {"id": "kelp-fan", "state": 1},
        {"id": "side-root-switch", "state": True},
    ]
    game = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    puzzle = game.puzzle
    puzzle.companion_mode = "assist"
    puzzle.companion_x, puzzle.companion_y = 3910.0, 340.0
    game.player.x = 3910.0 - game.player.width / 2
    game.player.y = 340.0 - game.player.height / 2
    puzzle.states["seedling-bud"] = True
    puzzle.states["kelp-fan"] = 1
    puzzle.states["side-root-switch"] = False
    puzzle.update_companion(0.1, game.player)
    assert puzzle.states["heart-root-gate"] is False
    puzzle.states["side-root-switch"] = True
    puzzle.update_companion(0.1, game.player)
    assert puzzle.states["heart-root-gate"] is True


def test_editor_places_and_inspects_kelp_growth_and_gate_fields() -> None:
    from orca_game.editor.app import Editor

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""
    editor.doc.setdefault("puzzle_devices", []).append({
        "id": "kelp-controller", "label": "Kelp controller", "x": 900.0, "y": 300.0,
        "initial_state": False,
    })
    editor.tool = "kelp_field"
    editor.place((900.0, 300.0))
    assert editor.selected == ("kelp_fields", 0)
    field = editor.doc["kelp_fields"][0]
    assert field["device_id"] in {
        item["id"] for item in editor.doc["puzzle_devices"]
    }
    specs = {item[0]: item for item in editor._inspector_specs()}
    assert specs["device_id"][3] == "enum"
    assert specs["ep7:flag|selected|gate.enabled"][2] is False

    editor._apply_inspector_value("growth_rate", 0.9)
    editor._apply_inspector_value("ep7:flag|selected|gate.enabled", True)
    editor._apply_inspector_value("ep7:value|selected|gate.0", "1000")
    editor._apply_inspector_value("ep7:value|selected|gate.1", "200")
    editor._apply_inspector_value("ep7:value|selected|gate.2", "30")
    editor._apply_inspector_value("ep7:value|selected|gate.3", "160")
    assert field["growth_rate"] == pytest.approx(0.9)
    assert field["gate"] == [1000.0, 200.0, 30.0, 160.0]
    editor._apply_inspector_value("ep7:value|selected|gate.2", "-3")
    assert field["gate"] == [1000.0, 200.0, 30.0, 160.0]
    assert "positive" in editor.message.lower()

    bounds = editor.object_bounds("kelp_fields", 0)
    assert bounds is not None and (bounds.width, bounds.height) == (160, 200)
    assert editor.hit_test((900.0, 300.0)) == ("kelp_fields", 0)


def test_campaign_level_one_current_matches_imported_custom_runtime() -> None:
    document = from_campaign_level(create_campaign_level(1))
    zone = document["current_zones"][0]
    campaign = Game(level_number=1)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    for requirement in zone.get("requires", ()):
        campaign.puzzle.states[requirement["id"]] = requirement.get("state", True)
        custom.puzzle.states[requirement["id"]] = requirement.get("state", True)
    centre_x = float(zone["x"]) + float(zone["w"]) / 2
    centre_y = float(zone["y"]) + float(zone["h"]) / 2
    for game in (campaign, custom):
        game.player.x = centre_x - game.player.width / 2
        game.player.y = centre_y - game.player.height / 2

    campaign.puzzle.update_currents(campaign.player)
    custom._update_custom_currents(custom.player)
    assert custom.player.current_flow_x == pytest.approx(campaign.player.current_flow_x)
    assert custom.player.current_flow_y == pytest.approx(campaign.player.current_flow_y)
    assert custom.player.current_surf_multiplier == pytest.approx(
        campaign.player.current_surf_multiplier
    )


def test_campaign_level_nine_echo_returns_match_imported_custom_runtime() -> None:
    document = from_campaign_level(create_campaign_level(9))
    campaign = Game(level_number=9)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    surface = document["echo_surfaces"][0]
    for game in (campaign, custom):
        game.player.x = float(surface["x"]) + float(surface["w"]) / 2 - game.player.width / 2
        game.player.y = float(surface["y"]) + float(surface["h"]) / 2 - game.player.height / 2

    campaign.puzzle.sonar(campaign.player)
    custom.puzzle.sonar(custom.player)
    assert [(item[0], item[1]) for item in custom.puzzle.last_echoes] == [
        (item[0], item[1]) for item in campaign.puzzle.last_echoes
    ]
    assert [item[2] for item in custom.puzzle.last_echoes] == pytest.approx(
        [item[2] for item in campaign.puzzle.last_echoes]
    )


def test_campaign_level_nineteen_gravity_matches_imported_custom_runtime() -> None:
    document = from_campaign_level(create_campaign_level(19))
    campaign = Game(level_number=19)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    field = document["gravity_fields"][0]
    for game in (campaign, custom):
        game.puzzle.states[field["gate_device"]] = field["gate_state"]
        game.puzzle.states[field["polarity_device"]] = field["attract_state"]
        game.player.x = float(field["x"]) - float(field["radius"]) * 0.55
        game.player.y = float(field["y"]) - game.player.height / 2
        game.player.vx = 0.0
        game.player.vy = 0.0

    campaign.puzzle.update_environment(campaign.player, 0.1)
    custom._apply_custom_gravity_fields(0.1)
    assert custom.player.vx == pytest.approx(campaign.player.vx)
    assert custom.player.vy == pytest.approx(campaign.player.vy)


def test_level_seven_acoustic_memory_record_replay_and_reveal_match_campaign() -> None:
    document = from_campaign_level(create_campaign_level(7))
    config = document["objective"]["acoustic_memory"]
    assert "memory-cache" in {
        item["id"] for item in document["puzzle_devices"]
    }
    assert config["required_surface_ids"] == [
        "memory-west-stone", "memory-east-hollow",
    ]
    assert not [
        issue for issue in validate_level(loads_level(dumps_level(document)))
        if issue.severity == "error"
    ]
    campaign = Game(level_number=7, coop=True)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
        coop=True,
    )
    origins = ((2120.0, 320.0, 0), (2550.0, 320.0, 1))
    for x, y, player_index in origins:
        for game in (campaign, custom):
            actor = game.player if player_index == 0 else game.partner
            assert actor is not None
            actor.x = x - actor.width / 2
            actor.y = y - actor.height / 2
        campaign_actor = campaign.player if player_index == 0 else campaign.partner
        custom_actor = custom.player if player_index == 0 else custom.partner
        assert campaign_actor is not None and custom_actor is not None
        campaign.puzzle.sonar(campaign_actor, player_index=player_index)
        custom.puzzle.sonar(custom_actor, player_index=player_index)

    campaign_echoes = {
        echo["surface_id"]
        for pulse in campaign.puzzle.recordings for echo in pulse["echoes"]
    }
    custom_echoes = {
        echo["surface_id"]
        for pulse in custom.puzzle.acoustic_recordings for echo in pulse["echoes"]
    }
    assert custom_echoes == campaign_echoes
    assert set(config["required_surface_ids"]).issubset(custom_echoes)
    assert [
        pulse["player_index"] for pulse in custom.puzzle.acoustic_recordings
    ] == [
        pulse["player_index"] for pulse in campaign.puzzle.recordings
    ] == [0, 1]

    console = config["console"]
    for game in (campaign, custom):
        game.player.x = float(console["x"]) - game.player.width / 2
        game.player.y = float(console["y"]) - game.player.height / 2
    campaign.puzzle.interact(campaign.player)
    custom.puzzle.interact(custom.player)
    for delta_time in (0.01, 0.65, 1.3):
        campaign.puzzle.update(delta_time)
        custom.puzzle.update(delta_time)

    assert "memory-cache" in campaign.puzzle.revealed
    assert "memory-cache" in custom.puzzle.revealed
    assert custom.puzzle.acoustic_cache_reveal_remaining == pytest.approx(
        campaign.puzzle.cache_reveal_remaining
    )


def test_level_ten_companion_import_is_live_and_completes_its_authored_task() -> None:
    document = from_campaign_level(create_campaign_level(10))
    companion = document["objective"]["companion"]
    assert companion["name"] == "Kelp sprite"
    assert companion["task"]["device_id"] == "heart-root-gate"
    assert {
        item["id"] for item in companion["task"]["prerequisites"]
    } == {"seedling-bud", "kelp-fan", "side-root-switch"}
    game = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    puzzle = game.puzzle
    assert puzzle.companion_enabled is True
    for requirement in companion["task"]["prerequisites"]:
        puzzle.states[requirement["id"]] = requirement["state"]
    puzzle.companion_mode = "assist"
    puzzle.companion_x = float(companion["task"]["x"])
    puzzle.companion_y = float(companion["task"]["y"])
    game.player.x = float(companion["task"]["x"]) - game.player.width / 2
    game.player.y = float(companion["task"]["y"]) - game.player.height / 2
    puzzle.update_companion(0.05, game.player)
    assert puzzle.states["heart-root-gate"] is True


def test_level_twenty_one_duet_roles_and_solo_release_match_campaign() -> None:
    document = from_campaign_level(create_campaign_level(21))
    assert len(document["objective"]["diver_plates"]) == 2
    assert document["objective"]["duet"]["min_players"] == 2
    assert not [
        issue for issue in validate_level(loads_level(dumps_level(document)))
        if issue.severity == "error"
    ]
    campaign = Game(level_number=21, coop=True)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
        coop=True,
    )
    assert campaign.partner is not None and custom.partner is not None
    for game in (campaign, custom):
        game.player.x = 3750.0 - game.player.width / 2
        game.player.y = 330.0 - game.player.height / 2
        game.partner.x = 4000.0 - game.partner.width / 2
        game.partner.y = 330.0 - game.partner.height / 2

    campaign.puzzle.update(0.0, campaign.player, campaign.partner)
    custom.puzzle.update_diver_occupancy((custom.player, custom.partner))
    for device_id in ("sanctum-dawn-role", "sanctum-dusk-role"):
        assert custom.puzzle.states[device_id] == campaign.puzzle.states[device_id]
    assert custom.puzzle.duet_ready is True
    assert custom.puzzle.duet_ready == campaign.puzzle.duet_ready
    assert custom.puzzle.states["sanctum-duet-cache"] == (
        campaign.puzzle.states["sanctum-duet-cache"]
    )
    assert "sanctum-duet-cache" in custom.puzzle.revealed

    solo_campaign = Game(level_number=21)
    solo_custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    solo_campaign.puzzle.states["sanctum-solo-switch"] = True
    solo_custom.puzzle.states["sanctum-solo-switch"] = True
    solo_campaign.puzzle.update(0.0, solo_campaign.player, None)
    solo_custom.puzzle.update_diver_occupancy((solo_custom.player,))
    assert solo_custom.puzzle.states["sanctum-duet-cache"] is True
    assert solo_custom.puzzle.states["sanctum-duet-cache"] == (
        solo_campaign.puzzle.states["sanctum-duet-cache"]
    )
    assert "sanctum-duet-cache" in solo_custom.puzzle.revealed


def test_custom_kelp_fields_grow_entangle_and_round_trip() -> None:
    document = sample_level()
    document["puzzle_devices"] = [{
        "id": "kelp-controller", "label": "Kelp controller",
        "x": 400, "y": 250, "initial_state": True,
    }]
    document["kelp_fields"] = [{
        "id": "kelp-test", "x": 100.0, "y": 100.0, "w": 120.0, "h": 120.0,
        "initial_growth": 0.0, "growth_rate": 0.65,
        "entangle_strength": 0.8, "flow_response": 0.5,
        "device_id": "kelp-controller", "active_value": True,
        "gate": None, "gate_threshold": 0.94,
    }]
    restored = loads_level(dumps_level(document))
    assert not [
        issue for issue in validate_level(restored) if issue.severity == "error"
    ]
    game = Game(
        custom_level=to_campaign_level(restored),
        custom_objective=restored["objective"],
    )
    game.player.x, game.player.y = 130.0, 170.0
    game.player.vx, game.player.vy = 100.0, 0.0
    game.puzzle.update_environment((game.player,), 0.1)
    assert game.puzzle.kelp_growth["kelp-test"] == pytest.approx(0.065)
    game.puzzle.kelp_growth["kelp-test"] = 1.0
    game.player.vx = 100.0
    game.puzzle.update_environment((game.player,), 0.1)
    assert game.player.vx < 100.0
    assert "kelp-test" in game.puzzle.kelp_contacts


def test_editor_places_links_resizes_and_saves_kelp_field() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["puzzle_devices"] = [{
        "id": "kelp-controller", "label": "Kelp controller",
        "x": 400, "y": 250, "initial_state": False,
    }]
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.tool = "kelp_field"
    editor.place((700.0, 250.0))
    assert editor.selected == ("kelp_fields", 0)
    field = editor.doc["kelp_fields"][0]
    assert field["device_id"] == "kelp-controller"
    specs = {item[0]: item for item in editor._inspector_specs()}
    assert specs["device_id"][3] == "enum"
    assert "kelp-controller" in specs["device_id"][4]
    bounds = editor.object_bounds("kelp_fields", 0)
    assert bounds is not None and (bounds.width, bounds.height) == (160, 200)
    editor.resize_state = (
        editor.selected, "e", bounds.copy(),
        (float(bounds.right), float(bounds.centery)),
    )
    editor.resize_snapshotted = False
    editor._apply_resize((float(bounds.right + 32), float(bounds.centery)))
    assert field["w"] == pytest.approx(192.0)
    saved = loads_level(dumps_level(editor.doc))
    assert saved["kelp_fields"] == editor.doc["kelp_fields"]


def test_editor_exposes_and_undoes_acoustic_memory_and_boss_station_settings() -> None:
    acoustic_document = from_campaign_level(create_campaign_level(7))
    editor = Editor(create_window=False)
    editor.doc = acoustic_document
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""

    specs = {item[0]: item for item in editor._inspector_specs()}
    for field in (
        "objective.acoustic_memory.bounds.x",
        "objective.acoustic_memory.console.radius",
        "objective.acoustic_memory.max_pulses",
        "objective.acoustic_memory.max_echoes_per_pulse",
        "objective.acoustic_memory.required_surface_ids",
    ):
        assert field in specs

    original_x = acoustic_document["objective"]["acoustic_memory"]["bounds"]["x"]
    editor._apply_inspector_value("objective.acoustic_memory.bounds.x", original_x + 10.0)
    assert acoustic_document["objective"]["acoustic_memory"]["bounds"]["x"] == original_x + 10.0
    assert editor.undo

    boss_document = from_campaign_level(create_campaign_level(1))
    editor.doc = boss_document
    editor.selected = None
    boss_specs = {item[0]: item for item in editor._inspector_specs()}
    assert "objective.boss_station.trigger" in boss_specs
    assert "objective.boss_station.window_seconds" in boss_specs
    original_window = boss_document["objective"]["boss_station"]["window_seconds"]
    editor._apply_inspector_value(
        "objective.boss_station.window_seconds", original_window + 0.1
    )
    assert boss_document["objective"]["boss_station"]["window_seconds"] == pytest.approx(
        original_window + 0.1
    )


def test_acoustic_memory_schema_bounds_echoes_per_pulse() -> None:
    document = from_campaign_level(create_campaign_level(7))
    document["objective"]["acoustic_memory"]["max_echoes_per_pulse"] = 33
    issues = validate_level(document)
    assert any(
        issue.severity == "error"
        and "max_echoes_per_pulse" in issue.message
        for issue in issues
    )


def test_level_fourteen_floe_physics_matches_imported_custom_runtime() -> None:
    document = from_campaign_level(create_campaign_level(14))
    campaign = Game(level_number=14)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    assert custom.custom_moving_platforms is not None
    valves = ("west-current-valve", "middle-current-valve", "east-current-valve")
    for game in (campaign, custom):
        for valve_id in valves:
            game.puzzle.states[valve_id] = True

    for _ in range(12):
        dt = 1.0 / 30.0
        campaign.puzzle.update(dt)
        campaign.puzzle.update_floes(dt, ())
        custom.custom_moving_platforms.update(dt, (), custom.puzzle.states)

    for floe_id in ("west-floe", "middle-floe", "east-floe"):
        source = campaign.puzzle.floe_motion[floe_id]
        imported = custom.custom_moving_platforms.motion[floe_id]
        for key in ("x", "y", "vx", "vy", "angle", "angular_velocity"):
            assert imported[key] == pytest.approx(source[key], abs=1e-6), (
                floe_id, key, imported[key], source[key]
            )
    for source_basin, custom_surface in zip(
        campaign.puzzle.water_render_data,
        custom.custom_moving_platforms.water_surfaces.values(),
    ):
        assert custom_surface == pytest.approx(source_basin["surface_y"], abs=1e-6)


def test_level_nineteen_shade_trace_and_playback_match_custom_import() -> None:
    document = from_campaign_level(create_campaign_level(19))
    campaign = Game(level_number=19)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    source_shade = campaign.shades[0]
    imported_shade = custom.shades[0]
    assert source_shade.allowed_device_ids == imported_shade.allowed_device_ids == {
        "shade-memory-sigil"
    }
    assert len(custom.shades) == 1

    source_player = Player(x=1000.0, y=300.0)
    imported_player = Player(x=1000.0, y=300.0)
    for system, actor in (
        (source_shade, source_player),
        (imported_shade, imported_player),
    ):
        assert system.start_recording(actor) is True
        for index in range(8):
            actor.x = 1000.0 + index * 24.0
            actor.y = 300.0 + (index % 2) * 8.0
            if index == 3:
                assert system.record_interaction("shade-memory-sigil") is True
            assert system.record(0.05, actor) is True
        assert system.stop_recording() is True

    assert imported_shade.frames == source_shade.frames
    assert imported_shade.start_playback() is True
    assert source_shade.start_playback() is True
    source_events = []
    imported_events = []
    for _ in range(8):
        source_shade.update(0.05, lambda device_id, actor: source_events.append((device_id, actor)))
        imported_shade.update(0.05, lambda device_id, actor: imported_events.append((device_id, actor)))
    assert imported_events == source_events
    assert imported_shade.actor == source_shade.actor



def _custom_predator_prey_profile() -> dict:
    return {
        "schema_version": 1,
        "bounds": [0.0, 0.0, 500.0, 300.0],
        "species": [
            {
                "species_id": "reef-hunter", "ecosystem_role": "predator",
                "behavior_tags": ["hunts"], "perception_radius": 120.0,
                "preferred_distance": 0.0, "cruise_speed": 0.0,
                "pursuit_speed": 0.0, "escape_speed": 0.0,
                "turn_rate": 0.0, "capture_radius": 24.0,
                "cooldown_seconds": 2.0, "group_id": None,
                "field_response_tags": [],
            },
            {
                "species_id": "silver-minnow", "ecosystem_role": "prey",
                "behavior_tags": ["evades", "schooling", "refuge_seeking"],
                "perception_radius": 120.0, "preferred_distance": 30.0,
                "cruise_speed": 0.0, "pursuit_speed": 0.0,
                "escape_speed": 0.0, "turn_rate": 0.0,
                "capture_radius": 0.0, "cooldown_seconds": 0.0,
                "group_id": "silver-minnow-school",
                "field_response_tags": ["attractible", "repellible"],
            },
        ],
        "relationships": [{
            "id": "reef-hunter-minnow",
            "predator_species": "reef-hunter",
            "prey_species": "silver-minnow",
            "enabled": True,
            "min_predator_count": 1,
            "max_active_hunts": 1,
            "outcome": "consume",
            "prey_recovery": "remain_absent",
            "cooldown_seconds": 2.0,
            "puzzle_tags": [],
        }],
        "roster": [
            {"id": "hunter-1", "species_id": "reef-hunter",
             "x": 100.0, "y": 100.0, "active": True},
            {"id": "minnow-1", "species_id": "silver-minnow",
             "x": 110.0, "y": 100.0, "active": True},
            {"id": "protected-school", "species_id": "silver-minnow",
             "x": 101.0, "y": 100.0, "active": True,
             "protected": True, "huntable": False,
             "group_id": "silver-minnow-school"},
        ],
        "refuges": [{"id": "reef-cave", "x": 300.0, "y": 160.0, "w": 90.0, "h": 70.0}],
        "occluders": [],
        "puzzle_tags": [],
        "recovery_targets": {},
        "recovery_speed": 90.0,
    }


def test_custom_predator_prey_profile_validates_round_trips_and_runs_bounded_lifecycle() -> None:
    document = sample_level()
    document["predator_prey"] = _custom_predator_prey_profile()
    assert not [
        issue for issue in validate_level(document)
        if issue.severity == "error"
    ], validate_level(document)

    restored = loads_level(dumps_level(document))
    assert restored["predator_prey"] == document["predator_prey"]
    campaign_level = to_campaign_level(restored)
    assert campaign_level.predator_prey == document["predator_prey"]

    game = Game(
        custom_level=campaign_level,
        custom_objective=restored["objective"],
    )
    runtime = game.puzzle.predator_prey_runtime
    assert runtime is not None
    assert len(runtime.roster) == 3
    assert runtime.bounds == (0.0, 0.0, 500.0, 300.0)
    for _ in range(10):
        game.puzzle.update_predator_prey(0.1)

    actors = {item["id"]: item for item in runtime.roster}
    assert actors["minnow-1"]["active"] is False
    assert actors["minnow-1"]["lifecycle_state"] == "consumed"
    assert actors["protected-school"]["active"] is True
    assert actors["protected-school"]["lifecycle_state"] not in {"consumed", "scattered"}
    assert len(runtime.processed_event_ids) == 1
    assert runtime.tick_id == 10

    game.puzzle.reset_runtime()
    reset_actors = {item["id"]: item for item in runtime.roster}
    assert reset_actors["minnow-1"]["active"] is True
    assert reset_actors["protected-school"]["active"] is True
    assert runtime.tick_id == 0
    assert runtime.processed_event_ids == ()


def test_custom_predator_prey_runtime_advances_from_the_main_game_step() -> None:
    document = sample_level()
    document["predator_prey"] = _custom_predator_prey_profile()
    level = to_campaign_level(loads_level(dumps_level(document)))
    game = Game(custom_level=level, custom_objective=document["objective"])
    runtime = game.puzzle.predator_prey_runtime
    assert runtime is not None
    assert runtime.tick_id == 0

    game._step(1.0 / 60.0)

    assert runtime.tick_id == 1
    assert len(runtime.roster) == 3


def test_campaign_echo_surfaces_for_levels_nine_and_nineteen_run_after_import() -> None:
    for level_number in (9, 19):
        document = from_campaign_level(create_campaign_level(level_number))
        assert document["echo_surfaces"], f"Level {level_number} lost its authored echo surfaces"
        restored = loads_level(dumps_level(document))
        imported = to_campaign_level(restored)
        game = Game(custom_level=imported, custom_objective=restored["objective"])

        surface = restored["echo_surfaces"][0]
        game.player.x = float(surface["x"])
        game.player.y = float(surface["y"])
        game.puzzle.sonar(game.player)

        assert surface["id"] in game.puzzle.revealed_surfaces
        assert any(
            surface_id == surface["id"] and material == surface["material"]
            for surface_id, material, _distance in game.puzzle.last_echoes
        ), f"Level {level_number} changed an echo material during import"


def test_custom_predator_prey_validation_rejects_missing_relationship_devices() -> None:
    document = sample_level()
    document["puzzle_devices"] = [{
        "id": "habitat-switch", "label": "Habitat switch",
        "x": 400.0, "y": 250.0, "initial_state": False,
    }]
    document["predator_prey"] = _custom_predator_prey_profile()
    document["predator_prey"]["puzzle_tags"] = ["habitat-switch"]
    document["predator_prey"]["relationships"][0]["puzzle_tags"] = ["missing-device"]
    issues = validate_level(document)
    assert any(
        issue.severity == "error"
        and "references missing puzzle device 'missing-device'" in issue.message
        for issue in issues
    )


def test_editor_custom_predator_prey_actors_and_refuges_are_editable_and_persist() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.dirty = False

    editor.tool = "predator_actor"
    editor.place((700.0, 300.0))
    assert editor.selected == ("predator_prey_roster", 0)
    profile = editor.doc["predator_prey"]
    actor = profile["roster"][0]
    assert actor["species_id"] == "reef-hunter"
    specs = {item[0]: item for item in editor._inspector_specs()}
    assert specs["species_id"][3] == "enum"
    assert set(specs["species_id"][4]) == {"reef-hunter", "reef-minnow"}

    original_x = actor["x"]
    editor.nudge_selection(12.0, 0.0)
    assert actor["x"] == pytest.approx(original_x + 12.0)

    editor.tool = "prey_actor"
    editor.place((820.0, 340.0))
    assert editor.selected == ("predator_prey_roster", 1)
    assert editor.doc["predator_prey"]["roster"][1]["species_id"] == "reef-minnow"

    editor.tool = "predator_prey_refuge"
    editor.place_rectangle((100.0, 120.0), (240.0, 210.0))
    assert editor.selected == ("predator_prey_refuges", 0)
    refuge = editor.doc["predator_prey"]["refuges"][0]
    assert editor.object_bounds("predator_prey_refuges", 0) is not None
    editor._apply_inspector_value("w", 170.0)
    assert refuge["w"] == pytest.approx(170.0)

    editor.delete_selection()
    assert editor.doc["predator_prey"]["refuges"] == []
    round_tripped = loads_level(dumps_level(editor.doc))
    assert [item["id"] for item in round_tripped["predator_prey"]["roster"]] == [
        "predator-1", "prey-1",
    ]
    assert not [
        issue for issue in validate_level(round_tripped)
        if issue.severity == "error"
    ]


def test_level_nineteen_shade_plate_switch_and_cache_gates_match_custom_import() -> None:
    document = from_campaign_level(create_campaign_level(19))
    campaign = Game(level_number=19)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    devices = {item.id: item for item in custom.puzzle.devices}
    assert devices["shade-memory-sigil"].requires == ({"id": "shore-rune", "state": True},)
    assert devices["shade-secret-switch"].requires == ({"id": "shade-memory-plate", "state": True},)
    assert devices["shade-memory-cache"].requires == ({"id": "shade-secret-switch", "state": True},)
    assert devices["shade-memory-plate"].interaction_enabled is False

    # Sonar alone must not reveal the optional memory cache in either runtime.
    for game in (campaign, custom):
        game.player.x = 1740.0 - game.player.width / 2
        game.player.y = 330.0 - game.player.height / 2
        game.puzzle.sonar(game.player)
    assert "shade-memory-cache" not in campaign.puzzle.revealed
    assert "shade-memory-cache" not in custom.puzzle.revealed

    campaign.puzzle.states["shore-rune"] = True
    custom.puzzle.states["shore-rune"] = True
    shade_at_sigil = {"x": 1095.0, "y": 220.0, "width": 50.0, "height": 50.0}
    assert campaign.puzzle.interact_from_shade("shade-memory-sigil", shade_at_sigil) is True
    assert custom.puzzle.interact_from_shade("shade-memory-sigil", shade_at_sigil) is True
    assert custom.puzzle.states["shade-memory-sigil"] == campaign.puzzle.states["shade-memory-sigil"]

    shade_on_plate = {"x": 1310.0, "y": 345.0, "width": 40.0, "height": 40.0}
    campaign.puzzle.update_shade_occupancy((shade_on_plate,))
    custom.puzzle.update_shade_occupancy((shade_on_plate,))
    assert campaign.puzzle.states["shade-memory-plate"] is True
    assert custom.puzzle.states["shade-memory-plate"] is True

    # The plate is shade-only and is not a diver-operated interaction target.
    for game in (campaign, custom):
        game.player.x = 1320.0 - game.player.width / 2
        game.player.y = 355.0 - game.player.height / 2
    assert campaign.puzzle.nearest(campaign.player) is None
    assert custom.puzzle.nearest(custom.player) is None

    for game in (campaign, custom):
        game.player.x = 1570.0 - game.player.width / 2
        game.player.y = 330.0 - game.player.height / 2
    campaign_hint = campaign.puzzle.interact(campaign.player)
    custom.puzzle.nearest(custom.player)
    custom_hint = custom.puzzle.interact(custom.player)
    assert "memory plate" in campaign_hint.lower()
    assert "waiting" not in custom_hint.lower() or custom.puzzle.states["shade-secret-switch"] is True
    assert campaign.puzzle.states["shade-secret-switch"] is True
    assert custom.puzzle.states["shade-secret-switch"] is True
    assert "shade-memory-cache" in campaign.puzzle.revealed
    assert "shade-memory-cache" in custom.puzzle.revealed

    for game in (campaign, custom):
        game.player.x = 1740.0 - game.player.width / 2
        game.player.y = 330.0 - game.player.height / 2
    campaign.puzzle.interact(campaign.player)
    custom.puzzle.nearest(custom.player)
    custom.puzzle.interact(custom.player)
    assert campaign.puzzle.states["shade-memory-cache"] is True
    assert custom.puzzle.states["shade-memory-cache"] is True


def test_level_fourteen_custom_floe_push_and_rotating_rider_match_campaign() -> None:
    document = from_campaign_level(create_campaign_level(14))
    campaign = Game(level_number=14)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    moving = custom.custom_moving_platforms
    assert moving is not None

    for game, motion in (
        (campaign, campaign.puzzle.floe_motion["west-floe"]),
        (custom, moving.motion["west-floe"]),
    ):
        motion["x"] = 900.0
        motion["y"] = 345.0
        motion["vx"] = 24.0
        motion["vy"] = 0.0
        motion["angle"] = 0.08
        motion["angular_velocity"] = 0.7
        game.player.x = 900.0 - game.player.width / 2
        game.player.y = 345.0 + 24.0 - game.player.height
        game.player.vx = 0.0
        game.player.vy = 0.0
        game.player.grounded = True

    assert campaign.puzzle.player_is_riding_floe(campaign.player, "west-floe") is True
    assert moving.is_riding(custom.player, "west-floe") is True
    previous = campaign.puzzle.floe_transform("west-floe")
    dt = 1.0 / 30.0
    campaign.puzzle.update_floes(dt, (campaign.player,))
    campaign.puzzle.carry_player_with_floe(campaign.player, "west-floe", previous)
    custom._step_custom_moving_platforms(dt)

    source = campaign.puzzle.floe_motion["west-floe"]
    imported = moving.motion["west-floe"]
    for key in ("x", "y", "vx", "vy", "angle", "angular_velocity"):
        assert imported[key] == pytest.approx(source[key], abs=1e-6)
    assert custom.player.x == pytest.approx(campaign.player.x, abs=1e-6)
    assert custom.player.y == pytest.approx(campaign.player.y, abs=1e-6)


def test_level_two_glowfish_school_plate_and_cache_match_campaign_custom_import() -> None:
    document = from_campaign_level(create_campaign_level(2))
    school = document["objective"]["school"]
    assert school["plate"] == {
        "device_id": "garden-ecosystem-plate",
        "cache_device_id": "garden-ecosystem-cache",
        "x": 3650.0, "y": 420.0, "radius": 58.0,
        "hold_seconds": 0.5,
    }
    restored = loads_level(dumps_level(document))
    custom = Game(
        custom_level=to_campaign_level(restored),
        custom_objective=restored["objective"],
    )
    campaign = Game(level_number=2)

    custom_devices = {item.id: item for item in custom.puzzle.devices}
    assert custom_devices["garden-ecosystem-plate"].interaction_enabled is False
    assert custom_devices["garden-ecosystem-cache"].hidden is True
    assert custom_devices["garden-ecosystem-cache"].requires == (
        {"id": "garden-ecosystem-plate", "state": True},
    )

    # Keep both schools on the authored plate with the same whistle command.
    for game in (campaign, custom):
        game.player.x = 3700.0 - game.player.width / 2
        game.player.y = 420.0 - game.player.height / 2
        game.puzzle.school_x = 3650.0
        game.puzzle.school_y = 420.0
        assert game.puzzle.emit_call(game.player, "whistle") is True

    for _ in range(12):
        # The authored LevelTwoPuzzle advances its school from update(); the
        # generic custom puzzle exposes the equivalent entity-current step.
        campaign.puzzle.update(0.05, campaign.player)
        custom.puzzle.update_entities_current(0.05, (custom.player,))

    assert campaign.puzzle.states["garden-ecosystem-plate"] is True
    assert custom.puzzle.states["garden-ecosystem-plate"] is True
    assert "garden-ecosystem-cache" not in {
        item.id for item in campaign.puzzle.devices if item.hidden
    }
    assert "garden-ecosystem-cache" in custom.puzzle.revealed

    # The cache becomes a normal optional interaction only after school occupancy.
    for game in (campaign, custom):
        game.player.x = 4050.0 - game.player.width / 2
        game.player.y = 220.0 - game.player.height / 2
        if game is campaign:
            hint = game.puzzle.interact(game.player)
        else:
            game.puzzle.nearest(game.player)
            hint = game.puzzle.interact(game.player)
        assert "cache" in hint.lower()
        assert game.puzzle.states["garden-ecosystem-cache"] is True

    custom.puzzle.reset_runtime()
    assert custom.puzzle.states["garden-ecosystem-plate"] is False
    assert custom.puzzle.states["garden-ecosystem-cache"] is False
    assert "garden-ecosystem-cache" not in custom.puzzle.revealed
    assert custom.puzzle.school_plate_seconds == 0.0


@pytest.mark.parametrize("level_number", [10, 11, 12])
def test_campaign_companion_progression_matches_custom_after_round_trip(level_number: int) -> None:
    """Compare companion commands, gating and completion against each authored puzzle."""
    document = from_campaign_level(create_campaign_level(level_number))
    restored = loads_level(dumps_level(document))
    custom = Game(
        custom_level=to_campaign_level(restored),
        custom_objective=restored["objective"],
    )
    campaign = Game(level_number=level_number)
    imported = restored["objective"]["companion"]
    campaign_puzzle, custom_puzzle = campaign.puzzle, custom.puzzle

    # The imported companion starts at the same authored recovery point.
    start = imported["start"]
    assert (custom_puzzle.companion_x, custom_puzzle.companion_y) == pytest.approx(
        (start["x"], start["y"])
    )
    assert campaign_puzzle.companion_position == pytest.approx(
        (start["x"], start["y"])
    )

    # Exercise the actual follow -> wait -> assist command cycle for both games.
    for game in (campaign, custom):
        game.player.x = start["x"] - game.player.width / 2
        game.player.y = start["y"] - game.player.height / 2
        assert "hold position" in game.puzzle.interact(game.player).lower()
        assert "assist" in game.puzzle.interact(game.player).lower()
        assert game.puzzle.companion_mode == "assist"

    task = imported["task"]
    task_position = (float(task["x"]), float(task["y"]))
    task_id = str(task["device_id"])

    if level_number in (10, 11):
        # Levels 10 and 11 recover to their authored start even during assist.
        # Level 12 intentionally keeps an assisting companion at its task.
        for game in (campaign, custom):
            game.puzzle.companion_x, game.puzzle.companion_y = (
                task_position[0] - 500.0, task_position[1]
            )
        campaign.puzzle.update_companion(0.05, campaign.player)
        custom.puzzle.update_companion(0.05, custom.player)
        assert campaign.puzzle.companion_mode == custom.puzzle.companion_mode == "follow"
        assert custom.puzzle.companion_position == pytest.approx(
            campaign.puzzle.companion_position, abs=1e-6
        )
    else:
        # The Level 12 authored update excludes assist mode from recovery.
        for game in (campaign, custom):
            game.puzzle.companion_x, game.puzzle.companion_y = (
                task_position[0] - 500.0, task_position[1]
            )
        campaign.puzzle.update_companion(0.05, campaign.player)
        custom.puzzle.update_companion(0.05, custom.player)
        assert campaign.puzzle.companion_mode == custom.puzzle.companion_mode == "assist"
        assert custom.puzzle.companion_position == pytest.approx(
            campaign.puzzle.companion_position, abs=1e-6
        )

    # Put the owner at the authored task so the recovery threshold does not
    # interfere with the remaining progression checks.
    for game in (campaign, custom):
        game.player.x = task_position[0] - game.player.width / 2
        game.player.y = task_position[1] - game.player.height / 2
        game.puzzle.companion_owner = game.player
        game.puzzle.companion_mode = "assist"
        game.puzzle.companion_x, game.puzzle.companion_y = task_position

    if level_number == 10:
        campaign_puzzle.sequence_progress = 1
        campaign_puzzle.states["kelp-fan"] = 1
        custom_puzzle.states.update({
            "seedling-bud": True, "kelp-fan": 1, "side-root-switch": False,
        })
        campaign_puzzle.update_companion(0.05, campaign.player)
        custom_puzzle.update_companion(0.05, custom.player)
        assert campaign_puzzle.states[task_id] is False
        assert custom_puzzle.states[task_id] is False
        assert campaign_puzzle.companion_mode == custom_puzzle.companion_mode == "assist"
        campaign_puzzle.sequence_progress = 2
        campaign_puzzle.states["side-root-switch"] = True
        custom_puzzle.states["side-root-switch"] = True
    elif level_number == 11:
        campaign_puzzle.sequence_progress = 2
        campaign_puzzle.states.update({
            "amber-spore-bell": True, "teal-spore-bell": True,
            "crosswind-fan": 1, "mooncap-frond": True,
        })
        custom_puzzle.states.update({
            "amber-spore-bell": True, "teal-spore-bell": True,
            "crosswind-fan": 1, "mooncap-frond": True,
            "violet-spore-bell": False,
        })
        campaign_puzzle.update_companion(0.05, campaign.player)
        custom_puzzle.update_companion(0.05, custom.player)
        assert campaign_puzzle.states[task_id] is False
        assert custom_puzzle.states[task_id] is False
        assert campaign_puzzle.companion_mode == custom_puzzle.companion_mode == "assist"
        campaign_puzzle.sequence_progress = 3
        campaign_puzzle.states["violet-spore-bell"] = True
        custom_puzzle.states["violet-spore-bell"] = True

    campaign_puzzle.update_companion(0.05, campaign.player)
    custom_puzzle.update_companion(0.05, custom.player)
    assert campaign_puzzle.states[task_id] is True
    assert custom_puzzle.states[task_id] is True
    assert campaign_puzzle.companion_mode == custom_puzzle.companion_mode == "follow"
    assert (custom_puzzle.companion_x, custom_puzzle.companion_y) == pytest.approx(
        campaign_puzzle.companion_position, abs=1e-6
    )


def test_campaign_companion_recovery_policy_is_preserved_in_custom_imports() -> None:
    expected = {
        10: (True, True),
        11: (True, True),
        12: (True, False),
    }
    for level_number, policy in expected.items():
        document = loads_level(dumps_level(from_campaign_level(create_campaign_level(level_number))))
        companion = document["objective"]["companion"]
        assert (
            companion["recover_to_start"],
            companion["recover_during_assist"],
        ) == policy
        assert not [
            issue for issue in validate_level(document)
            if issue.severity == "error"
        ]


def test_level_eleven_living_school_campaign_custom_route_and_device_parity() -> None:
    from orca_game.level_eleven import LevelElevenPuzzle

    document = from_campaign_level(create_campaign_level(11))
    restored = loads_level(dumps_level(document))
    custom_game = Game(
        custom_level=to_campaign_level(restored),
        custom_objective=restored["objective"],
    )
    campaign = LevelElevenPuzzle()
    custom = custom_game.puzzle

    def interact_both(device_id: str, x: float, y: float) -> None:
        actor_campaign = Player(x=x - 33.0, y=y - 21.5)
        actor_custom = Player(x=x - 33.0, y=y - 21.5)
        campaign.interact(actor_campaign)
        custom.nearest(actor_custom)
        custom.interact(actor_custom)
        assert custom.states[device_id] == campaign.states[device_id]

    def advance(steps: int = 1) -> None:
        for _ in range(steps):
            campaign.update(0.05)
            campaign.update_entities_current(0.05)
            custom.update_entities_current(0.05, (custom_game.player,))
            assert custom.school_position == pytest.approx(campaign.school_position)

    advance(30)
    interact_both("amber-spore-bell", 520.0, 340.0)
    advance(120)
    assert custom.school_y < 275.0
    assert campaign.school_y < 275.0

    interact_both("teal-spore-bell", 1710.0, 330.0)
    advance(8)
    interact_both("crosswind-fan", 2200.0, 330.0)
    assert custom.states["crosswind-fan"] == campaign.states["crosswind-fan"] == 1
    advance(24)

    interact_both("glowfish-lure", 1180.0, 250.0)
    advance(80)
    assert custom.school_lure_satisfied is campaign.school_lure_satisfied
    assert custom.school_lure_satisfied is True

    interact_both("violet-spore-bell", 3020.0, 335.0)
    advance(24)
    interact_both("mooncap-frond", 3650.0, 340.0)
    advance(24)

    campaign.companion_x, campaign.companion_y = 2000.0, 350.0
    custom.companion_x, custom.companion_y = 2000.0, 350.0
    campaign.school_x, campaign.school_y = 2000.0, 350.0
    custom.school_x, custom.school_y = 2000.0, 350.0
    # Isolate the entity-current comparison: the campaign's route update
    # runs in update(), while this direct call exercises only the current field.
    custom.school_config["route"] = []
    campaign.update_entities_current(0.05)
    custom.update_entities_current(0.05, (custom_game.player,))
    assert custom.school_position == pytest.approx(campaign.school_position)
    assert (custom.companion_x, custom.companion_y) == pytest.approx(
        campaign.companion_position
    )


@pytest.mark.parametrize(
    ("floe_id", "start_x"),
    [("west-floe", 900.0), ("middle-floe", 2200.0), ("east-floe", 3500.0)],
)
@pytest.mark.parametrize(("push_from", "direction"), [("left", 1.0), ("right", -1.0)])
def test_level_fourteen_all_floes_match_campaign_for_two_sided_diver_pushes(
    floe_id: str, start_x: float, push_from: str, direction: float,
) -> None:
    document = from_campaign_level(create_campaign_level(14))
    campaign = Game(level_number=14)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    moving = custom.custom_moving_platforms
    assert moving is not None

    for game, motion in (
        (campaign, campaign.puzzle.floe_motion[floe_id]),
        (custom, moving.motion[floe_id]),
    ):
        motion.update({
            "x": start_x, "y": 345.0, "vx": 0.0, "vy": 0.0,
            "angle": 0.0, "angular_velocity": 0.0,
        })
        player = game.player
        floe_width = 58.0
        offset = floe_width / 2 + player.width / 2 - 5.0
        player.x = start_x - offset - player.width / 2 if push_from == "left" else start_x + offset - player.width / 2
        player.y = 345.0 - player.height / 2
        player.vx = 160.0 * direction
        player.vy = 0.0

    dt = 1.0 / 30.0
    campaign.puzzle.update_floes(dt, (campaign.player,))
    moving.update(dt, (custom.player,), custom.puzzle.states)

    source = campaign.puzzle.floe_motion[floe_id]
    imported = moving.motion[floe_id]
    for key in ("x", "y", "vx", "vy", "angle", "angular_velocity"):
        assert imported[key] == pytest.approx(source[key], abs=1e-6)
    assert source["vx"] * direction > 0.0
    assert source["angular_velocity"] * direction > 0.0


@pytest.mark.parametrize(
    ("floe_id", "start_x"),
    [("west-floe", 900.0), ("middle-floe", 2200.0), ("east-floe", 3500.0)],
)
def test_level_fourteen_each_floe_carries_rider_then_allows_detachment(
    floe_id: str, start_x: float,
) -> None:
    document = from_campaign_level(create_campaign_level(14))
    campaign = Game(level_number=14)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    moving = custom.custom_moving_platforms
    assert moving is not None

    for game, motion in (
        (campaign, campaign.puzzle.floe_motion[floe_id]),
        (custom, moving.motion[floe_id]),
    ):
        motion.update({
            "x": start_x, "y": 345.0, "vx": 24.0, "vy": 0.0,
            "angle": 0.08, "angular_velocity": 0.7,
        })
        game.player.x = start_x - game.player.width / 2
        game.player.y = 345.0 + 24.0 - game.player.height
        game.player.vx = game.player.vy = 0.0
        game.player.grounded = True

    assert campaign.puzzle.player_is_riding_floe(campaign.player, floe_id)
    assert moving.is_riding(custom.player, floe_id)
    previous = campaign.puzzle.floe_transform(floe_id)
    dt = 1.0 / 30.0
    campaign.puzzle.update_floes(dt, (campaign.player,))
    campaign.puzzle.carry_player_with_floe(campaign.player, floe_id, previous)
    custom._step_custom_moving_platforms(dt)

    source = campaign.puzzle.floe_motion[floe_id]
    imported = moving.motion[floe_id]
    for key in ("x", "y", "vx", "vy", "angle", "angular_velocity"):
        assert imported[key] == pytest.approx(source[key], abs=1e-6)
    assert (custom.player.x, custom.player.y) == pytest.approx(
        (campaign.player.x, campaign.player.y), abs=1e-6
    )

    # Once the diver leaves the support surface, later floe motion must not
    # keep carrying the diver as if grounded.
    for game in (campaign, custom):
        game.player.grounded = False
    detached_positions = (
        (campaign.player.x, campaign.player.y),
        (custom.player.x, custom.player.y),
    )
    previous = campaign.puzzle.floe_transform(floe_id)
    campaign.puzzle.update_floes(dt, (campaign.player,))
    if campaign.puzzle.player_is_riding_floe(campaign.player, floe_id):
        campaign.puzzle.carry_player_with_floe(campaign.player, floe_id, previous)
    custom._step_custom_moving_platforms(dt)
    assert (campaign.player.x, campaign.player.y) == pytest.approx(detached_positions[0])
    assert (custom.player.x, custom.player.y) == pytest.approx(detached_positions[1])
    assert (custom.player.x, custom.player.y) == pytest.approx(
        (campaign.player.x, campaign.player.y), abs=1e-6
    )


@pytest.mark.parametrize(
    ("floe_id", "target_x", "valve_id"),
    [
        ("west-floe", 1220.0, "west-current-valve"),
        ("middle-floe", 2520.0, "middle-current-valve"),
        ("east-floe", 3820.0, "east-current-valve"),
    ],
)
def test_level_fourteen_each_floe_docks_and_releases_its_valve_gate(
    floe_id: str, target_x: float, valve_id: str,
) -> None:
    document = from_campaign_level(create_campaign_level(14))
    campaign = Game(level_number=14)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    moving = custom.custom_moving_platforms
    assert moving is not None

    mooring_id = f"{floe_id.removesuffix('-floe')}-mooring"
    assert campaign.puzzle._unmet(valve_id) is not None
    assert campaign.puzzle.states[mooring_id] is False
    assert custom.puzzle.states[mooring_id] is False

    for motion in (campaign.puzzle.floe_motion[floe_id], moving.motion[floe_id]):
        motion.update({
            "x": target_x - 5.0, "y": 345.0, "vx": 12.0, "vy": 0.0,
            "angle": 0.08, "angular_velocity": 0.4,
        })

    dt = 1.0 / 30.0
    campaign.puzzle.update_floes(dt, ())
    moving.update(dt, (), custom.puzzle.states)

    assert campaign.puzzle.states[floe_id] == custom.puzzle.states[floe_id] == 1
    assert campaign.puzzle.states[f"{floe_id.removesuffix('-floe')}-mooring"] is True
    assert custom.puzzle.states[f"{floe_id.removesuffix('-floe')}-mooring"] is True
    assert campaign.puzzle.floe_transform(floe_id) == pytest.approx(
        (target_x, 345.0, 0.0), abs=1e-6
    )
    assert moving.transform_with_angle(floe_id) == pytest.approx(
        (target_x, 345.0, 0.0), abs=1e-6
    )
    assert campaign.puzzle._unmet(valve_id) is None


@pytest.mark.parametrize(
    ("floe_id", "start_x"),
    [("west-floe", 900.0), ("middle-floe", 2200.0), ("east-floe", 3500.0)],
)
def test_level_fourteen_fall_recovery_does_not_leave_diver_attached_to_moving_floe(
    floe_id: str, start_x: float,
) -> None:
    document = from_campaign_level(create_campaign_level(14))
    campaign = Game(level_number=14)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )
    moving = custom.custom_moving_platforms
    assert moving is not None

    for game, motion in (
        (campaign, campaign.puzzle.floe_motion[floe_id]),
        (custom, moving.motion[floe_id]),
    ):
        motion.update({
            "x": start_x + 60.0, "y": 345.0, "vx": 36.0, "vy": 0.0,
            "angle": 0.04, "angular_velocity": 0.25,
        })
        game.lives = 2
        game.fall_recovery_seconds = 0.0
        game.player.x = start_x - game.player.width / 2
        game.player.y = 10000.0
        game.player.grounded = True
        game._check_void_fall()

    assert campaign.lives == custom.lives == 1
    assert (campaign.player.x, campaign.player.y) == pytest.approx(
        (custom.player.x, custom.player.y), abs=1e-6
    )
    recovered_campaign_position = (campaign.player.x, campaign.player.y)
    recovered_custom_position = (custom.player.x, custom.player.y)
    assert not campaign.puzzle.player_is_riding_floe(campaign.player, floe_id)
    assert not moving.is_riding(custom.player, floe_id)

    dt = 1.0 / 30.0
    campaign.puzzle.update_floes(dt, (campaign.player,))
    custom._step_custom_moving_platforms(dt)
    assert (campaign.player.x, campaign.player.y) == pytest.approx(
        recovered_campaign_position, abs=1e-6
    )
    assert (custom.player.x, custom.player.y) == pytest.approx(
        recovered_custom_position, abs=1e-6
    )
    assert custom.custom_moving_platforms.motion[floe_id]["x"] == pytest.approx(
        campaign.puzzle.floe_motion[floe_id]["x"], abs=1e-6
    )
    assert custom.custom_moving_platforms.motion[floe_id]["x"] > start_x + 60.0



@pytest.mark.parametrize("custom_runtime", [False, True], ids=["campaign", "custom"])
@pytest.mark.parametrize("interaction_slot", [0, 1], ids=["player-one-sigil", "player-two-sigil"])
def test_level_nineteen_coop_shade_traces_replay_sigil_and_hold_plate(
    custom_runtime: bool, interaction_slot: int,
) -> None:
    document = from_campaign_level(create_campaign_level(19))
    if custom_runtime:
        game = Game(
            custom_level=to_campaign_level(loads_level(dumps_level(document))),
            custom_objective=document["objective"],
            coop=True,
        )
    else:
        game = Game(level_number=19, coop=True)

    try:
        assert game.partner is not None
        assert len(game.shades) == 2
        puzzle = game.puzzle
        puzzle.states["shore-rune"] = True
        puzzle.states["shade-memory-sigil"] = False
        puzzle.revealed.add("shade-memory-sigil")

        actors = (game.player, game.partner)
        for slot, (shade, actor) in enumerate(zip(game.shades, actors)):
            actor.x, actor.y = 1087.0, 223.0
            assert shade.start_recording(actor)
            if slot == interaction_slot:
                assert shade.record_interaction("shade-memory-sigil")
            shade.record(0.05, actor)

            # Both independent traces finish on the shade-only memory plate.
            actor.x, actor.y = 1287.0, 355.0
            for _ in range(5):
                shade.record(0.05, actor)
            assert shade.stop_recording()
            assert shade.has_trace

        assert any(
            frame["interactDeviceId"] == "shade-memory-sigil"
            for frame in game.shades[interaction_slot].frames
        )
        other_slot = 1 - interaction_slot
        assert all(
            frame["interactDeviceId"] is None
            for frame in game.shades[other_slot].frames
        )

        # Each diver can independently replay their own trace; the shade action
        # is revalidated by the campaign or imported custom puzzle at playback.
        assert game.play_shade(0)
        assert game.play_shade(1)
        for _ in range(10):
            for shade in game.shades:
                shade.update(0.05, puzzle.interact_from_shade)
            puzzle.update_shade_occupancy([
                shade.actor for shade in game.shades if shade.actor is not None
            ])

        assert puzzle.states["shade-memory-sigil"] is True
        assert puzzle.states["shade-memory-plate"] is True
        assert all(shade.actor is not None for shade in game.shades)

        # Either co-op trace can maintain occupancy by itself. With no playback
        # actor present, the pressure plate releases again.
        for shade in game.shades:
            puzzle.update_shade_occupancy([shade.actor])
            assert puzzle.states["shade-memory-plate"] is True
        puzzle.update_shade_occupancy([])
        assert puzzle.states["shade-memory-plate"] is False
    finally:
        game.stop()



@pytest.mark.parametrize(
    ("level_number", "guardian_id"),
    [
        (3, "coral-warden"),
        (6, "ruin-colossus"),
        (9, "abyss-emperor"),
        (12, "kelp-guardian"),
        (15, "ice-leviathan"),
        (18, "hadal-sovereign"),
        (21, "frost-jotunn"),
    ],
)
def test_each_campaign_guardian_imports_and_matches_boss_station_vulnerability(
    level_number: int, guardian_id: str,
) -> None:
    document = from_campaign_level(create_campaign_level(level_number))
    restored = loads_level(dumps_level(document))
    station = restored["objective"]["boss_station"]
    assert restored["boss"]["id"] == guardian_id
    assert station["trigger"] in {"sonar", "device"}
    assert 0.1 <= station["window_seconds"] <= 60.0
    assert 0.0 <= station["cooldown_seconds"] <= 600.0
    if level_number == 15:
        from orca_game.level_fifteen import LevelFifteenPuzzle

        source = LevelFifteenPuzzle
        assert (station["x"], station["y"]) == pytest.approx(source.boss_station_position)
        assert station["radius"] == pytest.approx(source.boss_station_radius)
        assert station["window_seconds"] == pytest.approx(source.boss_weakness_window_seconds)
        assert station["cooldown_seconds"] == pytest.approx(
            max(0.0, source.boss_station_cooldown_seconds - source.boss_weakness_window_seconds)
        )
        assert station["min_safe_seconds"] == pytest.approx(source.boss_station_min_safe_seconds)
        assert station["safe_recovery_bounds"] == [float(value) for value in source.frost_bounds]
    elif level_number == 18:
        from orca_game.level_eighteen import LevelEighteenPuzzle

        source = LevelEighteenPuzzle.boss_station
        assert station["trigger"] == "device"
        assert station["device_id"] == source["id"]
        assert station["x"] == pytest.approx(source["x"])
        assert station["y"] == pytest.approx(source["y"])
        assert station["radius"] == pytest.approx(source["radius"])
        assert station["window_seconds"] == pytest.approx(source["window_ms"] / 1000.0)
        assert station["cooldown_seconds"] == pytest.approx(
            max(0.0, source["cooldown_ms"] - source["window_ms"]) / 1000.0
        )
        assert station["min_safe_seconds"] == pytest.approx(source["min_safe_ms"] / 1000.0)
        assert station["requires_boss_recovery"] is True
    elif level_number == 21:
        from orca_game.level_twenty_one import (
            BOSS_STATION, BOSS_WEAKNESS_WINDOW_MS, BOSS_WEAKNESS_COOLDOWN_MS,
        )

        assert (station["x"], station["y"], station["radius"]) == pytest.approx(BOSS_STATION)
        assert station["window_seconds"] == pytest.approx(BOSS_WEAKNESS_WINDOW_MS / 1000.0)
        assert station["cooldown_seconds"] == pytest.approx(
            max(0.0, BOSS_WEAKNESS_COOLDOWN_MS - BOSS_WEAKNESS_WINDOW_MS) / 1000.0
        )
        assert station["requires_complete"] is False
    assert not [
        issue for issue in validate_level(restored)
        if issue.severity == "error"
    ]

    campaign = Game(level_number=level_number)
    custom = Game(
        custom_level=to_campaign_level(restored),
        custom_objective=restored["objective"],
    )
    try:
        sx = float(station.get("x", 4480.0))
        sy = float(station.get("y", 335.0))
        actor = Player(x=sx - 33.0, y=sy - 21.5)

        # A completion-gated sonar station must remain closed until the
        # campaign's authored device prerequisites have been met.
        if station["trigger"] == "sonar" and station.get("requires_complete"):
            campaign.puzzle.sonar(actor)
            custom.puzzle.sonar(actor, player_index=0)
            assert campaign.puzzle.is_boss_vulnerable() is False
            assert custom.puzzle.is_boss_vulnerable() is False

        # Seed the same authored completion state in both runtimes before
        # comparing the guardian's station activation.
        for requirement in restored["objective"].get("required_states", ()):
            device_id, expected = requirement["id"], requirement["state"]
            campaign.puzzle.states[device_id] = expected
            custom.puzzle.states[device_id] = expected
        if hasattr(custom.puzzle, "_refresh_completion"):
            custom.puzzle._refresh_completion()

        boss_state = None
        if station["trigger"] == "sonar":
            if level_number == 15:
                safe_seconds = float(station["min_safe_seconds"])
                campaign.puzzle.boss_station_safe_seconds_by_player[0] = safe_seconds
                for _ in range(round(safe_seconds / 0.1)):
                    custom.puzzle.update_environment((actor,), 0.1)
            if "radius" in station:
                outside = Player(x=sx + float(station["radius"]) + 120.0, y=sy - 21.5)
                campaign.puzzle.sonar(outside)
                custom.puzzle.sonar(outside, player_index=0)
                assert campaign.puzzle.is_boss_vulnerable() is False
                assert custom.puzzle.is_boss_vulnerable() is False
            campaign.puzzle.sonar(actor)
            custom.puzzle.sonar(actor, player_index=0)
        else:
            # Level 18 exposes the Pressure Core only during the guardian's
            # non-dashing recovery state and after its authored engine sequence.
            boss_state = type("BossState", (), {
                "dash_state": None, "attack_timer": 1.0, "defeated": False,
            })()
            campaign.puzzle.update_boss_station(0.0, boss_state)
            custom.puzzle.update_boss_station(0.0, boss_state)
            campaign.puzzle.nearest(actor)
            custom.puzzle.nearest(actor)
            campaign.puzzle.interact(actor)
            custom.puzzle.interact(actor)

        assert campaign.puzzle.is_boss_vulnerable() is True
        assert custom.puzzle.is_boss_vulnerable() is True

        # Compare the live window part-way through and at expiry. This
        # catches both a shortened imported timer and a campaign/custom drift.
        remaining = float(station["window_seconds"])
        midpoint_step = min(0.05, remaining / 2.0)
        if midpoint_step > 0.0:
            if station["trigger"] == "device":
                campaign.puzzle.update_boss_station(midpoint_step, boss_state)
            else:
                campaign.puzzle.update(midpoint_step)
            custom.puzzle.update_boss_station(midpoint_step, boss_state)
            remaining -= midpoint_step
            assert campaign.puzzle.is_boss_vulnerable() is True
            assert custom.puzzle.is_boss_vulnerable() is True
        while remaining > 1e-9:
            step = min(0.05, remaining)
            if station["trigger"] == "device":
                campaign.puzzle.update_boss_station(step, boss_state)
            else:
                campaign.puzzle.update(step)
            custom.puzzle.update_boss_station(step, boss_state)
            remaining -= step
        assert campaign.puzzle.is_boss_vulnerable() is False
        assert custom.puzzle.is_boss_vulnerable() is False

        # The imported station keeps the same total lockout duration after
        # the weakness window, rather than adding the window twice.
        if station["cooldown_seconds"] > 0.0:
            assert custom.puzzle.boss_station_cooldown_remaining == pytest.approx(
                station["cooldown_seconds"], abs=1e-6
            )
            assert custom.puzzle._open_boss_station() is False
    finally:
        campaign.stop()
        custom.stop()


def test_level_one_legacy_boss_station_profile_import_round_trips() -> None:
    campaign_level = create_campaign_level(1)
    document = loads_level(dumps_level(from_campaign_level(campaign_level)))
    station = document["objective"]["boss_station"]

    # Level 1 retains the legacy sonar station but has no guardian boss ID.
    # The Coral Warden is the authored guardian for Level 3.
    assert document["boss"] == (
        {"id": campaign_level.boss_id} if campaign_level.boss_id else None
    )
    assert station["trigger"] == "sonar"
    assert station["requires_complete"] is True
    assert station["window_seconds"] == pytest.approx(2.2)
    assert station["cooldown_seconds"] == pytest.approx(0.0)
    assert not [
        issue for issue in validate_level(document)
        if issue.severity == "error"
    ]


def test_boss_station_canvas_tool_places_selects_moves_and_deletes_profile() -> None:
    editor = Editor.__new__(Editor)
    editor.doc = sample_level()
    editor.selected = None
    editor.selected_items = set()
    editor.history = type("History", (), {"push": lambda self, document: None})()
    editor.pending_delete_targets = []
    editor.pending_delete_dependents = []
    editor.dirty = False
    editor.message = ""
    editor.tool = "boss_station"
    editor.palette_group = 7
    editor.palette_search = ""
    assert ("Boss station", "boss_station") in editor.filtered_palette()

    editor.place((1800.0, 320.0))
    station = editor.doc["objective"]["boss_station"]
    assert station["trigger"] == "sonar"
    assert (station["x"], station["y"]) == (1800.0, 320.0)
    assert editor.selected == ("boss_station", 0)
    assert editor.object_bounds("boss_station", 0).center == (1800, 320)

    assert editor.hit_test((1800.0, 320.0)) == ("boss_station", 0)
    editor._apply_inspector_value("radius", 160.0)
    editor._apply_inspector_value("window_seconds", 2.8)
    editor._apply_inspector_value("cooldown_seconds", 4.5)
    editor._apply_inspector_value("requires_complete", True)
    editor._apply_inspector_value("trigger", "device")
    editor._apply_inspector_value("device_id", "station-switch")
    specs = {row[0]: row for row in editor._inspector_specs()}
    assert specs["trigger"][3] == "enum"
    assert specs["device_id"][3] == "enum"
    assert {"radius", "window_seconds", "cooldown_seconds", "requires_complete",
            "trigger", "device_id"} <= set(specs)
    assert station["radius"] == 160.0
    assert station["window_seconds"] == 2.8
    assert station["cooldown_seconds"] == 4.5
    assert station["requires_complete"] is True
    assert station["trigger"] == "device"
    assert station["device_id"] == "station-switch"

    editor._move_boss_station_by(40.0, -20.0)
    assert (station["x"], station["y"]) == (1840.0, 300.0)
    assert editor.hit_test((1840.0, 300.0)) == ("boss_station", 0)

    # The configured station is a normal level-file object: its geometry and
    # trigger contract survive the same JSON save/reload path used by authors.
    reloaded = loads_level(dumps_level(editor.doc))
    saved_station = reloaded["objective"]["boss_station"]
    assert saved_station == station
    editor.doc = reloaded
    editor.selected = ("boss_station", 0)

    editor.delete_selection()
    assert "boss_station" not in editor.doc["objective"]


@pytest.mark.parametrize(
    "number",
    [1, 2, 3, 5, 6, 8, 10, 11, 12, 14, 19, 20, 21],
)
def test_campaign_current_zone_vectors_match_custom_runtime_across_imported_levels(
    number: int,
) -> None:
    document = from_campaign_level(create_campaign_level(number))
    assert document["current_zones"], number
    restored = loads_level(dumps_level(document))
    campaign = Game(level_number=number)
    custom = Game(
        custom_level=to_campaign_level(restored),
        custom_objective=restored["objective"],
    )

    for zone in restored["current_zones"]:
        requirements = zone.get("requires", ())
        for game in (campaign, custom):
            for requirement in requirements:
                game.puzzle.states[requirement["id"]] = requirement.get("state", True)
            game.player.x = (
                float(zone["x"]) + float(zone["w"]) / 2 - game.player.width / 2
            )
            game.player.y = (
                float(zone["y"]) + float(zone["h"]) / 2 - game.player.height / 2
            )

        campaign.puzzle.update_currents(campaign.player)
        custom._update_custom_currents(custom.player)
        assert custom.player.current_flow_x == pytest.approx(
            campaign.player.current_flow_x
        ), (number, zone["id"])
        assert custom.player.current_flow_y == pytest.approx(
            campaign.player.current_flow_y
        ), (number, zone["id"])
        assert custom.player.current_surf_multiplier == pytest.approx(
            campaign.player.current_surf_multiplier
        ), (number, zone["id"])


@pytest.mark.parametrize("number", [8, 9, 19])
def test_campaign_echo_material_returns_match_custom_runtime_for_every_surface(
    number: int,
) -> None:
    document = from_campaign_level(create_campaign_level(number))
    campaign = Game(level_number=number)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )

    for surface in document["echo_surfaces"]:
        for game in (campaign, custom):
            game.player.x = (
                float(surface["x"]) + float(surface["w"]) / 2
                - game.player.width / 2
            )
            game.player.y = (
                float(surface["y"]) + float(surface["h"]) / 2
                - game.player.height / 2
            )
        campaign.puzzle.sonar(campaign.player)
        custom.puzzle.sonar(custom.player)
        campaign_echoes = campaign.puzzle.last_echoes
        custom_echoes = custom.puzzle.last_echoes
        assert [(item[0], item[1]) for item in custom_echoes] == [
            (item[0], item[1]) for item in campaign_echoes
        ], (number, surface["id"])
        assert [item[2] for item in custom_echoes] == pytest.approx(
            [item[2] for item in campaign_echoes]
        ), (number, surface["id"])
        assert surface["id"] in {item[0] for item in custom_echoes}


def test_level_seven_acoustic_material_attenuation_and_absorbing_wall_occlusion_match() -> None:
    document = from_campaign_level(create_campaign_level(7))
    campaign = Game(level_number=7)
    custom = Game(
        custom_level=to_campaign_level(loads_level(dumps_level(document))),
        custom_objective=document["objective"],
    )

    # Extend only the test chamber boundary so a pulse can approach the
    # authored absorbing wall from its far side and exercise real occlusion.
    campaign.puzzle.chamber_bounds = (1800.0, 200.0, 900.0, 230.0)
    custom.puzzle.acoustic_memory_config["bounds"] = {
        "x": 1800.0, "y": 200.0, "w": 900.0, "h": 230.0,
    }
    for game in (campaign, custom):
        game.player.x = 1900.0 - game.player.width / 2
        game.player.y = 320.0 - game.player.height / 2
    campaign.puzzle.sonar(campaign.player)
    custom.puzzle.sonar(custom.player)

    campaign_echoes = campaign.puzzle.recordings[-1]["echoes"]
    custom_echoes = custom.puzzle.acoustic_recordings[-1]["echoes"]
    campaign_by_id = {echo["surface_id"]: echo for echo in campaign_echoes}
    custom_by_id = {echo["surface_id"]: echo for echo in custom_echoes}
    assert set(custom_by_id) == set(campaign_by_id)
    assert "sound-absorbing-wall" in custom_by_id
    assert "memory-west-stone" not in custom_by_id
    assert "memory-east-hollow" not in custom_by_id
    for surface_id, campaign_echo in campaign_by_id.items():
        custom_echo = custom_by_id[surface_id]
        assert custom_echo["material"] == campaign_echo["material"]
        assert custom_echo["signature"] == campaign_echo["signature"]
        assert custom_echo["intensity"] == pytest.approx(
            campaign_echo["intensity"]
        )



def test_level_ten_kelp_fields_match_custom_runtime_growth_gate_and_entanglement() -> None:
    from orca_game.level_ten import LEVEL_TEN_FIELDS, LevelTenPuzzle

    document = from_campaign_level(create_campaign_level(10))
    assert len(document["kelp_fields"]) == len(LEVEL_TEN_FIELDS)
    assert not [issue for issue in validate_level(document) if issue.severity == "error"]
    restored = loads_level(dumps_level(document))
    imported = to_campaign_level(restored)
    game = Game(custom_level=imported)
    custom = game.puzzle
    campaign = LevelTenPuzzle()

    for field in LEVEL_TEN_FIELDS:
        record = next(item for item in document["kelp_fields"] if item["id"] == field.id)
        assert record["gate"] == (list(field.gate) if field.gate is not None else None)
        assert record["gate_threshold"] == field.gate_threshold
        assert custom.kelp_growth[field.id] == pytest.approx(campaign.fields[field.id])

    # The fan starts inactive: growth retreats from 1.0 and releases the authored gate.
    custom.states["kelp-fan"] = 0
    campaign.states["kelp-fan"] = 0
    custom.update_environment((game.player,), 0.1)
    campaign.update(0.1)
    assert custom.kelp_growth["fan-root-gate"] == pytest.approx(campaign.fields["fan-root-gate"])
    assert custom.kelp_gate_blocked("fan-root-gate") == campaign.gate_blocked()

    # Re-activate the fan; the current response accelerates growth in both runtimes.
    custom.states["kelp-fan"] = 1
    campaign.states["kelp-fan"] = 1
    for _ in range(12):
        custom.update_environment((game.player,), 0.1)
        campaign.update(0.1)
    assert custom.kelp_growth["fan-root-gate"] == pytest.approx(campaign.fields["fan-root-gate"])
    assert custom.kelp_gate_blocked("fan-root-gate") == campaign.gate_blocked()

    # Side-root growth and actor damping are represented in both runtimes.
    custom.states["side-root-switch"] = True
    campaign.states["side-root-switch"] = True
    actor = Player(x=2500, y=390)
    actor.vx = 100.0
    custom.update_environment((actor,), 0.1)
    campaign.update(0.1)
    assert custom.kelp_growth["side-root-tangle"] == pytest.approx(campaign.fields["side-root-tangle"])
    assert "side-root-tangle" in custom.kelp_contacts
    assert actor.vx < 100.0


def test_kelp_inspector_exposes_native_gate_controls_and_validates_geometry() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["puzzle_devices"] = [{"id": "fan", "label": "Fan", "x": 100, "y": 100, "initial_state": 0}]
    editor.doc["kelp_fields"] = [{
        "id": "root-kelp", "x": 300, "y": 180, "w": 120, "h": 200,
        "initial_growth": 0.2, "growth_rate": 0.5, "entangle_strength": 0.7,
        "flow_response": 0.8, "device_id": "fan", "active_value": 1,
        "gate": [340, 180, 24, 200], "gate_threshold": 0.94,
    }]
    editor.selected = ("kelp_fields", 0)
    specs = {spec[0]: spec for spec in editor._inspector_specs()}
    assert specs["gate.enabled"][2:4] == (True, "bool")
    assert specs["gate.x"][2:4] == (340.0, "number")
    assert specs["gate.w"][2:4] == (24.0, "number")
    assert specs["gate_threshold"][2:4] == (0.94, "number")

    editor._apply_inspector_value("gate.x", "352")
    editor._apply_inspector_value("gate.w", "32")
    editor._apply_inspector_value("gate_threshold", "0.8")
    field = editor.doc["kelp_fields"][0]
    assert field["gate"] == [352.0, 180.0, 32.0, 200.0]
    assert field["gate_threshold"] == pytest.approx(0.8)

    editor._apply_inspector_value("gate.w", "0")
    assert field["gate"][2] == 32.0
    assert "positive" in editor.message.lower()
    editor._apply_inspector_value("gate_threshold", "1.5")
    assert field["gate_threshold"] == pytest.approx(0.8)
    assert "between 0 and 1" in editor.message.lower()

    editor._apply_inspector_value("gate.enabled", False)
    assert field["gate"] is None
    editor._apply_inspector_value("gate.enabled", True)
    assert field["gate"] == [300.0, 180.0, 28.0, 200.0]



def test_editor_align_and_distribute_nested_actor_and_light_objects() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["predator_prey"] = {
        "roster": [{"id": "prey-1", "x": 1200.0, "y": 250.0, "species_id": "reef-fish"}],
        "refuges": [],
    }
    editor.doc["light_network"] = {
        "maxBounces": 0, "maxSegments": 16,
        "sources": [{"id": "light-source-a", "x": 2200.0, "y": 250.0, "radius": 10.0}],
        "mirrors": [], "receivers": [], "obstacles": [],
    }
    editor.selected = ("platforms", 0)
    editor.selected_items = {
        ("platforms", 0), ("predator_prey_roster", 0), ("light_sources", 0),
    }

    editor.align_selection("left")
    platform = editor.object_bounds("platforms", 0)
    actor = editor.object_bounds("predator_prey_roster", 0)
    source = editor.object_bounds("light_sources", 0)
    assert platform is not None and actor is not None and source is not None
    assert actor.left == platform.left
    assert source.left == platform.left
    # Actor and light-source coordinates are centres, not rectangle origins.
    assert editor.doc["predator_prey"]["roster"][0]["x"] == pytest.approx(12.0)
    assert editor.doc["light_network"]["sources"][0]["x"] == pytest.approx(10.0)

    editor.distribute_selection("x")
    actor = editor.object_bounds("predator_prey_roster", 0)
    source = editor.object_bounds("light_sources", 0)
    platform = editor.object_bounds("platforms", 0)
    assert actor is not None and source is not None and platform is not None
    ordered = sorted((source.centerx, actor.centerx, platform.centerx))
    assert ordered[1] == pytest.approx((ordered[0] + ordered[2]) / 2, abs=1)
    assert editor.doc["predator_prey"]["roster"][0]["species_id"] == "reef-fish"


def test_editor_keyboard_nudge_preserves_nested_and_centred_object_coordinates() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["ecosystem_fields"] = [{
        "id": "reef-attractor", "type": "attract", "center": [320.0, 180.0],
        "radius": 120.0, "strength": 80.0, "targets": ["attractible"],
    }]
    editor.doc["objective"]["boss_station"] = {
        "id": "reef-warden", "x": 640.0, "y": 240.0, "radius": 36.0,
    }
    editor.selected = ("ecosystem_fields", 0)
    editor.selected_items = {("ecosystem_fields", 0), ("boss_station", 0)}

    editor.nudge_selection(20.0, -15.0)

    field = editor.doc["ecosystem_fields"][0]
    assert field["center"] == [340.0, 165.0]
    assert "x" not in field and "y" not in field
    station = editor.doc["objective"]["boss_station"]
    assert (station["x"], station["y"]) == (660.0, 225.0)



def test_editor_canvas_drag_moves_centred_mechanics_without_adding_xy() -> None:
    import pygame
    from orca_game.editor.shared import SIDEBAR

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["movable_fields"] = [{"id": "magnet", "center": [320.0, 180.0], "radius": 80.0}]
    editor.doc["ecosystem_fields"] = [{"id": "ecosystem", "center": [520.0, 220.0], "radius": 70.0}]
    editor.doc["gravity_fields"] = [{"id": "gravity", "center": [720.0, 260.0], "radius": 60.0}]

    for key, index, start in (
        ("movable_fields", 0, (320.0, 180.0)),
        ("ecosystem_fields", 0, (520.0, 220.0)),
        ("gravity_fields", 0, (720.0, 260.0)),
    ):
        editor.selected = (key, index)
        editor.selected_items = {(key, index)}
        editor.drag_world = start
        screen_pos = (
            round(SIDEBAR + (start[0] + editor.grid - editor.camera_x) * editor.zoom),
            round(42 + (start[1] + editor.grid - editor.camera_y) * editor.zoom),
        )
        editor.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, {"button": 1, "pos": screen_pos}))

        item = editor.doc[key][index]
        assert item["center"] == [start[0] + editor.grid, start[1] + editor.grid]
        assert "x" not in item and "y" not in item


def test_editor_copy_paste_offsets_centred_mechanics_without_adding_xy() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["movable_fields"] = [{
        "id": "magnetic-field", "center": [320.0, 180.0], "radius": 120.0,
        "strength": 80.0, "targets": [],
    }]
    editor.doc["ecosystem_fields"] = [{
        "id": "ecosystem-field", "center": [520.0, 220.0], "radius": 100.0,
        "strength": 60.0, "targets": ["attractible"],
    }]
    editor.doc["gravity_fields"] = [{
        "id": "gravity-field", "center": [720.0, 260.0], "radius": 90.0,
        "strength": 1.0,
    }]
    editor.selected_items = {
        ("movable_fields", 0), ("ecosystem_fields", 0), ("gravity_fields", 0),
    }

    editor.copy_selection()
    editor.paste_selection()

    assert len(editor.doc["movable_fields"]) == 2
    assert len(editor.doc["ecosystem_fields"]) == 2
    assert len(editor.doc["gravity_fields"]) == 2
    for key, original_center in (
        ("movable_fields", [320.0, 180.0]),
        ("ecosystem_fields", [520.0, 220.0]),
        ("gravity_fields", [720.0, 260.0]),
    ):
        pasted = editor.doc[key][1]
        assert pasted["center"] == [
            original_center[0] + editor.grid,
            original_center[1] + editor.grid,
        ]
        assert "x" not in pasted and "y" not in pasted


def test_editor_hit_test_uses_authored_centres_for_movable_and_gravity_fields() -> None:
    from orca_game.editor.geometry import hit_test

    document = sample_level()
    document["movable_fields"] = [{
        "id": "magnetic-field", "center": [720.0, 260.0], "radius": 140.0,
        "strength": 80.0, "targets": [],
    }]
    document["gravity_fields"] = [{
        "id": "gravity-field", "center": [1120.0, 320.0], "radius": 90.0,
        "strength": 1.0,
    }]

    assert hit_test(document, (720.0, 260.0)) == ("movable_fields", 0)
    assert hit_test(document, (1120.0, 320.0)) == ("gravity_fields", 0)
    assert hit_test(document, (0.0, 0.0)) is None



def test_editor_select_all_includes_all_copyable_canvas_mechanics() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc.update({
        "moving_platforms": [{"id": "lift", "x": 900, "y": 260, "w": 120, "h": 24}],
        "movable_fields": [{"id": "magnet", "center": [1100, 260], "radius": 80}],
        "gravity_fields": [{"id": "gravity", "center": [1300, 260], "radius": 70}],
        "ecosystem_fields": [{"id": "ecosystem", "center": [1500, 260], "radius": 60}],
        "current_zones": [{"id": "current", "x": 1700, "y": 220, "w": 100, "h": 80}],
        "echo_surfaces": [{"id": "echo", "x": 1900, "y": 220, "w": 100, "h": 20}],
        "kelp_fields": [{"id": "kelp", "x": 2100, "y": 220, "w": 100, "h": 120}],
        "movable_objects": [{"id": "crate", "x": 2300, "y": 260, "w": 40, "h": 40}],
    })
    editor.doc["surface_profile"] = {"holes": [{"id": "opening", "x": 2500, "y": 80, "w": 80, "h": 30}]}
    editor.doc["predator_prey"] = {
        "roster": [{"id": "prey", "x": 2700, "y": 260, "species_id": "reef-fish"}],
        "refuges": [{"id": "refuge", "x": 2800, "y": 220, "w": 80, "h": 60}],
    }
    editor.doc["light_network"] = {
        "sources": [{"id": "source", "x": 3000, "y": 260}],
        "mirrors": [{"id": "mirror", "deviceId": "mirror-device", "x": 3100, "y": 260}],
        "receivers": [{"id": "receiver", "x": 3200, "y": 260}],
    }

    editor.select_all()

    expected = {
        ("moving_platforms", 0), ("movable_fields", 0), ("gravity_fields", 0),
        ("ecosystem_fields", 0), ("current_zones", 0), ("echo_surfaces", 0),
        ("kelp_fields", 0), ("movable_objects", 0), ("surface_openings", 0),
        ("predator_prey_roster", 0), ("predator_prey_refuges", 0),
        ("light_sources", 0), ("light_mirrors", 0), ("light_receivers", 0),
    }
    assert expected <= editor.selected_items
    assert editor.selected == ("platforms", 0)
    assert "Selected" in editor.message



def test_editor_box_selection_includes_all_copyable_canvas_mechanics() -> None:
    import pygame
    from orca_game.editor.shared import SIDEBAR

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc.update({
        "puzzle_devices": [{"id": "switch", "x": 180, "y": 120}],
        "moving_platforms": [{"id": "lift", "x": 260, "y": 120, "w": 80, "h": 20}],
        "movable_fields": [{"id": "magnet", "center": [420, 160], "radius": 40}],
        "ecosystem_fields": [{"id": "ecosystem", "center": [560, 160], "radius": 40}],
        "gravity_fields": [{"id": "gravity", "center": [700, 160], "radius": 40}],
        "current_zones": [{"id": "current", "x": 780, "y": 120, "w": 80, "h": 80}],
        "echo_surfaces": [{"id": "echo", "x": 900, "y": 120, "w": 80, "h": 20}],
        "kelp_fields": [{"id": "kelp", "x": 1020, "y": 120, "w": 80, "h": 100}],
        "movable_objects": [{"id": "crate", "x": 1140, "y": 120, "w": 40, "h": 40}],
    })
    editor.doc["surface_profile"] = {"holes": [{"id": "opening", "x": 1260, "y": 100, "w": 80, "h": 30}]}
    editor.doc["predator_prey"] = {
        "roster": [{"id": "prey", "x": 1400, "y": 150, "species_id": "reef-fish"}],
        "refuges": [{"id": "refuge", "x": 1480, "y": 120, "w": 80, "h": 60}],
    }
    editor.doc["light_network"] = {
        "sources": [{"id": "source", "x": 1640, "y": 150, "radius": 10}],
        "mirrors": [{"id": "mirror", "deviceId": "mirror-device", "x": 1740, "y": 150}],
        "receivers": [{"id": "receiver", "x": 1840, "y": 150}],
    }
    editor.doc["objective"]["boss_station"] = {
        "id": "station", "x": 1940, "y": 150, "radius": 30,
    }

    editor.box_start = (0.0, 0.0)
    end = (2100.0, 400.0)
    screen_pos = (
        round(SIDEBAR + (end[0] + editor.grid - editor.camera_x) * editor.zoom),
        round(42 + (end[1] + editor.grid - editor.camera_y) * editor.zoom),
    )
    editor.handle(pygame.event.Event(
        pygame.MOUSEBUTTONUP, {"button": 1, "pos": screen_pos},
    ))

    expected = {
        ("puzzle_devices", 0), ("moving_platforms", 0),
        ("movable_fields", 0), ("ecosystem_fields", 0), ("gravity_fields", 0),
        ("current_zones", 0), ("echo_surfaces", 0), ("kelp_fields", 0),
        ("movable_objects", 0), ("surface_openings", 0),
        ("predator_prey_roster", 0), ("predator_prey_refuges", 0),
        ("light_sources", 0), ("light_mirrors", 0), ("light_receivers", 0),
        ("boss_station", 0),
    }
    assert expected <= editor.selected_items


def test_editor_copy_paste_duplicates_nested_boss_station() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["objective"]["boss_station"] = {
        "id": "reef-warden-station", "x": 640.0, "y": 240.0,
        "radius": 48.0, "trigger": "sonar", "window_seconds": 2.5,
    }
    editor.selected = ("boss_station", 0)
    editor.selected_items = {("boss_station", 0)}

    editor.copy_selection()
    assert editor.clipboard == [("boss_station", editor.doc["objective"]["boss_station"])]

    editor.paste_selection()

    pasted = editor.doc["objective"]["boss_station"]
    assert pasted["id"] != "reef-warden-station"
    assert (pasted["x"], pasted["y"]) == (
        640.0 + editor.grid, 240.0 + editor.grid,
    )
    assert pasted["radius"] == 48.0
    assert pasted["trigger"] == "sonar"
    assert pasted["window_seconds"] == 2.5
    assert editor.selected == ("boss_station", 0)
    assert editor.selected_items == {("boss_station", 0)}



def test_editor_light_network_objects_have_canvas_bounds_and_hit_testing() -> None:
    from orca_game.editor.geometry import hit_test, object_bounds

    data = sample_level()
    data["light_network"] = {
        "sources": [{"id": "sun", "x": 100, "y": 120, "direction": [1, 0]}],
        "mirrors": [{"deviceId": "mirror-switch", "x": 240, "y": 120, "radius": 24}],
        "receivers": [{"id": "receiver-a", "x": 380, "y": 120, "radius": 18}],
    }

    assert hit_test(data, (100, 120)) == ("light_sources", 0)
    assert hit_test(data, (263, 120)) == ("light_mirrors", 0)
    assert hit_test(data, (397, 120)) == ("light_receivers", 0)
    assert hit_test(data, (100, 145)) is None

    source_bounds = object_bounds(data, "light_sources", 0)
    mirror_bounds = object_bounds(data, "light_mirrors", 0)
    receiver_bounds = object_bounds(data, "light_receivers", 0)
    assert source_bounds is not None and source_bounds.collidepoint(100, 120)
    assert mirror_bounds is not None and mirror_bounds.collidepoint(263, 120)
    assert receiver_bounds is not None and receiver_bounds.collidepoint(397, 120)
    assert object_bounds(data, "light_sources", 1) is None




def test_editor_light_network_bounds_match_geometry_hit_regions() -> None:
    from orca_game.editor.app import Editor
    from orca_game.editor.geometry import object_bounds as geometry_bounds

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["light_network"] = {
        "sources": [{"id": "source", "x": 100, "y": 120}],
        "mirrors": [{"deviceId": "mirror", "x": 240, "y": 120, "radius": 24}],
        "receivers": [{"id": "receiver", "x": 380, "y": 120, "radius": 18}],
    }

    for key in ("light_sources", "light_mirrors", "light_receivers"):
        bounds = editor.object_bounds(key, 0)
        expected = geometry_bounds(editor.doc, key, 0)
        assert bounds == expected
        assert bounds is not None
        assert bounds.collidepoint(bounds.right - 1, bounds.centery)


def test_editor_resizes_center_anchored_movable_objects_and_platforms() -> None:
    from orca_game.editor.app import Editor
    from orca_game.editor.shared import SIDEBAR

    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["movable_objects"] = [
        {"id": "crate", "x": 200.0, "y": 160.0, "w": 64.0, "h": 32.0}
    ]
    editor.doc["moving_platforms"] = [
        {"id": "lift", "x": 400.0, "y": 260.0, "w": 96.0, "h": 24.0}
    ]

    for key, index in (("movable_objects", 0), ("moving_platforms", 0)):
        editor.selected = (key, index)
        bounds = editor.object_bounds(key, index)
        assert bounds is not None
        assert editor.resize_handle_at((SIDEBAR + bounds.right, 42 + bounds.centery)) == "e"
        editor.resize_state = (
            (key, index), "e", bounds.copy(),
            (float(bounds.right), float(bounds.centery)),
        )
        editor.resize_snapshotted = False
        editor._apply_resize((float(bounds.right + 32), float(bounds.centery)))

        item = editor.doc[key][index]
        assert item["w"] == pytest.approx(bounds.width + 32)
        assert item["h"] == pytest.approx(bounds.height)
        assert item["x"] == pytest.approx(bounds.centerx + 16)
        assert item["y"] == pytest.approx(bounds.centery)
        resized = editor.object_bounds(key, index)
        assert resized is not None
        assert resized.width == bounds.width + 32
        assert resized.center == (round(item["x"]), round(item["y"]))



def test_editor_keyboard_nudge_moves_all_centred_field_families() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["movable_fields"] = [{
        "id": "magnetic-field", "center": [320.0, 180.0], "radius": 120.0,
    }]
    editor.doc["ecosystem_fields"] = [{
        "id": "ecosystem-field", "center": [520.0, 220.0], "radius": 100.0,
    }]
    editor.doc["gravity_fields"] = [{
        "id": "gravity-field", "center": [720.0, 260.0], "radius": 90.0,
    }]
    editor.selected_items = {
        ("movable_fields", 0), ("ecosystem_fields", 0), ("gravity_fields", 0),
    }

    editor.nudge_selection(20.0, -15.0)

    for key, expected in (
        ("movable_fields", [340.0, 165.0]),
        ("ecosystem_fields", [540.0, 205.0]),
        ("gravity_fields", [740.0, 245.0]),
    ):
        item = editor.doc[key][0]
        assert item["center"] == expected
        assert "x" not in item and "y" not in item



def test_editor_tab_cycle_includes_nested_and_mechanic_canvas_objects() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc.update({
        "puzzle_devices": [{"id": "switch", "x": 180, "y": 120}],
        "moving_platforms": [{"id": "lift", "x": 260, "y": 120, "w": 80, "h": 20}],
        "movable_objects": [{"id": "crate", "x": 340, "y": 150, "w": 40, "h": 40}],
        "movable_fields": [{"id": "magnet", "center": [420, 160], "radius": 40}],
        "ecosystem_fields": [{"id": "ecosystem", "center": [520, 160], "radius": 40}],
        "gravity_fields": [{"id": "gravity", "center": [620, 160], "radius": 40}],
        "current_zones": [{"id": "current", "x": 680, "y": 120, "w": 80, "h": 80}],
        "echo_surfaces": [{"id": "echo", "x": 780, "y": 120, "w": 80, "h": 20}],
        "kelp_fields": [{"id": "kelp", "x": 880, "y": 120, "w": 80, "h": 100}],
        "boss": {"id": "coral-warden"},
        "authored_puzzle": {"devices": [{"id": "source-device", "x": 980, "y": 160}]},
    })
    editor.doc["surface_profile"] = {
        "waterline_y": 100,
        "holes": [{"id": "opening", "x": 1080, "y": 100, "w": 48, "h": 16}],
    }
    editor.doc["predator_prey"] = {
        "roster": [{"id": "prey", "x": 1160, "y": 160, "species_id": "reef-minnow"}],
        "refuges": [{"id": "refuge", "x": 1220, "y": 120, "w": 80, "h": 60}],
    }
    editor.doc["light_network"] = {
        "sources": [{"id": "source", "x": 1340, "y": 160}],
        "mirrors": [{"deviceId": "mirror", "x": 1420, "y": 160, "radius": 20}],
        "receivers": [{"id": "receiver", "x": 1500, "y": 160, "radius": 20}],
    }
    editor.doc["objective"]["boss_station"] = {
        "id": "station", "x": 1580, "y": 160, "radius": 24,
    }
    editor.selected = None
    editor.selected_items.clear()

    visited = set()
    first = None
    for _ in range(100):
        editor.cycle_selection()
        if first is None:
            first = editor.selected
        elif editor.selected == first:
            break
        visited.add(editor.selected)

    # The first selected item starts the cycle and is not visited again
    # before the loop stops, so include it in the completed cycle set.
    if first is not None:
        visited.add(first)

    expected = {
        ("puzzle_devices", 0), ("moving_platforms", 0), ("movable_objects", 0),
        ("movable_fields", 0), ("ecosystem_fields", 0), ("gravity_fields", 0),
        ("current_zones", 0), ("echo_surfaces", 0), ("kelp_fields", 0),
        ("surface_openings", 0), ("predator_prey_roster", 0),
        ("predator_prey_refuges", 0), ("light_sources", 0), ("light_mirrors", 0),
        ("light_receivers", 0), ("authored_puzzle_devices", 0),
        ("boss", 0), ("boss_station", 0), ("start", 0), ("exit", 0),
    }
    assert expected <= visited


def test_editor_reverse_tab_cycle_starts_at_last_canvas_object() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    # Isolate this traversal contract from default anchors and geometry so
    # the rightmost authored object is unambiguous.
    for key in (
        "platforms", "hazards", "enemies", "collectibles", "decorations",
        "movable_objects", "movable_fields", "ecosystem_fields", "gravity_fields",
        "current_zones", "echo_surfaces", "kelp_fields", "moving_platforms",
    ):
        editor.doc[key] = []
    editor.doc["start"] = None
    editor.doc["exit"] = None
    editor.doc["boss"] = None
    editor.doc.setdefault("surface_profile", {"schema_version": 1, "waterline_y": 0.0, "holes": []})["holes"] = []
    editor.doc["predator_prey"] = {"roster": [], "refuges": [], "occluders": []}
    editor.doc["light_network"] = {"sources": [], "mirrors": [], "receivers": [], "prisms": [], "obstacles": []}
    editor.doc["authored_puzzle"] = {"devices": []}
    editor.doc["puzzle_devices"] = [
        {"id": "first-switch", "x": 180, "y": 120},
        {"id": "last-switch", "x": 480, "y": 120},
    ]
    editor.selected = None
    editor.selected_items.clear()

    editor.cycle_selection(reverse=True)
    assert editor.selected == ("puzzle_devices", 1)
    editor.cycle_selection(reverse=True)
    assert editor.selected == ("puzzle_devices", 0)



def test_editor_light_network_hit_testing_matches_rendered_radii() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.doc["light_network"] = {
        "sources": [{"id": "source", "x": 100, "y": 120}],
        "mirrors": [{"deviceId": "mirror", "x": 240, "y": 120}],
        "receivers": [{"id": "receiver", "x": 380, "y": 120}],
    }

    # Light sources render with a 7px hit radius, not the editor's former 14px.
    assert editor.hit_test((108, 120)) is None
    # Mirrors and receivers use their rendered default 20px radius.
    assert editor.hit_test((259, 120)) == ("light_mirrors", 0)
    assert editor.hit_test((399, 120)) == ("light_receivers", 0)



def test_mechanics_showcase_example_validates_and_round_trips() -> None:
    example_path = (
        Path(__file__).resolve().parents[1]
        / "examples"
        / "mechanics_showcase.orcalevel.json"
    )
    document = loads_level(example_path.read_text(encoding="utf-8"))
    errors = [issue for issue in validate_level(document) if issue.severity == "error"]
    assert errors == []

    restored = loads_level(dumps_level(document))
    assert restored == document
    imported = to_campaign_level(restored)
    assert imported.width == document["width"]
    assert imported.height == document["height"]
    assert len(document["puzzle_devices"]) >= 8
    assert document["objective"]["type"] == "complete_sequence"
    assert len(document["objective"]["steps"]) == 3
    assert document["movable_objects"]
    assert document["movable_fields"]
    assert document["ecosystem_fields"]
    assert document["current_zones"]
    assert document["echo_surfaces"]
    assert document["gravity_fields"]
    assert document["moving_platforms"]
    assert document["kelp_fields"]
    assert document["predator_prey"]["roster"]
    assert document["light_network"]["sources"]
    assert document["breath_profile"]["pockets"]
    assert document["pressure_profile"]["emitters"]
    assert document["objective"]["boss_station"]["trigger"] == "sonar"


def test_custom_scatter_capture_moves_school_and_round_trips_live_member_state() -> None:
    from orca_game.custom_puzzle import CustomLevelPuzzle

    profile = _custom_predator_prey_profile()
    profile["relationships"][0]["outcome"] = "scatter"
    profile["roster"][1]["group_id"] = "silver-minnow-school"
    objective = {"type": "reach_exit"}
    puzzle = CustomLevelPuzzle(objective, predator_prey=profile)

    for _ in range(12):
        puzzle.update_predator_prey(0.1)

    prey = next(item for item in puzzle.predator_prey_runtime.roster if item["id"] == "minnow-1")
    assert prey["lifecycle_state"] == "scattered"
    school = puzzle.school_runtimes["silver-minnow-school"]
    assert school.state == "scattered"
    assert set(school.destinations) == {"minnow-1", "protected-school"}

    checkpoint = puzzle.snapshot_ecosystem_state()
    restored = CustomLevelPuzzle(objective, predator_prey=profile)
    restored.restore_ecosystem_state(checkpoint)
    assert restored.snapshot_ecosystem_state() == checkpoint

    for _ in range(5):
        puzzle.update_predator_prey(0.1)
        restored.update_predator_prey(0.1)
    assert restored.snapshot_ecosystem_state() == puzzle.snapshot_ecosystem_state()


def _campaign_runtime_puzzle(
    kind: str, runtime: dict, device_ids: tuple[str, ...],
    movable_object_ids: tuple[str, ...] = (),
) -> CustomLevelPuzzle:
    devices = [
        {"id": device_id, "x": 100.0 + index * 120.0, "y": 300.0}
        for index, device_id in enumerate(device_ids)
    ]
    return CustomLevelPuzzle(
        {"type": "complete_devices", "required_states": [{"id": device_ids[0], "state": True}],
         "campaign_runtime": {"kind": kind, **runtime}},
        devices=devices, movable_object_ids=movable_object_ids,
    )


def _test_world_tree_root_objects() -> dict:
    return {
        "west": {
            "id": "west-root-weight", "plate_id": "west-root-plate",
            "start": [850.0, 345.0], "stops": [[850.0, 345.0], [1200.0, 345.0]],
            "target_stop": 1, "snap_radius": 34.0,
            "bounds": [790.0, 1200.0, 300.0, 420.0],
            "object_size": [52.0, 42.0], "plate_bounds": [1148.0, 320.0, 104.0, 50.0],
        },
        "east": {
            "id": "east-root-weight", "plate_id": "east-root-plate",
            "start": [3300.0, 345.0], "stops": [[3300.0, 345.0], [3600.0, 345.0]],
            "target_stop": 1, "snap_radius": 34.0,
            "bounds": [3240.0, 3600.0, 300.0, 420.0],
            "object_size": [52.0, 42.0], "plate_bounds": [3548.0, 320.0, 104.0, 50.0],
        },
    }


def _test_ragnarok_root_object() -> dict:
    return {
        "anchor": {
            "id": "root-anchor", "plate_id": "root-cradle",
            "start": [3000.0, 345.0], "stops": [[3000.0, 345.0], [3400.0, 345.0]],
            "target_stop": 1, "snap_radius": 34.0,
            "bounds": [2940.0, 3400.0, 295.0, 425.0],
            "object_size": [56.0, 46.0], "plate_bounds": [3346.0, 319.0, 108.0, 52.0],
        },
    }


def test_custom_level_twenty_runtime_preserves_ordered_root_weight_mechanics() -> None:
    runtime = {
        "weight_speed": 220.0,
        "west_weight_start": [850.0, 345.0],
        "west_weight_target": [1200.0, 345.0],
        "east_weight_start": [3300.0, 345.0],
        "east_weight_target": [3600.0, 345.0],
        "root_objects": _test_world_tree_root_objects(),
    }
    movable_ids = ("west-root-weight", "east-root-weight")
    device_ids = (
        "root-current-valve", "yggdrasil-gravity-anchor", "yggdrasil-repel-anchor",
        "hidden-root-rune-a", "hidden-root-rune-b", "west-root-weight",
        "east-root-weight", "west-root-plate", "east-root-plate",
        "world-tree-mirror", "world-root-prism",
    )
    puzzle = _campaign_runtime_puzzle("world_tree_roots", runtime, device_ids, movable_ids)
    assert puzzle._interact_campaign_mechanic("hidden-root-rune-a", "First rune")
    assert puzzle.states["hidden-root-rune-a"] is False
    puzzle._interact_campaign_mechanic("root-current-valve", "Current valve")
    puzzle._interact_campaign_mechanic("hidden-root-rune-a", "First rune")
    puzzle._interact_campaign_mechanic("hidden-root-rune-b", "Second rune")
    puzzle._interact_campaign_mechanic("yggdrasil-gravity-anchor", "Gravity anchor")
    puzzle._interact_campaign_mechanic("yggdrasil-repel-anchor", "Repel anchor")
    puzzle._interact_campaign_mechanic("yggdrasil-repel-anchor", "Repel anchor")
    # Timer updates no longer move roots. Only physical object positions can
    # satisfy the source-authored stop and its corresponding linked cradle.
    puzzle._update_campaign_environment((), 2.0)
    assert puzzle.states["west-root-plate"] is False
    assert puzzle.states["east-root-plate"] is False
    puzzle.set_movable_object_stops(
        {"west-root-weight": 1, "east-root-weight": 1},
        positions={
            "west-root-weight": {"x": 1200.0, "y": 345.0},
            "east-root-weight": {"x": 3600.0, "y": 345.0},
        },
    )
    assert puzzle.states["west-root-weight"] == 1
    assert puzzle.states["east-root-weight"] == 1
    assert puzzle.states["west-root-plate"] is True
    assert puzzle.states["east-root-plate"] is True
    puzzle._interact_campaign_mechanic("world-tree-mirror", "World Tree mirror")
    puzzle._interact_campaign_mechanic("world-tree-mirror", "World Tree mirror")
    assert puzzle.states["world-root-prism"] is True
    assert puzzle.west_weight_position == (1200.0, 345.0)
    assert puzzle.east_weight_position == (3600.0, 345.0)
    snapshot = puzzle.snapshot_ecosystem_state()
    restored = _campaign_runtime_puzzle(
        "world_tree_roots", runtime, device_ids, movable_ids,
    )
    restored.restore_ecosystem_state(snapshot)
    assert restored.west_weight_position == puzzle.west_weight_position
    assert restored.east_weight_position == puzzle.east_weight_position
    assert restored.campaign_object_positions == puzzle.campaign_object_positions
    assert len([item for item in puzzle.beam_segments if item["source"] in {
        "World Tree lantern", "World Tree mirror"
    }]) == 2


def test_custom_level_twenty_one_runtime_preserves_rune_gate_and_root_cradle() -> None:
    runtime = {
        "anchor_start": [3000.0, 345.0],
        "anchor_target_x": 3400.0,
        "anchor_speed": 220.0,
        "root_objects": _test_ragnarok_root_object(),
    }
    device_ids = (
        "fjord-rune-a", "fjord-rune-b", "fjord-rune-c", "root-valve",
        "ragnarok-gravity-anchor", "root-anchor", "root-cradle",
        "hidden-aurora-receiver", "sanctum-wheel", "sanctum-prism",
    )
    puzzle = _campaign_runtime_puzzle(
        "ragnarok_sanctum", runtime, device_ids, ("root-anchor",),
    )
    puzzle._interact_campaign_mechanic("fjord-rune-b", "Second rune")
    assert puzzle.states["fjord-rune-b"] is False
    puzzle._interact_campaign_mechanic("fjord-rune-a", "First rune")
    puzzle._interact_campaign_mechanic("fjord-rune-b", "Second rune")
    puzzle._interact_campaign_mechanic("fjord-rune-c", "Sky rune")
    puzzle._interact_campaign_mechanic("root-valve", "Root valve")
    puzzle._interact_campaign_mechanic("ragnarok-gravity-anchor", "Gravity anchor")
    puzzle._update_campaign_environment((), 2.0)
    assert puzzle.states["root-cradle"] is False
    puzzle.set_movable_object_stops(
        {"root-anchor": 1},
        positions={"root-anchor": {"x": 3400.0, "y": 345.0}},
    )
    assert puzzle.states["root-anchor"] == 1
    assert puzzle.states["root-cradle"] is True
    puzzle._interact_campaign_mechanic("sanctum-wheel", "Sanctum wheel")
    puzzle._interact_campaign_mechanic("sanctum-wheel", "Sanctum wheel")
    assert puzzle.states["sanctum-prism"] is True
    snapshot = puzzle.snapshot_ecosystem_state()
    restored = _campaign_runtime_puzzle(
        "ragnarok_sanctum", runtime, device_ids, ("root-anchor",),
    )
    restored.restore_ecosystem_state(snapshot)
    assert restored.root_anchor_position == puzzle.root_anchor_position
    assert restored.campaign_object_positions == puzzle.campaign_object_positions
    assert len([item for item in puzzle.beam_segments if item["source"] in {
        "Sanctum aurora lantern", "Ragnarok wheel"
    }]) == 2


def test_imported_level_twenty_uses_two_gated_magnetic_root_objects() -> None:
    document = from_campaign_level(create_campaign_level(20))
    objects = {item["id"]: item for item in document["movable_objects"]}
    fields = {item["id"]: item for item in document["movable_fields"]}
    devices = {item["id"]: item for item in document["puzzle_devices"]}

    assert set(objects) >= {"west-root-weight", "east-root-weight"}
    assert set(fields) >= {"yggdrasil-west-root-well", "yggdrasil-east-root-well"}
    assert objects["west-root-weight"]["stops"] == [[850.0, 345.0], [1200.0, 345.0]]
    assert objects["east-root-weight"]["stops"] == [[3300.0, 345.0], [3600.0, 345.0]]
    assert objects["east-root-weight"]["requires"] == [
        {"id": "hidden-root-rune-b", "state": True},
    ]
    assert fields["yggdrasil-west-root-well"]["object_ids"] == ["west-root-weight"]
    assert fields["yggdrasil-west-root-well"]["controller_id"] == "yggdrasil-gravity-anchor"
    assert fields["yggdrasil-west-root-well"]["requires"] == [
        {"id": "root-current-valve", "state": True},
    ]
    assert fields["yggdrasil-east-root-well"]["object_ids"] == ["east-root-weight"]
    assert fields["yggdrasil-east-root-well"]["controller_id"] == "yggdrasil-repel-anchor"
    assert fields["yggdrasil-east-root-well"]["requires"] == [
        {"id": "hidden-root-rune-b", "state": True},
    ]
    for device_id in ("west-root-weight", "west-root-plate", "east-root-weight", "east-root-plate"):
        assert devices[device_id]["interaction_enabled"] is False
    assert not [issue for issue in validate_level(document) if issue.severity == "error"]

    game = Game(
        custom_level=to_campaign_level(document),
        custom_objective=document["objective"],
    )
    try:
        assert game.movable_objects is not None
        states = game.puzzle.states
        states["yggdrasil-gravity-anchor"] = 1
        states["yggdrasil-repel-anchor"] = 2
        # Both controller polarities are set, but the current and second rune
        # still gate their respective root routes.
        for _ in range(24):
            game._step_custom_movable_objects(1 / 60)
        assert game.movable_objects.x("west-root-weight") == 850.0
        assert game.movable_objects.x("east-root-weight") == 3300.0

        states["root-current-valve"] = True
        for _ in range(240):
            game._step_custom_movable_objects(1 / 60)
        assert game.movable_objects.x("west-root-weight") > 1170.0
        assert game.puzzle.states["west-root-weight"] == 1
        assert game.puzzle.states["west-root-plate"] is True
        assert game.movable_objects.x("east-root-weight") == 3300.0

        states["hidden-root-rune-b"] = True
        for _ in range(240):
            game._step_custom_movable_objects(1 / 60)
        assert game.movable_objects.x("east-root-weight") == 3600.0
        assert game.puzzle.states["east-root-weight"] == 1
        assert game.puzzle.states["east-root-plate"] is True

        # A weight cannot activate the other weight's cradle.
        game.puzzle.set_movable_object_stops(
            {"west-root-weight": -1, "east-root-weight": -1},
            positions={
                "west-root-weight": {"x": 3600.0, "y": 345.0},
                "east-root-weight": {"x": 1200.0, "y": 345.0},
            },
        )
        assert game.puzzle.states["west-root-plate"] is False
        assert game.puzzle.states["east-root-plate"] is False
    finally:
        game.stop()


def test_imported_level_twenty_one_root_gravity_is_gated_and_resumes_exact_position() -> None:
    document = from_campaign_level(create_campaign_level(21))
    objects = {item["id"]: item for item in document["movable_objects"]}
    fields = {item["id"]: item for item in document["movable_fields"]}
    assert "root-anchor" in objects
    root_field = fields["ragnarok-root-well"]
    assert root_field["controller_id"] == "ragnarok-gravity-anchor"
    assert root_field["x"] == 3400.0 and root_field["y"] == 345.0
    assert root_field["radius"] == 520.0 and root_field["strength"] == 220.0
    assert root_field["object_ids"] == ["root-anchor"]
    assert root_field["requires"] == [{"id": "root-valve", "state": True}]
    assert objects["root-anchor"]["requires"] == [{"id": "root-valve", "state": True}]
    assert not [issue for issue in validate_level(document) if issue.severity == "error"]

    game = Game(
        custom_level=to_campaign_level(document),
        custom_objective=document["objective"],
    )
    restored = None
    try:
        assert game.movable_objects is not None
        game.puzzle.states["ragnarok-gravity-anchor"] = 1
        # The anchor's polarity alone is insufficient: the World Root valve
        # gates both the pushable and its magnetic field.
        for _ in range(30):
            game._step_custom_movable_objects(1 / 60)
        assert game.movable_objects.x("root-anchor") == 3000.0

        game.puzzle.states["root-valve"] = True
        for _ in range(18):
            game._step_custom_movable_objects(1 / 60)
        partial = game.movable_objects.positions["root-anchor"].copy()
        assert 3000.0 < partial["x"] < 3400.0

        snapshot = game.snapshot_custom_ecosystem_state()
        restored = Game(
            custom_level=to_campaign_level(document),
            custom_objective=document["objective"],
        )
        restored.restore_custom_ecosystem_state(snapshot)
        assert restored.movable_objects is not None
        assert restored.movable_objects.positions["root-anchor"] == partial
        for _ in range(240):
            game._step_custom_movable_objects(1 / 60)
            restored._step_custom_movable_objects(1 / 60)
        assert restored.movable_objects.positions["root-anchor"] == game.movable_objects.positions["root-anchor"]
        assert game.puzzle.states["root-anchor"] == 1
        assert game.puzzle.states["root-cradle"] is True
        assert restored.puzzle.states["root-cradle"] is True
    finally:
        game.stop()
        if restored is not None:
            restored.stop()


@pytest.mark.parametrize(
    ("level_number", "runtime_kind"),
    ((20, "world_tree_roots"), (21, "ragnarok_sanctum")),
)
def test_campaign_export_includes_executable_root_mechanic_profile(
    level_number: int, runtime_kind: str,
) -> None:
    document = from_campaign_level(create_campaign_level(level_number))
    assert document["objective"]["campaign_runtime"]["kind"] == runtime_kind


def test_campaign_level_twenty_one_export_gates_sonar_reveal_of_hidden_sky_rune() -> None:
    document = from_campaign_level(create_campaign_level(21))
    sky_rune = next(
        item for item in document["puzzle_devices"]
        if item["id"] == "fjord-rune-c"
    )
    assert sky_rune["hidden"] is True
    assert sky_rune["reveal_requires"] == [{"id": "fjord-rune-b", "state": True}]


def test_custom_level_twenty_one_sonar_gate_and_revealed_state_survive_resume() -> None:
    document = from_campaign_level(create_campaign_level(21))
    puzzle = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        sonar_range=document["sonar_range"],
        light_network=document.get("light_network"),
    )
    actor = type("SonarActor", (), {"center_x": 2500.0, "center_y": 335.0})()

    # The campaign only reveals the sky rune after the second rune is restored.
    assert "fjord-rune-c" not in puzzle.sonar(actor)
    assert "fjord-rune-c" not in puzzle.revealed

    puzzle.states["fjord-rune-b"] = True
    assert "fjord-rune-c" in puzzle.sonar(actor)
    snapshot = puzzle.snapshot_ecosystem_state()

    restored = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        sonar_range=document["sonar_range"],
        light_network=document.get("light_network"),
    )
    restored.restore_ecosystem_state(snapshot)
    assert "fjord-rune-c" in restored.revealed


def test_custom_level_twenty_one_duet_cache_is_revealed_only_by_authored_occupancy() -> None:
    document = from_campaign_level(create_campaign_level(21))
    cache = next(
        item for item in document["puzzle_devices"]
        if item["id"] == "sanctum-duet-cache"
    )
    assert cache["hidden"] is True
    assert cache["sonar_reveal"] is False
    puzzle = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        sonar_range=document["sonar_range"],
    )
    diver = lambda x, y: type("Diver", (), {
        "x": x, "y": y, "width": 40.0, "height": 30.0,
        "center_x": x + 20.0, "center_y": y + 15.0,
    })()
    dawn = diver(3730.0, 315.0)
    dusk = diver(3980.0, 315.0)
    near_cache = diver(4140.0, 230.0)

    puzzle.sonar(near_cache)
    assert "sanctum-duet-cache" not in puzzle.revealed

    puzzle.update_diver_occupancy((dawn, dusk))
    assert puzzle.duet_ready is True
    assert puzzle.states["sanctum-duet-cache"] is False
    assert "sanctum-duet-cache" in puzzle.revealed

    puzzle.update_diver_occupancy((dawn,))
    assert puzzle.duet_ready is False
    assert "sanctum-duet-cache" not in puzzle.revealed

    puzzle.states["sanctum-solo-switch"] = True
    puzzle.update_diver_occupancy((dawn,))
    assert puzzle.states["sanctum-duet-cache"] is True
    assert "sanctum-duet-cache" in puzzle.revealed

    puzzle.update_diver_occupancy((dawn, dusk))
    assert puzzle.states["sanctum-duet-cache"] is False
    assert "sanctum-duet-cache" in puzzle.revealed


def test_custom_level_twenty_import_preserves_campaign_sonar_range() -> None:
    document = from_campaign_level(create_campaign_level(20))
    assert document["sonar_range"] == 900.0
    puzzle = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        sonar_range=document["sonar_range"],
    )
    actor = type("SonarActor", (), {"center_x": 1400.0, "center_y": 330.0})()
    assert "hidden-root-rune-a" in puzzle.sonar(actor)


def test_custom_level_fifteen_preserves_ordered_beacons_and_aurora_optics() -> None:
    document = from_campaign_level(create_campaign_level(15))
    runtime = document["objective"]["campaign_runtime"]
    assert runtime["kind"] == "aurora_vault"
    beacon_sequence = next(
        item for item in runtime["ordered_sequences"]
        if item["id"] == "aurora-beacons"
    )
    assert beacon_sequence["steps"] == ["low-beacon", "vault-beacon", "crown-beacon"]
    puzzle = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        sonar_range=document["sonar_range"],
        light_network=document.get("light_network"),
    )

    assert puzzle.states["aurora-prism"] is False
    assert puzzle.states["aurora-ice-prism"] is False
    assert [item["source"] for item in puzzle.beam_segments] == ["vault lantern"]

    puzzle._interact_campaign_mechanic("vault-beacon", "Vault aurora beacon")
    assert puzzle.states["vault-beacon"] is False
    puzzle._interact_campaign_mechanic("low-beacon", "Low aurora beacon")
    puzzle._interact_campaign_mechanic("vault-beacon", "Vault aurora beacon")
    puzzle._interact_campaign_mechanic("prism-wheel", "Prism wheel")
    assert puzzle.states["prism-wheel"] == 0

    puzzle._interact_campaign_mechanic("crown-beacon", "Crown aurora beacon")
    puzzle._interact_campaign_mechanic("prism-wheel", "Prism wheel")
    puzzle._interact_campaign_mechanic("prism-wheel", "Prism wheel")

    assert puzzle.states["prism-wheel"] == 2
    assert puzzle.states["aurora-prism"] is True
    assert puzzle.states["aurora-ice-prism"] is True
    assert {item["source"] for item in puzzle.beam_segments} == {
        "vault lantern", "aurora prism wheel",
        "cyan aurora refraction", "amber aurora refraction",
    }

    puzzle._interact_campaign_mechanic("hidden-archive-receiver", "Hidden archive receiver")
    assert puzzle.states["hidden-archive-receiver"] is True
    assert puzzle.completed is True

    snapshot = puzzle.snapshot_ecosystem_state()
    restored = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        sonar_range=document["sonar_range"],
        light_network=document.get("light_network"),
    )
    restored.restore_ecosystem_state(snapshot)
    assert restored.campaign_sequence_index == 3
    assert restored.beam_segments == puzzle.beam_segments
    assert restored.completed is True


def test_custom_level_sixteen_sonar_keeps_sponge_receiver_behind_deflector_gate() -> None:
    document = from_campaign_level(create_campaign_level(16))
    receiver = next(
        item for item in document["puzzle_devices"]
        if item["id"] == "hidden-sponge-receiver"
    )
    prerequisite = [{"id": "north-deflector", "state": 2}]
    assert receiver["hidden"] is True
    assert receiver["reveal_requires"] == prerequisite
    assert receiver["requires"] == prerequisite

    puzzle = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        sonar_range=document["sonar_range"],
    )
    diver = type("Diver", (), {
        "x": 2480.0, "y": 315.0, "width": 40.0, "height": 30.0,
        "center_x": 2500.0, "center_y": 330.0,
    })()
    assert "hidden-sponge-receiver" not in puzzle.sonar(diver)
    assert "hidden-sponge-receiver" not in puzzle.revealed

    puzzle.states["north-deflector"] = 2
    assert "hidden-sponge-receiver" in puzzle.sonar(diver)
    puzzle.nearest(diver)
    assert puzzle._nearest_device is not None
    assert puzzle._nearest_device.id == "hidden-sponge-receiver"
    puzzle.interact(diver)
    assert puzzle.states["hidden-sponge-receiver"] is True


def test_custom_level_fifteen_boss_station_resets_the_successful_divers_recovery_timer() -> None:
    document = from_campaign_level(create_campaign_level(15))
    puzzle = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        sonar_range=document["sonar_range"],
        light_network=document.get("light_network"),
    )
    puzzle.states.update({
        "low-beacon": True,
        "vault-beacon": True,
        "hidden-archive-receiver": True,
        "crown-beacon": True,
        "prism-wheel": 2,
        "aurora-prism": True,
        "aurora-ice-prism": True,
    })
    puzzle._refresh_campaign_mechanics()
    assert puzzle.completed is True
    puzzle.revealed.add("hidden-archive-receiver")
    puzzle.boss_station_safe_seconds_by_player[0] = 1.0
    diver = type("Diver", (), {"center_x": 4480.0, "center_y": 330.0})()

    puzzle.sonar(diver, player_index=0)

    assert puzzle.boss_vulnerability_remaining == pytest.approx(1.9)
    assert puzzle.boss_station_cooldown_remaining == pytest.approx(3.2)
    assert puzzle.boss_station_safe_seconds_by_player[0] == 0.0


def test_custom_level_fifteen_frost_profile_tracks_exposure_recovery_and_damage_per_diver() -> None:
    document = from_campaign_level(create_campaign_level(15))
    profile = document["objective"]["campaign_runtime"]["frost_zones"][0]
    assert [profile[key] for key in ("x", "y", "w", "h")] == [2760.0, 250.0, 520.0, 205.0]
    assert profile["max_exposure_seconds"] == 9.0
    assert profile["recovery_seconds"] == 5.0
    assert profile["damage_interval_seconds"] == 2.5

    puzzle = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        sonar_range=document["sonar_range"],
        light_network=document.get("light_network"),
    )
    puzzle.states["vault-beacon"] = True
    assert puzzle._interact_campaign_mechanic("vault-frost-relay", "Vault frost relay")
    assert puzzle.states["vault-frost-relay"] is True
    assert puzzle.frost_control_active is True

    def diver(x: float, y: float):
        return type("Diver", (), {
            "x": x, "y": y, "width": 40.0, "height": 30.0,
            "center_x": x + 20.0, "center_y": y + 15.0,
            "vx": 0.0, "vy": 0.0,
            "current_flow_x": 0.0, "current_flow_y": 0.0,
        })()

    exposed = diver(2800.0, 270.0)
    safe = diver(3400.0, 270.0)
    damaged = ()
    for _ in range(90):
        damaged = puzzle.update_environment((exposed, safe), 0.1)

    assert exposed in damaged
    assert puzzle.frost_exposure_by_player == [9.0, 0.0]
    assert puzzle.frost_damage_cooldown_by_player == [2.5, 0.0]
    assert puzzle.boss_station_safe_seconds_by_player[0] == 0.0
    assert puzzle.boss_station_safe_seconds_by_player[1] == pytest.approx(9.0)

    snapshot = puzzle.snapshot_ecosystem_state()
    restored = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        sonar_range=document["sonar_range"],
        light_network=document.get("light_network"),
    )
    restored.restore_ecosystem_state(snapshot)
    assert restored.frost_exposure_by_player == puzzle.frost_exposure_by_player
    assert restored.frost_recovery_by_player == puzzle.frost_recovery_by_player
    assert restored.frost_damage_cooldown_by_player == puzzle.frost_damage_cooldown_by_player
    assert restored.boss_station_safe_seconds_by_player == puzzle.boss_station_safe_seconds_by_player
    assert restored.frost_control_active is True

    exposed.x = 3400.0
    for _ in range(50):
        restored.update_environment((exposed, safe), 0.1)
    assert restored.frost_exposure_by_player[0] == 0.0
    assert restored.frost_recovery_by_player[0] == 0.0
    assert restored.boss_station_safe_seconds_by_player[0] == pytest.approx(0.1)
    for _ in range(4):
        restored.update_environment((exposed, safe), 0.1)
    assert restored.boss_station_safe_seconds_by_player[0] == pytest.approx(0.5)


@pytest.mark.parametrize(
    ("number", "kind", "section"),
    [
        (11, "spore_garden_sequence", "rotating_fans"),
        (12, "kelp_cathedral_sequence", "deflectors"),
        (15, "aurora_vault", "frost_zones"),
        (17, "smoker_fields", "phased_currents"),
        (20, "world_tree_roots", "root_weights"),
        (21, "ragnarok_sanctum", "anchors"),
    ],
)
def test_ep1_campaign_runtime_imports_typed_editable_sections(
    number: int, kind: str, section: str,
) -> None:
    document = from_campaign_level(create_campaign_level(number))
    runtime = document["objective"]["campaign_runtime"]
    assert runtime["schema_version"] == 1
    assert runtime["kind"] == kind
    assert runtime[section]
    assert runtime["ordered_sequences"] or kind in {"smoker_fields", "world_tree_roots", "ragnarok_sanctum"}
    assert not [
        issue for issue in validate_level(loads_level(dumps_level(document)))
        if issue.severity == "error"
    ]
    restored = loads_level(dumps_level(document))
    imported = to_campaign_level(restored)
    # Campaign-authored content is imported into a custom level, whose
    # internal runtime number is deliberately zero.
    assert imported.number == 0
    if number in {20, 21}:
        authored_objects = runtime["root_weights"] if number == 20 else runtime["anchors"]
        object_ids = {item["id"] for item in document["movable_objects"]}
        assert all(item["object_id"] in object_ids for item in authored_objects)


def test_ep1_legacy_campaign_runtime_payload_remains_readable() -> None:
    from orca_game.custom_puzzle import CustomLevelPuzzle

    legacy = {
        "kind": "spore_garden_sequence",
        "sequence": ["teal-spore-bell", "violet-spore-bell"],
        "fan_device": "crosswind-fan",
        "fan_orientation": 1,
        "fan_cycle": 4,
    }
    puzzle = CustomLevelPuzzle({"type": "reach_exit", "campaign_runtime": legacy})
    assert puzzle.campaign_runtime["sequence"] == legacy["sequence"]
    assert puzzle.campaign_runtime["fan_device"] == "crosswind-fan"


def test_ep1_light_source_device_gates_control_receiver_activation() -> None:
    from orca_game.custom_puzzle import CustomLevelPuzzle

    puzzle = CustomLevelPuzzle(
        {"type": "reach_exit"},
        devices=[{"id": "lantern-valve", "x": 20, "y": 20, "initial_state": False}],
        light_network={
            "maxBounces": 0,
            "maxSegments": 8,
            "sources": [{
                "id": "gated-lantern", "x": 0, "y": 20, "direction": [1, 0],
                "maxDistance": 200, "color": "#ffffff",
                "requires": [{"id": "lantern-valve", "state": True}],
            }],
            "mirrors": [], "prisms": [],
            "receivers": [{"id": "lantern-receiver", "x": 120, "y": 20, "radius": 14}],
            "obstacles": [],
        },
    )
    puzzle.update_light_network()
    assert puzzle.states["lantern-receiver"] is False
    puzzle.states["lantern-valve"] = True
    puzzle.update_light_network()
    assert puzzle.states["lantern-receiver"] is True


@pytest.mark.parametrize(
    ("tool", "section"),
    [
        ("campaign_fan", "rotating_fans"),
        ("campaign_deflector", "deflectors"),
        ("campaign_frost_zone", "frost_zones"),
        ("campaign_phased_current", "phased_currents"),
        ("campaign_thermal_field", "thermal_fields"),
        ("campaign_pressure_pulse", "pressure_pulses"),
        ("campaign_root_weight", "root_weights"),
        ("campaign_anchor", "anchors"),
        ("campaign_sequence", "ordered_sequences"),
    ],
)
def test_ep1_editor_palette_creates_valid_typed_campaign_objects(
    tool: str, section: str,
) -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.tool = tool
    editor.selected = None
    editor.selected_items = set()
    editor.undo = []
    editor.redo = []
    editor.dirty = False
    editor.message = ""
    editor.place((520.0, 300.0))
    runtime = editor.doc["objective"]["campaign_runtime"]
    assert runtime["schema_version"] == 1
    assert runtime[section]
    assert not [
        issue for issue in validate_level(editor.doc)
        if issue.severity == "error"
    ]
    assert editor.selected is not None
    assert editor.undo


def test_ep1_campaign_runtime_validation_rejects_broken_device_and_object_refs() -> None:
    document = sample_level()
    document["objective"]["campaign_runtime"] = {
        "schema_version": 1,
        "kind": "world_tree_roots",
        "ordered_sequences": [{
            "id": "root-sequence", "steps": ["missing-step"],
        }],
        "rotating_fans": [],
        "deflectors": [],
        "frost_zones": [],
        "phased_currents": [],
        "pressure_pulses": [],
        "thermal_fields": [],
        "root_weights": [{
            "id": "west-root", "position_key": "west",
            "object_id": "missing-object", "plate_id": "missing-plate",
            "x": 10, "y": 10, "w": 52, "h": 42,
            "start_x": 36, "start_y": 31, "target_x": 100, "target_y": 31,
            "min_x": 0, "max_x": 200, "min_y": 0, "max_y": 100,
            "plate_x": 80, "plate_y": 10, "plate_w": 60, "plate_h": 40,
            "movement_speed": 300, "gate": [{"id": "missing-valve", "state": True}],
        }],
        "anchors": [],
        "mirror_requirements": [],
    }
    messages = [
        issue.message for issue in validate_level(document)
        if issue.severity == "error"
    ]
    assert any("references missing device" in message for message in messages)
    assert any("references missing movable object" in message for message in messages)
    assert any("gate references missing device" in message for message in messages)



def test_ep1_level15_light_prism_is_selectable_and_inspectable() -> None:
    from orca_game.editor.geometry import hit_test

    document = from_campaign_level(create_campaign_level(15))
    editor = Editor(create_window=False)
    editor.doc = document
    prisms = document["light_network"]["prisms"]
    assert prisms
    prism = prisms[0]
    assert editor._selection_item("light_prisms", 0) is prism
    assert editor.object_bounds("light_prisms", 0) is not None
    assert hit_test(document, (float(prism["x"]), float(prism["y"]))) == ("light_prisms", 0)


def test_ep1_light_prism_palette_tool_creates_a_selectable_prism() -> None:
    editor = Editor(create_window=False)
    editor.doc = sample_level()
    editor.tool = "light_prism"
    editor.selected = None
    editor.selected_items = set()
    editor.undo = []
    editor.redo = []
    editor.place((520.0, 300.0))
    assert editor.doc["light_network"]["prisms"]
    assert editor.selected == ("light_prisms", 0)
    assert editor._property_item() is editor.doc["light_network"]["prisms"][0]
    assert editor.undo



def test_ep1_frost_zones_keep_their_own_exposure_limits() -> None:
    from types import SimpleNamespace
    from orca_game.custom_puzzle import CustomLevelPuzzle

    puzzle = CustomLevelPuzzle({
        "type": "reach_exit",
        "campaign_runtime": {
            "schema_version": 1,
            "kind": "aurora_vault",
            "aligned_orientation": 2,
            "ordered_sequences": [{"id": "aurora-beacons", "steps": ["vault-beacon"]}],
            "rotating_fans": [], "deflectors": [],
            "frost_zones": [
                {"id": "short-frost", "x": 0, "y": 0, "w": 100, "h": 100,
                 "max_exposure_seconds": 1.0, "recovery_seconds": 2.0,
                 "damage_interval_seconds": 1.0, "temperature": -42,
                 "control_activate_at": -30, "control_release_at": -20},
                {"id": "long-frost", "x": 200, "y": 0, "w": 100, "h": 100,
                 "max_exposure_seconds": 5.0, "recovery_seconds": 8.0,
                 "damage_interval_seconds": 4.0, "temperature": -42,
                 "control_activate_at": -30, "control_release_at": -20},
            ],
            "phased_currents": [], "pressure_pulses": [], "thermal_fields": [],
            "root_weights": [], "anchors": [], "mirror_requirements": [],
        },
    })
    puzzle.states["vault-beacon"] = True
    actor = SimpleNamespace(x=210.0, y=10.0, width=20.0, height=20.0)
    assert puzzle._update_campaign_frost_environment((actor,), 1.0) is False
    assert puzzle.frost_zone_exposure_by_player[0]["long-frost"] == 1.0
    assert "short-frost" not in puzzle.frost_zone_exposure_by_player[0]




def test_ep5_ordered_state_machine_transitions_requirements_and_recovery() -> None:
    from orca_game.campaign_state_machines import DeviceStateMachines

    states = {"valve": False, "first": False, "second": False, "output": False}
    machines = DeviceStateMachines([{
        "id": "ordered-route", "mode": "ordered",
        "requires": [{"id": "valve", "state": True}],
        "steps": [
            {"device_id": "first", "state": True,
             "effects": [{"device_id": "output", "state": True}]},
            {"device_id": "second", "state": True},
        ],
        "reset_on_wrong": True, "reset_state": False,
        "blocked_hint": "Open valve first.", "wrong_hint": "Sequence reset.",
        "recovery_effects": [{"device_id": "output", "state": False}],
    }])

    handled, hint = machines.interact("first", states)
    assert handled and hint == "Open valve first."
    assert states["first"] is False
    states["valve"] = True
    handled, _ = machines.interact("first", states)
    assert handled and states["first"] is True and states["output"] is True
    handled, hint = machines.interact("first", states)
    assert handled and hint == "Sequence reset."
    assert states["first"] is False and states["second"] is False
    assert states["output"] is False
    handled, _ = machines.interact("first", states)
    assert handled and states["first"] is True
    handled, _ = machines.interact("second", states)
    assert handled and states["second"] is True


def test_ep5_cycle_state_machine_wraps_and_blocks_until_prerequisite() -> None:
    from orca_game.campaign_state_machines import DeviceStateMachines

    states = {"valve": False, "deflector": 0}
    machines = DeviceStateMachines([{
        "id": "deflector", "mode": "cycle", "device_id": "deflector",
        "states": [0, 1, 2, 3], "target_state": 1,
        "requires": [{"id": "valve", "state": True}],
        "blocked_hint": "Valve closed.", "aligned_hint": "Aligned.",
    }])
    handled, hint = machines.interact("deflector", states)
    assert handled and hint == "Valve closed." and states["deflector"] == 0
    states["valve"] = True
    hints = [machines.interact("deflector", states)[1] for _ in range(4)]
    assert states["deflector"] == 0
    assert hints[0] == "Aligned."


def test_ep5_light_network_effects_enable_sources_set_mirror_and_gate_receivers() -> None:
    from orca_game.light_beams import trace_light_network

    network = {
        "maxBounces": 3,
        "maxSegments": 12,
        "sources": [{
            "id": "lantern", "x": 0, "y": 50, "direction": [1, 0],
            "maxDistance": 300, "color": "#ffffff", "enabled": False,
        }],
        "mirrors": [{
            "deviceId": "mirror", "x": 100, "y": 50, "radius": 15,
            "normals": [[1, 0], [0, 1]],
        }],
        "prisms": [],
        "receivers": [{
            "id": "receiver", "x": 100, "y": 150, "radius": 15,
            "requires": [{"id": "archive_ready", "state": True}],
        }],
        "obstacles": [],
        "effects": [
            {"target": "source", "target_id": "lantern", "action": "enable",
             "when": [{"id": "valve", "state": True}]},
            {"target": "mirror", "target_id": "mirror", "action": "set_normal",
             "normal": [0.70710678, -0.70710678], "when": [{"id": "mirror_aligned", "state": True}]},
        ],
    }
    states = {"valve": False, "mirror": 0, "mirror_aligned": False, "archive_ready": False}
    result = trace_light_network(network, states)
    assert result["segments"] == []
    states["valve"] = True
    states["mirror_aligned"] = True
    result = trace_light_network(network, states)
    assert result["segments"]
    assert result["receivers"][0]["active"] is False
    states["archive_ready"] = True
    result = trace_light_network(network, states)
    assert result["receivers"][0]["active"] is True


def test_ep5_campaign_import_builds_reusable_level_12_and_15_machines() -> None:
    from orca_game.custom_puzzle import CustomLevelPuzzle

    for number, expected_ids in (
        (12, {"tide-deflector", "spore-pillar-a", "spore-pillar-b", "spore-pillar-c"}),
        (15, {"low-beacon", "vault-beacon", "crown-beacon", "prism-wheel"}),
    ):
        document = from_campaign_level(create_campaign_level(number))
        puzzle = CustomLevelPuzzle(
            document["objective"], devices=document["puzzle_devices"],
            sonar_range=document["sonar_range"],
            light_network=document.get("light_network"),
        )
        machine_ids = {
            machine["device_id"] for machine in puzzle.campaign_state_machines.definitions
            if machine.get("mode") == "cycle"
        } | {
            step["device_id"] for machine in puzzle.campaign_state_machines.definitions
            if machine.get("mode") == "ordered"
            for step in machine.get("steps", ())
        }
        assert expected_ids <= machine_ids
        assert puzzle.campaign_state_machines.definitions


def test_ep5_level_twelve_deflector_and_root_pillars_use_data_driven_effects() -> None:
    document = from_campaign_level(create_campaign_level(12))
    puzzle = CustomLevelPuzzle(
        document["objective"], devices=document["puzzle_devices"],
        sonar_range=document["sonar_range"],
        light_network=document.get("light_network"),
    )
    assert puzzle.states["tide-receiver"] is False
    assert puzzle.beam_segments == ()

    assert puzzle._interact_campaign_mechanic("tide-valve", "Tide valve") is True
    assert puzzle.states["tide-receiver"] is False
    assert len(puzzle.beam_segments) == 1
    assert puzzle._interact_campaign_mechanic("tide-deflector", "Tide deflector") is True
    assert puzzle.states["tide-deflector"] == 1
    assert puzzle.states["tide-receiver"] is True
    assert len(puzzle.beam_segments) == 2

    assert puzzle._interact_campaign_mechanic("spore-pillar-b", "Second pillar") is True
    assert puzzle.states["spore-pillar-a"] is False
    assert puzzle.states["spore-pillar-b"] is False
    assert puzzle._interact_campaign_mechanic("spore-pillar-a", "First pillar") is True
    assert puzzle.states["spore-pillar-a"] is True
    assert puzzle._interact_campaign_mechanic("spore-pillar-b", "Second pillar") is True
    assert puzzle.states["spore-pillar-b"] is True
    assert puzzle._interact_campaign_mechanic("spore-pillar-c", "Third pillar") is True
    assert puzzle.campaign_sequence_index == 3


def test_ep5_legacy_campaign_runtime_keeps_level_twelve_optics_and_sequences() -> None:
    puzzle = CustomLevelPuzzle({
        "type": "reach_exit",
        "campaign_runtime": {
            "kind": "kelp_cathedral_sequence",
            "sequence": ["spore-pillar-a", "spore-pillar-b", "spore-pillar-c"],
            "first_step_requires": {"id": "tide-receiver", "state": True},
            "deflector_device": "tide-deflector",
            "deflector_orientation": 1,
            "deflector_cycle": 4,
            "base_light_segments": [{"from": [0, 0], "to": [10, 0], "source": "tide lantern"}],
            "aligned_light_segments": [{"from": [10, 0], "to": [20, 0], "source": "tide deflector"}],
        },
    }, devices=[
        {"id": "tide-valve", "x": 1, "y": 1, "initial_state": False},
        {"id": "tide-deflector", "x": 2, "y": 1, "initial_state": 0},
        {"id": "tide-receiver", "x": 3, "y": 1, "initial_state": False},
        {"id": "spore-pillar-a", "x": 4, "y": 1, "initial_state": False},
        {"id": "spore-pillar-b", "x": 5, "y": 1, "initial_state": False},
        {"id": "spore-pillar-c", "x": 6, "y": 1, "initial_state": False},
    ])
    assert puzzle.campaign_state_machines.definitions
    assert puzzle.beam_segments == ()
    puzzle._interact_campaign_mechanic("tide-valve", "Tide valve")
    puzzle._interact_campaign_mechanic("tide-deflector", "Tide deflector")
    assert puzzle.states["tide-receiver"] is True
    assert len(puzzle.beam_segments) == 2



def test_tide_memory_pools_exchange_water_through_shared_sluice() -> None:
    document = sample_level()
    document["puzzle_devices"] = [
        {"id": "tide-memory-sluice", "label": "Tide-memory sluice",
         "x": 400, "y": 250, "initial_state": False},
        {"id": "tide-memory-bell", "label": "Tide-memory bell",
         "x": 500, "y": 250, "initial_state": False},
    ]
    document["pressure_profile"] = {"water_volumes": [
        {
            "id": "west-pool", "x": 200, "y": 200, "w": 300, "h": 180,
            "surface_y": 380, "target_y": 218, "closed_target_y": 380,
            "device_id": "tide-memory-sluice", "hold_device_id": "tide-memory-bell", "transition_speed": 72,
            "buoyancy": 0.42, "drag": 0.18,
        },
        {
            "id": "east-pool", "x": 900, "y": 200, "w": 300, "h": 180,
            "surface_y": 218, "target_y": 380, "closed_target_y": 218,
            "device_id": "tide-memory-sluice", "hold_device_id": "tide-memory-bell", "transition_speed": 72,
            "buoyancy": 0.42, "drag": 0.18,
        },
    ]}
    restored = loads_level(dumps_level(document))
    game = Game(custom_level=to_campaign_level(restored))
    west, east = game.custom_water_volumes

    assert west["surface_y"] == 380
    assert east["surface_y"] == 218
    game.puzzle.states["tide-memory-sluice"] = True
    game._apply_custom_water_volumes(1.0)

    assert west["surface_y"] == pytest.approx(372.8)
    assert east["surface_y"] == pytest.approx(225.2)
    assert game.custom_water_volumes[0]["device_id"] == game.custom_water_volumes[1]["device_id"]
    assert game.custom_water_volumes[0]["hold_device_id"] == "tide-memory-bell"
    game.puzzle.states["tide-memory-bell"] = True
    held_surface = west["surface_y"]
    game._apply_custom_water_volumes(1.0)
    assert west["surface_y"] == held_surface
    game.puzzle.states["tide-memory-bell"] = False
    game.puzzle.states["tide-memory-sluice"] = False
    for _ in range(24):
        game._apply_custom_water_volumes(0.1)
    assert west["surface_y"] == pytest.approx(380.0)
    assert east["surface_y"] == pytest.approx(218.0)


def test_editor_tide_pool_tool_creates_coupled_sluice_pools(make_editor) -> None:
    from orca_game.editor.app import PALETTE, new_document
    from orca_game.editor import geometry

    editor = make_editor()
    editor.doc = new_document()
    try:
        assert ("Tide-memory pool", "tide_pool") in PALETTE
        editor.tool = "tide_pool"
        editor.place_rectangle((200, 200), (500, 380))
        editor.place_rectangle((900, 200), (1200, 380))

        pools = editor.doc["pressure_profile"]["water_volumes"]
        assert len(pools) == 2
        assert pools[0]["device_id"] == pools[1]["device_id"] == "tide-memory-sluice"
        assert pools[0]["hold_device_id"] == pools[1]["hold_device_id"] == "tide-memory-bell"
        assert {item["id"] for item in editor.doc["puzzle_devices"]} >= {"tide-memory-sluice", "tide-memory-bell"}
        assert pools[0]["target_y"] < pools[0]["closed_target_y"]
        assert pools[1]["target_y"] > pools[1]["closed_target_y"]
        assert geometry.hit_test(editor.doc, (300, 260)) == ("water_volumes", 0)
        assert geometry.hit_test(editor.doc, (1000, 260)) == ("water_volumes", 1)
        editor.draw()
        saved = loads_level(dumps_level(editor.doc))
        assert saved == editor.doc
        assert to_campaign_level(editor.doc).pressure_profile["water_volumes"] == pools
    finally:
        editor.running = False



def test_tide_memory_pool_validation_rejects_bad_waterlines_and_missing_controls() -> None:
    document = sample_level()
    document["puzzle_devices"] = [{
        "id": "tide-memory-sluice", "label": "Sluice", "x": 400, "y": 180,
        "initial_state": False,
    }]
    document["pressure_profile"] = {"water_volumes": [{
        "id": "broken-pool", "x": 200, "y": 200, "w": 300, "h": 180,
        "surface_y": 500, "target_y": 220, "closed_target_y": 380,
        "device_id": "tide-memory-sluice", "hold_device_id": "missing-bell",
        "transition_speed": 72, "buoyancy": 0.42, "drag": 0.18,
    }]}
    errors = [issue.message for issue in validate_level(document) if issue.severity == "error"]
    assert any("surface_y must remain inside the pool bounds" in message for message in errors)
    assert any("references missing tide-bell device" in message for message in errors)



def test_custom_contact_call_rallies_companion_and_expires_visual_wave() -> None:
    puzzle = CustomLevelPuzzle({
        "type": "reach_exit",
        "companion": {
            "enabled": True,
            "start": {"x": 420.0, "y": 260.0},
        },
    })
    player = Player(x=380.0, y=240.0)
    partner = Player(x=460.0, y=240.0)

    assert puzzle.emit_call(player, "contact", actor_index=0)
    assert puzzle.companion_mode == "follow"
    assert puzzle.companion_owner is player
    assert puzzle.call_waves[0][2] == "contact"

    puzzle.record_contact_response(partner, actor_index=1)
    assert puzzle.call_waves[-1][2] == "contact-response"
    assert puzzle.emit_call(partner, "pulse", actor_index=1)

    # Cooldowns are shared across call kinds for each diver.
    assert puzzle.emit_call(player, "whistle", actor_index=0) is False
    puzzle.update(0.72)
    assert puzzle.call_cooldowns == {}
    assert puzzle.call_waves == []
    assert puzzle.emit_call(player, "contact", actor_index=0)

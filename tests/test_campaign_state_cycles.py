from __future__ import annotations

import os
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from orca_game.custom_level import from_campaign_level, validate_level
from orca_game.custom_puzzle import CustomLevelPuzzle
from orca_game.campaign_state_machines import DeviceStateMachines
from orca_game.game import Game
from orca_game.world import create_campaign_level


def _actor_at(x: float, y: float):
    return type("Actor", (), {
        "x": x - 20.0, "y": y - 15.0, "width": 40.0, "height": 30.0,
        "center_x": x, "center_y": y,
    })()



def test_unknown_cycle_value_restarts_at_first_authored_state() -> None:
    states = {"deflector": 99}
    machines = DeviceStateMachines([{
        "id": "deflector-cycle",
        "mode": "cycle",
        "device_id": "deflector",
        "states": [0, 1, 2, 3],
        "target_state": 2,
    }])

    handled, hint = machines.interact("deflector", states)

    assert handled
    assert states["deflector"] == 0
    assert hint == "deflector state 0; target 2."


def test_campaign_light_mirrors_export_their_authored_orientation_count() -> None:
    for level_number, expected in (
        (4, {"forecourt-mirror": 4, "gallery-mirror": 4, "court-mirror": 4}),
        (19, {"fjord-gate": 4}),
    ):
        document = from_campaign_level(create_campaign_level(level_number))
        cycles = {
            device["id"]: device.get("state_cycle")
            for device in document["puzzle_devices"]
        }
        for device_id, count in expected.items():
            assert cycles[device_id] == count
        assert not [issue for issue in validate_level(document) if issue.severity == "error"]


def test_campaign_fjord_gravity_anchor_exports_three_orientations() -> None:
    document = from_campaign_level(create_campaign_level(19))
    device = next(
        item for item in document["puzzle_devices"]
        if item["id"] == "fjord-gravity-anchor"
    )
    assert device["state_cycle"] == 3


def test_custom_mirror_interaction_wraps_at_authored_orientation_count() -> None:
    document = from_campaign_level(create_campaign_level(19))
    puzzle = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        light_network=document.get("light_network"),
    )
    mirror = next(item for item in puzzle.devices if item.id == "fjord-gate")
    actor = _actor_at(mirror.x, mirror.y)

    observed = []
    for _ in range(mirror.state_cycle):
        puzzle.nearest(actor)
        puzzle.interact(actor)
        observed.append(puzzle.states[mirror.id])

    assert observed == [1, 2, 3, 0]
    puzzle.update_light_network()
    assert puzzle.states["fjord-gate"] == 0


def test_custom_gravity_controller_wraps_neutral_attract_repel() -> None:
    document = from_campaign_level(create_campaign_level(19))
    puzzle = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        light_network=document.get("light_network"),
    )
    anchor = next(item for item in puzzle.devices if item.id == "fjord-gravity-anchor")
    actor = _actor_at(anchor.x, anchor.y)

    observed = []
    for _ in range(anchor.state_cycle):
        puzzle.nearest(actor)
        puzzle.interact(actor)
        observed.append(puzzle.states[anchor.id])

    assert observed == [1, 2, 0]


def _campaign_puzzle(level_number: int):
    document = from_campaign_level(create_campaign_level(level_number))
    puzzle = CustomLevelPuzzle(
        document["objective"],
        devices=document["puzzle_devices"],
        light_network=document.get("light_network"),
    )
    return document, puzzle


def _interact_device(puzzle: CustomLevelPuzzle, device_id: str) -> str:
    device = next(item for item in puzzle.devices if item.id == device_id)
    actor = _actor_at(device.x, device.y)
    puzzle.nearest(actor)
    return puzzle.interact(actor)


def test_level_eleven_custom_runtime_preserves_spore_bell_order_and_fan_gate() -> None:
    document, puzzle = _campaign_puzzle(11)
    sequence = next(
        item for item in document["objective"]["campaign_runtime"]["ordered_sequences"]
        if item["id"] == "spore-bells"
    )
    assert sequence["steps"] == [
        "amber-spore-bell", "teal-spore-bell", "violet-spore-bell"
    ]

    blocked_fan = _interact_device(puzzle, "crosswind-fan")
    assert "teal spore bell" in blocked_fan
    assert puzzle.states["crosswind-fan"] == 0

    blocked = _interact_device(puzzle, "violet-spore-bell")
    assert "Align the crosswind fan" in blocked
    assert puzzle.campaign_sequence_index == 0

    wrong = _interact_device(puzzle, "teal-spore-bell")
    assert "harmony breaks" in wrong
    assert puzzle.campaign_sequence_index == 0
    assert not puzzle.states["amber-spore-bell"]
    assert not puzzle.states["teal-spore-bell"]

    _interact_device(puzzle, "amber-spore-bell")
    _interact_device(puzzle, "teal-spore-bell")
    assert puzzle.campaign_sequence_index == 2

    _interact_device(puzzle, "crosswind-fan")
    assert puzzle.states["crosswind-fan"] == 1
    _interact_device(puzzle, "violet-spore-bell")
    assert puzzle.campaign_sequence_index == 3
    assert puzzle.states["violet-spore-bell"] is True

    _interact_device(puzzle, "mooncap-frond")
    assert puzzle.states["mooncap-frond"] is True


def test_level_twelve_custom_runtime_gates_root_sequence_on_live_light_receiver() -> None:
    document, puzzle = _campaign_puzzle(12)
    sequence = next(
        item for item in document["objective"]["campaign_runtime"]["ordered_sequences"]
        if item["id"] == "root-pillars"
    )
    assert sequence["steps"] == [
        "spore-pillar-a", "spore-pillar-b", "spore-pillar-c"
    ]
    assert sequence["requires_device_id"] == "tide-receiver"
    assert sequence["requires_state"] is True
    root_machine = next(
        item for item in puzzle.campaign_state_machines.definitions
        if item.get("id") == "root-pillars"
    )
    assert root_machine["requires"] == [{"id": "tide-receiver", "state": True}]

    blocked = _interact_device(puzzle, "spore-pillar-a")
    assert "Focus the tide deflector" in blocked
    assert puzzle.campaign_sequence_index == 0

    blocked_deflector = _interact_device(puzzle, "tide-deflector")
    assert "Open the tide valve" in blocked_deflector
    assert puzzle.states["tide-deflector"] == 0

    blocked_stone = _interact_device(puzzle, "root-seed-stone")
    assert "Restore all three root pillars" in blocked_stone
    assert puzzle.states["root-seed-stone"] == 0

    _interact_device(puzzle, "tide-valve")
    assert puzzle.states["tide-valve"] is True
    assert len(puzzle.beam_segments) == 1
    _interact_device(puzzle, "tide-deflector")
    assert puzzle.states["tide-receiver"] is True
    assert len(puzzle.beam_segments) == 2

    wrong = _interact_device(puzzle, "spore-pillar-b")
    assert "harmony breaks" in wrong
    assert puzzle.campaign_sequence_index == 0

    for device_id in ("spore-pillar-a", "spore-pillar-b", "spore-pillar-c"):
        _interact_device(puzzle, device_id)
    assert puzzle.campaign_sequence_index == 3
    _interact_device(puzzle, "root-seed-stone")
    assert puzzle.states["root-seed-stone"] == 1
    assert puzzle.states["root-cradle"] is True


def test_level_twelve_typed_runtime_keeps_gate_without_schema_marker() -> None:
    document, _ = _campaign_puzzle(12)
    runtime = dict(document["objective"]["campaign_runtime"])
    runtime.pop("schema_version", None)
    objective = dict(document["objective"])
    objective["campaign_runtime"] = runtime

    puzzle = CustomLevelPuzzle(
        objective,
        devices=document["puzzle_devices"],
        light_network=document.get("light_network"),
    )
    root_machine = next(
        item for item in puzzle.campaign_state_machines.definitions
        if item.get("id") == "root-pillars"
    )
    assert root_machine["requires"] == [{"id": "tide-receiver", "state": True}]


def test_custom_device_state_cycle_validation_rejects_invalid_ranges() -> None:
    document = from_campaign_level(create_campaign_level(19))
    mirror = next(
        item for item in document["puzzle_devices"]
        if item["id"] == "fjord-gate"
    )
    mirror["state_cycle"] = 1
    issues = validate_level(document)
    assert any(
        issue.severity == "error" and "state_cycle" in issue.message
        for issue in issues
    )

def test_hadal_campaign_baffles_and_relief_wheel_export_finite_cycles() -> None:
    expected_cycles = {
        16: {"north-deflector": 4, "transit-relief-wheel": 4},
        17: {"west-basalt-baffle": 4, "east-basalt-baffle": 4},
    }
    for level_number, expected in expected_cycles.items():
        document, puzzle = _campaign_puzzle(level_number)
        if level_number == 17:
            # The western baffle is locked until sonar reveals the smoker receiver.
            puzzle.states["hidden-smoker-receiver"] = True
        exported = {
            device["id"]: device.get("state_cycle")
            for device in document["puzzle_devices"]
        }
        for device_id, cycle in expected.items():
            assert exported[device_id] == cycle
            if level_number == 17 and device_id == "east-basalt-baffle":
                # The eastern baffle is gated by seating the pressure-driven
                # basalt core in its cradle.
                puzzle.states["smoker-cradle"] = True
            device = next(item for item in puzzle.devices if item.id == device_id)
            actor = _actor_at(device.x, device.y)
            observed = []
            for _ in range(cycle):
                puzzle.nearest(actor)
                puzzle.interact(actor)
                observed.append(puzzle.states[device_id])
            expected_states = (
                [1, 2, 3, 0] if level_number == 16 else
                [1, 2, 2, 2] if device_id == "west-basalt-baffle" else
                [1, 2, 3, 3]
            )
            assert observed == expected_states


def test_level_seventeen_smoker_result_props_are_not_direct_interactions() -> None:
    document, puzzle = _campaign_puzzle(17)
    for device_id in ("smoker-cradle", "smoker-thermal-relay"):
        exported = next(
            item for item in document["puzzle_devices"]
            if item["id"] == device_id
        )
        runtime = next(item for item in puzzle.devices if item.id == device_id)
        assert exported["interaction_enabled"] is False
        assert runtime.interaction_enabled is False
        actor = _actor_at(runtime.x, runtime.y)
        puzzle.nearest(actor)
        assert puzzle.nearest(actor) is None



def test_level_seventeen_custom_smoker_applies_authored_currents_and_pressure_burst() -> None:
    document, puzzle = _campaign_puzzle(17)
    assert document["objective"]["campaign_runtime"]["kind"] == "smoker_fields"

    west_actor = _actor_at(1500.0, 335.0)
    west_actor.vx = west_actor.vy = 0.0
    puzzle.states["hidden-smoker-receiver"] = True
    puzzle.states["west-basalt-baffle"] = 2
    puzzle.update_environment((west_actor,), 0.05)
    assert west_actor.vx > 0.0

    valve_actor = _actor_at(2180.0, 345.0)
    valve_actor.vx = valve_actor.vy = 0.0
    _interact_device(puzzle, "smoker-burst-valve")
    for _ in range(4):
        puzzle.update_environment((valve_actor,), 0.1)
    assert valve_actor.vx > 0.0
    assert puzzle.smoker_pressure_pulse > 0.0


class _RecordingPressureNetwork:
    def __init__(self) -> None:
        self.emitter = SimpleNamespace(cooldown=1.4)
        self.fire_count = 0

    def fire(self, actors) -> None:
        self.fire_count += 1


def test_custom_pressure_emitter_waits_for_warning_and_fires_once_per_activation() -> None:
    game = Game.__new__(Game)
    network = _RecordingPressureNetwork()
    game.player = _actor_at(3000.0, 340.0)
    game.partner = None
    game.puzzle = SimpleNamespace(states={"pressure-coil": False})
    game.custom_pressure_fields = ()
    game.custom_pressure_networks = [("pressure-coil", network, 0.0)]
    game.custom_pressure_network_active = {}
    game.custom_pressure_network_warnings = {}

    Game._apply_custom_pressure_fields(game, 0.1)
    assert network.fire_count == 0

    game.puzzle.states["pressure-coil"] = True
    Game._apply_custom_pressure_fields(game, 0.2)
    assert network.fire_count == 0
    assert game.custom_pressure_network_warnings["pressure-coil"] > 0.0

    Game._apply_custom_pressure_fields(game, 0.2)
    assert network.fire_count == 1
    assert "pressure-coil" not in game.custom_pressure_network_warnings

    Game._apply_custom_pressure_fields(game, 2.0)
    assert network.fire_count == 1


def test_custom_pressure_emitter_cancels_pending_burst_when_coil_closes() -> None:
    game = Game.__new__(Game)
    network = _RecordingPressureNetwork()
    game.player = _actor_at(3000.0, 340.0)
    game.partner = None
    game.puzzle = SimpleNamespace(states={"pressure-coil": True})
    game.custom_pressure_fields = ()
    game.custom_pressure_networks = [("pressure-coil", network, 0.0)]
    game.custom_pressure_network_active = {}
    game.custom_pressure_network_warnings = {}

    Game._apply_custom_pressure_fields(game, 0.1)
    assert game.custom_pressure_network_warnings["pressure-coil"] > 0.0

    game.puzzle.states["pressure-coil"] = False
    Game._apply_custom_pressure_fields(game, 0.1)
    assert "pressure-coil" not in game.custom_pressure_network_warnings
    assert network.fire_count == 0


def test_level_eighteen_exports_authored_intake_basin_water_profile() -> None:
    document, _ = _campaign_puzzle(18)
    water = document["pressure_profile"]["water_volumes"]
    assert len(water) == 1
    basin = water[0]
    assert basin["id"] == "engine-intake-water"
    assert (basin["x"], basin["y"], basin["w"], basin["h"]) == (
        2200.0, 250.0, 850.0, 220.0
    )
    assert basin["surface_y"] == 440.0
    assert basin["target_y"] == 315.0
    assert basin["closed_target_y"] == 440.0
    assert basin["device_id"] == "pressure-coil"


def test_custom_level_eighteen_basin_tracks_coil_and_applies_buoyancy_drag() -> None:
    game = Game.__new__(Game)
    actor = _actor_at(2300.0, 425.0)
    actor.vx = 100.0
    actor.vy = 0.0
    game.player = actor
    game.partner = None
    game.puzzle = SimpleNamespace(states={"pressure-coil": True})
    game.custom_water_volumes = [{
        "id": "engine-intake-water", "x": 2200.0, "y": 250.0,
        "w": 850.0, "h": 220.0, "surface_y": 440.0,
        "target_y": 315.0, "closed_target_y": 440.0,
        "device_id": "pressure-coil", "transition_speed": 110.0,
        "buoyancy": 165.0, "drag": 1.9,
    }]

    Game._apply_custom_water_volumes(game, 0.1)
    assert game.custom_water_volumes[0]["surface_y"] == 429.0
    assert actor.vy < 0.0
    assert 0.0 < actor.vx < 100.0

    game.puzzle.states["pressure-coil"] = False
    Game._apply_custom_water_volumes(game, 0.1)
    assert game.custom_water_volumes[0]["surface_y"] > 429.0

from __future__ import annotations

import pytest

from orca_game.game import Game
from orca_game.models import Player
from orca_game.puzzle import LevelFourPuzzle
from orca_game.world import create_campaign_level


def _interact_at(puzzle: LevelFourPuzzle, device_id: str, times: int = 1) -> str:
    device = next(device for device in puzzle.devices if device.id == device_id)
    player = Player(x=device.x - 33, y=device.y - 21)
    message = ""
    for _ in range(times):
        message = puzzle.interact(player)
        puzzle.update(0.0)
    return message


def _settle_relic(puzzle: LevelFourPuzzle, frames: int = 600) -> None:
    """Let the coil draw the relic in while the swimmer stays out of reach."""
    far = Player(x=10.0, y=10.0)
    for _ in range(frames):
        puzzle.update(1 / 60, far)


def _push_shield(puzzle: LevelFourPuzzle, frames: int = 300) -> None:
    pusher = Player()
    for _ in range(frames):
        pusher.x = puzzle.shield_x - 32 - pusher.width + 10
        pusher.y = puzzle.shield_y - pusher.height / 2
        pusher.vx = 180.0
        puzzle.update(1 / 60, pusher)


def _beam(puzzle: LevelFourPuzzle, source_id: str) -> dict[str, object]:
    return next(segment for segment in puzzle.beam_segments if segment["source"] == source_id)


def test_level_four_required_states_preserve_boolean_and_integer_types():
    from orca_game.puzzle import SUNKEN_RUINS_REQUIRED

    puzzle = LevelFourPuzzle()
    for device_id, expected in SUNKEN_RUINS_REQUIRED:
        puzzle.states[device_id] = expected

    assert puzzle.completed is True
    assert puzzle.progress == (9, 9)

    puzzle.states["forecourt-magnet"] = True
    assert puzzle.completed is False
    assert puzzle.progress == (8, 9)

    puzzle.states["forecourt-magnet"] = 1
    puzzle.states["forecourt-mirror"] = True
    assert puzzle.completed is False
    assert puzzle.progress == (8, 9)


def test_level_four_numeric_device_states_do_not_alias_boolean_states():
    puzzle = LevelFourPuzzle()
    puzzle.states["forecourt-magnet"] = True

    # A bool is not one of the coil's integer polarity states.
    device = next(device for device in puzzle.devices if device.id == "forecourt-magnet")
    player = Player(x=device.x - 33, y=device.y - 21)
    assert puzzle.nearest(player) is None

    # An integer 1 is not an active boolean cradle.
    puzzle.states["forecourt-magnet"] = 1
    puzzle.states["forecourt-magnetic-cradle"] = 1
    _interact_at(puzzle, "forecourt-mirror")
    assert puzzle.states["forecourt-mirror"] == 0
    assert "seat the iron relic" in puzzle.last_hint


def test_sunken_ruins_level_four_matches_authored_static_layout():
    level = create_campaign_level(4)

    assert level.id == "level-04"
    assert level.name == "Sunken Ruins — Dive 1"
    assert level.world_id == "sunken-ruins"
    assert level.width == 4_800
    assert len(level.platforms) == 4
    assert len(level.hazards) == 3
    assert len(level.decorations) == 17
    assert len(level.enemy_spawn_points) == 4

    assert level.platforms[0].id == "ruin-forecourt"
    assert [platform.id for platform in level.platforms] == [
        "ruin-forecourt", "broken-causeway", "temple-court", "vault-floor",
    ]
    assert (level.hazards[0].id, level.hazards[0].x) == ("floor-spikes", 650)
    assert (level.enemy_spawn_points[2].x, level.enemy_spawn_points[2].y) == (2550, 280)


def test_sunken_ruins_level_four_pickup_checkpoint_and_badge_coordinates():
    level = create_campaign_level(4)
    items = {item.id: item for item in level.collectibles}

    assert len(items) == 7
    assert (items["sea-berry-4-1"].x, items["sea-berry-4-1"].y) == (540, 442)
    assert (items["checkpoint-4-5"].x, items["checkpoint-4-5"].y) == (2060, 465)
    assert (items["badge-4"].x, items["badge-4"].y) == (2345, 442)
    assert items["golden-krill-4-2"].power_up == "golden-krill"


def test_game_can_start_sunken_ruins_with_five_authored_enemy_spawns():
    game = Game(level_number=4)

    assert game.world.number == 4
    assert isinstance(game.puzzle, LevelFourPuzzle)
    assert len(game.walkers.living()) == 5
    assert game.bosses.boss is None


def test_forecourt_mirror_is_locked_until_the_relic_is_seated():
    puzzle = LevelFourPuzzle()

    _interact_at(puzzle, "forecourt-mirror")

    assert puzzle.states["forecourt-mirror"] == 0
    assert "seat the iron relic" in puzzle.last_hint


def test_three_guardian_mirror_paths_activate_all_required_receivers():
    puzzle = LevelFourPuzzle()

    _interact_at(puzzle, "forecourt-magnet")
    assert puzzle.states["forecourt-magnet"] == 1

    _settle_relic(puzzle)
    assert puzzle.states["forecourt-iron-relic"] == 1
    assert puzzle.states["forecourt-magnetic-cradle"] is True
    assert next(item for item in puzzle.devices if item.id == "forecourt-iron-relic").x == pytest.approx(1650, abs=20.0)

    _interact_at(puzzle, "forecourt-mirror", 1)
    _interact_at(puzzle, "gallery-mirror", 3)
    _interact_at(puzzle, "court-mirror", 2)
    puzzle.update(1 / 60)

    assert puzzle.states["forecourt-prism"] is True
    assert puzzle.states["gallery-prism"] is True
    assert puzzle.states["guardian-prism"] is True
    assert puzzle.progress == (9, 9)
    assert puzzle.completed


def test_mirror_orientation_really_redirects_the_forecourt_beam():
    puzzle = LevelFourPuzzle()
    before = _beam(puzzle, "forecourt-lantern")
    assert before["hit_type"] == "mirror"
    assert before["hit_id"] == "forecourt-mirror"

    _interact_at(puzzle, "forecourt-magnet")
    _settle_relic(puzzle)
    _interact_at(puzzle, "forecourt-mirror")
    puzzle.update(0.0)

    after = _beam(puzzle, "forecourt-lantern")
    assert after["hit_type"] == "mirror"
    reflected = next(
        segment for segment in puzzle.beam_segments
        if segment["source"] == "forecourt-lantern" and segment["from"] != before["from"]
    )
    assert reflected["hit_type"] == "receiver"
    assert reflected["hit_id"] == "forecourt-prism"


def test_optional_shield_moves_off_the_harmful_statue_eye_beam():
    puzzle = LevelFourPuzzle()

    initial = _beam(puzzle, "statue-eye-beam")
    assert initial["hit_type"] == "obstacle"
    assert initial["hit_id"] == "sentinel-shield"
    assert initial["to"][1] == pytest.approx(320.0)

    _push_shield(puzzle)
    exposed = _beam(puzzle, "statue-eye-beam")

    assert exposed["hit_type"] == "range"
    assert exposed["to"][1] > 500
    assert next(item for item in puzzle.devices if item.id == "sentinel-shield").x == pytest.approx(3200, abs=15.0)


def test_game_applies_damage_when_player_crosses_the_authored_harmful_beam():
    game = Game(level_number=4)
    game.player.x = 2990
    game.player.y = 250
    game.player.invulnerability_seconds = 0.0

    game._apply_light_hazards()

    assert game.lives == 2
    assert "statue-eye-beam" in game.status_message


def test_sentinel_lamp_can_be_aimed_into_its_optional_sensor():
    puzzle = LevelFourPuzzle()

    _interact_at(puzzle, "sentinel-deflector")
    puzzle.update(0.0)

    assert puzzle.states["sentinel-deflector"] == 1
    assert puzzle.states["sentinel-sensor"] is True


def test_sunken_ruins_level_five_is_available_after_static_layout_port():
    level = create_campaign_level(5)

    assert level.id == "level-05"
    assert level.world_id == "sunken-ruins"
    assert level.name == "Sunken Ruins — Dive 2"


def test_relic_is_drawn_continuously_and_only_while_the_coil_is_on():
    puzzle = LevelFourPuzzle()
    _settle_relic(puzzle, 120)
    assert puzzle.relic_x == 2050, "an unpowered coil exerts no force"
    puzzle.states["forecourt-magnet"] = 1
    xs = []
    far = Player(x=10.0, y=10.0)
    for _ in range(30):
        puzzle.update(1 / 60, far)
        xs.append(puzzle.relic_x)
    assert 1650 < xs[-1] < 2050 and puzzle.states["forecourt-iron-relic"] == -1
    assert all(b <= a for a, b in zip(xs, xs[1:]))


def test_swimmer_pushes_relic_and_object_positions_survive_resume():
    from orca_game.resume_data import restore_game, snapshot_game

    game = Game(level_number=4)
    game.puzzle.object_positions["sentinel-shield"]["x"] = 3100.0
    other = Game(level_number=4)
    restore_game(other, snapshot_game(game))
    other.puzzle.update(0.0)
    assert other.puzzle.shield_x == 3100.0
    pusher = Player(x=2050 - 26 - 66 + 10, y=420 - 24)
    pusher.vx = -180.0
    other.puzzle.update(1 / 60, pusher)
    assert other.puzzle.relic_x < 2050

def test_level_four_uses_shared_bounded_light_network(monkeypatch):
    import orca_game.puzzle as puzzle_module

    original = puzzle_module.trace_light_network
    calls = []

    def recording_tracer(network, states, obstacles=()):
        result = original(network, states, obstacles)
        calls.append((network, obstacles, result))
        return result

    monkeypatch.setattr(puzzle_module, "trace_light_network", recording_tracer)
    puzzle = LevelFourPuzzle()

    assert len(calls) == 1
    network, obstacles, result = calls[0]
    assert network["maxBounces"] == puzzle.max_bounces == 2
    assert network["maxSegments"] <= 128
    assert {source["id"] for source in network["sources"]} == {
        "forecourt-lantern", "gallery-lantern", "court-lantern",
        "statue-eye-beam", "sentinel-lamp",
    }
    assert {mirror["deviceId"] for mirror in network["mirrors"]} == set(puzzle._MIRRORS)
    assert {receiver["id"] for receiver in network["receivers"]} == set(puzzle._RECEIVERS)
    assert obstacles == ({
        "id": "sentinel-shield",
        "x": puzzle.shield_x,
        "y": puzzle.shield_y,
        "w": 64.0,
        "h": 48.0,
    },)
    assert puzzle.beam_segments == result["segments"]
    assert all("sourceId" in segment and "intensity" in segment for segment in puzzle.beam_segments)

def test_forecourt_magnet_cycles_off_attract_repel_and_back_off():
    puzzle = LevelFourPuzzle()

    messages = [
        _interact_at(puzzle, "forecourt-magnet"),
        _interact_at(puzzle, "forecourt-magnet"),
        _interact_at(puzzle, "forecourt-magnet"),
        _interact_at(puzzle, "forecourt-magnet"),
    ]

    assert puzzle.states["forecourt-magnet"] == 1
    assert messages == [
        "The forecourt magnetic coil is attracting the iron relic.",
        "The forecourt magnetic coil is repelling the iron relic.",
        "The forecourt magnetic coil is off.",
        "The forecourt magnetic coil is attracting the iron relic.",
    ]


def test_forecourt_magnet_polarity_attracts_repels_and_off_is_inert():
    puzzle = LevelFourPuzzle()
    far = Player(x=10.0, y=10.0)
    position = puzzle.object_positions["forecourt-iron-relic"]

    position.update({"x": 1800.0, "y": 420.0})
    puzzle.states["forecourt-magnet"] = 2
    puzzle.update(0.05, far)
    repelled_x = puzzle.relic_x
    assert repelled_x > 1800.0

    puzzle.states["forecourt-magnet"] = 0
    puzzle.update(0.05, far)
    assert puzzle.relic_x == pytest.approx(repelled_x)

    puzzle.states["forecourt-magnet"] = 1
    puzzle.update(0.05, far)
    assert puzzle.relic_x < repelled_x

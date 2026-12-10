import pytest

from orca_game.level_seven import LevelSevenPuzzle
from orca_game.models import Player
from orca_game.world import create_campaign_level


def player_at(center_x: float, center_y: float) -> Player:
    return Player(x=center_x - 33, y=center_y - 21.5)


def test_level_seven_authored_trench_layout_and_campaign_identity():
    level = create_campaign_level(7)

    assert level.id == "level-07"
    assert level.name == "Deep Sea Trench — Echo Caverns"
    assert level.world_id == "deep-sea-trench"
    assert len(level.platforms) == 13
    assert len(level.hazards) == 3
    assert len(level.enemy_spawn_points) == 4
    assert level.boss_id is None
    assert {item.id for item in level.collectibles} >= {
        "sea-berry-7-1", "golden-krill-7-2", "bubble-shell-7-3",
        "life-7-4", "checkpoint-7-5", "badge-7",
    }


def test_three_beacon_objective_uses_sonar_reveal_and_crystal_relay():
    puzzle = LevelSevenPuzzle()

    mouth = player_at(760, 340)
    assert puzzle.sonar(mouth) == ("mouth-beacon",)
    assert "mouth-beacon" in puzzle.revealed
    assert "activated" in puzzle.interact(mouth).lower()

    crystal = player_at(1700, 445)
    assert "crystal" in puzzle.interact(crystal).lower()
    assert puzzle.states["resonant-crystal"] == 1
    assert puzzle.states["gallery-beacon"] is True

    vault = player_at(3820, 330)
    assert puzzle.sonar(vault) == ("vault-beacon",)
    puzzle.interact(vault)
    assert puzzle.completed
    assert puzzle.progress == (4, 4)


def test_memory_cache_is_locked_from_normal_sonar_and_not_required():
    puzzle = LevelSevenPuzzle()
    inside = player_at(2150, 315)

    puzzle.sonar(inside)

    assert "memory-cache" not in puzzle.revealed
    assert puzzle.states["memory-cache"] is False
    assert puzzle.progress == (0, 4)
    assert not puzzle.completed


def test_two_separated_recordings_replay_and_reveal_optional_cache():
    puzzle = LevelSevenPuzzle()

    west = player_at(2150, 315)
    east = player_at(2580, 315)
    puzzle.sonar(west)
    puzzle.sonar(east)

    assert puzzle.recording_count == 2
    assert "memory-cache" not in puzzle.revealed

    console = player_at(2380, 370)
    assert "replaying" in puzzle.interact(console).lower()
    assert puzzle.playback_active
    puzzle.update(0.65)
    assert puzzle.playback_active
    puzzle.update(0.65)
    assert puzzle.playback_active
    puzzle.update(1.25)

    assert not puzzle.playback_active
    assert "memory-cache" in puzzle.revealed
    assert puzzle.cache_reveal_remaining == pytest.approx(9.0)
    assert puzzle.progress == (0, 4)

    cache = player_at(2600, 360)
    assert "cache opened" in puzzle.interact(cache).lower()
    assert puzzle.states["memory-cache"] is True


def test_memory_playback_can_be_cancelled_without_losing_recordings():
    puzzle = LevelSevenPuzzle()
    puzzle.sonar(player_at(2150, 315))
    puzzle.sonar(player_at(2580, 315))
    console = player_at(2380, 370)

    puzzle.interact(console)
    assert puzzle.playback_active
    message = puzzle.interact(console)

    assert "cancelled" in message.lower()
    assert not puzzle.playback_active
    assert puzzle.recording_count == 2


def test_memory_recording_buffer_is_bounded_to_four_pulses():
    puzzle = LevelSevenPuzzle()

    for x in (2100, 2200, 2300, 2400, 2500, 2600):
        puzzle.sonar(player_at(x, 315))

    assert puzzle.recording_count == 4
    # player_at() accepts the intended centre coordinate, not the top-left edge.
    assert puzzle.recordings[0]["origin"][0] == pytest.approx(2300)



def test_game_composes_level_seven_with_the_echo_caverns_puzzle():
    from orca_game.game import Game

    game = Game(level_number=7)

    assert game.world.number == 7
    assert isinstance(game.puzzle, LevelSevenPuzzle)
    assert game.world.boss_id is None

def test_recorded_pulses_preserve_player_identity_and_material_echo_signatures():
    puzzle = LevelSevenPuzzle()
    west = player_at(2150, 315)
    east = player_at(2580, 315)

    puzzle.sonar(west, player_index=0)
    puzzle.sonar(east, player_index=1)

    assert [pulse["player_index"] for pulse in puzzle.recordings] == [0, 1]
    assert all(pulse["range"] == pytest.approx(puzzle.sonar_range) for pulse in puzzle.recordings)
    captured = {
        echo["surface_id"]
        for pulse in puzzle.recordings
        for echo in pulse["echoes"]
    }
    assert {"memory-west-stone", "memory-east-hollow"}.issubset(captured)
    signatures = {
        echo["signature"]
        for pulse in puzzle.recordings
        for echo in pulse["echoes"]
    }
    assert {"sharp", "ring"}.issubset(signatures)
    assert ("pulse", 1.0) in puzzle.audio_events
    assert any(signature == "sharp" for signature, _ in puzzle.audio_events)
    assert any(signature == "ring" for signature, _ in puzzle.audio_events)


def test_replay_reemits_each_recorded_echo_and_retains_originating_player():
    puzzle = LevelSevenPuzzle()
    puzzle.sonar(player_at(2150, 315), player_index=0)
    puzzle.sonar(player_at(2580, 315), player_index=1)
    puzzle.audio_events.clear()

    assert "replaying" in puzzle.interact(player_at(2380, 370)).lower()
    puzzle.update(0.65)

    assert puzzle.playback_wave is not None
    assert puzzle.playback_wave["player_index"] == 0
    assert puzzle.playback_wave["range"] == pytest.approx(puzzle.sonar_range)
    assert puzzle.playback_echoes
    assert any(signature == "pulse" for signature, _ in puzzle.audio_events)
    assert any(signature in ("sharp", "ring") for signature, _ in puzzle.audio_events)

    puzzle.update(0.65)
    assert puzzle.playback_wave["player_index"] == 1


def test_partner_sonar_is_attributed_as_player_two_in_game_runtime():
    from orca_game.game import Game

    game = Game(level_number=7, coop=True)
    game.player.x, game.player.y = 2150 - 33, 315 - 21.5
    game.partner.x, game.partner.y = 2580 - 33, 315 - 21.5
    game.input.press_key("q")
    game.partner_input.press_key("right alt")
    game.update(1 / 60)

    assert game.puzzle.recording_count == 2
    assert [pulse["player_index"] for pulse in game.puzzle.recordings] == [0, 1]



def test_recording_is_blocked_until_the_final_replay_wave_has_faded():
    puzzle = LevelSevenPuzzle()
    puzzle.sonar(player_at(2150, 315))
    puzzle.sonar(player_at(2580, 315))
    console = player_at(2380, 370)

    puzzle.interact(console)
    puzzle.update(0.0)
    puzzle.update(puzzle.replay_interval)

    assert puzzle.recording_count == 2
    assert not puzzle.playback
    assert puzzle.playback_active

    puzzle.sonar(player_at(2380, 315))
    assert puzzle.recording_count == 2

    puzzle.update(1.25)
    assert not puzzle.playback_active
    assert "memory-cache" in puzzle.revealed
    assert puzzle.cache_reveal_remaining == pytest.approx(puzzle.reveal_duration)


def test_large_update_emits_only_one_recorded_pulse_per_update():
    puzzle = LevelSevenPuzzle()
    puzzle.sonar(player_at(2150, 315))
    puzzle.sonar(player_at(2580, 315))
    puzzle.interact(player_at(2380, 370))

    puzzle.update(3.0)
    assert puzzle.playback_index == 1
    assert len(puzzle.playback) == 1
    assert len(puzzle.playback_waves) == 1

    puzzle.update(3.0)
    assert puzzle.playback_index == 2
    assert not puzzle.playback
    assert len(puzzle.playback_waves) == 1
    assert puzzle.playback_wave["player_index"] == 0


def test_level_seven_sonar_rejects_an_unknown_player_slot():
    puzzle = LevelSevenPuzzle()

    with pytest.raises(ValueError, match="player_index"):
        puzzle.sonar(player_at(2150, 315), player_index=2)


def test_replay_does_not_change_beacon_or_cache_device_state():
    puzzle = LevelSevenPuzzle()
    puzzle.sonar(player_at(2150, 315))
    puzzle.sonar(player_at(2580, 315))
    before = dict(puzzle.states)

    puzzle.interact(player_at(2380, 370))
    puzzle.update(0.0)
    puzzle.update(puzzle.replay_interval)
    puzzle.update(1.25)

    assert puzzle.states == before
    assert "memory-cache" in puzzle.revealed
    assert puzzle.states["memory-cache"] is False



def test_resume_validation_rejects_unhashable_echo_surface_ids():
    puzzle = LevelSevenPuzzle()
    puzzle.sonar(player_at(2150, 315))

    echo_snapshot = puzzle.resume_state()
    assert echo_snapshot["recordings"][0]["echoes"]
    echo_snapshot["recordings"][0]["echoes"][0]["surface_id"] = ["memory-west-stone"]
    assert LevelSevenPuzzle.validate_resume_state(echo_snapshot) is False

    trace_snapshot = puzzle.resume_state()
    assert trace_snapshot["echo_traces"]
    trace_snapshot["echo_traces"][0]["surface_id"] = {"id": "memory-west-stone"}
    assert LevelSevenPuzzle.validate_resume_state(trace_snapshot) is False


def test_resume_validation_rejects_last_replayed_pulse_after_elapsed_time():
    puzzle = LevelSevenPuzzle()
    puzzle.sonar(player_at(2150, 315))
    puzzle.sonar(player_at(2580, 315))
    puzzle.interact(player_at(2380, 370))
    puzzle.update(0.0)

    snapshot = puzzle.resume_state()
    assert snapshot["last_replayed"] is not None
    snapshot["last_replayed"]["recorded_at"] = snapshot["elapsed"] + 0.1

    assert LevelSevenPuzzle.validate_resume_state(snapshot) is False


def test_sonar_keeps_pending_audio_events_bounded():
    puzzle = LevelSevenPuzzle()
    puzzle.audio_events = [("stale", 0.0)] * 100

    puzzle.sonar(player_at(2150, 315))

    assert len(puzzle.audio_events) == 64
    assert puzzle.audio_events[-1] == ("pulse", 1.0)

from __future__ import annotations

import math

import pytest

from orca_game.game import Game
from orca_game.level_nineteen import (
    LEVEL_NINETEEN_REQUIRED,
    LEVEL_NINETEEN_ECHO_SURFACES,
    LevelNineteenPuzzle,
    NornsShadeSystem,
)
from orca_game.models import Platform, Player
from orca_game.resume_data import restore_game, snapshot_game, validate_resume
from orca_game.world import create_campaign_level


def at(x: float, y: float) -> Player:
    return Player(x=x - 33, y=y - 21.5)


def test_level_nineteen_matches_authored_rune_fjords_layout():
    level = create_campaign_level(19)

    assert level.id == "level-19"
    assert level.name == "Nordic Realms — Dive 1"
    assert level.world_id == "nordic-realms"
    assert level.world_name == "Nordic Realms"
    assert level.boss_id is None
    assert [(p.id, p.x, p.width) for p in level.platforms] == [
        ("fjord-shore", 0, 700),
        ("rune-bridge", 860, 880),
        ("frozen-rootway", 1900, 900),
        ("valhalla-road", 2960, 1840),
    ]
    assert [(h.id, h.kind, h.x) for h in level.hazards] == [
        ("rune-thorns", "spikes", 620),
        ("frost-geyser", "vent", 1510),
        ("broken-rune", "spikes", 2760),
    ]
    assert len(level.decorations) == 14
    assert [(p.x, p.y, p.platform_index) for p in level.enemy_spawn_points] == [
        (450, 255, 0), (2400, 260, 2), (3100, 330, 3), (4550, 310, 3)
    ]
    items = {item.id: item for item in level.collectibles}
    assert set(items) == {
        "sea-berry-19-1", "golden-krill-19-2", "bubble-shell-19-3",
        "life-19-4", "checkpoint-19-5", "pearl-clam-19", "badge-19",
    }
    assert (items["checkpoint-19-5"].x, items["checkpoint-19-5"].y) == (2020, 465)
    assert (items["badge-19"].x, items["badge-19"].y) == (2335, 442)


def test_three_fjord_runes_are_ordered_and_gate_prism_complete_the_route():
    puzzle = LevelNineteenPuzzle()

    blocked = puzzle.interact(at(2150, 335))
    assert "shore rune" in blocked
    assert puzzle.states["tide-rune"] is False

    puzzle.interact(at(700, 335))
    assert puzzle.states["shore-rune"] is True
    puzzle.interact(at(2150, 335))
    assert puzzle.states["tide-rune"] is True
    assert puzzle.states["fjord-prism"] is False

    puzzle.sonar(at(3650, 335))
    assert "sky-rune" in puzzle.revealed
    puzzle.interact(at(3650, 335))
    assert puzzle.states["sky-rune"] is True

    puzzle.interact(at(4250, 330))
    assert puzzle.states["fjord-gate"] == 1
    assert puzzle.states["fjord-prism"] is True
    assert puzzle.completed
    assert puzzle.progress == (len(LEVEL_NINETEEN_REQUIRED), len(LEVEL_NINETEEN_REQUIRED))


def test_fjord_current_and_optional_player_gravity_well_follow_device_states():
    puzzle = LevelNineteenPuzzle()
    player = Player(x=2600, y=300)

    puzzle.update_currents(player)
    assert player.current_flow_x == 0
    puzzle.states["tide-rune"] = True
    puzzle.update_currents(player)
    assert player.current_flow_x == 105

    gravity_player = Player(x=2350, y=300)
    puzzle.states["fjord-gravity-anchor"] = 1
    before = gravity_player.vx
    puzzle.update_environment(gravity_player, 0.5)
    assert gravity_player.vx > before

    puzzle.states["fjord-gravity-anchor"] = 2
    before = gravity_player.vx
    puzzle.update_environment(gravity_player, 0.5)
    assert gravity_player.vx < before


def test_sonar_reveals_authored_hidden_runes_and_material_echo_surfaces():
    puzzle = LevelNineteenPuzzle()
    revealed = puzzle.sonar(at(1120, 245))

    assert "shade-memory-sigil" in revealed
    assert "fjord-stone-return" in puzzle.revealed_surfaces
    assert "fjord-crystal-return" in puzzle.revealed_surfaces
    assert puzzle.last_echoes
    assert {surface.material for surface in LEVEL_NINETEEN_ECHO_SURFACES} == {
        "stone", "crystal", "soft", "absorbing"
    }


def test_norns_shade_trace_is_bounded_and_interaction_allowlisted():
    shade = NornsShadeSystem()
    player = at(1120, 245)

    assert shade.start_recording(player)
    assert shade.record_interaction("not-allowlisted") is False
    for _ in range(5):
        shade.record(0.05, player)
    assert shade.record_interaction("shade-memory-sigil")
    for _ in range(5):
        shade.record(0.05, player)
    assert shade.stop_recording()
    assert shade.has_trace
    assert len(shade.frames) <= 160
    assert shade.frames[-1]["t"] <= 8000
    assert sum(frame["interactDeviceId"] is not None for frame in shade.frames) == 1

    assert shade.start_playback()
    called = []
    for _ in range(10):
        shade.update(0.05, lambda device_id, actor: called.append((device_id, actor)))
    assert not shade.is_playing
    assert shade.actor is not None
    assert called and called[0][0] == "shade-memory-sigil"


def test_norns_shade_rejects_missing_or_non_finite_recording_samples():
    shade = NornsShadeSystem()
    player = at(1120, 245)

    assert shade.start_recording(None) is False
    assert shade.start_recording(player)
    assert shade.record(0.05, None) is False
    assert shade.record(True, player) is False

    # Preserve the last valid samples when a player's coordinates become invalid.
    assert shade.record(0.05, player)
    assert shade.record(0.025, player)
    player.x = float("nan")
    assert shade.record(0.025, player) is False
    assert shade.stop_recording()
    assert shade.has_trace
    assert all(math.isfinite(frame["x"]) and math.isfinite(frame["y"])
               for frame in shade.frames)
    assert shade.validate_resume_state(shade.resume_state())


def test_optional_norn_cache_requires_shade_occupancy_and_live_switch():
    puzzle = LevelNineteenPuzzle()
    shade = NornsShadeSystem()
    sigil_player = at(1120, 245)

    puzzle.states["shore-rune"] = True
    puzzle.sonar(sigil_player)
    assert shade.start_recording(sigil_player)
    puzzle.interact(sigil_player)
    assert puzzle.last_interaction_id == "shade-memory-sigil"
    shade.record_interaction(puzzle.last_interaction_id)
    shade.record(0.05, sigil_player)

    plate_player = at(1378, 379)
    for _ in range(4):
        shade.record(0.05, plate_player)
    assert shade.stop_recording()

    # Clear the live sigil so the playback has to perform its allowlisted action.
    puzzle.states["shade-memory-sigil"] = False
    assert shade.start_playback()
    for _ in range(10):
        shade.update(0.05, puzzle.interact_from_shade)
        puzzle.update_shade_occupancy(shade.actor)

    assert puzzle.states["shade-memory-sigil"] is True
    assert puzzle.states["shade-memory-plate"] is True
    assert puzzle.states["shade-secret-switch"] is False

    puzzle.interact(at(1570, 330))
    assert puzzle.states["shade-secret-switch"] is True
    assert "shade-memory-cache" in puzzle.revealed
    puzzle.interact(at(1740, 330))
    assert puzzle.states["shade-memory-cache"] is True
    assert puzzle.completed is False, "the memory route is optional and never gates campaign completion"


def test_fjord_beam_reflects_into_receiver_only_at_target_orientation():
    puzzle = LevelNineteenPuzzle()

    assert puzzle.states["fjord-prism"] is False
    assert len(puzzle.beam_segments) == 2  # source reaches the unaligned mirror, then reflects away
    assert puzzle.beam_segments[0]["source"] == "fjord-lantern"
    assert puzzle.beam_segments[0]["from"] == (3650.0, 205.0)
    assert puzzle.beam_segments[0]["hit_type"] == "mirror"
    assert all(not beam["harmful"] for beam in puzzle.beam_segments)

    puzzle.states["fjord-gate"] = 1
    puzzle.update(0.0)
    assert puzzle.states["fjord-prism"] is True
    assert puzzle.beam_segments[0]["hit_type"] == "mirror"
    assert puzzle.beam_segments[1]["hit_type"] == "receiver"
    assert puzzle.beam_segments[1]["hit_id"] == "fjord-prism"
    assert puzzle.beam_segments[1]["to"][0] > 4600


def test_fjord_ray_is_occluded_by_live_solid_platform_geometry():
    puzzle = LevelNineteenPuzzle()
    puzzle.states["fjord-gate"] = 1
    puzzle.light_obstacles = [Platform(4350.0, 300.0, 24.0, 60.0, False, "beam-blocker")]
    puzzle.update(0.0)

    assert puzzle.states["fjord-prism"] is False
    assert puzzle.beam_segments[1]["hit_type"] == "obstacle"
    assert puzzle.beam_segments[1]["hit_id"] == "beam-blocker"


def test_norns_shade_traces_are_independent_for_both_coop_slots():
    game = Game(level_number=19, coop=True)
    try:
        assert game.partner is not None
        assert game.toggle_shade_recording(0)
        assert game.toggle_shade_recording(1)
        assert game.shades[0].is_recording
        assert game.shades[1].is_recording

        game.player.x, game.player.y = 1087.0, 223.0
        game.partner.x, game.partner.y = 1087.0, 223.0
        game.shades[0].record_interaction("shade-memory-sigil")
        game.shades[0].record(0.05, game.player)
        game.shades[1].record(0.05, game.partner)

        assert game.toggle_shade_recording(0)
        assert game.toggle_shade_recording(1)
        assert game.shades[0].has_trace and game.shades[1].has_trace
        assert any(frame["interactDeviceId"] == "shade-memory-sigil" for frame in game.shades[0].frames)
        assert all(frame["interactDeviceId"] is None for frame in game.shades[1].frames)

        # Each diver owns and starts only their own replay.
        assert game.play_shade(1)
        assert game.shades[1].is_playing
        assert game.shades[0].mode == "ready"
    finally:
        game.stop()


def test_player_two_sigil_interaction_is_recorded_on_the_player_two_trace():
    game = Game(level_number=19, coop=True)
    try:
        assert game.partner is not None
        game.puzzle.states["shore-rune"] = True
        game.puzzle.revealed.add("shade-memory-sigil")
        game.partner.x, game.partner.y = 1087.0, 223.0
        assert game.toggle_shade_recording(1)

        game.partner_input.press_key("e")
        game._try_interact(game.partner, game.partner_input, False)
        game.partner_input.release_key("e")
        game.shades[1].record(0.05, game.partner)
        assert game.toggle_shade_recording(1)

        assert any(
            frame["interactDeviceId"] == "shade-memory-sigil"
            for frame in game.shades[1].frames
        )
        assert all(
            frame["interactDeviceId"] is None
            for frame in game.shades[0].frames
        )
    finally:
        game.stop()


def test_both_norn_shades_can_hold_the_optional_memory_plate():
    puzzle = LevelNineteenPuzzle()
    first = {"x": 1287.0, "y": 355.0, "width": 66.0, "height": 43.0}
    second = {"x": 2000.0, "y": 200.0, "width": 66.0, "height": 43.0}

    puzzle.update_shade_occupancy([first, second])
    assert puzzle.states["shade-memory-plate"] is True
    puzzle.update_shade_occupancy([second])
    assert puzzle.states["shade-memory-plate"] is False
    puzzle.update_shade_occupancy(None)
    assert puzzle.states["shade-memory-plate"] is False


def test_norns_shade_traces_round_trip_and_resume_as_independent_playbacks():
    source = Game(level_number=19, coop=True)
    try:
        assert source.partner is not None
        assert source.shades[0].start_recording(source.player)
        assert source.shades[1].start_recording(source.partner)
        for _ in range(4):
            source.shades[0].record(0.05, source.player)
            source.shades[1].record(0.05, source.partner)
        source.shades[0].record_interaction("shade-memory-sigil")
        source.shades[0].record(0.05, source.player)
        source.shades[1].record(0.05, source.partner)
        assert source.shades[0].stop_recording()
        assert source.shades[1].stop_recording()

        source.puzzle.states.update({
            "shore-rune": True,
            "tide-rune": True,
            "sky-rune": True,
            "fjord-gate": 1,
        })
        source.puzzle.update(0.0)
        assert source.puzzle.states["fjord-prism"] is True

        snapshot = snapshot_game(source)
        assert "beam_segments" not in snapshot["puzzle_state"]
        assert "light_obstacles" not in snapshot["puzzle_state"]
        valid, reason = validate_resume(snapshot)
        assert valid, reason
        assert len(snapshot["shade_traces"]) == 2
        assert snapshot["shade_traces"][0] is not None
        assert snapshot["shade_traces"][1] is not None

        target = Game(level_number=19, coop=True)
        try:
            restore_game(target, snapshot)
            assert target.shades[0].is_playing
            assert target.shades[1].is_playing
            assert target.shades[0].frames == source.shades[0].frames
            assert target.shades[1].frames == source.shades[1].frames
            assert target.puzzle.states["fjord-prism"] is True
            assert target.puzzle.beam_segments[-1]["hit_type"] == "receiver"
            target.update(0.05)
            assert target.shades[0].actor is not None
            assert target.shades[1].actor is not None
        finally:
            target.stop()

        malformed = dict(snapshot)
        malformed["shade_traces"] = list(snapshot["shade_traces"])
        malformed["shade_traces"][1] = {
            "version": 1,
            "frames": [{
                "t": 0.0, "x": 0.0, "y": 0.0, "w": 66.0, "h": 43.0,
                "interactDeviceId": "unapproved-device",
            }, {
                "t": 50.0, "x": 1.0, "y": 0.0, "w": 66.0, "h": 43.0,
                "interactDeviceId": None,
            }],
        }
        assert not validate_resume(malformed)[0]

        solo_snapshot = dict(snapshot)
        solo_snapshot["coop"] = False
        solo_snapshot["partner"] = None
        assert not validate_resume(solo_snapshot)[0], "solo snapshots cannot include a second-player trace"
    finally:
        source.stop()


def test_level_nineteen_runtime_selects_runes_shade_and_optional_gate():
    game = Game(level_number=19)

    assert game.world.number == 19
    assert isinstance(game.puzzle, LevelNineteenPuzzle)
    assert isinstance(game.shade, NornsShadeSystem)
    assert game.boss_arena is None
    assert game._norns_gate in game.active_platforms

    assert game.toggle_shade_recording()
    game.update(0.05)
    assert game.shade.is_recording
    assert game.toggle_shade_recording()
    assert game.shade.has_trace
    assert game.play_shade()
    game.update(0.05)
    assert game.shade.is_playing or game.shade.mode == "ready"


def test_norns_shade_enforces_eight_second_160_sample_and_24_interaction_caps():
    shade = NornsShadeSystem()
    player = at(1120, 245)

    assert shade.start_recording(player)
    accepted = []
    for _ in range(160):
        accepted.append(shade.record_interaction("shade-memory-sigil"))
        shade.record(0.05, player)

    assert shade.is_recording is False
    assert shade.mode == "ready"
    assert shade.recorded_ms == pytest.approx(8000)
    assert len(shade.frames) == 160
    assert sum(accepted) == 24
    assert shade.interaction_count == 24


def test_shade_interaction_rechecks_range_allowlist_and_completion():
    puzzle = LevelNineteenPuzzle()
    puzzle.states["shore-rune"] = True
    far_actor = {"x": 4000, "y": 400, "width": 66, "height": 43}

    assert puzzle.interact_from_shade("not-allowlisted", far_actor) is False
    assert puzzle.interact_from_shade("shade-memory-sigil", far_actor) is False

    near_actor = {"x": 1087, "y": 223, "width": 66, "height": 43}
    assert puzzle.interact_from_shade("shade-memory-sigil", near_actor) is True
    puzzle.states.update({
        "tide-rune": True, "sky-rune": True, "fjord-gate": 1, "fjord-prism": True,
    })
    assert puzzle.completed
    assert puzzle.interact_from_shade("shade-memory-sigil", near_actor) is False


def test_game_records_live_sigil_interaction_and_replays_shade_onto_memory_plate():
    game = Game(level_number=19)
    try:
        # Reveal the authored sigil through the same Q control used in play.
        game.player.x = 1087
        game.player.y = 223
        game.input.press_key("q")
        game.update(0.05)
        game.input.release_key("q")
        game.update(0.05)
        assert "shade-memory-sigil" in game.puzzle.revealed
        # The optional memory sigil is gated by the first shore rune.
        game.puzzle.states["shore-rune"] = True

        assert game.toggle_shade_recording()
        game.input.press_key("e")
        game.update(0.05)
        game.input.release_key("e")
        game.update(0.05)

        assert game.puzzle.states["shade-memory-sigil"] is True
        assert any(
            frame["interactDeviceId"] == "shade-memory-sigil"
            for frame in game.shade.frames
        ), "the actual E interaction must be captured in the active trace"

        # Continue recording as the player swims from the sigil to the shade-only plate.
        game.player.x = 1287
        game.player.y = 355
        game.player.vx = 0.0
        game.player.vy = 0.0
        for _ in range(3):
            game.update(0.05)
        assert game.toggle_shade_recording()
        assert game.shade.has_trace

        # Replay must perform the allowlisted sigil action and leave the shade on the plate.
        game.puzzle.states["shade-memory-sigil"] = False
        assert game.play_shade()
        for _ in range(5):
            game.update(0.05)

        assert game.puzzle.states["shade-memory-sigil"] is True
        assert game.puzzle.states["shade-memory-plate"] is True
        assert game._norns_gate not in game.active_platforms
    finally:
        game.stop()



def test_game_dispatches_source_shade_keys_for_both_coop_players():
    game = Game(level_number=19, coop=True)
    assert game.partner is not None

    assert game.handle_shade_key("r")
    assert game.shades[0].is_recording
    for _ in range(3):
        game.shades[0].record(0.05, game.player)
    assert game.handle_shade_key("r")
    assert not game.shades[0].is_recording
    assert game.shades[0].has_trace
    assert game.handle_shade_key("t")
    assert game.shades[0].is_playing

    assert game.handle_shade_key("keypad /")
    assert game.shades[1].is_recording
    for _ in range(3):
        game.shades[1].record(0.05, game.partner)
    assert game.handle_shade_key("keypad divide")
    assert not game.shades[1].is_recording
    assert game.shades[1].has_trace
    assert game.handle_shade_key("keypad 5")
    assert game.shades[1].is_playing
    assert game.handle_shade_key("unknown") is False

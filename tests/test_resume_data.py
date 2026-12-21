import copy
import json

from orca_game.bosses import BossProjectile
from orca_game.bonus_runtime import BonusProjectile, EchoEncounter
from orca_game.enemies import EnemyProjectile
from orca_game.game import Game
from orca_game.resume_data import (
    ResumeDataStore,
    restore_game,
    snapshot_game,
    validate_resume,
)


def test_midlevel_snapshot_restores_player_puzzle_and_collectibles():
    source = Game(1)
    source.player.x = 725.5
    source.player.y = 312.0
    source.player.vx = 44.0
    source.lives = 2
    source.score = 950
    source.collected_ids.add("reef-shell")
    source.checkpoint = (620.0, 330.0)
    source.puzzle.states["outer-bud"] = True

    snapshot = snapshot_game(source)
    assert validate_resume(snapshot) == (True, "")

    restored = Game(1)
    restore_game(restored, snapshot)
    assert restored.player.x == 725.5
    assert restored.player.y == 312.0
    assert restored.player.vx == 44.0
    assert restored.lives == 2
    assert restored.score == 950
    assert restored.collected_ids == {"reef-shell"}
    assert restored.checkpoint == (620.0, 330.0)
    assert restored.puzzle.states["outer-bud"] is True


def test_resume_store_round_trip_and_corrupt_snapshot_rejection(tmp_path):
    path = tmp_path / "resume.json"
    store = ResumeDataStore(path)
    snapshot = snapshot_game(Game(2))
    assert store.save_if_changed(snapshot)
    assert not store.save_if_changed(snapshot)
    loaded = ResumeDataStore(path).load()
    assert loaded == snapshot

    path.write_text('{"version":99}', encoding="utf-8")
    broken = ResumeDataStore(path)
    assert broken.load() is None
    assert broken.last_error


def test_snapshot_validation_rejects_tampered_player_fields():
    snapshot = snapshot_game(Game(1))
    snapshot["player"]["x"] = "not-a-number"
    valid, reason = validate_resume(snapshot)
    assert not valid
    assert "player" in reason.lower() or "motion" in reason.lower()


def test_coop_snapshot_restores_second_diver():
    source = Game(3, coop=True)
    source.partner.x = 410.0
    snapshot = snapshot_game(source)
    restored = Game(3, coop=True)
    restore_game(restored, snapshot)
    assert restored.partner is not None
    assert restored.partner.x == 410.0


def test_level_two_game_can_be_constructed_and_snapshotted():
    """Regression: LEVEL_TWO_DEVICES went missing and Game(2) crashed on creation."""
    game = Game(2)
    assert [device.id for device in game.puzzle.devices][:2] == ["blue-anemone", "crosscurrent-anemone"]
    assert snapshot_game(game)["puzzle_state"]["states"]["blue-anemone"] is False



def test_level_seven_acoustic_recordings_and_inflight_playback_resume():
    source = Game(7)
    west = source.player
    west.x, west.y = 2150 - 33, 315 - 21.5
    source.puzzle.sonar(west, player_index=0)
    east = source.partner
    # Keep the second recording attributed to diver one in this solo run.
    source.player.x, source.player.y = 2580 - 33, 315 - 21.5
    source.puzzle.sonar(source.player, player_index=0)
    source.player.x, source.player.y = 2380 - 33, 370 - 21.5
    source.puzzle.interact(source.player)
    source.puzzle.update(0.65)

    snapshot = snapshot_game(source)
    assert validate_resume(snapshot) == (True, "")
    assert "puzzle_resume" in snapshot

    restored = Game(7)
    restore_game(restored, snapshot)
    assert restored.puzzle.recording_count == 2
    assert [pulse["origin"] for pulse in restored.puzzle.recordings] == [
        pulse["origin"] for pulse in source.puzzle.recordings
    ]
    assert restored.puzzle.playback_active
    assert restored.puzzle.playback_index == source.puzzle.playback_index
    assert restored.puzzle.playback_wave["origin"] == source.puzzle.playback_wave["origin"]
    assert len(restored.puzzle.playback_echoes) == len(source.puzzle.playback_echoes)

    source.puzzle.update(0.65)
    restored.puzzle.update(0.65)
    assert restored.puzzle.playback_wave["origin"] == source.puzzle.playback_wave["origin"]
    assert restored.puzzle.playback_index == source.puzzle.playback_index


def test_level_seven_acoustic_resume_rejects_invalid_recording_data():
    snapshot = snapshot_game(Game(7))
    snapshot["puzzle_resume"]["recordings"] = [{
        "origin": [100.0, 200.0],
        "player_index": 9,
        "range": 760.0,
        "recorded_at": 1.0,
        "echoes": [],
    }]

    valid, reason = validate_resume(snapshot)
    assert not valid
    assert "acoustic" in reason.lower()



def test_enemy_and_guardian_ai_state_round_trips_mid_encounter():
    source = Game(3)
    enemy = source.walkers.enemies[0]
    enemy.x += 37.5
    enemy.hp = 1
    enemy.hit_flash = 0.08
    enemy.fireTimer = 0.37
    source.walkers.projectiles.append(
        EnemyProjectile(410.0, 280.0, -120.0, 45.0, radius=6, ttl=1.7)
    )
    source.walkers.rng.random()

    assert source.boss_arena is not None
    boss = source.bosses.spawn("coral-warden", "easy", source.boss_arena)
    boss.health = 13
    boss.phase = 2
    boss.attack_count = 4
    boss.dash_state = {"phase": "telegraph", "timer": 0.21}
    source.bosses.projectiles.append(
        BossProjectile(720.0, 250.0, -90.0, 40.0, 2, 120.0, (255, 112, 67), ttl=2.2)
    )
    source.bosses.rng.random()
    source.boss_started = True

    snapshot = snapshot_game(source)
    assert validate_resume(snapshot) == (True, "")

    restored = Game(3)
    restore_game(restored, snapshot)

    restored_enemy = restored.walkers.enemies[0]
    assert restored_enemy.x == enemy.x
    assert restored_enemy.hp == 1
    assert restored_enemy.fireTimer == enemy.fireTimer
    assert restored.walkers.projectiles[0].ttl == 1.7
    assert restored.boss_started is True
    assert restored.bosses.boss is not None
    assert restored.bosses.boss.health == 13
    assert restored.bosses.boss.phase == 2
    assert restored.bosses.boss.dash_state == {"phase": "telegraph", "timer": 0.21}
    assert restored.bosses.projectiles[0].colour == (255, 112, 67)

    # Restored systems carry forward the same RNG stream.
    assert restored.walkers.rng.random() == source.walkers.rng.random()
    assert restored.bosses.rng.random() == source.bosses.rng.random()


def test_encounter_resume_rejects_tampered_enemy_and_boss_data():
    snapshot = snapshot_game(Game(3))
    snapshot["encounters"]["walkers"]["enemies"][0]["direction"] = 0
    valid, reason = validate_resume(snapshot)
    assert not valid
    assert "enemy" in reason.lower()

    snapshot = snapshot_game(Game(3))
    snapshot["encounters"]["bosses"]["boss"] = {
        "id": "not-a-boss",
    }
    valid, reason = validate_resume(snapshot)
    assert not valid
    assert "guardian" in reason.lower()


def test_portable_save_file_round_trips_progress_and_resume():
    from orca_game.save_data import (
        create_portable_save,
        default_save,
        parse_portable_save,
    )

    progress = default_save()
    progress["profile_name"] = "Portable Diver"
    progress["completed_levels"] = [1, 3]
    resume = snapshot_game(Game(3))
    exported = create_portable_save(progress, resume)

    imported_progress, imported_resume, source = parse_portable_save(
        json.dumps(exported)
    )

    assert source == "Pygame transfer"
    assert imported_progress == progress
    assert imported_resume == resume


def test_resume_store_uses_injected_browser_local_storage():
    class FakeLocalStorage:
        def __init__(self):
            self.items = {}

        def getItem(self, key):
            return self.items.get(key)

        def setItem(self, key, value):
            self.items[key] = value

        def removeItem(self, key):
            self.items.pop(key, None)

    storage = FakeLocalStorage()
    source = snapshot_game(Game(2))
    store = ResumeDataStore(browser_storage=storage)

    assert store.save_if_changed(source)
    assert ResumeDataStore(browser_storage=storage).load() == source
    store.clear()
    assert ResumeDataStore(browser_storage=storage).load() is None


def test_guardian_resume_rejects_boss_for_different_campaign_level():
    source = Game(3)
    source.bosses.spawn("coral-warden", "easy", source.boss_arena)
    source.boss_started = True
    snapshot = snapshot_game(source)
    snapshot["encounters"]["bosses"]["boss"]["id"] = "ruin-colossus"

    valid, reason = validate_resume(snapshot)

    assert not valid
    assert "campaign level" in reason.lower()



def test_level_seven_cache_reveal_countdown_round_trips_and_audio_is_not_replayed():
    source = Game(7)
    source.player.x, source.player.y = 2150 - 33, 315 - 21.5
    source.puzzle.sonar(source.player, player_index=0)
    source.player.x, source.player.y = 2580 - 33, 315 - 21.5
    source.puzzle.sonar(source.player, player_index=0)
    source.player.x, source.player.y = 2380 - 33, 370 - 21.5
    source.puzzle.interact(source.player)
    source.puzzle.update(0.0)
    source.puzzle.update(source.puzzle.replay_interval)
    source.puzzle.update(1.25)

    assert source.puzzle.cache_reveal_remaining == 9.0
    assert "memory-cache" in source.puzzle.revealed
    source.puzzle.audio_events.append(("pulse", 1.0))
    snapshot = snapshot_game(source)
    assert validate_resume(snapshot) == (True, "")
    assert "audio_events" not in snapshot["puzzle_resume"]

    restored = Game(7)
    restore_game(restored, snapshot)
    assert restored.puzzle.cache_reveal_remaining == 9.0
    assert "memory-cache" in restored.puzzle.revealed
    assert restored.puzzle.audio_events == []

    restored.puzzle.update(8.99)
    assert "memory-cache" in restored.puzzle.revealed
    restored.puzzle.update(0.02)
    assert "memory-cache" not in restored.puzzle.revealed


def test_level_seven_resume_rejects_malformed_nested_wave_and_echo_trace():
    source = Game(7)
    source.player.x, source.player.y = 2150 - 33, 315 - 21.5
    source.puzzle.sonar(source.player, player_index=0)
    source.player.x, source.player.y = 2580 - 33, 315 - 21.5
    source.puzzle.sonar(source.player, player_index=1)
    source.player.x, source.player.y = 2380 - 33, 370 - 21.5
    source.puzzle.interact(source.player)
    source.puzzle.update(0.0)
    base = snapshot_game(source)
    assert validate_resume(base) == (True, "")

    bad_wave = copy.deepcopy(base)
    bad_wave["puzzle_resume"]["playback_wave"]["remaining"] = float("nan")
    assert validate_resume(bad_wave)[0] is False

    bad_echo = copy.deepcopy(base)
    bad_echo["puzzle_resume"]["playback_echoes"][0]["signature"] = "forged"
    assert validate_resume(bad_echo)[0] is False

    bad_trace = copy.deepcopy(base)
    bad_trace["puzzle_resume"]["echo_traces"][0]["target"] = [999999.0, 999999.0]
    assert validate_resume(bad_trace)[0] is False


def test_level_seven_resume_payload_is_detached_from_live_nested_mutations():
    source = Game(7)
    source.player.x, source.player.y = 2150 - 33, 315 - 21.5
    source.puzzle.sonar(source.player)
    state = source.puzzle.resume_state()
    original_echo_x = state["recordings"][0]["echoes"][0]["x1"]

    source.puzzle.recordings[0]["echoes"][0]["x1"] += 100
    assert state["recordings"][0]["echoes"][0]["x1"] == original_echo_x




def test_echo_guardian_ai_and_inflight_projectiles_resume_mid_encounter():
    # Stage 2 uses the Echo Recall rule whose state includes history/markers.
    source = Game(bonus_stage=2)
    encounter = EchoEncounter(2, source.boss_arena, source.difficulty)
    source.bonus_encounter = encounter
    source.boss_started = True
    boss = encounter.boss
    boss.x += 47.5
    boss.health = boss.max_health - 18
    boss.phase = 2
    boss.bonus["mode"] = "recall"
    boss.bonus["t"] = 8.4
    boss.bonus["history"] = [{"x": 410, "y": 260}, {"x": 430, "y": 270}]
    boss.bonus["markers"] = [
        {"x": 410, "y": 260, "born": 8.0, "fireAt": 8.8, "done": False}
    ]
    encounter.projectiles.append(
        BonusProjectile(720.0, 250.0, -135.0, 42.0, 1, 18.0, (255, 112, 67), 7.0, 2.4)
    )
    encounter.rng.random()

    snapshot = snapshot_game(source)
    assert validate_resume(snapshot) == (True, "")
    assert "echo_encounter" in snapshot

    restored = Game(bonus_stage=2)
    restore_game(restored, snapshot)
    assert restored.boss_started is True
    assert restored.bonus_encounter is not None
    assert restored.bonus_encounter.boss.x == boss.x
    assert restored.bonus_encounter.boss.health == boss.health
    assert restored.bonus_encounter.boss.phase == 2
    assert restored.bonus_encounter.boss.bonus == boss.bonus
    assert restored.bonus_encounter.projectiles[0].ttl == 2.4
    assert restored.bonus_encounter.projectiles[0].colour == (255, 112, 67)

    # The next AI update consumes the same private RNG stream and advances identically.
    source.bonus_encounter.update(0.1, source.player, [], source.world.width, source.world.height)
    restored.bonus_encounter.update(0.1, restored.player, [], restored.world.width, restored.world.height)
    assert restored.bonus_encounter.boss.bonus == source.bonus_encounter.boss.bonus
    assert restored.bonus_encounter.boss.x == source.bonus_encounter.boss.x
    assert restored.bonus_encounter.projectiles[0].x == source.bonus_encounter.projectiles[0].x


def test_echo_guardian_resume_rejects_wrong_stage_invalid_ai_and_projectiles():
    source = Game(bonus_stage=1)
    source.bonus_encounter = EchoEncounter(1, source.boss_arena, source.difficulty)
    source.boss_started = True
    base = snapshot_game(source)
    assert validate_resume(base) == (True, "")

    wrong_stage = copy.deepcopy(base)
    wrong_stage["echo_encounter"]["stage"] = 2
    assert validate_resume(wrong_stage)[0] is False

    invalid_ai = copy.deepcopy(base)
    invalid_ai["echo_encounter"]["boss"]["bonus"]["mode"] = "unknown-mode"
    assert validate_resume(invalid_ai)[0] is False

    invalid_projectile = copy.deepcopy(base)
    invalid_projectile["echo_encounter"]["projectiles"] = [{
        "x": float("nan"), "y": 0.0, "vx": 0.0, "vy": 0.0, "damage": 1,
        "gravity": 0.0, "colour": [255, 0, 0], "radius": 6.0, "ttl": 1.0, "alive": True,
    }]
    assert validate_resume(invalid_projectile)[0] is False


def test_convergence_guardian_resume_uses_its_own_rule_state():
    source = Game(bonus_stage=8)
    source.bonus_encounter = EchoEncounter(8, source.boss_arena, source.difficulty)
    source.boss_started = True
    source.bonus_encounter.boss.bonus["mode"] = "cycle"
    source.bonus_encounter.boss.bonus["t"] = 12.5
    snapshot = snapshot_game(source)
    assert validate_resume(snapshot) == (True, "")

    restored = Game(bonus_stage=8)
    restore_game(restored, snapshot)
    assert restored.bonus_encounter is not None
    assert restored.bonus_encounter.boss.id == "primordial-convergence"
    assert restored.bonus_encounter.boss.bonus == source.bonus_encounter.boss.bonus



def test_all_echo_guardian_rules_accept_fresh_encounter_snapshots():
    for stage in range(1, 9):
        source = Game(bonus_stage=stage)
        source.bonus_encounter = EchoEncounter(stage, source.boss_arena, source.difficulty)
        source.boss_started = True
        snapshot = snapshot_game(source)
        assert validate_resume(snapshot) == (True, ""), f"Echo stage {stage}"


def _custom_resume_game(coop=True, *, shade=False, shade_device_id="custom-shade-switch"):
    from dataclasses import replace
    from orca_game.game import Game
    from orca_game.world import create_campaign_level

    objective = {
        "type": "reach_exit",
        "school": {"start": [100, 120], "bounds": [0, 0, 500, 500]},
        "companion": {
            "enabled": True, "start": {"x": 140, "y": 120},
            "bounds": [0, 500, 0, 500],
        },
    }
    world = replace(create_campaign_level(1))
    if shade:
        world = replace(world, puzzle_devices=({
            "id": "custom-shade-switch", "label": "Custom shade switch",
            "x": 160.0, "y": 418.0, "initial_state": False,
        },))
        objective["shade"] = {"interactions": [shade_device_id]}
    return Game(custom_level=world, custom_objective=objective, coop=coop)


def test_custom_shade_traces_round_trip_and_resume_as_playback(tmp_path):
    from orca_game.resume_data import (
        CustomResumeDataStore, restore_custom_game, snapshot_custom_game,
        validate_custom_resume,
    )

    level_id = "e" * 64
    for coop in (False, True):
        source = _custom_resume_game(coop=coop, shade=True)
        shade = source.shades[0]
        source.player.x = 135.0
        source.player.y = 400.0
        assert shade.start_recording(source.player)
        assert shade.record_interaction("custom-shade-switch")
        assert shade.record(0.05, source.player)
        source.player.x += 20.0
        assert shade.record(0.05, source.player)
        assert shade.stop_recording()

        snapshot = snapshot_custom_game(source, level_id)
        assert snapshot["shade_allowed_device_ids"] == ["custom-shade-switch"]
        assert len(snapshot["shade_traces"]) == (2 if coop else 1)
        assert validate_custom_resume(snapshot, level_id) == (True, "")

        # The allowlist is bound to the exact custom level and cannot be widened
        # by editing the saved trace alongside the interaction IDs.
        tampered = copy.deepcopy(snapshot)
        tampered["shade_allowed_device_ids"] = ["different-switch"]
        assert validate_custom_resume(tampered, level_id)[0] is False

        store = CustomResumeDataStore(tmp_path / f"shade-{coop}.resume.json", level_id)
        assert store.save_if_changed(snapshot)
        loaded = CustomResumeDataStore(
            tmp_path / f"shade-{coop}.resume.json", level_id,
        ).load()
        assert loaded == snapshot

        restored = _custom_resume_game(coop=coop, shade=True)
        restore_custom_game(restored, loaded, level_id)
        assert len(restored.shades) == (2 if coop else 1)
        assert restored.shades[0].frames == shade.frames
        assert restored.shades[0].is_playing
        if coop:
            assert restored.shades[1].has_trace is False

        # The custom interaction is replayed only after it has been restored
        # into the same authored allowlist and revalidated against live geometry.
        restored.shades[0].update(0.05, restored.puzzle.interact_from_shade)
        assert restored.puzzle.states["custom-shade-switch"] is True

        # A trace cannot be replayed into a custom level that uses another
        # allowlist, even when the caller supplies the same document identity.
        mismatched = _custom_resume_game(
            coop=coop, shade=True, shade_device_id="different-switch",
        )
        original_x = mismatched.player.x
        try:
            restore_custom_game(mismatched, loaded, level_id)
        except ValueError:
            pass
        else:
            raise AssertionError("custom shade trace was restored into a different allowlist")
        assert mismatched.player.x == original_x


def test_custom_ecosystem_resume_round_trips_and_isolated_store(tmp_path):
    from orca_game.resume_data import (
        CustomResumeDataStore, restore_custom_game, snapshot_custom_game,
    )

    level_id = "a" * 64
    source = _custom_resume_game()
    source.player.x = 275.0
    source.partner.x = 360.0
    source.puzzle.school_x = 190.0
    source.puzzle.school_follow_remaining = 0.75
    source.puzzle.school_owner = source.player
    source.puzzle.companion_x = 245.0
    source.puzzle.companion_mode = "wait"
    source.puzzle.companion_wait_position = (250.0, 215.0)
    source.puzzle.companion_owner = source.partner

    snapshot = snapshot_custom_game(source, level_id)
    store = CustomResumeDataStore(tmp_path / "level.resume.json", level_id)
    assert store.save_if_changed(snapshot)
    loaded = CustomResumeDataStore(tmp_path / "level.resume.json", level_id).load()
    assert loaded == snapshot

    restored = _custom_resume_game()
    restore_custom_game(restored, loaded, level_id)
    assert restored.player.x == 275.0
    assert restored.partner.x == 360.0
    assert restored.puzzle.school_x == 190.0
    assert restored.puzzle.school_owner is restored.player
    assert restored.puzzle.companion_x == 245.0
    assert restored.puzzle.companion_mode == "wait"
    assert restored.puzzle.companion_owner is restored.partner


def test_custom_resume_restores_live_waterline_and_rejects_mismatched_basin():
    import copy
    import pytest
    from orca_game.resume_data import restore_custom_game, snapshot_custom_game

    level_id = "e" * 64
    source = _custom_resume_game()
    source.custom_water_volumes = [{
        "id": "engine-intake-water", "x": 2200.0, "y": 250.0,
        "w": 850.0, "h": 220.0, "surface_y": 372.5,
    }]
    snapshot = snapshot_custom_game(source, level_id)
    assert snapshot["water_volumes"] == [{
        "id": "engine-intake-water", "surface_y": 372.5,
    }]

    restored = _custom_resume_game()
    restored.custom_water_volumes = [{
        "id": "engine-intake-water", "x": 2200.0, "y": 250.0,
        "w": 850.0, "h": 220.0, "surface_y": 440.0,
    }]
    restore_custom_game(restored, snapshot, level_id)
    assert restored.custom_water_volumes[0]["surface_y"] == 372.5

    invalid = copy.deepcopy(snapshot)
    invalid["water_volumes"][0]["surface_y"] = 900.0
    before_player_x = restored.player.x
    before_waterline = restored.custom_water_volumes[0]["surface_y"]
    with pytest.raises(ValueError, match="outside its authored basin"):
        restore_custom_game(restored, invalid, level_id)
    assert restored.player.x == before_player_x
    assert restored.custom_water_volumes[0]["surface_y"] == before_waterline


def test_custom_resume_rejects_changed_level_and_invalid_ecosystem_atomically():
    import copy
    import pytest
    from orca_game.resume_data import restore_custom_game, snapshot_custom_game

    level_id = "b" * 64
    source = _custom_resume_game()
    snapshot = snapshot_custom_game(source, level_id)
    restored = _custom_resume_game()
    with pytest.raises(ValueError, match="does not match"):
        restore_custom_game(restored, snapshot, "c" * 64)

    invalid = copy.deepcopy(snapshot)
    invalid["ecosystem_state"]["school"]["x"] = 900.0
    before_player_x = restored.player.x
    before_school_x = restored.puzzle.school_x
    with pytest.raises(ValueError, match="school position is outside bounds"):
        restore_custom_game(restored, invalid, level_id)
    assert restored.player.x == before_player_x
    assert restored.puzzle.school_x == before_school_x


def test_custom_resume_store_clears_only_its_document_checkpoint(tmp_path):
    from orca_game.resume_data import CustomResumeDataStore, snapshot_custom_game

    level_id = "d" * 64
    path = tmp_path / "level.resume.json"
    store = CustomResumeDataStore(path, level_id)
    assert store.save_if_changed(snapshot_custom_game(_custom_resume_game(), level_id))
    assert path.exists()
    store.clear()
    assert not path.exists()
    assert CustomResumeDataStore(path, level_id).load() is None



def test_custom_pressure_network_warning_and_cooldown_resume_round_trip():
    from types import SimpleNamespace
    from orca_game.resume_data import restore_custom_game, snapshot_custom_game

    level_id = "f" * 64
    source = _custom_resume_game()
    emitter = SimpleNamespace(id="engine-pressure-coil", cooldown=1.4)
    source.custom_pressure_networks = [("pressure-coil", SimpleNamespace(emitter=emitter), 0.82)]
    source.custom_pressure_network_active = {"pressure-coil": True}
    source.custom_pressure_network_warnings = {"pressure-coil": 0.17}

    snapshot = snapshot_custom_game(source, level_id)
    assert snapshot["pressure_networks"] == [{
        "emitter_id": "engine-pressure-coil",
        "device_id": "pressure-coil",
        "cooldown": 0.82,
        "active": True,
        "warning_seconds": 0.17,
    }]

    restored = _custom_resume_game()
    restored_emitter = SimpleNamespace(id="engine-pressure-coil", cooldown=1.4)
    restored.custom_pressure_networks = [
        ("pressure-coil", SimpleNamespace(emitter=restored_emitter), 0.0)
    ]
    restored.custom_pressure_network_active = {}
    restored.custom_pressure_network_warnings = {}
    restore_custom_game(restored, snapshot, level_id)

    assert restored.custom_pressure_networks[0][2] == 0.82
    assert restored.custom_pressure_network_active == {"pressure-coil": True}
    assert restored.custom_pressure_network_warnings == {"pressure-coil": 0.17}


def test_custom_pressure_network_resume_rejects_tampered_cooldown_atomically():
    import copy
    import pytest
    from types import SimpleNamespace
    from orca_game.resume_data import restore_custom_game, snapshot_custom_game

    level_id = "9" * 64
    source = _custom_resume_game()
    source.custom_pressure_networks = [
        ("pressure-coil", SimpleNamespace(
            emitter=SimpleNamespace(id="engine-pressure-coil", cooldown=1.4)
        ), 0.5)
    ]
    source.custom_pressure_network_active = {"pressure-coil": True}
    source.custom_pressure_network_warnings = {"pressure-coil": 0.1}
    invalid = copy.deepcopy(snapshot_custom_game(source, level_id))
    invalid["pressure_networks"][0]["cooldown"] = 9.0

    restored = _custom_resume_game()
    restored.custom_pressure_networks = [
        ("pressure-coil", SimpleNamespace(
            emitter=SimpleNamespace(id="engine-pressure-coil", cooldown=1.4)
        ), 0.0)
    ]
    restored.custom_pressure_network_active = {}
    restored.custom_pressure_network_warnings = {}
    before = (restored.custom_pressure_networks[0][2], dict(restored.custom_pressure_network_active))
    with pytest.raises(ValueError, match="cooldown exceeds"):
        restore_custom_game(restored, invalid, level_id)
    assert (restored.custom_pressure_networks[0][2], restored.custom_pressure_network_active) == before


def test_custom_pressure_depth_resume_round_trips_per_diver_and_rejects_invalid_state_atomically():
    import copy
    import pytest
    from orca_game.environment import PressureDepthSystem, PressureDome
    from orca_game.resume_data import restore_custom_game, snapshot_custom_game

    level_id = "b" * 64
    source = _custom_resume_game(coop=True)
    domes = (PressureDome("safe", 10, 10, 80, 80),)
    def make_system():
        return PressureDepthSystem(
            (0, 0, 500, 500), domes, max_exposure=100,
            warning_at=60, grace_seconds=5, damage_interval_seconds=2.5,
        )
    source.pressure_depth = make_system()
    source.pressure_depth_partner = make_system()
    source.pressure_depth.exposure = 100.0
    source.pressure_depth.grace_remaining = 2.25
    source.pressure_depth.warning = True
    source.pressure_depth_partner.exposure = 72.0
    source.pressure_depth_partner.damage_cooldown = 1.25
    source.pressure_depth_partner.warning = True

    snapshot = snapshot_custom_game(source, level_id)
    assert snapshot["pressure_depth"] == {
        "player": {"exposure": 100.0, "grace_remaining": 2.25,
                   "damage_cooldown": 0.0, "warning": True},
        "partner": {"exposure": 72.0, "grace_remaining": 0.0,
                    "damage_cooldown": 1.25, "warning": True},
    }

    restored = _custom_resume_game(coop=True)
    restored.pressure_depth = make_system()
    restored.pressure_depth_partner = make_system()
    restore_custom_game(restored, snapshot, level_id)
    assert restored.pressure_depth.exposure == 100.0
    assert restored.pressure_depth.grace_remaining == 2.25
    assert restored.pressure_depth.warning is True
    assert restored.pressure_depth_partner.exposure == 72.0
    assert restored.pressure_depth_partner.damage_cooldown == 1.25

    invalid = copy.deepcopy(snapshot)
    invalid["pressure_depth"]["player"]["grace_remaining"] = 9.0
    before = (restored.pressure_depth.exposure, restored.pressure_depth.grace_remaining)
    with pytest.raises(ValueError, match="grace exceeds"):
        restore_custom_game(restored, invalid, level_id)
    assert (restored.pressure_depth.exposure, restored.pressure_depth.grace_remaining) == before


def test_custom_pressure_depth_resume_keeps_older_snapshots_compatible():
    from orca_game.resume_data import restore_custom_game, snapshot_custom_game
    level_id = "c" * 64
    source = _custom_resume_game(coop=False)
    snapshot = snapshot_custom_game(source, level_id)
    snapshot.pop("pressure_depth", None)
    restored = _custom_resume_game(coop=False)
    restore_custom_game(restored, snapshot, level_id)


def test_score_milestone_crossing_survives_resume_without_extra_saved_state():
    source = Game(1)
    source.score = 9_999
    snapshot = snapshot_game(source)

    restored = Game(1)
    restore_game(restored, snapshot)
    assert restored.add_score(1) == (10_000,)
    assert restored.lives == 4

    # A second resume after the award derives the next boundary from score.
    after_award = snapshot_game(restored)
    resumed_again = Game(1)
    restore_game(resumed_again, after_award)
    assert resumed_again.add_score(1) == ()
    assert resumed_again.lives == 4


def test_pre_feature_resume_at_a_milestone_does_not_grant_a_retroactive_life():
    # This is the shape of an older resume: it has score/lives but no separate
    # milestone bookkeeping because the threshold rule did not exist yet.
    old_snapshot = snapshot_game(Game(1))
    old_snapshot["score"] = 10_000
    old_snapshot["lives"] = 3

    restored = Game(1)
    restore_game(restored, old_snapshot)

    assert restored.add_score(1) == ()
    assert restored.lives == 3
    assert restored.add_score(9_999) == (20_000,)
    assert restored.lives == 4


def test_level_two_campaign_ecosystem_state_round_trips_with_encounters_and_recomputes_fields():
    source = Game(2)
    puzzle = source.puzzle
    puzzle.states["garden-flee-lamp"] = True
    puzzle.shell_positions["garden-shell-weight"].update({"x": 3070.0, "y": 430.0})
    puzzle.update(0.0, source.player)
    puzzle.states["garden-ecosystem-plate"] = True
    puzzle.school_follow_seconds = 3.0
    puzzle.school_owner_index = 0
    puzzle.school_plate_seconds = 0.25

    snapshot = snapshot_game(source)
    assert "ecosystem_resume" in snapshot
    assert "encounters" in snapshot
    assert validate_resume(snapshot) == (True, "")

    restored = Game(2)
    restore_game(restored, snapshot)
    assert restored.puzzle.states["garden-flee-lamp"] is True
    assert restored.puzzle.states["shell-plate"] is True
    assert restored.puzzle.states["garden-ecosystem-plate"] is True
    assert restored.puzzle.school_follow_seconds == 3.0
    assert restored.puzzle.school_owner_index == 0
    assert restored.puzzle.school_plate_seconds == 0.25
    assert restored.puzzle.school_runtime.snapshot() == snapshot["ecosystem_resume"]["school"]
    assert restored.walkers.resume_state() == snapshot["encounters"]["walkers"]
    assert restored.bosses.resume_state()["rng_state"] == snapshot["encounters"]["bosses"]["rng_state"]

    # Neither the school field acceleration nor its vector is serialized. Both
    # runs derive the same next step from restored source states and geometry.
    source.puzzle.update(0.1, source.player)
    restored.puzzle.update(0.1, restored.player)
    assert restored.puzzle.school_x == source.puzzle.school_x
    assert restored.puzzle.school_y == source.puzzle.school_y


def test_level_two_campaign_ecosystem_resume_rejects_unknown_controller_creature_and_object_ids():
    snapshot = snapshot_game(Game(2))
    assert validate_resume(snapshot) == (True, "")

    invalid_controller = copy.deepcopy(snapshot)
    invalid_controller["ecosystem_resume"]["field_sources"]["unknown-lamp"] = True
    assert not validate_resume(invalid_controller)[0]

    invalid_creature = copy.deepcopy(snapshot)
    invalid_creature["ecosystem_resume"]["school"]["members"][0]["id"] = "unknown-glowfish"
    assert not validate_resume(invalid_creature)[0]

    invalid_object = copy.deepcopy(snapshot)
    invalid_object["ecosystem_resume"]["movable_objects"] = {
        "unknown-shell": {"x": 2870.0, "y": 430.0}
    }
    assert not validate_resume(invalid_object)[0]


def test_level_two_predator_prey_checkpoint_is_fully_validated_before_restore():
    import pytest

    snapshot = snapshot_game(Game(2))
    predator_state = snapshot["ecosystem_resume"]["predator_prey"]
    predator_state["hunt_states"] = {"missing-predator": {}}

    valid, reason = validate_resume(snapshot)
    assert not valid
    assert "predator-prey" in reason

    target = Game(2)
    target.player.x = 1234.5
    with pytest.raises(ValueError, match="predator-prey"):
        restore_game(target, snapshot)
    assert target.player.x == 1234.5

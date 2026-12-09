import copy
import json

from orca_game.bosses import BossProjectile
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


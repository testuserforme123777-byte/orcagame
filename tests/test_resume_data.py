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
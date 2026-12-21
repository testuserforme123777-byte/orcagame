import pygame

from orca_game.game import Game
from orca_game.hud import build_hud_chips
from orca_game.presentation import CHARACTERS, Presentation


def key(keycode):
    return pygame.event.Event(pygame.KEYDOWN, key=keycode)



def test_journal_hotkeys_navigation_and_screen_reader_field_notes():
    from orca_game.journal import SPECIES_CATALOG

    pygame.init()
    ui = Presentation()

    # The title screen and atlas both provide a direct Journal entry point.
    ui.handle_event(key(pygame.K_j))
    assert ui.mode == "journal"
    assert "Coral Coast" in ui.narration_text()
    assert "Unknown creature" in ui.narration_text()
    assert "Sideways locomotion" not in ui.narration_text()

    # Browsing moves the narrated entry; changing realm resets its scroll.
    ui.handle_event(key(pygame.K_DOWN))
    assert ui.journal_scroll == 1
    assert "Entry 2 of 11" in ui.narration_text()
    ui.handle_event(key(pygame.K_RIGHT))
    assert ui.journal_realm_index == 1
    assert ui.journal_scroll == 0
    assert "Sunken Ruins" in ui.narration_text()

    # A discovered entry exposes its field note and source domain to narration.
    ui.journal_realm_index = 0
    ui.journal_scroll = 3  # reef-crab is the fourth Coral Coast catalogue entry.
    ui.journal_species.add("reef-crab")
    spoken = ui.narration_text()
    assert "Sideways locomotion" in spoken
    assert "pubmed.ncbi.nlm.nih.gov" in spoken

    ui.journal_species.add("coral-warden")
    ui.journal_scroll = next(
        index for index, entry in enumerate(SPECIES_CATALOG)
        if entry[0] == "coral-warden"
    )
    guardian_spoken = ui.narration_text()
    assert "Coral Warden" in guardian_spoken
    assert "In-game guardian record" in guardian_spoken
    assert "fictional guardian" in guardian_spoken

    # A Journal opened from the title screen returns to the title, not the atlas.
    assert ui.journal_return_mode == "title"
    ui.handle_event(key(pygame.K_ESCAPE))
    assert ui.mode == "title"

    # The atlas has a separate Journal entry path and returns to the atlas.
    ui.handle_event(key(pygame.K_RETURN))
    assert ui.mode == "atlas"
    ui.handle_event(key(pygame.K_j))
    assert ui.mode == "journal"
    assert ui.journal_return_mode == "atlas"
    ui.handle_event(key(pygame.K_ESCAPE))
    assert ui.mode == "atlas"
    pygame.quit()


def test_title_to_atlas_starts_campaign():
    pygame.init()
    ui = Presentation()
    assert ui.mode == "title"
    ui.handle_event(key(pygame.K_RETURN))
    assert ui.mode == "atlas"
    game = ui.handle_event(key(pygame.K_RETURN))
    assert game is None
    assert ui.mode == "briefing"
    assert ui.pending_intro_level == 1
    game = ui.handle_event(key(pygame.K_RETURN))
    assert game is not None
    assert game.world.number == 1
    assert ui.mode == "playing"
    pygame.quit()


def test_echo_stage_selector_starts_selected_bonus_realm():
    pygame.init()
    ui = Presentation()
    ui.mode = "stages"
    ui.echo_mode = True
    ui.badges = set(range(1, 22))
    ui.handle_event(key(pygame.K_RIGHT))
    game = ui.handle_event(key(pygame.K_RETURN))
    assert game is not None
    assert game.is_bonus and game.bonus_stage == 2
    pygame.quit()


def test_profile_and_accessibility_preferences_are_applied_to_game():
    pygame.init()
    ui = Presentation()
    ui.mode = "character"
    ui.handle_event(key(pygame.K_RIGHT))
    ui.profile_name = "Reef Pilot"
    ui.options["high_contrast"] = True
    ui.options["large_text"] = True
    game = ui.begin(level=1)
    assert game.player.character_type == ui.character
    assert game.profile_name == "Reef Pilot"
    assert game.accessibility["high_contrast"] is True
    assert game.accessibility["large_text"] is True
    pygame.quit()


def test_options_return_to_the_screen_that_opened_them():
    pygame.init()
    ui = Presentation()
    ui.mode = "pause"
    ui.handle_event(key(pygame.K_o))
    assert ui.mode == "options"
    ui.handle_event(key(pygame.K_ESCAPE))
    assert ui.mode == "pause"
    pygame.quit()


def test_presentation_progress_round_trips_profile_options_and_unlocks():
    pygame.init()
    source = Presentation()
    source.profile_name = "Reef Pilot"
    source.character_index = 3
    source.difficulty_index = 1
    source.options["high_contrast"] = True
    source.completed_levels.update({1, 2, 21})
    source.badges.update({1, 2, 21})
    source.echo_cleared.update(range(1, 8))
    source.convergence_complete = True
    source.records["21"] = {"best_score": 9000, "completions": 1}

    target = Presentation()
    target.restore_progress(source.export_progress())
    assert target.profile_name == "Reef Pilot"
    assert target.character == "fox"
    assert target.difficulty == "hard"
    assert target.options["high_contrast"] is True
    assert target.completed_levels == {1, 2, 21}
    assert target.badges == {1, 2, 21}
    assert target.echo_cleared == set(range(1, 8))
    assert target.convergence_complete is True
    assert target.records["21"]["best_score"] == 9000
    pygame.quit()


def test_completed_campaign_and_echo_stages_are_recorded_once_per_victory():
    pygame.init()
    ui = Presentation()
    game = ui.begin(level=1)
    game.score = 1250
    game.elapsed_seconds = 18.25
    game.level_complete = True
    ui.observe(game)
    assert ui.completed_levels == {1}
    assert ui.records["1"] == {"best_score": 1250, "completions": 1, "best_time": 18.25}

    ui.mode = "playing"
    echo = ui.begin(bonus=3)
    echo.level_complete = True
    ui.observe(echo)
    assert ui.echo_cleared == {3}
    pygame.quit()


def test_orcalord_unlock_requires_all_hard_clears_and_is_permanent():
    pygame.init()
    ui = Presentation()
    ui.hard_completed_levels.update(range(1, 21))
    ui.mode = "playing"
    final = ui.begin(level=21)
    final.difficulty = "easy"
    final.level_complete = True
    ui.observe(final)
    assert ui.orcalord_unlocked is False

    ui.mode = "playing"
    final_hard = ui.begin(level=21)
    final_hard.difficulty = "hard"
    final_hard.level_complete = True
    ui.observe(final_hard)
    assert ui.orcalord_unlocked is True
    assert ui.orcalord_notice_pending is True
    assert "Orcalord access unlocked" in ui.narration_text()
    assert ui.orcalord_notice_pending is False
    assert "Every campaign level has now been completed" not in ui.narration_text()
    saved = ui.export_progress()
    restored = Presentation()
    restored.restore_progress(saved)
    assert restored.orcalord_unlocked is True
    assert restored.hard_completed_levels == set(range(1, 22))
    pygame.quit()


def test_title_banner_renders_when_orcalord_is_unlocked():
    pygame.init()
    ui = Presentation()
    ui.orcalord_unlocked = True
    screen = pygame.Surface((960, 540))
    ui.draw(screen)
    assert len(set(screen.get_at((x, y))[:3] for x in range(300, 660, 5) for y in range(140, 158, 3))) > 1
    pygame.quit()


def test_journal_narration_reports_orcalord_unlock_state():
    ui = Presentation()
    ui.mode = "journal"
    assert "21 campaign levels on Hard" in ui.narration_text()
    ui.orcalord_unlocked = True
    assert "Orcalord access unlocked" in ui.narration_text()


def test_profile_customization_round_trips_palette_and_title():
    pygame.init()
    source = Presentation()
    source.profile_name = "Tide Runner"
    source.profile_title = "Echo Seeker"
    source.palette = "twilight"
    target = Presentation()
    target.restore_progress(source.export_progress())
    assert target.profile_name == "Tide Runner"
    assert target.profile_title == "Echo Seeker"
    assert target.palette == "twilight"
    pygame.quit()


def test_tide_trial_menu_starts_a_generated_realm_challenge():
    pygame.init()
    ui = Presentation()
    ui.mode = "title"
    ui.handle_event(key(pygame.K_t))
    assert ui.mode == "tides"
    game = ui.handle_event(key(pygame.K_RETURN))
    assert game is not None
    assert game.is_tide_trial
    assert game.tide_trial["tier"] == "easy"
    assert game.puzzle.trial["title"] == game.tide_trial["title"]
    assert ui.mode == "playing"
    pygame.quit()


def test_tide_trial_victory_records_best_time():
    pygame.init()
    ui = Presentation()
    game = ui._start_tide_trial()
    game.elapsed_seconds = 42.5
    game.level_complete = True
    ui.observe(game)
    key_name = f"{game.tide_trial['date']}:{game.tide_trial['tier']}"
    assert ui.mode == "victory"
    assert ui.tide_results[key_name] == {"best_time_ms": 42500, "clears": 1}
    pygame.quit()

def test_expanded_profile_cosmetics_round_trip_and_apply_to_game():
    pygame.init()
    ui = Presentation()
    ui.mode = "character"
    ui.handle_event(key(pygame.K_p))
    ui.handle_event(key(pygame.K_t))
    ui.handle_event(key(pygame.K_v))
    ui.handle_event(key(pygame.K_e))
    assert ui.profile_palette == "arctic"
    assert ui.profile_title == "Reef Guardian"
    assert ui.trail_style == "stardust"
    assert ui.victory_effect == "burst"

    restored = Presentation()
    restored.restore_progress(ui.export_progress())
    assert restored.profile_palette == "arctic"
    assert restored.profile_title == "Reef Guardian"
    assert restored.trail_style == "stardust"
    assert restored.victory_effect == "burst"

    game = restored.begin(level=1)
    assert game.profile_palette == "arctic"
    assert game.trail_style == "stardust"
    assert game.victory_effect == "burst"
    pygame.quit()


def test_campaign_completion_is_tracked_separately_for_each_difficulty():
    pygame.init()
    ui = Presentation()
    for level, difficulty in ((1, "explorer"), (2, "easy"), (3, "hard")):
        ui.mode = "playing"
        game = ui.begin(level=level)
        game.difficulty = difficulty
        game.level_complete = True
        ui.observe(game)
    assert ui.completed_levels == {1, 2, 3}
    assert ui.explorer_completed_levels == {1}
    assert ui.easy_completed_levels == {2}
    assert ui.hard_completed_levels == {3}
    restored = Presentation()
    restored.restore_progress(ui.export_progress())
    assert restored.explorer_completed_levels == {1}
    assert restored.easy_completed_levels == {2}
    assert restored.hard_completed_levels == {3}
    pygame.quit()


def test_victory_effects_render_and_reduced_motion_skips_them():
    pygame.init()
    ui = Presentation()
    ui.mode = "victory"
    ui.victory_effect = "bubbles"
    screen = pygame.Surface((800, 600))
    ui.draw(screen)
    ui.options["reduced_motion"] = True
    ui.draw(screen)
    pygame.quit()



def test_keyboard_controls_can_be_remapped_and_saved():
    pygame.init()
    pygame.display.set_mode((800, 600))
    ui = Presentation()
    ui.mode = "options"
    ui.handle_event(key(pygame.K_k))
    assert ui.mode == "controls"
    ui.handle_event(key(pygame.K_RETURN))
    ui.handle_event(key(pygame.K_j))
    assert ui.control_bindings["player1"]["left"] == "j"
    restored = Presentation()
    restored.restore_progress(ui.export_progress())
    assert restored.control_bindings["player1"]["left"] == "j"
    pygame.quit()


def test_touch_layout_calibration_updates_normalized_saved_position():
    pygame.init()
    pygame.display.set_mode((800, 600))
    ui = Presentation()
    ui.mode = "controls"
    ui.handle_event(key(pygame.K_t))
    assert ui.mode == "touch_layout"
    event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(480, 270))
    ui.handle_event(event)
    assert ui.touch_layout["left"] == [0.5, 0.5]
    assert ui._touch_key((480, 270)) == "a"
    restored = Presentation()
    restored.restore_progress(ui.export_progress())
    assert restored.touch_layout["left"] == [0.5, 0.5]
    pygame.quit()



def test_spoken_interface_summary_tracks_menu_selection_and_bindings():
    pygame.init()
    ui = Presentation()
    assert "Orca Adventure" in ui.narration_text()
    ui.mode = "worlds"
    ui.world_index = 1
    assert "Sunken Ruins" in ui.narration_text()
    ui.mode = "controls"
    ui.controls_index = 0
    assert "left is a" in ui.narration_text()
    pygame.quit()



def test_new_game_receives_saved_player_specific_keyboard_maps():
    pygame.init()
    ui = Presentation()
    ui.control_bindings["player1"]["left"] = "j"
    ui.control_bindings["player2"]["left"] = "f"
    game = ui.begin(level=1)
    game.input.press_key("j")
    game.partner_input.press_key("f")
    assert game.input.is_down("left")
    assert game.partner_input.is_down("left")
    assert not game.input.is_down("right")
    pygame.quit()



def test_player_two_touch_controls_route_to_partner_input():
    pygame.init()
    pygame.display.set_mode((800, 600))
    ui = Presentation()
    ui.options["local_coop"] = True
    game = ui.begin(level=1)
    assert game.partner is not None
    pos = (round(ui.touch_layout_player2["left"][0] * 960), round(ui.touch_layout_player2["left"][1] * 540))
    down = pygame.event.Event(pygame.FINGERDOWN, finger_id=23)
    up = pygame.event.Event(pygame.FINGERUP, finger_id=23)
    ui._handle_touch(down, pos, game)
    assert game.partner_input.is_down("left")
    assert not game.input.is_down("left")
    ui._handle_touch(up, pos, game)
    assert not game.partner_input.is_down("left")
    pygame.quit()


def test_player_two_touch_layout_calibration_is_independent_and_persistent():
    pygame.init()
    pygame.display.set_mode((800, 600))
    ui = Presentation()
    ui.mode = "controls"
    ui.controls_player = 1
    ui.handle_event(key(pygame.K_t))
    assert ui.touch_layout_player == 1
    ui.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(600, 270)))
    assert ui.touch_layout_player2["left"] == [0.625, 0.5]
    assert ui.touch_layout["left"] == [0.09, 0.88]
    restored = Presentation()
    restored.restore_progress(ui.export_progress())
    assert restored.touch_layout_player2["left"] == [0.625, 0.5]
    pygame.quit()


def test_game_starts_on_the_title_screen_not_the_atlas():
    assert Presentation().mode == "title"


def test_character_screen_draws_a_portrait_for_every_playable_character():
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    pygame.display.set_mode((960, 540))
    ui = Presentation()
    ui.mode = "character"
    background = (5, 37, 67)
    screen = pygame.Surface((960, 540))
    screen.fill(background)
    ui.draw(screen)
    changed = []
    for index in range(len(CHARACTERS)):
        slot = min(190, (960 - 80) // len(CHARACTERS))
        left = (960 - slot * len(CHARACTERS)) // 2
        card = pygame.Rect(left + index * slot + 6, 92, slot - 12, 112)
        pixels = {screen.get_at((x, y))[:3] for x in range(card.left + 8, card.right - 8, 4) for y in range(card.top + 8, card.bottom - 24, 4)}
        changed.append(len(pixels))
    assert all(count > 3 for count in changed), "each card should contain a drawn sprite, not a flat fill"


def test_title_menu_buttons_are_evenly_spaced_and_fit_the_canvas():
    for large_text in (False, True):
        for resume in (False, True):
            ui = Presentation()
            ui.options["large_text"] = large_text
            ui.resume_available = resume
            rects = [rect for _action, rect in ui.title_button_rects()]
            assert len(rects) == (8 if resume else 7)
            assert all(a.bottom < b.top for a, b in zip(rects, rects[1:])), "buttons must not touch"
            assert rects[0].top > 150 and rects[-1].bottom + 60 <= 540, "footer must fit under the buttons"


def test_title_menu_buttons_respond_to_clicks_arrows_and_hotkeys():
    ui = Presentation()
    actions = dict(ui.title_button_rects())
    ui.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=actions["options"].center))
    assert ui.mode == "options"
    ui.mode = "title"
    ui.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=actions["tides"].center))
    assert ui.mode == "tides"
    ui.mode = "title"
    ui.handle_event(key(pygame.K_DOWN))
    ui.handle_event(key(pygame.K_DOWN))
    ui.handle_event(key(pygame.K_RETURN))
    assert ui.mode == "journal"
    ui.mode = "title"
    ui.handle_event(key(pygame.K_c))
    assert ui.mode == "character"


def test_player_name_can_be_edited_by_clicking_the_name_field():
    pygame.init()
    ui = Presentation()
    ui.mode = "character"
    click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(480, 315))
    ui.handle_event(click)
    assert ui.editing_name is True

    ui.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, mod=pygame.KMOD_CTRL))
    ui.handle_event(pygame.event.Event(pygame.TEXTINPUT, text="Mira"))
    assert ui.profile_name == "Mira"

    ui.handle_event(key(pygame.K_RETURN))
    assert ui.editing_name is False
    assert ui.mode == "character"
    assert ui.export_progress()["profile_name"] == "Mira"
    pygame.quit()




def test_clearing_profile_name_does_not_break_autosave_or_leave_invalid_name():
    from orca_game.save_data import validate_save

    pygame.init()
    ui = Presentation()
    ui.mode = "character"
    ui.editing_name = True

    ui.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, mod=pygame.KMOD_CTRL))
    # The main loop autosaves even during text entry; the exported document
    # must remain valid while the visible field is temporarily empty.
    progress = ui.export_progress()
    assert progress["profile_name"] == "Ocean Explorer"
    assert validate_save(progress) == (True, [])

    ui.handle_event(key(pygame.K_RETURN))
    assert ui.editing_name is False
    assert ui.profile_name == "Ocean Explorer"
    assert validate_save(ui.export_progress()) == (True, [])
    pygame.quit()


def test_whitespace_only_profile_name_is_normalized_and_trimmed():
    from orca_game.save_data import validate_save

    ui = Presentation()
    ui.profile_name = "   "
    assert ui.export_progress()["profile_name"] == "Ocean Explorer"
    ui.profile_name = "  Reef Pilot  "
    assert ui.export_progress()["profile_name"] == "Reef Pilot"
    assert validate_save(ui.export_progress()) == (True, [])


def test_observe_persists_badges_as_soon_as_they_are_collected():
    pygame.init()
    ui = Presentation()
    game = Game(4)
    game.badges.add(4)
    ui.mode = "playing"

    ui.observe(game)

    assert ui.badges == {4}
    assert ui.export_progress()["badges"] == [4]
    pygame.quit()




def test_campaign_hud_shows_profile_wide_badge_total_on_new_level():
    pygame.init()
    ui = Presentation()
    ui.badges.update({1, 4, 21})

    game = ui.begin(level=7)

    assert game.badges == {1, 4, 21}
    assert ("✪", "3/21", "Badges") in build_hud_chips(game)
    pygame.quit()


def test_replaying_a_stage_keeps_its_previously_earned_badge_claimed():
    pygame.init()
    ui = Presentation()
    ui.badges.add(4)

    game = ui.begin(level=4)

    badge_id = next(item.id for item in game.world.collectibles if item.kind == "badge")
    assert 4 in game.badges
    assert badge_id in game.collected_ids
    pygame.quit()


def test_sound_radar_and_sonar_captions_have_independent_persistent_options():
    pygame.init()
    ui = Presentation()
    assert ui.options["sound_radar_enabled"] is True
    assert ui.options["sonar_captions_enabled"] is True
    ui.options["sound_radar_enabled"] = False
    saved = ui.export_progress()
    restored = Presentation()
    restored.restore_progress(saved)
    assert restored.options["sound_radar_enabled"] is False
    assert restored.options["sonar_captions_enabled"] is True
    pygame.quit()



def test_atlas_mouse_click_selects_before_enter_opens_the_briefing():
    pygame.init()
    ui = Presentation()
    ui.mode = "atlas"
    ui.completed_levels.update({1, 2, 3})
    from orca_game.world_map import MAP_RECT, level_position
    size = (960, 540)
    rect = pygame.Rect(round(size[0] * MAP_RECT[0]), round(size[1] * MAP_RECT[1]),
                       round(size[0] * MAP_RECT[2]), round(size[1] * MAP_RECT[3]))
    target_pos = level_position(4, rect)

    ui.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=target_pos))
    assert ui.mode == "atlas"
    assert ui.selected_level == 4
    assert ui.pending_intro_level is None

    ui.handle_event(key(pygame.K_RETURN))
    assert ui.mode == "briefing"
    assert ui.pending_intro_level == 4
    pygame.quit()


def test_atlas_locked_marker_cannot_be_selected_by_mouse():
    pygame.init()
    ui = Presentation()
    ui.mode = "atlas"
    ui.completed_levels.update({1, 2, 3})
    ui.selected_level = 4
    from orca_game.world_map import MAP_RECT, level_position
    size = (960, 540)
    rect = pygame.Rect(round(size[0] * MAP_RECT[0]), round(size[1] * MAP_RECT[1]),
                       round(size[0] * MAP_RECT[2]), round(size[1] * MAP_RECT[3]))
    locked_pos = level_position(7, rect)

    ui.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=locked_pos))
    assert ui.mode == "atlas"
    assert ui.selected_level == 4
    pygame.quit()


def test_atlas_screen_reader_announcement_reports_realm_level_and_guardian_state():
    pygame.init()
    ui = Presentation()
    ui.mode = "atlas"
    first = ui.narration_text()
    assert "Coral Coast, realm 1 of 7" in first
    assert "Level 1, ready to dive" in first
    assert "Guardian seal locked" in first
    assert "Press Enter or Space" in first

    ui.completed_levels.update({1, 2, 3})
    ui.selected_level = 3
    cleared = ui.narration_text()
    assert "Level 3, cleared" in cleared
    assert "Guardian seal broken" in cleared

    ui.selected_level = 4
    next_realm = ui.narration_text()
    assert "Sunken Ruins, realm 2 of 7" in next_realm
    assert "Level 4, ready to dive" in next_realm
    assert "0 of 3 levels cleared in this realm" in next_realm
    pygame.quit()



def test_atlas_keyboard_navigation_selects_unlocked_levels_before_dive():
    pygame.init()
    ui = Presentation()
    ui.mode = "atlas"
    ui.completed_levels.update({1, 2, 3})

    ui.handle_event(key(pygame.K_RIGHT))
    assert ui.selected_level == 2
    ui.handle_event(key(pygame.K_d))
    assert ui.selected_level == 3
    ui.handle_event(key(pygame.K_RIGHT))
    assert ui.selected_level == 4
    ui.handle_event(key(pygame.K_RETURN))
    assert ui.mode == "briefing"
    assert ui.pending_intro_level == 4
    pygame.quit()


def test_expedition_journal_uses_original_creature_and_guardian_sprite_sheets():
    import os
    from orca_game.journal import SPECIES_CATALOG

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    screen = pygame.Surface((960, 540))
    screen.fill((5, 37, 67))
    ui = Presentation()
    ui.mode = "journal"
    ui.journal_species.update({"reef-crab", "coral-warden"})
    font = pygame.font.Font(None, 26)
    small = pygame.font.Font(None, 20)
    title = pygame.font.Font(None, 38)

    # Reef crab maps to the original walker sheet in the species catalogue.
    ui.journal_scroll = 0
    ui._draw_journal(screen, title, font, small, (225, 240, 245), (90, 220, 195), (130, 155, 170))
    assert ui._journal_enemy_sheets is not None
    assert "walker" in ui._journal_enemy_sheets._frames, ui._journal_enemy_sheets.errors
    assert ui._journal_enemy_sheets._frames["walker"][0][0].get_bounding_rect().width > 0

    # The guardian entry uses the original Coral Warden boss sheet.
    screen.fill((5, 37, 67))
    ui.journal_scroll = next(
        index for index, entry in enumerate(SPECIES_CATALOG)
        if entry[0] == "coral-warden"
    )
    ui._draw_journal(screen, title, font, small, (225, 240, 245), (90, 220, 195), (130, 155, 170))
    assert ui._journal_boss_sheets is not None
    assert "coral-warden" in ui._journal_boss_sheets._frames
    assert ui._journal_boss_sheets._frames["coral-warden"][0][0].get_bounding_rect().width > 0

    # Realm reward artwork remains vector-drawn and does not rely on font glyphs.
    reward_region = pygame.Rect(960 // 2 - 166, 185, 28, 28)
    reward_pixels = sum(
        1 for x in range(reward_region.left, reward_region.right)
        for y in range(reward_region.top, reward_region.bottom)
        if screen.get_at((x, y))[:3] != (5, 37, 67)
    )
    assert reward_pixels > 8
    pygame.quit()

def test_gta6_profile_name_unlocks_campaign_echo_and_convergence_without_clears():
    from orca_game.world_map import unlocked_campaign_levels

    pygame.init()
    ui = Presentation()
    ui.mode = "character"
    ui.editing_name = True
    ui.profile_name = "gta6"
    ui.handle_event(key(pygame.K_RETURN))

    assert ui.cheat_unlocked is True
    assert ui.badges == set(range(1, 22))
    assert ui.bonus_unlocked is True
    assert ui.echo_cleared == set()
    assert unlocked_campaign_levels(ui.completed_levels, all_unlocked=ui.cheat_unlocked) == list(range(1, 22))
    assert ui.completed_levels == set()
    assert ui.hard_completed_levels == set()
    assert ui.orcalord_unlocked is False

    ui.mode = "playing"
    restored = Presentation()
    restored.restore_progress(ui.export_progress())
    assert restored.cheat_unlocked is True
    assert restored.badges == set(range(1, 22))
    assert restored.echo_cleared == set()
    assert restored.hard_completed_levels == set()
    assert restored.orcalord_unlocked is False

    ui.mode = "stages"
    ui.echo_mode = True
    ui.stage_index = 7
    convergence = ui._start_selected_stage()
    assert convergence is not None and convergence.is_convergence
    pygame.quit()

def test_saved_gta6_profile_name_reapplies_all_unlocks_without_cheat_flag():
    from orca_game.world_map import unlocked_campaign_levels

    pygame.init()
    source = Presentation()
    saved = source.export_progress()
    saved["profile_name"] = "  GtA6  "
    saved["cheat_unlocked"] = False
    saved["badges"] = []

    restored = Presentation()
    restored.restore_progress(saved)

    assert restored.profile_name == "  GtA6  "
    assert restored.cheat_unlocked is True
    assert restored.badges == set(range(1, 22))
    assert restored.bonus_unlocked is True
    assert unlocked_campaign_levels(restored.completed_levels, all_unlocked=restored.cheat_unlocked) == list(range(1, 22))
    # The cheat grants access, not fabricated campaign/hard clears.
    assert restored.completed_levels == set()
    assert restored.hard_completed_levels == set()
    assert restored.orcalord_unlocked is False
    pygame.quit()


def test_campaign_best_time_tracks_fastest_completion_and_round_trips():
    pygame.init()
    ui = Presentation()

    first = ui.begin(level=4)
    first.score = 2100
    first.elapsed_seconds = 42.75
    first.level_complete = True
    ui.observe(first)
    assert ui.records["4"] == {
        "best_score": 2100, "completions": 1, "best_time": 42.75,
    }

    ui.mode = "playing"
    slower = ui.begin(level=4)
    slower.score = 1900
    slower.elapsed_seconds = 51.0
    slower.level_complete = True
    ui.observe(slower)
    assert ui.records["4"]["best_time"] == 42.75
    assert ui.records["4"]["completions"] == 2

    ui.mode = "playing"
    faster = ui.begin(level=4)
    faster.score = 2400
    faster.elapsed_seconds = 37.5
    faster.level_complete = True
    ui.observe(faster)
    assert ui.records["4"]["best_time"] == 37.5
    assert ui.records["4"]["best_score"] == 2400
    assert ui.records["4"]["completions"] == 3

    restored = Presentation()
    restored.restore_progress(ui.export_progress())
    assert restored.records["4"]["best_time"] == 37.5
    pygame.quit()


def test_old_campaign_record_without_best_time_remains_compatible():
    ui = Presentation()
    ui.completed_levels = {2}
    ui.records = {"2": {"best_score": 900, "completions": 1}}
    restored = Presentation()
    restored.restore_progress(ui.export_progress())
    assert restored.records["2"] == {"best_score": 900, "completions": 1}



def test_atlas_footer_journal_button_returns_to_atlas():
    pygame.init()
    ui = Presentation()
    ui.mode = "atlas"
    click_journal = pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, button=1, pos=(120, 520),
    )

    ui.handle_event(click_journal)

    assert ui.mode == "journal"
    assert ui.journal_return_mode == "atlas"
    ui.handle_event(key(pygame.K_ESCAPE))
    assert ui.mode == "atlas"
    pygame.quit()

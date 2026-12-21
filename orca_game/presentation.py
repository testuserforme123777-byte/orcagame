"""Title, profile, accessibility, recovery and touch presentation flows."""

from __future__ import annotations

import math
import pygame

from .config import WINDOW_HEIGHT, WINDOW_WIDTH
from .game import Game
from .models import Player
from .sprite_manifest import SUPPORTED_CHARACTERS
from .sprites import CharacterSpriteSheets
from .enemy_sprites import EnemySpriteSheets
from .boss_sprites import BossSpriteSheets
from .visuals import PALETTES
from .tide_trials import TIERS, generate_tide_trial
from .save_data import DEFAULT_CONTROL_BINDINGS, DEFAULT_TOUCH_LAYOUT, DEFAULT_TOUCH_LAYOUT_PLAYER2
from .world_map import draw_world_map, hit_test_world_map, unlocked_campaign_levels
from .journal import SPECIES_CATALOG, REALM_REWARDS, realm_progress, sanitize_species_ids
from .level_introductions import LEVEL_INTRODUCTIONS

WORLDS = (
    ("Coral Coast", 1, 3),
    ("Sunken Ruins", 4, 6),
    ("Deep Sea Trench", 7, 9),
    ("Kelp Forest", 10, 12),
    ("Arctic Ice Shelf", 13, 15),
    ("Hadal Depths", 16, 18),
    ("Nordic Realms", 19, 21),
)
CHARACTERS = tuple(SUPPORTED_CHARACTERS)
PROFILE_PALETTES = ("classic", "arctic", "coral", "kelp", "twilight")
PROFILE_TITLES = ("Ocean Explorer", "Reef Guardian", "Current Keeper", "Echo Seeker", "Tide Champion", "Wayfinder", "Tidecaller", "Abyss Champion")
TRAIL_STYLES = ("none", "bubbles", "stardust", "coral")
VICTORY_EFFECTS = ("aurora", "burst", "bubbles")


TITLE_ITEMS = (
    ("play", "Expedition World Map", "ENTER"),
    ("custom_levels", "Custom Levels", "U"),
    ("resume", "Resume Last Run", "R"),
    ("journal", "Expedition Journal", "J"),
    ("badges", "Badge Collection", "B"),
    ("character", "Character & Profile", "C"),
    ("options", "Accessibility, Co-op & Options", "O"),
    ("tides", "Daily Tide Trials", "T"),
)
TITLE_HOTKEYS = {
    "custom_levels": pygame.K_u, "journal": pygame.K_j, "badges": pygame.K_b, "character": pygame.K_c, "options": pygame.K_o, "tides": pygame.K_t,
}


class Presentation:
    """Small state machine for all front-end and between-stage screens."""

    def __init__(self) -> None:
        self.mode = "title"
        self._portrait_sheets: CharacterSpriteSheets | None = None
        self._journal_enemy_sheets: EnemySpriteSheets | None = None
        self._journal_boss_sheets: BossSpriteSheets | None = None
        self.title_index_selected = 0
        self.world_index = 0
        self.stage_index = 0
        self.selected_level = 1
        self.pending_intro_level: int | None = None
        self.custom_level_entries: list[dict] = []
        self.custom_level_index = 0
        self.custom_levels_return_mode = "title"
        self.pending_custom_level_path: str | None = None
        self.custom_run_active = False
        self.echo_mode = False
        self.echo_cleared: set[int] = set()
        self.convergence_complete = False
        self.completed_levels: set[int] = set()
        self.easy_completed_levels: set[int] = set()
        self.badges: set[int] = set()
        self.hard_completed_levels: set[int] = set()
        self.explorer_completed_levels: set[int] = set()
        self.orcalord_unlocked = False
        self.cheat_unlocked = False
        self.orcalord_notice_pending = False
        self.journal_species: set[str] = set()
        self.journal_return_mode = "title"
        self.journal_realm_index = 0
        self.journal_scroll = 0
        self.records: dict[str, dict[str, int | float | None]] = {}
        self.save_notice = ""
        self.resume_available = False
        self.character_index = 0
        self.profile_name = "Ocean Explorer"
        self.profile_title = "Ocean Explorer"
        self.profile_palette = "classic"
        self.trail_style = "bubbles"
        self.victory_effect = "aurora"
        self.palette_index = 0
        self.title_index = 0
        self.trail_index = 1
        self.effect_index = 0
        self.palette = "ocean"
        self.editing_name = False
        self.tide_tier_index = 0
        self.tide_results: dict[str, dict[str, int]] = {}
        self.difficulty_index = 0
        self.difficulties = ("easy", "hard", "explorer")
        self.options = {
            "high_contrast": False,
            "large_text": False,
            "reduced_motion": False,
            "touch_controls": False,
            "sonar_hints": True,
            "local_coop": False,
            "music_enabled": True,
            "sound_enabled": True,
            "sound_radar_enabled": True,
            "sonar_captions_enabled": True,
            "screen_reader": False,
        }
        self.option_index = 0
        self.options_return_mode = "title"
        self.option_names = (
            ("high_contrast", "High-contrast interface"),
            ("large_text", "Larger menu and HUD text"),
            ("reduced_motion", "Reduced motion effects"),
            ("touch_controls", "On-screen touch controls"),
            ("sonar_hints", "Extra sonar guidance"),
            ("local_coop", "Local co-op (two players)"),
            ("music_enabled", "Background music"),
            ("sound_enabled", "Sound effects"),
            ("sound_radar_enabled", "Sound radar (positional ticks & edge markers)"),
            ("sonar_captions_enabled", "Sonar direction/distance captions"),
            ("screen_reader", "Spoken interface narration (desktop)"),
        )
        self._last_deaths = 0
        self._touches: dict[object, tuple[str, str]] = {}
        self._mouse_key: tuple[str, str] | None = None
        self.control_bindings = {player: dict(values) for player, values in DEFAULT_CONTROL_BINDINGS.items()}
        self.touch_layout = {name: list(point) for name, point in DEFAULT_TOUCH_LAYOUT.items()}
        self.touch_layout_player2 = {name: list(point) for name, point in DEFAULT_TOUCH_LAYOUT_PLAYER2.items()}
        self.touch_layout_player = 0
        self.controls_player = 0
        self.controls_index = 0
        self.binding_capture = False
        self.touch_layout_index = 0
        self.touch_layout_capture = False
        self.touch_action_names = ("left", "right", "down", "up", "shoot", "interact", "sonar")

    @property
    def character(self) -> str:
        return CHARACTERS[self.character_index % len(CHARACTERS)]

    @property
    def difficulty(self) -> str:
        return self.difficulties[self.difficulty_index]

    @property
    def bonus_unlocked(self) -> bool:
        """Echo content unlocks only after all 21 campaign badges are collected."""
        return set(range(1, 22)).issubset(self.badges)

    def _apply_gta6_cheat(self) -> None:
        """Grant access without fabricating campaign clears or Hard completions."""
        self.cheat_unlocked = True
        self.badges.update(range(1, 22))
        self.save_notice = "GTA6 CHEAT ENABLED — all campaign and bonus content unlocked."

    def begin(self, *, level: int | None = None, bonus: int | None = None) -> Game:
        game = Game(level_number=level or 1, difficulty=self.difficulty, bonus_stage=bonus, coop=self.options["local_coop"])
        if not game.is_bonus and not game.is_tide_trial:
            # The gameplay HUD reads Game.badges; seed it with the profile-wide
            # campaign collection so its total matches the Badge Collection page.
            game.badges.update(self.badges)
        if not game.is_bonus and game.world.number in self.badges:
            game.badges.add(game.world.number)
            badge_id = next((item.id for item in game.world.collectibles if item.kind == "badge"), None)
            if badge_id is not None:
                game.collected_ids.add(badge_id)
        game.input.configure_bindings(self.control_bindings["player1"])
        game.partner_input.configure_bindings(self.control_bindings["player2"])
        game.select_character(self.character)
        if game.partner is not None:
            game.partner.character_type = {"orca": "raccoon", "raccoon": "orca", "octopus": "fox", "fox": "octopus"}[self.character]
        game.journal_discovered = set(self.journal_species)
        game.profile_name = self.profile_name
        game.profile_title = self.profile_title
        game.profile_palette = self.profile_palette
        game.trail_style = self.trail_style
        game.victory_effect = self.victory_effect
        game.accessibility = {**self.options, "palette": self.palette}
        self.mode = "playing"
        self._last_deaths = game.deaths
        return game

    def export_progress(self) -> dict:
        """Return the portable profile/progression document (no transient runtime state)."""
        from .save_data import SAVE_VERSION
        # Autosave runs while the name field is being edited. Never emit an
        # invalid blank/whitespace-only profile while the user is clearing it.
        profile_name = self.profile_name.strip()[:24] or "Ocean Explorer"
        return {
            "version": SAVE_VERSION,
            "profile_name": profile_name,
            "profile_title": self.profile_title,
            "profile_palette": self.profile_palette,
            "trail_style": self.trail_style,
            "victory_effect": self.victory_effect,
            "palette": self.palette,
            "tide_records": {key: dict(value) for key, value in self.tide_results.items()},
            "character": self.character,
            "difficulty": self.difficulty,
            "options": dict(self.options),
            "control_bindings": {player: dict(values) for player, values in self.control_bindings.items()},
            "touch_layout": {name: list(point) for name, point in self.touch_layout.items()},
            "touch_layout_player2": {name: list(point) for name, point in self.touch_layout_player2.items()},
            "completed_levels": sorted(self.completed_levels),
            "easy_completed_levels": sorted(self.easy_completed_levels),
            "badges": sorted(self.badges),
            "hard_completed_levels": sorted(self.hard_completed_levels),
            "explorer_completed_levels": sorted(self.explorer_completed_levels),
            "orcalord_unlocked": self.orcalord_unlocked,
            "cheat_unlocked": self.cheat_unlocked,
            "journal_species": sorted(self.journal_species),
            "echo_cleared": sorted(self.echo_cleared),
            "convergence_complete": self.convergence_complete,
            "records": {key: dict(value) for key, value in self.records.items()},
        }

    def restore_progress(self, data: dict) -> None:
        """Apply a document only after SaveDataStore has migrated and validated it."""
        self.profile_name = data["profile_name"]
        self.profile_title = data.get("profile_title", "Ocean Explorer")
        self.profile_palette = data.get("profile_palette", "classic")
        self.palette_index = PROFILE_PALETTES.index(self.profile_palette)
        self.trail_style = data.get("trail_style", "bubbles")
        self.trail_index = TRAIL_STYLES.index(self.trail_style)
        self.victory_effect = data.get("victory_effect", "aurora")
        self.effect_index = VICTORY_EFFECTS.index(self.victory_effect)
        self.title_index = PROFILE_TITLES.index(self.profile_title)
        self.palette = data.get("palette", "ocean")
        self.tide_results = {key: dict(value) for key, value in data.get("tide_records", {}).items()}
        self.character_index = CHARACTERS.index(data["character"])
        self.difficulty_index = self.difficulties.index(data["difficulty"])
        self.options = dict(data["options"])
        self.control_bindings = {player: dict(values) for player, values in data.get("control_bindings", DEFAULT_CONTROL_BINDINGS).items()}
        self.touch_layout = {name: list(point) for name, point in data.get("touch_layout", DEFAULT_TOUCH_LAYOUT).items()}
        self.touch_layout_player2 = {name: list(point) for name, point in data.get("touch_layout_player2", DEFAULT_TOUCH_LAYOUT_PLAYER2).items()}
        self.completed_levels = set(data["completed_levels"])
        self.easy_completed_levels = set(data.get("easy_completed_levels", self.completed_levels - set(data.get("hard_completed_levels", []))))
        self.badges = set(data.get("badges", []))
        self.hard_completed_levels = set(data.get("hard_completed_levels", []))
        self.explorer_completed_levels = set(data.get("explorer_completed_levels", []))
        self.orcalord_unlocked = bool(data.get("orcalord_unlocked", False)) or self.hard_completed_levels == set(range(1, 22))
        self.cheat_unlocked = data.get("cheat_unlocked", False) is True
        # Older saves may contain the GTA6 profile name without the persisted
        # cheat flag. The name itself is the unlock code, so always re-derive
        # its grants when loading a profile.
        if self.profile_name.strip().casefold() == "gta6":
            self._apply_gta6_cheat()
        self.orcalord_notice_pending = False
        self.journal_species = set(sanitize_species_ids(data.get("journal_species", [])))
        self.echo_cleared = set(data["echo_cleared"])
        self.convergence_complete = data["convergence_complete"]
        self.records = {key: dict(value) for key, value in data["records"].items()}

    def observe(self, game: Game) -> None:
        if self.mode != "playing":
            return
        self.badges.update(
            badge for badge in getattr(game, "badges", set())
            if type(badge) is int and 1 <= badge <= 21
        )
        for event in getattr(game, "journal_events", []):
            self.journal_species.add(event["id"])
        game.journal_events.clear()
        if game.level_complete:
            if getattr(game, "is_tide_trial", False):
                trial = game.tide_trial
                key = f"{trial['date'] or trial['seed']}:{trial['tier']}"
                result = self.tide_results.setdefault(key, {"best_time_ms": 0, "clears": 0})
                elapsed = max(1, round(game.elapsed_seconds * 1000))
                result["best_time_ms"] = elapsed if not result["best_time_ms"] else min(result["best_time_ms"], elapsed)
                result["clears"] += 1
            elif game.is_bonus and game.bonus_stage in range(1, 8):
                self.echo_cleared.add(game.bonus_stage)
            elif game.is_convergence:
                self.convergence_complete = True
            elif not game.is_bonus:
                level = game.world.number
                self.completed_levels.add(level)
                if game.difficulty == "hard":
                    self.hard_completed_levels.add(level)
                elif game.difficulty == "explorer":
                    self.explorer_completed_levels.add(level)
                else:
                    self.easy_completed_levels.add(level)
                key = str(level)
                record = self.records.setdefault(
                    key, {"best_score": 0, "completions": 0, "best_time": None}
                )
                record.setdefault("best_time", None)
                record["best_score"] = max(record["best_score"], int(game.score))
                record["completions"] += 1
                elapsed = game.elapsed_seconds
                if (type(elapsed) in (int, float) and elapsed >= 0
                        and (type(elapsed) is int or math.isfinite(elapsed))):
                    best_time = record["best_time"]
                    record["best_time"] = elapsed if best_time is None else min(best_time, elapsed)
            if not self.orcalord_unlocked and self.hard_completed_levels == set(range(1, 22)):
                self.orcalord_unlocked = True
                self.orcalord_notice_pending = True
                self.save_notice = "ORCALORD ACCESS UNLOCKED — all 21 levels cleared on Hard."
            self.mode = "victory"
        elif game.deaths > self._last_deaths:
            self._last_deaths = game.deaths
            self.mode = "recovery"

    def _start_tide_trial(self) -> Game:
        trial = generate_tide_trial(TIERS[self.tide_tier_index])
        game = Game(tide_trial=trial, difficulty=self.difficulty, coop=self.options["local_coop"])
        game.journal_discovered = set(self.journal_species)
        game.input.configure_bindings(self.control_bindings["player1"])
        game.partner_input.configure_bindings(self.control_bindings["player2"])
        game.select_character(self.character)
        game.profile_name = self.profile_name
        game.profile_title = self.profile_title
        game.accessibility = {**self.options, "palette": self.palette}
        self.mode = "playing"
        self._last_deaths = game.deaths
        return game

    def request_campaign_level(self, level: int) -> None:
        """Show the source-authored briefing before constructing a campaign stage."""
        if not 1 <= level <= len(LEVEL_INTRODUCTIONS):
            raise ValueError(f"Campaign level must be between 1 and {len(LEVEL_INTRODUCTIONS)}")
        self.pending_intro_level = level
        self.selected_level = level
        self.mode = "briefing"

    def _start_selected_stage(self) -> Game | None:
        if self.echo_mode:
            if not self.bonus_unlocked:
                self.save_notice = (
                    f"Collect all 21 campaign badges to unlock the Echo bonus realms ({len(self.badges)}/21)."
                )
                return None
            if self.stage_index == 7 and len(self.echo_cleared) < 7 and not self.cheat_unlocked:
                self.save_notice = (
                    f"Defeat all seven Echo guardians to unlock The Convergence "
                    f"({len(self.echo_cleared)}/7)."
                )
                return None
            return self.begin(bonus=self.stage_index + 1)
        _, first, last = WORLDS[self.world_index]
        level = max(first, min(last, first + self.stage_index))
        self.request_campaign_level(level)
        return None


    def handle_event(self, event: pygame.event.Event, game: Game | None = None) -> Game | None:
        """Handle menu navigation and gameplay touch/mouse virtual buttons."""
        if event.type == pygame.TEXTINPUT and self.mode == "character" and self.editing_name:
            self.profile_name = (self.profile_name + event.text)[:24]
            return None

        if event.type in (pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION):
            width, height = (WINDOW_WIDTH, WINDOW_HEIGHT)
            pos = (int(event.x * width), int(event.y * height))
            if self.mode == "touch_layout" and event.type == pygame.FINGERDOWN:
                self._set_touch_position(pos)
            elif self.mode == "playing" and self.options["touch_controls"] and game is not None:
                self._handle_touch(event, pos, game)
            elif event.type == pygame.FINGERDOWN:
                return self._menu_click(pos, game)
            return None

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.mode == "touch_layout":
                self._set_touch_position(event.pos)
            elif self.mode == "playing" and self.options["touch_controls"] and game is not None:
                self._mouse_key = self._touch_binding(event.pos)
                if self._mouse_key:
                    self._input_for_touch_player(game, self._mouse_key[0]).press_key(self._mouse_key[1])
            else:
                return self._menu_click(event.pos, game)
            return None
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if game is not None and self._mouse_key:
                self._input_for_touch_player(game, self._mouse_key[0]).release_key(self._mouse_key[1])
            self._mouse_key = None
            return None

        if event.type == pygame.KEYDOWN:
            key = event.key
            if self.mode == "controls" and self.binding_capture:
                if key != pygame.K_ESCAPE:
                    player = "player1" if self.controls_player == 0 else "player2"
                    other_player = "player2" if player == "player1" else "player1"
                    action = tuple(DEFAULT_CONTROL_BINDINGS[player])[self.controls_index]
                    key_name = pygame.key.name(key).lower()
                    reserved = {"escape", "p", "o", "r", "t", "1", "2", "3", "4"}
                    reserved.update(f"f{number}" for number in range(1, 22))
                    if key_name in reserved:
                        self.save_notice = f"{key_name.upper()} is reserved by a game or menu shortcut."
                    elif key_name in self.control_bindings[other_player].values():
                        self.save_notice = f"{key_name.upper()} is already assigned to Player {2 if other_player == 'player2' else 1}."
                    else:
                        previous = next((name for name, value in self.control_bindings[player].items() if value == key_name), None)
                        old_key = self.control_bindings[player][action]
                        self.control_bindings[player][action] = key_name
                        if previous is not None and previous != action:
                            self.control_bindings[player][previous] = old_key
                        self.save_notice = f"Player {self.controls_player + 1}: {action.replace('_', ' ')} bound to {key_name.upper()}."
                self.binding_capture = False
                return None
            if self.mode == "controls":
                actions = tuple(DEFAULT_CONTROL_BINDINGS["player1"])
                if key == pygame.K_ESCAPE:
                    self.mode = self.options_return_mode
                elif key == pygame.K_TAB:
                    self.controls_player = 1 - self.controls_player
                    self.controls_index = 0
                elif key in (pygame.K_UP, pygame.K_w):
                    self.controls_index = (self.controls_index - 1) % len(actions)
                elif key in (pygame.K_DOWN, pygame.K_s):
                    self.controls_index = (self.controls_index + 1) % len(actions)
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.binding_capture = True
                elif key == pygame.K_t:
                    self.mode = "touch_layout"
                    self.touch_layout_capture = True
                    self.touch_layout_player = self.controls_player
                elif key == pygame.K_r:
                    player = "player1" if self.controls_player == 0 else "player2"
                    self.control_bindings[player] = dict(DEFAULT_CONTROL_BINDINGS[player])
                return None
            if self.mode == "touch_layout":
                if key == pygame.K_ESCAPE:
                    self.mode = "controls"
                    self.touch_layout_capture = False
                elif key == pygame.K_TAB:
                    self.touch_layout_player = 1 - self.touch_layout_player
                elif key in (pygame.K_LEFT, pygame.K_UP):
                    self.touch_layout_index = (self.touch_layout_index - 1) % len(self.touch_action_names)
                elif key in (pygame.K_RIGHT, pygame.K_DOWN):
                    self.touch_layout_index = (self.touch_layout_index + 1) % len(self.touch_action_names)
                return None
            if self.mode == "custom_levels":
                if key == pygame.K_ESCAPE:
                    self.mode = self.custom_levels_return_mode
                elif key in (pygame.K_UP, pygame.K_w):
                    self.custom_level_index = max(0, self.custom_level_index - 1)
                elif key in (pygame.K_DOWN, pygame.K_s):
                    self.custom_level_index = min(max(0, len(self.custom_level_entries) - 1), self.custom_level_index + 1)
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.request_custom_level()
                return None
            if self.mode == "badges":
                if key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    self.mode = "title"
            elif self.mode == "journal":
                if key == pygame.K_ESCAPE:
                    self.mode = self.journal_return_mode
                elif key in (pygame.K_LEFT, pygame.K_a):
                    self.journal_realm_index = (self.journal_realm_index - 1) % len(REALM_REWARDS)
                    self.journal_scroll = 0
                elif key in (pygame.K_RIGHT, pygame.K_d):
                    self.journal_realm_index = (self.journal_realm_index + 1) % len(REALM_REWARDS)
                    self.journal_scroll = 0
                elif key in (pygame.K_UP, pygame.K_w):
                    self.journal_scroll = max(0, self.journal_scroll - 1)
                elif key in (pygame.K_DOWN, pygame.K_s):
                    realm = REALM_REWARDS[self.journal_realm_index][0]
                    count = sum(entry[2] == realm for entry in SPECIES_CATALOG)
                    self.journal_scroll = min(max(0, count - 4), self.journal_scroll + 1)
            elif self.mode == "briefing":
                if key in (pygame.K_RETURN, pygame.K_SPACE):
                    level = self.pending_intro_level
                    self.pending_intro_level = None
                    return self.begin(level=level) if level is not None else None
                if key == pygame.K_ESCAPE:
                    self.pending_intro_level = None
                    self.mode = "atlas"
            elif self.mode == "atlas":
                unlocked = unlocked_campaign_levels(self.completed_levels, all_unlocked=self.cheat_unlocked)
                if key in (pygame.K_LEFT, pygame.K_a):
                    self.selected_level = unlocked[(unlocked.index(self.selected_level) - 1) % len(unlocked)] if self.selected_level in unlocked else unlocked[-1]
                elif key in (pygame.K_RIGHT, pygame.K_d):
                    self.selected_level = unlocked[(unlocked.index(self.selected_level) + 1) % len(unlocked)] if self.selected_level in unlocked else unlocked[0]
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.request_campaign_level(self.selected_level)
                elif key == pygame.K_ESCAPE:
                    self.mode = "title"
                elif key == pygame.K_j:
                    self.journal_return_mode = "atlas"
                    self.journal_realm_index = 0
                    self.journal_scroll = 0
                    self.mode = "journal"
                elif key == pygame.K_u:
                    self.open_custom_levels("atlas")
            elif self.mode == "title":
                actions = [action for action, _rect in self.title_button_rects()]
                if key in (pygame.K_DOWN, pygame.K_s):
                    self.title_index_selected = (self.title_index_selected + 1) % len(actions)
                elif key in (pygame.K_UP, pygame.K_w):
                    self.title_index_selected = (self.title_index_selected - 1) % len(actions)
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._activate_title_action(actions[self.title_index_selected % len(actions)])
                else:
                    for action, hotkey in TITLE_HOTKEYS.items():
                        if key == hotkey:
                            self._activate_title_action(action)
            elif self.mode == "worlds":
                if key in (pygame.K_LEFT, pygame.K_a):
                    self.world_index = (self.world_index - 1) % len(WORLDS)
                elif key in (pygame.K_RIGHT, pygame.K_d):
                    self.world_index = (self.world_index + 1) % len(WORLDS)
                elif key == pygame.K_TAB:
                    self.echo_mode = not self.echo_mode
                    self.stage_index = 0
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    # The graphical atlas is the campaign stage selector.
                    self.mode = "atlas"
                elif key == pygame.K_c:
                    self.mode = "character"
                elif key == pygame.K_o:
                    self.options_return_mode = "worlds"
                    self.mode = "options"
                elif key == pygame.K_ESCAPE:
                    self.mode = "title"
            elif self.mode == "stages":
                count = 8 if self.echo_mode else 3
                if key in (pygame.K_LEFT, pygame.K_a):
                    self.stage_index = (self.stage_index - 1) % count
                elif key in (pygame.K_RIGHT, pygame.K_d):
                    self.stage_index = (self.stage_index + 1) % count
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    return self._start_selected_stage()
                elif key == pygame.K_TAB:
                    self.echo_mode = not self.echo_mode
                    self.stage_index = 0
                    self.mode = "worlds"
                elif key == pygame.K_ESCAPE:
                    self.mode = "worlds" if self.echo_mode else "atlas"
            elif self.mode == "tides":
                if key in (pygame.K_LEFT, pygame.K_a):
                    self.tide_tier_index = (self.tide_tier_index - 1) % len(TIERS)
                elif key in (pygame.K_RIGHT, pygame.K_d):
                    self.tide_tier_index = (self.tide_tier_index + 1) % len(TIERS)
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    return self._start_tide_trial()
                elif key == pygame.K_ESCAPE:
                    self.mode = "title"
            elif self.mode == "character":
                if self.editing_name:
                    if key == pygame.K_BACKSPACE:
                        self.profile_name = self.profile_name[:-1]
                    elif key == pygame.K_a and event.mod & pygame.KMOD_CTRL:
                        self.profile_name = ""
                    elif key in (pygame.K_RETURN, pygame.K_ESCAPE):
                        self.profile_name = self.profile_name.strip()[:24] or "Ocean Explorer"
                        if key == pygame.K_RETURN and self.profile_name.upper() == "GTA6":
                            self._apply_gta6_cheat()
                        self.editing_name = False
                        pygame.key.stop_text_input()
                    return None
                if key == pygame.K_LEFT:
                    self.character_index = (self.character_index - 1) % len(CHARACTERS)
                elif key == pygame.K_RIGHT:
                    self.character_index = (self.character_index + 1) % len(CHARACTERS)
                elif key == pygame.K_p:
                    self.palette_index = (self.palette_index + 1) % len(PROFILE_PALETTES)
                    self.profile_palette = PROFILE_PALETTES[self.palette_index]
                elif key == pygame.K_t:
                    self.title_index = (self.title_index + 1) % len(PROFILE_TITLES)
                    self.profile_title = PROFILE_TITLES[self.title_index]
                elif key == pygame.K_v:
                    self.trail_index = (self.trail_index + 1) % len(TRAIL_STYLES)
                    self.trail_style = TRAIL_STYLES[self.trail_index]
                elif key == pygame.K_e:
                    self.effect_index = (self.effect_index + 1) % len(VICTORY_EFFECTS)
                    self.victory_effect = VICTORY_EFFECTS[self.effect_index]
                elif key == pygame.K_n:
                    self.editing_name = True
                    pygame.key.start_text_input()
                elif key == pygame.K_RETURN:
                    self.mode = "title"
                elif key == pygame.K_ESCAPE:
                    self.mode = "title"
            elif self.mode == "options":
                if key == pygame.K_k:
                    self.mode = "controls"
                    self.controls_index = 0
                elif key in (pygame.K_UP, pygame.K_w):
                    self.option_index = (self.option_index - 1) % (len(self.option_names) + 1)
                elif key in (pygame.K_DOWN, pygame.K_s):
                    self.option_index = (self.option_index + 1) % (len(self.option_names) + 1)
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    if self.option_index == len(self.option_names):
                        self.difficulty_index = (self.difficulty_index + 1) % len(self.difficulties)
                    else:
                        name = self.option_names[self.option_index][0]
                        self.options[name] = not self.options[name]
                elif key == pygame.K_ESCAPE:
                    self.mode = self.options_return_mode
            elif self.mode == "playing":
                if key == pygame.K_ESCAPE or key == pygame.K_p:
                    self.mode = "pause"
                    game.input.release_all()
                    game.partner_input.release_all()
                    self._touches.clear()
                elif key == pygame.K_o:
                    self.options_return_mode = "playing"
                    self.mode = "options"
                    game.input.release_all()
                    self._touches.clear()
            elif self.mode == "pause":
                if key in (pygame.K_ESCAPE, pygame.K_p, pygame.K_RETURN, pygame.K_SPACE):
                    self.mode = "playing"
                elif key == pygame.K_m:
                    self.mode = "custom_levels" if self.custom_run_active else "title"
                elif key == pygame.K_r and game is not None:
                    if getattr(game, "is_tide_trial", False):
                        return self._start_tide_trial()
                    return self.begin(level=game.world.number if not game.is_bonus else None,
                                      bonus=game.bonus_stage if game.is_bonus else None)
                elif key == pygame.K_o:
                    self.options_return_mode = "pause"
                    self.mode = "options"
            elif self.mode == "recovery":
                if key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.mode = "playing"
                elif key == pygame.K_r and game is not None:
                    if getattr(game, "is_tide_trial", False):
                        return self._start_tide_trial()
                    return self.begin(level=game.world.number if not game.is_bonus else None,
                                      bonus=game.bonus_stage if game.is_bonus else None)
                elif key == pygame.K_m:
                    self.mode = "title"
            elif self.mode == "victory":
                if self.custom_run_active and key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE, pygame.K_m):
                    self.mode = "custom_levels"
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    if game is not None and getattr(game, "is_tide_trial", False):
                        self.mode = "tides"
                    elif game is not None and not game.is_bonus and game.world.number < 21:
                        self.request_campaign_level(game.world.number + 1)
                    elif game is not None and game.is_bonus and game.bonus_stage <= 7:
                        self.echo_mode = True
                        self.stage_index = game.bonus_stage
                        self.mode = "stages"
                    else:
                        self.mode = "worlds" if game is not None and game.is_bonus else "atlas"
                elif key == pygame.K_m:
                    self.mode = "title"
                elif key == pygame.K_ESCAPE:
                    self.mode = "worlds" if game is not None and game.is_bonus else "atlas"
        elif event.type == pygame.KEYUP and self.mode != "playing" and game is not None:
            game.input.release_key(pygame.key.name(event.key))
        return None

    def _input_for_touch_player(self, game: Game, player: str):
        return game.input if player == "player1" else game.partner_input

    def _handle_touch(self, event: pygame.event.Event, pos: tuple[int, int], game: Game) -> None:
        finger = getattr(event, "finger_id", 0)
        if event.type == pygame.FINGERDOWN:
            binding = self._touch_binding(pos)
            if binding:
                player, key = binding
                self._touches[finger] = binding
                self._input_for_touch_player(game, player).press_key(key)
        elif event.type == pygame.FINGERUP:
            binding = self._touches.pop(finger, None)
            if binding:
                player, key = binding
                self._input_for_touch_player(game, player).release_key(key)
        elif event.type == pygame.FINGERMOTION:
            old = self._touches.get(finger)
            new = self._touch_binding(pos)
            if old != new:
                if old:
                    self._input_for_touch_player(game, old[0]).release_key(old[1])
                if new:
                    self._input_for_touch_player(game, new[0]).press_key(new[1])
                    self._touches[finger] = new
                else:
                    self._touches.pop(finger, None)

    def _touch_binding(self, pos: tuple[int, int]) -> tuple[str, str] | None:
        x, y = pos
        width, height = (WINDOW_WIDTH, WINDOW_HEIGHT)
        radius = min(37, max(20, round(min(width, height) * 0.06)))
        players = ("player1", "player2") if self.options["local_coop"] else ("player1",)
        layouts = {"player1": self.touch_layout, "player2": self.touch_layout_player2}
        candidates = []
        for player in players:
            for name in self.touch_action_names:
                bx = round(layouts[player][name][0] * width)
                by = round(layouts[player][name][1] * height)
                distance = (x - bx) ** 2 + (y - by) ** 2
                if distance <= (radius + 5) ** 2:
                    candidates.append((distance, player, self.control_bindings[player][name]))
        if not candidates:
            return None
        _, player, key = min(candidates)
        return player, key

    def _touch_key(self, pos: tuple[int, int]) -> str | None:
        binding = self._touch_binding(pos)
        return binding[1] if binding else None

    def _set_touch_position(self, pos: tuple[int, int]) -> None:
        width, height = (WINDOW_WIDTH, WINDOW_HEIGHT)
        radius = min(37, max(20, round(min(width, height) * 0.06)))
        x, y = pos
        margin_x = min(0.45, (radius + 5) / max(1, width))
        margin_y = min(0.45, (radius + 5) / max(1, height))
        layout = self.touch_layout if self.touch_layout_player == 0 else self.touch_layout_player2
        layout[self.touch_action_names[self.touch_layout_index]] = [
            round(max(margin_x, min(1 - margin_x, x / max(1, width))), 4),
            round(max(margin_y, min(1 - margin_y, y / max(1, height))), 4),
        ]
        self.touch_layout_capture = False

    def _menu_click(self, pos: tuple[int, int], game: Game | None) -> Game | None:
        x, y = pos
        if self.mode == "touch_layout":
            self._set_touch_position(pos)
        elif self.mode == "title":
            for action, rect in self.title_button_rects():
                if rect.collidepoint(pos):
                    self._activate_title_action(action)
                    break
        elif self.mode == "briefing":
            if y >= 455 or y < 390:
                self.pending_intro_level = None
                self.mode = "atlas"
            elif y >= 390:
                level = self.pending_intro_level
                self.pending_intro_level = None
                return self.begin(level=level) if level is not None else None
        elif self.mode == "badges":
            if y > WINDOW_HEIGHT - 58:
                self.mode = "title"
        elif self.mode == "custom_levels":
            row_index = (y - 112) // 48
            start = min(max(0, self.custom_level_index - 6), max(0, len(self.custom_level_entries) - 7))
            if 0 <= row_index < min(7, len(self.custom_level_entries)):
                self.custom_level_index = start + int(row_index)
        elif self.mode == "atlas":
            selected = hit_test_world_map(pos, (WINDOW_WIDTH, WINDOW_HEIGHT), self.completed_levels, all_unlocked=self.cheat_unlocked)
            if selected is not None:
                # A pointer click selects; Enter/Space is the explicit dive action.
                # This mirrors the keyboard flow and gives screen-reader users time
                # to hear the newly selected level before launching its briefing.
                self.selected_level = selected
                return None
            if y > (WINDOW_WIDTH, WINDOW_HEIGHT)[1] - 58:
                if x < (WINDOW_WIDTH, WINDOW_HEIGHT)[0] // 3:
                    self.journal_return_mode = "atlas"
                    self.journal_realm_index = 0
                    self.journal_scroll = 0
                    self.mode = "journal"
                elif x < (WINDOW_WIDTH, WINDOW_HEIGHT)[0] * 2 // 3:
                    self.open_custom_levels("atlas")
                else:
                    self.mode = "title"
        elif self.mode == "worlds":
            if y > 390:
                self.echo_mode = not self.echo_mode
                self.stage_index = 0
            elif x < 300:
                self.world_index = (self.world_index - 1) % len(WORLDS)
            elif x > 660:
                self.world_index = (self.world_index + 1) % len(WORLDS)
            else:
                # Keep mouse and keyboard navigation on the same atlas flow.
                self.mode = "atlas"
        elif self.mode == "stages":
            if y >= 420:
                self.echo_mode = not self.echo_mode
                self.stage_index = 0
                self.mode = "worlds"
            else:
                return self._start_selected_stage()
        elif self.mode == "tides":
            if y >= 440:
                self.mode = "title"
            elif x < 300:
                self.tide_tier_index = (self.tide_tier_index - 1) % len(TIERS)
            elif x > 660:
                self.tide_tier_index = (self.tide_tier_index + 1) % len(TIERS)
            else:
                return self._start_tide_trial()
        elif self.mode == "character":
            name_rect = pygame.Rect(round(WINDOW_WIDTH * 0.12), 296, round(WINDOW_WIDTH * 0.76), 42)
            if name_rect.collidepoint(pos):
                self.editing_name = True
                pygame.key.start_text_input()
            elif y > 430:
                self.character_index = (self.character_index + 1) % len(CHARACTERS)
        elif self.mode == "options":
            row = max(0, min(len(self.option_names), (y - 112) // 31))
            self.option_index = int(row)
            if self.option_index == len(self.option_names):
                self.difficulty_index = (self.difficulty_index + 1) % len(self.difficulties)
            else:
                name = self.option_names[self.option_index][0]
                self.options[name] = not self.options[name]
        elif self.mode == "victory":
            if self.custom_run_active:
                self.mode = "custom_levels"
            elif y > 390:
                self.mode = "title"
            elif y > 320:
                if game is not None and getattr(game, "is_tide_trial", False):
                    self.mode = "tides"
                elif game is not None and not game.is_bonus and game.world.number < 21:
                    self.request_campaign_level(game.world.number + 1)
                    return None
                elif game is not None and game.is_bonus and game.bonus_stage <= 7:
                    self.echo_mode = True
                    self.stage_index = game.bonus_stage
                    self.mode = "stages"
                else:
                    self.mode = "worlds" if game is not None and game.is_bonus else "atlas"
        elif self.mode == "pause":
            if 290 <= y <= 350:
                self.options_return_mode = "pause"
                self.mode = "options"
            elif y > 390:
                self.mode = "custom_levels" if self.custom_run_active else "title"
            elif y > 320:
                self.mode = "playing"
        elif self.mode == "recovery":
            if y > 390:
                self.mode = "custom_levels" if self.custom_run_active else "title"
            elif y > 320:
                self.mode = "playing"
        return None

    def narration_text(self, game: Game | None = None) -> str:
        """Describe the current screen and selection for spoken UI feedback."""
        if self.orcalord_notice_pending:
            self.orcalord_notice_pending = False
            return "Orcalord access unlocked. Every campaign level has now been completed on Hard difficulty."
        if self.mode == "title":
            status = "Orcalord access unlocked. " if self.orcalord_unlocked else ""
            return f"Orca Adventure. Profile {self.profile_name}, {self.profile_title}. {status}Press Enter to open the expedition world map, U for Custom Levels, J for the Expedition Journal or B for the Badge Collection."
        if self.mode == "custom_levels":
            if not self.custom_level_entries:
                return "Custom Levels. No user-authored level files found. Save a .orcalevel.json file from the editor. Escape returns to the previous screen."
            entry = self.custom_level_entries[self.custom_level_index]
            state = str(entry.get("status") or "Invalid")
            detail = str(entry.get("detail") or "")
            return f"Custom Levels. Entry {self.custom_level_index + 1} of {len(self.custom_level_entries)}. {entry.get('name', 'Untitled')}, by {entry.get('author') or 'Unknown author'}. {state}. {detail}. Use up and down to select, Enter to play a valid level, Escape to return."
        if self.mode == "badges":
            earned = len(self.badges.intersection(range(1, 22)))
            return f"Badge Collection. {earned} of 21 campaign badges earned. Each badge is awarded by completing its campaign level. Press Escape to return to the title screen."
        if self.mode == "briefing" and self.pending_intro_level is not None:
            title, world, story = LEVEL_INTRODUCTIONS[self.pending_intro_level - 1]
            return f"Level {self.pending_intro_level}. {title}. {world}. {story} Press Enter to begin or Escape to return to the atlas."
        if self.mode == "atlas":
            level = self.selected_level
            world_index = (level - 1) // 3
            world_name, first, last = WORLDS[world_index]
            available = set(unlocked_campaign_levels(self.completed_levels))
            level_state = "cleared" if level in self.completed_levels else "ready to dive" if level in available else "locked"
            guardian_state = (
                "seal broken" if last in self.completed_levels
                else "encounter available" if last in available
                else "seal locked"
            )
            realm_clears = sum(stage in self.completed_levels for stage in range(first, last + 1))
            return (
                f"Expedition Atlas. {world_name}, realm {world_index + 1} of 7. "
                f"Level {level}, {level_state}. {realm_clears} of 3 levels cleared in this realm. "
                f"Guardian {guardian_state}. {len(self.completed_levels)} of 21 campaign levels cleared. "
                "Use left and right arrows or A and D to select an unlocked level. "
                "Click an unlocked marker to select it. Press Enter or Space to open its briefing. "
                "Press J for the Expedition Journal, U for Custom Levels or Escape for the title screen."
            )
        if self.mode == "journal":
            realm, found, total, reward, mark, complete = realm_progress(self.journal_species)[self.journal_realm_index]
            entries = [entry for entry in SPECIES_CATALOG if entry[2] == realm]
            entry_index = min(self.journal_scroll, max(0, len(entries) - 1))
            entry_id, name, _realm, kind, _key, fact, source = entries[entry_index]
            if entry_id in self.journal_species:
                record_kind = "In-game guardian record" if kind == "guardian" else "Creature field note"
                source_label = f" Source: {source.split('/')[2]}." if source else " No external source; this is a fictional guardian."
                entry_summary = f"Entry {entry_index + 1} of {len(entries)}. {name}. {record_kind}. {fact}{source_label}"
            else:
                target = "active guardian encounter" if kind == "guardian" else "creature"
                entry_summary = f"Entry {entry_index + 1} of {len(entries)}. Unknown {target}. Not discovered. Pulse sonar near the {target} to record it."
            state = "unlocked" if complete else "locked"
            orcalord = "Orcalord access unlocked." if self.orcalord_unlocked else "Orcalord access locked; clear all 21 campaign levels on Hard to unlock it."
            discovered = len(set(self.journal_species).intersection(
                entry[0] for entry in SPECIES_CATALOG
            ))
            overall = f"{discovered} of {len(SPECIES_CATALOG)} discoveries recorded."
            return f"Expedition Journal. {overall} {realm}. {found} of {total} discoveries in this realm. Reward {reward}: {state}. {orcalord} {entry_summary} Use left and right arrows for realms, up and down to browse entries, Escape for atlas."
        if self.mode == "worlds":
            name = "Echo bonus realms" if self.echo_mode else WORLDS[self.world_index][0]
            return f"Choose your journey. {name}. Realm {self.world_index + 1} of {len(WORLDS)}. Use left and right arrows to change, Enter to select."
        if self.mode == "stages":
            if self.echo_mode:
                convergence = " The Convergence is unlocked by the GTA6 cheat." if self.cheat_unlocked else ""
                return f"Echo stage selection. Stage {self.stage_index + 1}. {len(self.echo_cleared)} of seven guardians cleared.{convergence} Enter to play."
            first, last = WORLDS[self.world_index][1:]
            return f"{WORLDS[self.world_index][0]}. Stage {min(last, first + self.stage_index)} of {last}. Enter to play."
        if self.mode == "options":
            if self.option_index < len(self.option_names):
                name, label = self.option_names[self.option_index]
                return f"Accessibility and options. {label}: {'on' if self.options[name] else 'off'}. Use up and down to select, Enter to toggle. Press K to remap controls."
            return f"Difficulty for next stage: {self.difficulty}."
        if self.mode == "controls":
            player = "player1" if self.controls_player == 0 else "player2"
            action = tuple(DEFAULT_CONTROL_BINDINGS[player])[self.controls_index]
            binding = self.control_bindings[player][action]
            if self.binding_capture:
                return f"Player {self.controls_player + 1}. Press a key to assign {action.replace('_', ' ')}. Escape cancels."
            return f"Keyboard controls. Player {self.controls_player + 1}. {action.replace('_', ' ')} is {binding}. Enter to remap, Tab to switch player, T for touch layout."
        if self.mode == "touch_layout":
            action = self.touch_action_names[self.touch_layout_index]
            return f"Touch layout calibration. Player {self.touch_layout_player + 1}. Selected {action}. Tap the screen to place this control. Tab switches player; left and right arrows select another control."
        if self.mode == "pause":
            return "Paused. Enter or P to resume, R to restart, O for options, M for main menu."
        if self.mode == "recovery":
            return "Checkpoint recovered. Three lives restored. Enter to continue or R to restart."
        if self.mode == "victory":
            return f"Stage complete. Score {game.score if game else 0}. Press Enter to continue or M for the main menu."
        if self.mode == "playing" and game is not None:
            playing = f"Playing {game.world.world_name}, stage {game.world.number}. Use your configured movement, sonar and interaction keys."
            if game.status_remaining > 0 and game.status_message:
                return f"{playing} {game.status_message}"
            return playing
        return self.mode.replace("_", " ").title()

    def draw(self, screen: pygame.Surface, game: Game | None = None) -> None:
        if self.mode == "playing":
            if self.options["touch_controls"]:
                self.draw_touch_controls(screen)
            return
        width, height = screen.get_size()
        overlay = pygame.Surface((width, height), pygame.SRCALPHA)
        overlay.fill((3, 17, 34, 244 if self.mode == "title" else 214))
        screen.blit(overlay, (0, 0))
        scale = 1.28 if self.options["large_text"] else 1.0
        title_font = pygame.font.Font(None, int(66 * scale))
        font = pygame.font.Font(None, int(34 * scale))
        small = pygame.font.Font(None, int(24 * scale))
        high = self.options["high_contrast"]
        palette = PALETTES.get(self.palette, PALETTES["ocean"])
        primary = (255, 255, 255) if high else palette["primary"]
        accent = (255, 245, 90) if high else palette["accent"]
        muted = (220, 230, 238) if high else (161, 197, 211)

        def centred(value: str, y: int, chosen_font: pygame.font.Font = font, colour=primary) -> None:
            """Center menu copy and draw navigation arrows as portable vector icons."""
            arrow_marks = {"←": "left", "→": "right", "↑": "up", "↓": "down", "▶": "right"}
            icon_size = max(12, round(chosen_font.get_height() * 0.68))
            parts = []
            cursor = 0
            total_width = 0
            while cursor < len(value):
                mark = value[cursor]
                if mark in arrow_marks:
                    parts.append(("icon", arrow_marks[mark], total_width))
                    total_width += icon_size + 3
                    cursor += 1
                    continue
                end = cursor + 1
                while end < len(value) and value[end] not in arrow_marks:
                    end += 1
                image = chosen_font.render(value[cursor:end], True, colour)
                parts.append(("text", image, total_width))
                total_width += image.get_width()
                cursor = end
            x = width // 2 - total_width // 2
            for kind, item, offset in parts:
                if kind == "text":
                    screen.blit(item, (x + offset, y))
                    continue
                cx = x + offset + icon_size // 2
                cy = y + chosen_font.get_height() // 2
                half = max(4, icon_size // 2 - 2)
                if item == "left":
                    points = [(cx + half, cy - half), (cx - half, cy), (cx + half, cy + half)]
                elif item == "right":
                    points = [(cx - half, cy - half), (cx + half, cy), (cx - half, cy + half)]
                elif item == "up":
                    points = [(cx - half, cy + half), (cx, cy - half), (cx + half, cy + half)]
                else:
                    points = [(cx - half, cy - half), (cx, cy + half), (cx + half, cy - half)]
                pygame.draw.lines(screen, colour, False, points, max(2, icon_size // 7))

        if self.mode == "title":
            self._draw_title(screen, title_font, font, small, primary, accent, muted)
        elif self.mode == "custom_levels":
            self._draw_custom_levels(screen, width, title_font, font, small, primary, accent, muted)
        elif self.mode == "briefing":
            self._draw_level_briefing(screen, width, title_font, font, small, primary, accent, muted)
        elif self.mode == "atlas":
            draw_world_map(screen, self.completed_levels, self.selected_level, high_contrast=high, reduced_motion=self.options["reduced_motion"], orcalord_unlocked=self.orcalord_unlocked, all_unlocked=self.cheat_unlocked, easy_completed=self.easy_completed_levels, hard_completed=self.hard_completed_levels, explorer_completed=self.explorer_completed_levels)
        elif self.mode == "journal":
            self._draw_journal(screen, title_font, font, small, primary, accent, muted)
        elif self.mode == "badges":
            self._draw_badges(screen, title_font, font, small, primary, accent, muted)
        elif self.mode == "worlds":
            centred("CHOOSE YOUR JOURNEY", 65, title_font, accent)
            if self.echo_mode:
                centred("ECHO BONUS REALMS", 180, font)
                centred("Seven empowered guardians + the Convergence finale", 250, small, muted)
                if not self.bonus_unlocked:
                    centred(
                        f"LOCKED · COLLECT ALL 21 BADGES ({len(self.badges)}/21)",
                        320, small, (255, 190, 130),
                    )
            else:
                name, first, last = WORLDS[self.world_index]
                centred(name.upper(), 190, title_font)
                centred(f"Campaign stages {first}–{last}", 270, font, muted)
                centred(f"Realm {self.world_index + 1} of {len(WORLDS)}", 320, small)
            centred("← / →  CHANGE REALM     ENTER  SELECT STAGES", 390, small, accent)
            centred("TAB  ·  SWITCH CAMPAIGN / ECHO REALMS     ESC  ·  BACK", 438, small)
        elif self.mode == "stages":
            centred("SELECT A STAGE", 70, title_font, accent)
            if self.echo_mode:
                if not self.bonus_unlocked:
                    centred("ECHO BONUS REALMS · LOCKED", 190, title_font)
                    centred(
                        f"Collect all 21 campaign badges first ({len(self.badges)}/21)",
                        270, font, muted,
                    )
                elif self.stage_index == 7 and len(self.echo_cleared) < 7:
                    centred("CONVERGENCE · LOCKED", 190, title_font)
                    centred(f"Defeat all seven Echo guardians first ({len(self.echo_cleared)}/7)", 270, font, muted)
                elif self.stage_index == 7:
                    centred("THE CONVERGENCE", 190, title_font)
                    centred("The Primordial Convergence · Final encounter", 270, font, muted)
                else:
                    centred(f"ECHO {self.stage_index + 1}", 190, title_font)
                    centred("Empowered guardian bonus encounter", 270, font, muted)
            else:
                name, first, last = WORLDS[self.world_index]
                level = first + self.stage_index
                centred(name.upper(), 165, font)
                centred(f"STAGE {level}", 220, title_font)
                centred("Campaign route", 285, small, muted)
            centred("← / →  CHANGE STAGE     ENTER  PLAY", 385, small, accent)
            centred("TAB  ·  CAMPAIGN / ECHO     ESC  ·  BACK", 435, small)
        elif self.mode == "character":
            centred("CHARACTER & PROFILE", 40, title_font, accent)
            self._draw_character_choices(screen, width, small, primary, accent, muted)
            centred(self.character.upper(), 215, font, accent)
            centred("← / →  CHANGE CHARACTER", 255, small)
            name_colour = accent if self.editing_name else muted
            name_label = f"Player name: {self.profile_name}{'|' if self.editing_name else ''}"
            centred(name_label, 315, font, name_colour)
            centred("TYPE TO EDIT  ·  CTRL+A CLEAR  ·  ENTER DONE" if self.editing_name else "CLICK NAME OR PRESS N TO EDIT", 340, small, accent if self.editing_name else muted)
            centred(f"Title: {self.profile_title}   ·   Sprite tint: {self.profile_palette.title()}", 370, small, muted)
            centred(f"Swim trail: {self.trail_style.title()}   ·   Victory: {self.victory_effect.title()}", 395, small, muted)
            centred("P  ·  SPRITE PALETTE     T  ·  TITLE", 425, small)
            centred("V  ·  SWIM TRAIL     E  ·  VICTORY EFFECT", 450, small)
            centred("ENTER  ·  SAVE PROFILE", 480, small, accent)
        elif self.mode == "tides":
            tier = TIERS[self.tide_tier_index]
            trial = generate_tide_trial(tier)
            centred("DAILY TIDE TRIALS", 70, title_font, accent)
            centred(trial["date"] or "SHARED CHALLENGE", 150, font, muted)
            centred(tier.upper() + " · " + trial["title"], 220, title_font)
            centred(trial["realm"]["name"], 285, font, accent)
            centred("← / →  CHANGE DIFFICULTY     ENTER  DIVE IN", 375, small, accent)
            centred("Share code: " + trial["share_code"], 420, small, muted)
            centred("ESC  ·  BACK", 465, small)
        elif self.mode == "options":
            centred("ACCESSIBILITY & OPTIONS", 45, title_font, accent)
            for index, (name, label) in enumerate(self.option_names):
                marker = "▶" if index == self.option_index else " "
                state = "ON" if self.options[name] else "OFF"
                centred(f"{marker} {label}: {state}", 112 + index * 31, font if index == self.option_index else small,
                        accent if index == self.option_index else primary)
            marker = "▶" if self.option_index == len(self.option_names) else " "
            centred(f"{marker} Difficulty (next stage): {self.difficulty.title()}", 112 + len(self.option_names) * 31, font, accent)
            centred("↑ / ↓  SELECT     ENTER  TOGGLE / CHANGE     ESC  BACK", 510, small)
            centred("K  ·  REMAP KEYBOARD & CALIBRATE TOUCH CONTROLS", 485, small, accent)
        elif self.mode == "controls":
            centred("KEYBOARD CONTROLS", 48, title_font, accent)
            player = "player1" if self.controls_player == 0 else "player2"
            centred(f"PLAYER {self.controls_player + 1}  ·  TAB TO SWITCH", 100, font, accent)
            actions = tuple(DEFAULT_CONTROL_BINDINGS[player])
            for index, action in enumerate(actions):
                marker = "▶" if index == self.controls_index else " "
                value = "PRESS A KEY..." if self.binding_capture and index == self.controls_index else self.control_bindings[player][action].upper()
                centred(f"{marker} {action.replace(chr(95), chr(32)).title()}: {value}", 145 + index * 30, small)
            centred("ENTER REMAP  ·  R RESET PLAYER  ·  T TOUCH LAYOUT  ·  ESC BACK", 490, small, accent)
            if self.save_notice:
                centred(self.save_notice[:72], 525, small, (255, 190, 130))
        elif self.mode == "touch_layout":
            centred("TOUCH CONTROL LAYOUT", 50, title_font, accent)
            centred("Choose a control with ← / →, then tap where it should go.", 125, small)
            centred(f"Selected: {self.touch_action_names[self.touch_layout_index].upper()}", 170, font, accent)
            centred("Tap the screen to place this control. Changes are saved with your profile.", 215, small)
            layouts = (self.touch_layout, self.touch_layout_player2)
            for player_index, layout in enumerate(layouts):
                player_colour = accent if player_index == self.touch_layout_player else muted
                for name in self.touch_action_names:
                    x = round(layout[name][0] * width)
                    y = round(layout[name][1] * height)
                    selected = player_index == self.touch_layout_player and name == self.touch_action_names[self.touch_layout_index]
                    radius = min(37, max(20, round(min(width, height) * 0.06)))
                    pygame.draw.circle(screen, accent if selected else player_colour, (x, y), radius, width=3)
                    marker = pygame.font.Font(None, 16).render(name.upper()[:3], True, accent if selected else player_colour)
                    screen.blit(marker, (x - marker.get_width() // 2, y - marker.get_height() // 2))
            centred(f"PLAYER {self.touch_layout_player + 1}  ·  TAB SWITCHES PLAYER", 260, small, accent)
            centred("ESC  ·  BACK TO KEYBOARD CONTROLS", height - 38, small)
        elif self.mode == "pause":
            centred("PAUSED", 125, title_font, accent)
            centred("ENTER / P  ·  RESUME", 250, font)
            centred("R  ·  RESTART STAGE     O  ·  OPTIONS", 315, font)
            centred("M  ·  MAIN MENU", 380, font, accent)
            centred("CTRL+I  IMPORT SAVE     CTRL+E  EXPORT SAVE", 435, small, muted)
        elif self.mode == "recovery":
            centred("POD RECOVERED", 110, title_font, accent)
            centred("Your checkpoint is safe. Three lives restored.", 220, font)
            centred("ENTER  ·  CONTINUE", 320, font, accent)
            centred("R  ·  RESTART     M  ·  MAIN MENU", 380, small)
        elif self.mode == "victory":
            centred("REALM RESTORED!", 105, title_font, accent)
            if game is not None:
                stage_name = ("The Convergence — Heart of All Realms" if game.is_convergence else f"Echo {game.bonus_stage}" if game.is_bonus else f"{game.world.world_name} · Stage {game.world.number}")
                centred(stage_name, 210, font)
                centred(f"Score  {game.score}     Badges  {len(game.badges)}", 270, font, muted)
            if game is not None and getattr(game, "is_tide_trial", False):
                trial = game.tide_trial
                centred(f"Tide Trial {trial['tier'].upper()} · {trial['realm']['name']}", 310, small, muted)
                centred("Share code: " + trial["share_code"], 338, small, accent)
            centred("ENTER  ·  NEXT STAGE / REALM SELECT", 375, font, accent)
            centred("M  ·  MAIN MENU", 405, small)
        if self.mode == "victory" and not self.options["reduced_motion"]:
            self._draw_victory_effects(screen)
        if self.options["touch_controls"] and self.mode != "playing":
            centred("Touch controls can be enabled in options", height - 34, small, muted)

    def title_button_rects(self) -> list[tuple[str, pygame.Rect]]:
        """Menu buttons in logical canvas coordinates (shared by drawing, keys and clicks)."""
        items = [item for item in TITLE_ITEMS if item[0] != "resume" or self.resume_available]
        large = bool(self.options["large_text"])
        height = 40 if large else 34
        gap = 1 if large else 3
        top = (176 if large else 184) if self.orcalord_unlocked else (152 if large else 160)
        width = 460
        left = (WINDOW_WIDTH - width) // 2
        return [
            (action, pygame.Rect(left, top + index * (height + gap), width, height))
            for index, (action, _label, _hotkey) in enumerate(items)
        ]

    def _activate_title_action(self, action: str) -> None:
        if action == "play":
            self.mode = "atlas"
        elif action == "custom_levels":
            self.open_custom_levels("title")
        elif action == "resume":
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_r, "mod": 0, "unicode": "r"}))
        elif action == "journal":
            self.journal_return_mode = "title"
            self.journal_realm_index = 0
            self.journal_scroll = 0
            self.mode = "journal"
        elif action == "badges":
            self.mode = "badges"
        elif action == "character":
            self.mode = "character"
        elif action == "options":
            self.options_return_mode = "title"
            self.mode = "options"
        elif action == "tides":
            self.mode = "tides"

    def set_custom_level_entries(self, entries: list[dict]) -> None:
        """Replace the discovered catalog while keeping the selected row in range."""
        self.custom_level_entries = list(entries)
        self.custom_level_index = min(self.custom_level_index, max(0, len(self.custom_level_entries) - 1))

    def open_custom_levels(self, return_mode: str = "title") -> None:
        self.custom_levels_return_mode = return_mode if return_mode in {"title", "atlas"} else "title"
        self.custom_level_index = 0
        self.pending_custom_level_path = None
        self.save_notice = ""
        self.mode = "custom_levels"

    def request_custom_level(self) -> None:
        if not self.custom_level_entries:
            self.save_notice = "No custom levels found. Save a level from the editor first."
            return
        entry = self.custom_level_entries[self.custom_level_index]
        if not entry.get("valid"):
            self.save_notice = str(entry.get("detail") or "This level is invalid and cannot be played.")
            return
        self.pending_custom_level_path = str(entry["path"])
        self.save_notice = ""

    def _draw_custom_levels(self, screen, width, title_font, font, small, primary, accent, muted) -> None:
        title = title_font.render("CUSTOM LEVELS", True, accent)
        screen.blit(title, (width // 2 - title.get_width() // 2, 34))
        subtitle = small.render("USER-AUTHORED ADVENTURES  ·  ENTER TO PLAY  ·  ESC TO RETURN", True, muted)
        screen.blit(subtitle, (width // 2 - subtitle.get_width() // 2, 84))
        row_height = 48
        visible = 7
        start = min(max(0, self.custom_level_index - visible + 1), max(0, len(self.custom_level_entries) - visible))
        if not self.custom_level_entries:
            message = font.render("No custom levels found", True, primary)
            screen.blit(message, (width // 2 - message.get_width() // 2, 220))
            detail = small.render("Save a .orcalevel.json file from the Level Editor.", True, muted)
            screen.blit(detail, (width // 2 - detail.get_width() // 2, 264))
        meta_font = pygame.font.Font(None, 18)
        for row, entry in enumerate(self.custom_level_entries[start:start + visible]):
            index = start + row
            rect = pygame.Rect(88, 112 + row * row_height, width - 176, 42)
            selected = index == self.custom_level_index
            pygame.draw.rect(screen, (24, 78, 102) if selected else (8, 39, 57), rect, border_radius=7)
            pygame.draw.rect(screen, accent if selected else (56, 103, 122), rect, 2 if selected else 1, border_radius=7)
            name = str(entry.get("name") or entry.get("filename") or "Untitled")[:42]
            author = str(entry.get("author") or "Unknown author")[:28]
            label = small.render(name, True, primary)
            screen.blit(label, (rect.x + 14, rect.y + 3))
            meta = meta_font.render(f"by {author}", True, muted)
            screen.blit(meta, (rect.x + 16, rect.y + 26))
            status_colour = (135, 235, 180) if entry.get("valid") else (255, 164, 145)
            status = small.render(str(entry.get("status") or "Invalid")[:30], True, status_colour)
            screen.blit(status, (rect.right - status.get_width() - 12, rect.y + 12))
        selected_entry = self.custom_level_entries[self.custom_level_index] if self.custom_level_entries else None
        detail_text = str(selected_entry.get("detail", "")) if selected_entry else self.save_notice
        if detail_text:
            detail = small.render(detail_text[:100], True, (255, 190, 145) if selected_entry and not selected_entry.get("valid") else muted)
            screen.blit(detail, (width // 2 - detail.get_width() // 2, 462))
        footer = small.render("↑ / ↓ SELECT     ENTER PLAY     ESC BACK", True, accent)
        screen.blit(footer, (width // 2 - footer.get_width() // 2, 505))

    def _draw_level_briefing(self, screen, width, title_font, font, small, primary, accent, muted) -> None:
        level = self.pending_intro_level
        if level is None:
            centred = title_font.render("LEVEL BRIEFING UNAVAILABLE", True, accent)
            screen.blit(centred, (width // 2 - centred.get_width() // 2, 110))
            return
        title, world, story = LEVEL_INTRODUCTIONS[level - 1]
        def centred(value: str, y: int, chosen_font=font, colour=primary) -> None:
            image = chosen_font.render(value, True, colour)
            screen.blit(image, (width // 2 - image.get_width() // 2, y))
        centred(f"LEVEL {level}  ·  {world.upper()}", 68, small, accent)
        centred(title, 112, title_font, primary)
        max_width = round(width * 0.82)
        words = story.split()
        story_font = font
        while True:
            lines: list[str] = []
            line = ""
            for word in words:
                candidate = f"{line} {word}".strip()
                if line and story_font.size(candidate)[0] > max_width:
                    lines.append(line)
                    line = word
                else:
                    line = candidate
            if line:
                lines.append(line)
            line_height = story_font.get_linesize() + 4
            block_height = len(lines) * line_height
            if block_height <= 198 or story_font.get_height() <= 24:
                break
            story_font = pygame.font.Font(None, story_font.get_height() - 2)
        y = 194 + max(0, (198 - block_height) // 2)
        for value in lines:
            centred(value, y, story_font, muted)
            y += line_height
        centred("ENTER  ·  BEGIN LEVEL", 430, small, accent)
        centred("ESC  ·  BACK TO EXPEDITION ATLAS", 468, small, muted)

    def _draw_title(self, screen, title_font, font, small, primary, accent, muted) -> None:
        width = screen.get_width()

        def centred(value: str, y: int, chosen_font, colour) -> None:
            image = chosen_font.render(value, True, colour)
            screen.blit(image, (width // 2 - image.get_width() // 2, y))

        centred("ORCA ADVENTURE", 34, title_font, accent)
        centred("A journey through seven ocean realms", 98, small, primary)
        centred(f"{self.profile_name}  ·  {self.profile_title}", 128, small, muted)
        labels = {action: (label, hotkey) for action, label, hotkey in TITLE_ITEMS}
        menu_font = pygame.font.Font(None, 38 if self.options["large_text"] else 34)
        rects = self.title_button_rects()
        for index, (action, rect) in enumerate(rects):
            selected = index == self.title_index_selected % len(rects)
            label, hotkey = labels[action]
            pygame.draw.rect(screen, (24, 78, 102) if selected else (12, 40, 58), rect, border_radius=9)
            pygame.draw.rect(screen, accent if selected else (70, 112, 132), rect, 3 if selected else 1, border_radius=9)
            badge = small.render(hotkey, True, (6, 24, 38))
            badge_rect = pygame.Rect(rect.x + 10, rect.y + 7, max(34, badge.get_width() + 14), rect.height - 14)
            pygame.draw.rect(screen, accent if selected else muted, badge_rect, border_radius=6)
            screen.blit(badge, (badge_rect.centerx - badge.get_width() // 2, badge_rect.centery - badge.get_height() // 2))
            text = menu_font.render(label, True, primary if selected else (206, 228, 238))
            screen.blit(text, (badge_rect.right + 16, rect.centery - text.get_height() // 2))
        if self.orcalord_unlocked:
            centred("✦  ORCALORD ACCESS UNLOCKED  ·  ALL 21 HARD CLEARS  ✦", 148, small, (255, 218, 132))
        footer = rects[-1][1].bottom + 14
        centred(f"Saved progress: {len(self.completed_levels)}/21 campaign  ·  {len(self.echo_cleared)}/7 Echo", footer, small, muted)
        if self.save_notice:
            centred(self.save_notice[:72], footer + 24, small, (255, 190, 130))
        else:
            centred("↑ / ↓ SELECT   ENTER OPEN   CTRL+I IMPORT SAVE   CTRL+E EXPORT SAVE", footer + 24, small, muted)

    def _draw_character_choices(self, screen, width, small, primary, accent, muted) -> None:
        """Show every playable character as an animated portrait; the chosen one is larger."""
        if self._portrait_sheets is None:
            self._portrait_sheets = CharacterSpriteSheets()
        count = len(CHARACTERS)
        slot = min(190, (width - 80) // count)
        left = (width - slot * count) // 2
        seconds = pygame.time.get_ticks() / 1000.0
        for index, name in enumerate(CHARACTERS):
            chosen = index == self.character_index
            card = pygame.Rect(left + index * slot + 6, 92, slot - 12, 112)
            pygame.draw.rect(screen, (18, 64, 86) if chosen else (11, 33, 50), card, border_radius=10)
            pygame.draw.rect(screen, accent if chosen else (62, 96, 118), card, 3 if chosen else 1, border_radius=10)
            portrait = Player(character_type=name, facing=1)
            portrait.base_width, portrait.base_height = (66.0, 43.0) if chosen else (50.0, 33.0)
            drawn = self._portrait_sheets.draw(
                screen, portrait, card.centerx - portrait.width / 2, card.centery - portrait.height / 2 - 6,
                seconds if chosen else 0.0, palette=self.profile_palette if chosen else "classic",
            )
            if not drawn:
                pygame.draw.ellipse(screen, muted, pygame.Rect(card.centerx - 24, card.centery - 16, 48, 28), 2)
            label = small.render(name.upper(), True, primary if chosen else muted)
            screen.blit(label, (card.centerx - label.get_width() // 2, card.bottom - 20))

    def _draw_badges(self, screen, title_font, font, small, primary, accent, muted) -> None:
        """Show the full campaign badge set, with earned and locked states."""
        width, height = screen.get_size()

        def centred(value: str, y: int, chosen_font=font, colour=primary) -> None:
            image = chosen_font.render(value, True, colour)
            screen.blit(image, (width // 2 - image.get_width() // 2, y))

        earned = self.badges.intersection(range(1, 22))
        centred("BADGE COLLECTION", 25, title_font, accent)
        centred(f"{len(earned)} OF 21 CAMPAIGN BADGES EARNED", 78, small, muted)

        columns = 3
        margin = max(24, round(width * 0.045))
        gap_x, gap_y = 12, 8
        card_width = (width - margin * 2 - gap_x * (columns - 1)) // columns
        card_height, top = 47, 112
        for level, (stage_title, _world_name, _story) in enumerate(LEVEL_INTRODUCTIONS, start=1):
            index = level - 1
            column, row = index % columns, index // columns
            x = margin + column * (card_width + gap_x)
            y = top + row * (card_height + gap_y)
            unlocked = level in earned
            card = pygame.Rect(x, y, card_width, card_height)
            fill = (18, 68, 78) if unlocked else (19, 34, 48)
            outline = accent if unlocked else (75, 96, 111)
            pygame.draw.rect(screen, fill, card, border_radius=8)
            pygame.draw.rect(screen, outline, card, 2, border_radius=8)

            cx, cy = x + 24, y + 22
            # Keep the browser edition's seven world palettes and seven
            # repeating reef/ruin/trench/forest/ice/abyss/rune motifs.
            badge_palettes = (
                ((255, 176, 110), (113, 59, 69)),
                ((98, 227, 207), (18, 84, 106)),
                ((181, 162, 255), (62, 57, 119)),
                ((159, 231, 210), (36, 94, 87)),
                ((212, 241, 255), (49, 95, 134)),
                ((107, 232, 223), (18, 63, 96)),
                ((217, 244, 255), (69, 109, 145)),
            )
            badge_accent, badge_shadow = badge_palettes[(level - 1) // 3]
            if not unlocked:
                badge_accent = tuple(round(channel * 0.43 + 48 * 0.57) for channel in badge_accent)
                badge_shadow = (20, 38, 52)
            # Faceted shield silhouette with a bright inset, matching the
            # browser collectible rather than the previous generic star medal.
            outer = [(cx, cy - 14), (cx + 12, cy - 9), (cx + 14, cy + 3),
                     (cx + 8, cy + 13), (cx, cy + 17), (cx - 8, cy + 13),
                     (cx - 14, cy + 3), (cx - 12, cy - 9)]
            inner = [(cx, cy - 10), (cx + 9, cy - 6), (cx + 10, cy + 3),
                     (cx, cy + 12), (cx - 10, cy + 3), (cx - 9, cy - 6)]
            pygame.draw.polygon(screen, badge_shadow, outer)
            pygame.draw.polygon(screen, (255, 242, 200) if unlocked else muted, outer, 2)
            pygame.draw.polygon(screen, badge_accent, inner)
            motif = (level - 1) % 7
            motif_colour = (255, 248, 220) if unlocked else (174, 190, 199)
            if motif == 0:  # paired wave crests
                pygame.draw.arc(screen, motif_colour, (cx - 7, cy - 5, 7, 9), 3.5, 6.0, 2)
                pygame.draw.arc(screen, motif_colour, (cx, cy - 5, 7, 9), 3.5, 6.0, 2)
            elif motif == 1:  # branching kelp
                pygame.draw.line(screen, motif_colour, (cx, cy + 7), (cx, cy - 8), 2)
                pygame.draw.line(screen, motif_colour, (cx, cy - 1), (cx - 5, cy - 7), 2)
                pygame.draw.line(screen, motif_colour, (cx, cy - 3), (cx + 5, cy - 9), 2)
            elif motif == 2:  # coral branches
                pygame.draw.line(screen, motif_colour, (cx, cy + 7), (cx, cy - 8), 2)
                pygame.draw.line(screen, motif_colour, (cx, cy - 1), (cx - 6, cy - 6), 2)
                pygame.draw.line(screen, motif_colour, (cx, cy - 3), (cx + 6, cy - 7), 2)
            elif motif == 3:  # crystal
                pygame.draw.polygon(screen, motif_colour, [(cx, cy - 8), (cx + 7, cy), (cx, cy + 8), (cx - 7, cy)], 2)
            elif motif == 4:  # shell
                pygame.draw.ellipse(screen, motif_colour, (cx - 7, cy - 4, 14, 9), 2)
                pygame.draw.line(screen, motif_colour, (cx, cy - 4), (cx + 4, cy + 4), 2)
            elif motif == 5:  # curling current
                pygame.draw.arc(screen, motif_colour, (cx - 7, cy - 7, 14, 14), 0.3, 5.4, 2)
                pygame.draw.arc(screen, motif_colour, (cx - 3, cy - 3, 7, 7), 0.4, 5.0, 2)
            else:  # rune mark
                pygame.draw.rect(screen, motif_colour, (cx - 6, cy - 6, 12, 12), 2)
                pygame.draw.lines(screen, motif_colour, False, [(cx - 4, cy + 1), (cx, cy + 5), (cx + 4, cy + 1)], 2)
            pygame.draw.circle(screen, (255, 255, 255) if unlocked else (175, 188, 195), (cx - 7, cy - 8), 2)

            label = f"{level:02d}  {stage_title}"
            available_width = card_width - 58
            while label and small.size(label)[0] > available_width:
                label = label[:-4].rstrip() + "..."
            screen.blit(small.render(label, True, primary if unlocked else muted), (x + 45, y + 4))
            status_font = pygame.font.Font(None, max(14, round(small.get_height() * 0.68)))
            status_colour = badge_accent if unlocked else muted
            status_image = status_font.render("EARNED" if unlocked else "LOCKED", True, status_colour)
            screen.blit(status_image, (x + 46, y + 27))

        centred("ESC  ·  BACK TO TITLE", height - 31, small, accent)

    def _draw_journal(self, screen, title_font, font, small, primary, accent, muted) -> None:
        width, height = screen.get_size()
        progress = realm_progress(self.journal_species)
        total_found = len(self.journal_species)
        total_entries = len(SPECIES_CATALOG)
        def centred(value, y, chosen=font, colour=primary):
            image = chosen.render(value, True, colour)
            screen.blit(image, (width // 2 - image.get_width() // 2, y))
        # The Journal is a browsing screen, so keep its heading hierarchy
        # compact and leave most of the vertical space for the field notes.
        journal_title_font = pygame.font.Font(None, max(1, round(title_font.get_height() * 0.72)))
        realm_font = pygame.font.Font(None, max(1, round(font.get_height() * 0.82)))
        centred("EXPEDITION JOURNAL", 28, journal_title_font, accent)
        centred(f"FIELD NOTES  ·  {total_found}/{total_entries} DISCOVERIES RECORDED", 78, small, muted)
        centred("ORCALORD ACCESS UNLOCKED" if self.orcalord_unlocked else "ORCALORD ACCESS · 21 HARD CLEARS REQUIRED", height - 62, small, (255, 218, 132) if self.orcalord_unlocked else muted)
        realm, found, total, reward, mark, complete = progress[self.journal_realm_index]
        centred(f"{realm.upper()}  ·  {found}/{total} DISCOVERED", 112, realm_font, accent)
        bar = pygame.Rect(round(width * .30), 148, round(width * .40), 8)
        pygame.draw.rect(screen, (37, 65, 82), bar, border_radius=4)
        if found:
            fill = pygame.Rect(bar.x, bar.y, round(bar.width * found / total), bar.height)
            pygame.draw.rect(screen, (91, 211, 183), fill, border_radius=4)
        # Draw catalogue marks as vector artwork rather than Unicode glyphs.
        # pygame's default bitmap font does not contain several of the symbols
        # used by the source UI, which made these icons disappear on desktop
        # and in the browser build.
        def journal_icon(x, y, kind, colour, size=28):
            cx, cy = round(x + size / 2), round(y + size / 2)
            pygame.draw.circle(screen, (9, 35, 51), (cx, cy), size // 2)
            pygame.draw.circle(screen, colour, (cx, cy), size // 2, 2)
            if kind == "guardian":
                shield = [(cx, cy - 9), (cx + 9, cy - 5), (cx + 7, cy + 5), (cx, cy + 11), (cx - 7, cy + 5), (cx - 9, cy - 5)]
                pygame.draw.polygon(screen, colour, shield, 2)
                pygame.draw.line(screen, colour, (cx - 5, cy - 3), (cx, cy - 7), 2)
                pygame.draw.line(screen, colour, (cx, cy - 7), (cx + 5, cy - 3), 2)
                pygame.draw.circle(screen, colour, (cx, cy + 2), 2)
            elif kind == "reward":
                points = [(cx, cy - 9), (cx + 3, cy - 3), (cx + 9, cy), (cx + 3, cy + 3), (cx, cy + 9), (cx - 3, cy + 3), (cx - 9, cy), (cx - 3, cy - 3)]
                pygame.draw.polygon(screen, colour, points, 2)
                pygame.draw.circle(screen, colour, (cx, cy), 2)
            else:
                body = pygame.Rect(cx - 7, cy - 5, 13, 10)
                pygame.draw.ellipse(screen, colour, body, 2)
                pygame.draw.polygon(screen, colour, [(cx - 6, cy), (cx - 12, cy - 6), (cx - 12, cy + 6)], 2)
                pygame.draw.circle(screen, colour, (cx + 3, cy - 2), 1)

        reward_colour = accent if complete else muted
        journal_icon(width // 2 - 166, 166, "reward", reward_colour, 24)
        centred(f"{reward}  ·  POD MARKING {'UNLOCKED' if complete else 'LOCKED'}", 171, small, reward_colour)
        entries = [entry for entry in SPECIES_CATALOG if entry[2] == realm]
        visible = entries[self.journal_scroll:self.journal_scroll + 4]
        top = 205
        for index, entry in enumerate(visible):
            entry_id, name, _realm, kind, _key, fact, source = entry
            logged = entry_id in self.journal_species
            card = pygame.Rect(round(width * .09), top + index * 68, round(width * .82), 64)
            pygame.draw.rect(screen, (15, 54, 72) if logged else (24, 39, 54), card, border_radius=9)
            pygame.draw.rect(screen, (88, 194, 179) if logged else (83, 106, 122), card, 2, border_radius=9)
            label = name if logged else "Unknown creature"
            icon_colour = accent if logged else muted
            sprite = None
            if logged:
                if kind == "guardian":
                    if self._journal_boss_sheets is None:
                        self._journal_boss_sheets = BossSpriteSheets()
                    if self._journal_boss_sheets._load(_key):
                        sprite = self._journal_boss_sheets._frames[_key][0][0]
                else:
                    if self._journal_enemy_sheets is None:
                        self._journal_enemy_sheets = EnemySpriteSheets()
                    if self._journal_enemy_sheets._load(_key):
                        sprite = self._journal_enemy_sheets._frames[_key][0][0]
            if sprite is not None:
                thumbnail = pygame.transform.smoothscale(sprite, (44, 44))
                screen.blit(thumbnail, (card.x + 7, card.y + 10))
            else:
                journal_icon(card.x + 10, card.y + 18, "guardian" if kind == "guardian" else "creature", icon_colour)

            text_x = card.x + 60
            text_width = card.right - text_x - 12

            def fit_line(value, chosen_font):
                """Keep Journal copy inside its text column without clipping."""
                if chosen_font.size(value)[0] <= text_width:
                    return value
                suffix = "..."
                while value and chosen_font.size(value + suffix)[0] > text_width:
                    value = value[:-1]
                return value.rstrip() + suffix

            label_font = small
            detail_font = pygame.font.Font(None, 18)
            source_font = pygame.font.Font(None, 13)
            screen.blit(
                label_font.render(fit_line(label, label_font), True, accent if logged else muted),
                (text_x, card.y + 5),
            )
            detail = fact if logged else "Pulse sonar near this creature or guardian during its encounter to record a field note."
            screen.blit(
                detail_font.render(fit_line(detail, detail_font), True, primary if logged else muted),
                (text_x, card.y + 27),
            )
            if logged and source:
                domain = source.split("/")[2] if "://" in source else source
                source_line = "FIELD SOURCE  ·  " + domain
                screen.blit(
                    source_font.render(fit_line(source_line, source_font), True, muted),
                    (text_x, card.y + 47),
                )
        centred(f"← / → REALM     ↑ / ↓ ENTRIES     ESC ATLAS     {self.journal_realm_index + 1}/7", height - 38, small, accent)

    def _draw_victory_effects(self, screen: pygame.Surface) -> None:
        """Draw the selected bounded celebration; reduced-motion mode skips it."""
        import math
        elapsed = (pygame.time.get_ticks() % 6000) / 1000.0
        width, height = screen.get_size()
        palettes = {
            "aurora": ((90, 245, 220), (150, 170, 255), (255, 220, 150)),
            "burst": ((255, 205, 105), (255, 125, 155), (225, 245, 255)),
            "bubbles": ((125, 220, 255), (180, 245, 230), (235, 220, 255)),
        }
        colours = palettes.get(self.victory_effect, palettes["aurora"])
        for index in range(28):
            angle = index * 2.399963 + elapsed * 0.4
            radius = 70 + (index % 7) * 25
            x = round(width / 2 + math.cos(angle) * radius)
            y = round(height / 2 + math.sin(angle) * radius * 0.58)
            size = 2 + index % 4
            colour = colours[index % len(colours)]
            if self.victory_effect == "bubbles":
                pygame.draw.circle(screen, colour, (x, y), size + 2, width=1)
            else:
                pygame.draw.circle(screen, colour, (x, y), size)

    def draw_touch_controls(self, screen: pygame.Surface) -> None:
        width, height = screen.get_size()
        layer = pygame.Surface((width, height), pygame.SRCALPHA)
        labels = {"shoot": "SH", "interact": "IN", "sonar": "SO"}
        layouts = (self.touch_layout, self.touch_layout_player2) if self.options["local_coop"] else (self.touch_layout,)
        colours = ((235, 250, 255, 85), (90, 190, 255, 85))
        outlines = ((255, 255, 255, 190), (120, 220, 255, 220))
        radius = min(37, max(20, round(min(width, height) * 0.06)))
        for player_index, layout in enumerate(layouts):
            for name in self.touch_action_names:
                x = round(layout[name][0] * width)
                y = round(layout[name][1] * height)
                pygame.draw.circle(layer, colours[player_index], (x, y), radius)
                pygame.draw.circle(layer, outlines[player_index], (x, y), radius, 2)
                if name in {"left", "right", "up", "down"}:
                    arm = max(8, round(radius * 0.48))
                    if name == "left":
                        points = [(x + arm // 2, y - arm), (x - arm // 2, y), (x + arm // 2, y + arm)]
                    elif name == "right":
                        points = [(x - arm // 2, y - arm), (x + arm // 2, y), (x - arm // 2, y + arm)]
                    elif name == "up":
                        points = [(x - arm, y + arm // 2), (x, y - arm // 2), (x + arm, y + arm // 2)]
                    else:
                        points = [(x - arm, y - arm // 2), (x, y + arm // 2), (x + arm, y - arm // 2)]
                    pygame.draw.lines(layer, (255, 255, 255), False, points, max(3, radius // 7))
                else:
                    image = pygame.font.Font(None, max(18, round(radius * 0.78))).render(labels[name], True, (255, 255, 255))
                    layer.blit(image, (x - image.get_width() // 2, y - image.get_height() // 2))
        screen.blit(layer, (0, 0))

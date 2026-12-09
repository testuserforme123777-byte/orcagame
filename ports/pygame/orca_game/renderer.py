"""Pygame scene renderer using the original character, enemy and guardian sprite sheets."""

from __future__ import annotations

import math
import random

import pygame

from .config import WINDOW_HEIGHT, WINDOW_WIDTH
from .game import Game
from .sprites import CharacterSpriteSheets
from .enemy_sprites import EnemySpriteSheets
from .boss_sprites import BossSpriteSheets
from .level_eighteen import PRESSURE_DOMES
from .level_seven import ECHO_SURFACES
from .level_eight import LEVEL_EIGHT_ECHO_SURFACES
from .level_nine import LEVEL_NINE_ECHO_SURFACES
from .level_nineteen import LEVEL_NINETEEN_ECHO_SURFACES, FJORD_GRAVITY_FIELD, SHADE_MEMORY_PLATE


def _hex_colour(value: str) -> tuple[int, int, int]:
    text = value.lstrip("#")
    return tuple(int(text[index:index + 2], 16) for index in (0, 2, 4))


class Renderer:
    def __init__(self, width: int = WINDOW_WIDTH, height: int = WINDOW_HEIGHT) -> None:
        self.width = width
        self.height = height
        self.font = pygame.font.Font(None, 25)
        self.small_font = pygame.font.Font(None, 20)
        self.character_sprites = CharacterSpriteSheets()
        self.enemy_sprites = EnemySpriteSheets()
        self.boss_sprites = BossSpriteSheets()
        self._background_key: tuple[str, str] | None = None
        self.background: pygame.Surface | None = None
        rng = random.Random(21)
        self.bubbles = [
            (rng.randrange(0, 4_800), rng.randrange(25, height - 20), rng.randrange(2, 6), rng.random() * math.tau)
            for _ in range(72)
        ]

    def _make_background(self, palette: tuple[str, str]) -> pygame.Surface:
        top, bottom = map(_hex_colour, palette)
        surface = pygame.Surface((self.width, self.height))
        for y in range(self.height):
            amount = y / max(1, self.height - 1)
            colour = tuple(
                round(start + (end - start) * amount)
                for start, end in zip(top, bottom)
            )
            pygame.draw.line(surface, colour, (0, y), (self.width, y))
        return surface

    def draw(self, screen: pygame.Surface, game: Game) -> None:
        if self._background_key != game.world.background:
            self.background = self._make_background(game.world.background)
            self._background_key = game.world.background
        assert self.background is not None
        screen.blit(self.background, (0, 0))
        if not getattr(game, "accessibility", {}).get("reduced_motion", False):
            self._draw_bubbles(screen, game.elapsed_seconds, game.camera.x)
        self._draw_decorations(screen, game)
        self._draw_platforms(screen, game)
        self._draw_hazards(screen, game)
        self._draw_currents(screen, game)
        self._draw_pressure_domes(screen, game)
        self._draw_light_beams(screen, game)
        self._draw_acoustic_memory(screen, game)
        self._draw_norns_shade(screen, game)
        self._draw_vent_echoes(screen, game)
        self._draw_rift_echoes(screen, game)
        self._draw_collectibles(screen, game)
        if game.is_bonus:
            self._draw_bonus_puzzle(screen, game)
        else:
            self._draw_devices(screen, game)
            self._draw_level_ten_living_systems(screen, game)
            self._draw_level_eleven_living_systems(screen, game)
            self._draw_level_twelve_living_systems(screen, game)
            self._draw_level_thirteen_air_holes(screen, game)
            self._draw_level_two_living_systems(screen, game)
        self._draw_projectiles(screen, game)
        self._draw_exit(screen, game)
        self._draw_enemies(screen, game)
        self._draw_boss(screen, game)
        self._draw_player(screen, game)
        if game.partner is not None:
            self._draw_partner(screen, game)
        self._draw_hud(screen, game)
        if game.level_complete:
            self._draw_completion(screen, game)

    def _draw_pressure_domes(self, screen: pygame.Surface, game: Game) -> None:
        if game.world.number != 18:
            return
        states = game.puzzle.states
        for dome in PRESSURE_DOMES:
            powered = dome.device_id is None or states.get(dome.device_id) == dome.device_value
            x, y = game.camera.world_to_screen(dome.x, dome.y)
            rect = pygame.Rect(round(x), round(y), round(dome.width), round(dome.height))
            if rect.right < 0 or rect.left > self.width or rect.bottom < 0 or rect.top > self.height:
                continue
            colour = (104, 239, 223) if powered else (76, 115, 142)
            fill = pygame.Surface(rect.size, pygame.SRCALPHA)
            fill.fill((*colour, 22 if powered else 9))
            screen.blit(fill, rect.topleft)
            pygame.draw.ellipse(screen, colour, rect, width=2)

    def _draw_bubbles(self, screen: pygame.Surface, elapsed: float, camera_x: float) -> None:
        for world_x, base_y, radius, phase in self.bubbles:
            screen_x = (world_x - camera_x * 0.22) % (self.width + 80) - 40
            screen_y = (
                base_y - elapsed * (9 + radius * 1.6) + math.sin(elapsed + phase) * 7
            ) % (self.height + 30)
            pygame.draw.circle(
                screen,
                (112, 205, 218),
                (round(screen_x), round(screen_y)),
                radius,
                width=1,
            )

    def _draw_decorations(self, screen: pygame.Surface, game: Game) -> None:
        camera = game.camera
        for decoration in game.world.decorations:
            x, y = camera.world_to_screen(decoration.x, decoration.y)
            if x < -90 or x > self.width + 90 or y < -90 or y > self.height + 90:
                continue
            scale = decoration.scale
            base_x, base_y = round(x), round(y)
            stem = (18, 83, 91)
            highlight = (240, 178, 125)
            if "bubble" in decoration.kind:
                for index in range(5):
                    radius = max(2, round((5 + index % 2 * 2) * scale))
                    pygame.draw.circle(
                        screen, (166, 233, 229),
                        (base_x + (index % 2) * 9, base_y - index * 24),
                        radius, width=1,
                    )
            elif "shell" in decoration.kind or "mosaic" in decoration.kind:
                radius = max(8, round(17 * scale))
                pygame.draw.arc(
                    screen, highlight,
                    pygame.Rect(base_x - radius, base_y - radius, radius * 2, radius * 2),
                    math.pi, math.tau, max(2, round(3 * scale)),
                )
                pygame.draw.line(screen, stem, (base_x - radius, base_y), (base_x + radius, base_y), 3)
            else:
                height = round(42 * scale)
                pygame.draw.line(screen, stem, (base_x, base_y), (base_x, base_y - height), max(3, round(5 * scale)))
                for branch in (-1, 1):
                    pygame.draw.line(
                        screen, stem,
                        (base_x, base_y - round(height * 0.42)),
                        (base_x + round(branch * 20 * scale), base_y - round(height * 0.72)),
                        max(2, round(4 * scale)),
                    )
                    pygame.draw.circle(
                        screen, highlight,
                        (base_x + round(branch * 20 * scale), base_y - round(height * 0.72)),
                        max(3, round(5 * scale)),
                    )
                pygame.draw.circle(screen, (255, 207, 142), (base_x, base_y - height), max(3, round(5 * scale)))

    def _draw_platforms(self, screen: pygame.Surface, game: Game) -> None:
        camera = game.camera
        terrain = _hex_colour(dict(game.world.theme)["terrain"])
        trim = _hex_colour(dict(game.world.theme)["trim"])
        for platform in game.active_platforms:
            x, y = camera.world_to_screen(platform.x, platform.y)
            if x + platform.width < 0 or x > self.width:
                continue
            rect = pygame.Rect(round(x), round(y), round(platform.width), round(platform.height))
            if platform.id == "upper-reef-seal":
                pygame.draw.rect(screen, (18, 54, 80), rect, border_radius=7)
                pygame.draw.rect(screen, (112, 221, 225), rect, width=3, border_radius=7)
                for offset in range(12, rect.height, 26):
                    pygame.draw.line(screen, (65, 155, 181), (rect.left + 8, rect.top + offset), (rect.right - 8, rect.top + offset), 3)
            elif platform.one_way:
                pygame.draw.rect(screen, terrain, rect, border_radius=8)
                pygame.draw.line(screen, trim, rect.topleft, rect.topright, 4)
                pygame.draw.circle(screen, (255, 224, 168), (rect.left + 18, rect.top + 8), 3)
            else:
                pygame.draw.rect(screen, terrain, rect)
                pygame.draw.rect(screen, trim, (rect.x, rect.y, rect.width, 9))
                for offset in range(35, rect.width, 110):
                    pygame.draw.line(
                        screen,
                        (25, 82, 88),
                        (rect.x + offset, rect.y + 9),
                        (rect.x + offset + 24, rect.y),
                        3,
                    )

    def _draw_hazards(self, screen: pygame.Surface, game: Game) -> None:
        for hazard in game.world.hazards:
            x, y = game.camera.world_to_screen(hazard.x, hazard.y)
            if x + hazard.width < 0 or x > self.width:
                continue
            left, top = round(x), round(y)
            if hazard.kind == "spikes":
                count = max(1, round(hazard.width // 18))
                tooth_width = hazard.width / count
                for index in range(count):
                    x0 = left + round(index * tooth_width)
                    x1 = left + round((index + 1) * tooth_width)
                    pygame.draw.polygon(
                        screen, (239, 131, 117),
                        [(x0, top + round(hazard.height)), (round((x0 + x1) / 2), top), (x1, top + round(hazard.height))],
                    )
            else:
                pygame.draw.ellipse(
                    screen, (24, 97, 108),
                    pygame.Rect(left, top + round(hazard.height * 0.55), round(hazard.width), round(hazard.height * 0.45)),
                )
                for index in range(3):
                    bubble_x = left + round(hazard.width * (0.25 + 0.25 * index))
                    pygame.draw.circle(screen, (170, 239, 224), (bubble_x, top + 8 - index * 5), 4, width=1)

    def _draw_currents(self, screen: pygame.Surface, game: Game) -> None:
        """Show active water-current corridors without obscuring the level art."""
        puzzle = game.puzzle
        regions = []
        if game.is_bonus:
            for current in puzzle.definition.get("currents", ()):
                condition = current.get("when", {})
                active = True
                if "deviceId" in condition:
                    active = puzzle.states.get(condition["deviceId"]) == condition.get("value")
                if "phaseId" in condition:
                    active = puzzle.phase_active == bool(condition.get("active"))
                if not active:
                    continue
                sx, sy = game.camera.world_to_screen(current["x"], current["y"])
                rect = pygame.Rect(round(sx), round(sy), round(current["w"]), round(current["h"]))
                if rect.right < 0 or rect.left > self.width:
                    continue
                overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
                overlay.fill((95, 220, 220, 18))
                screen.blit(overlay, rect.topleft)
                pygame.draw.rect(screen, (95, 220, 220), rect, width=2, border_radius=8)
                direction = 1 if current["vx"] >= 0 else -1
                for index in range(4):
                    ax = rect.left + 35 + index * max(1, (rect.width - 70) // 3)
                    tip = ax + direction * 13
                    pygame.draw.line(screen, (151, 238, 225), (ax-direction*9, rect.centery), (tip, rect.centery), 2)
                    pygame.draw.line(screen, (151, 238, 225), (tip, rect.centery), (tip-direction*7, rect.centery-6), 2)
                    pygame.draw.line(screen, (151, 238, 225), (tip, rect.centery), (tip-direction*7, rect.centery+6), 2)
            return
        if hasattr(puzzle, "states") and "engine-valve-a" in puzzle.states:
            regions = [
                (puzzle.states["engine-valve-a"], 3220, 280, 500, 175, 1),
                (puzzle.states["engine-valve-b"], 3720, 280, 500, 175, 1),
            ]
        elif hasattr(puzzle, "states") and "reservoir-gate" in puzzle.states:
            regions = [
                (puzzle.states["reservoir-gate"], 1050, 285, 760, 170, 1),
                (puzzle.states["west-current-gate"], 1950, 285, 760, 170, -1),
                (puzzle.states["east-waterwheel-gate"], 2850, 285, 720, 170, 1),
                (puzzle.states["east-waterwheel-gate"], 4000, 280, 280, 175, 1),
            ]
        elif hasattr(puzzle, "states") and "basalt-baffle-a" in puzzle.states:
            regions = [
                (puzzle.states["basalt-baffle-a"] == 1, 560, 280, 850, 180, 1),
                (puzzle.states["basalt-baffle-b"] == 3, 1850, 280, 850, 180, -1),
                (puzzle.states["crystal-regulator"], 3000, 280, 850, 180, 1),
            ]
        elif hasattr(puzzle, "states") and "smoker-burst-valve" in puzzle.states:
            regions = [
                (puzzle.states["west-basalt-baffle"] == 2, 1320, 280, 560, 180, 1),
                (puzzle.phase_active, 2440, 280, 440, 180, 1),
                (puzzle.states["east-basalt-baffle"] == 3, 3340, 280, 560, 180, 1),
            ]
        elif hasattr(puzzle, "states") and "north-station-valve" in puzzle.states:
            regions = [
                (puzzle.states["north-deflector"] == 2, 820, 280, 820, 180, 1),
                (puzzle.states["hidden-sponge-receiver"], 1900, 280, 820, 180, 1),
                (puzzle.states["lower-lock-valve"], 3000, 280, 900, 180, 1),
            ]
        elif hasattr(puzzle, "states") and "west-current-valve" in puzzle.states:
            regions = [(puzzle.states["west-current-valve"], 1280, 285, 340, 175, 1), (puzzle.states["middle-current-valve"], 2580, 285, 240, 175, 1), (puzzle.states["east-current-valve"], 4180, 285, 420, 175, 1)]
        elif hasattr(puzzle, "states") and "kelp-fan" in puzzle.states:
            regions = [
                (puzzle.states["kelp-fan"] == 1, 920, 270, 720, 190, 1),
                (puzzle.states["kelp-fan"] == 1, 1640, 270, 520, 190, 1),
                (puzzle.states["side-root-switch"], 2400, 270, 1320, 190, 1),
            ]
        elif hasattr(puzzle, "states") and "shell-plate" in puzzle.states and puzzle.states["shell-plate"]:
            regions = [(3140, 330, 330, 140, 1)]
        for region in regions:
            if len(region) == 6:
                active, x, y, width, height, direction = region
                if not active:
                    continue
            else:
                x, y, width, height, direction = region
            sx, sy = game.camera.world_to_screen(x, y)
            bounds = pygame.Rect(round(sx), round(sy), round(width), round(height))
            if bounds.right < 0 or bounds.left > self.width or bounds.bottom < 0 or bounds.top > self.height:
                continue
            overlay = pygame.Surface((max(1, bounds.width), max(1, bounds.height)), pygame.SRCALPHA)
            overlay.fill((95, 220, 220, 18))
            screen.blit(overlay, bounds.topleft)
            centre_y = bounds.centery
            for index in range(5):
                arrow_x = bounds.left + 35 + index * max(1, (bounds.width - 70) // 4)
                tip_x = arrow_x + direction * 13
                pygame.draw.line(screen, (151, 238, 225), (arrow_x - direction * 9, centre_y), (tip_x, centre_y), 2)
                pygame.draw.line(screen, (151, 238, 225), (tip_x, centre_y), (tip_x - direction * 7, centre_y - 6), 2)
                pygame.draw.line(screen, (151, 238, 225), (tip_x, centre_y), (tip_x - direction * 7, centre_y + 6), 2)

        if hasattr(puzzle, "phase_active") and "smoker-burst-valve" in getattr(puzzle, "states", {}):
            phase_label = "SMOKER PULSE  ·  SURGE" if puzzle.phase_active else "SMOKER PULSE  ·  QUIET"
            phase_x, phase_y = game.camera.world_to_screen(2650, 238)
            phase_surface = self.small_font.render(phase_label, True, (255, 207, 151) if puzzle.phase_active else (174, 202, 215))
            screen.blit(phase_surface, (round(phase_x - phase_surface.get_width() / 2), round(phase_y - 20)))

        if hasattr(puzzle, "thermal_exposure") and "smoker-burst-valve" in getattr(puzzle, "states", {}):
            thermal = (
                (puzzle.phase_active, 2380, 270, 520, 185, (255, 113, 77), "HOT SMOKER PLUME"),
                (puzzle.states["smoker-burst-valve"], 2940, 270, 430, 185, (105, 190, 238), "COOLING FLOW"),
            )
            for active, wx, wy, ww, wh, tint, label_text in thermal:
                if not active:
                    continue
                sx, sy = game.camera.world_to_screen(wx, wy)
                rect = pygame.Rect(round(sx), round(sy), round(ww), round(wh))
                if rect.right < 0 or rect.left > self.width:
                    continue
                layer = pygame.Surface(rect.size, pygame.SRCALPHA)
                layer.fill((*tint, 24))
                screen.blit(layer, rect.topleft)
                pygame.draw.rect(screen, tint, rect, width=2, border_radius=8)
                label = self.small_font.render(label_text, True, tint)
                screen.blit(label, (rect.left + 8, rect.top + 7))

        if hasattr(puzzle, "water_surface_y") and "north-station-valve" in getattr(puzzle, "states", {}):
            sx, sy = game.camera.world_to_screen(920, puzzle.water_surface_y)
            ex, _ = game.camera.world_to_screen(1440, puzzle.water_surface_y)
            pygame.draw.line(screen, (110, 224, 238), (round(sx), round(sy)), (round(ex), round(sy)), 3)

        warning = getattr(puzzle, "pressure_warning_seconds", 0.0)
        pulse = getattr(puzzle, "pressure_pulse_seconds", 0.0)
        if warning > 0 or pulse > 0:
            origin = (2180, 345) if "smoker-burst-valve" in getattr(puzzle, "states", {}) else (700, 340)
            ox, oy = game.camera.world_to_screen(*origin)
            end_a = game.camera.world_to_screen(origin[0] + 700, origin[1] - 310)
            end_b = game.camera.world_to_screen(origin[0] + 700, origin[1] + 310)
            tint = (255, 179, 112) if warning > 0 else (140, 240, 218)
            pygame.draw.line(screen, tint, (round(ox), round(oy)), (round(end_a[0]), round(end_a[1])), 2)
            pygame.draw.line(screen, tint, (round(ox), round(oy)), (round(end_b[0]), round(end_b[1])), 2)

    def _draw_light_beams(self, screen: pygame.Surface, game: Game) -> None:
        """Draw the current optical paths, including the harmful red sentinel ray."""
        for beam in getattr(game.puzzle, "beam_segments", ()):
            x1, y1 = game.camera.world_to_screen(*beam["from"])
            x2, y2 = game.camera.world_to_screen(*beam["to"])
            colour = _hex_colour(str(beam["colour"]))
            width = max(1, round(float(beam["width"])))
            # A dark outer line keeps the light readable over both pale and dark terrain.
            pygame.draw.line(
                screen, (7, 28, 43), (round(x1), round(y1)), (round(x2), round(y2)),
                width=max(3, width + 5),
            )
            pygame.draw.line(
                screen, colour, (round(x1), round(y1)), (round(x2), round(y2)),
                width=width,
            )
            if beam["harmful"]:
                for pulse in range(3):
                    offset = (game.elapsed_seconds * 95 + pulse * 34) % max(1.0, math.hypot(x2 - x1, y2 - y1))
                    ratio = offset / max(1.0, math.hypot(x2 - x1, y2 - y1))
                    pygame.draw.circle(
                        screen, (255, 242, 222),
                        (round(x1 + (x2 - x1) * ratio), round(y1 + (y2 - y1) * ratio)),
                        3,
                    )

    def _draw_collectibles(self, screen: pygame.Surface, game: Game) -> None:
        palette = {
            "sea-berry": (255, 183, 109),
            "golden-krill": (255, 220, 111),
            "bubble-shell": (141, 225, 238),
            "life": (255, 139, 158),
            "checkpoint": (128, 232, 198),
            "badge": (255, 232, 151),
        }
        for item in game.world.collectibles:
            if item.id in game.collected_ids:
                continue
            x, y = game.camera.world_to_screen(item.x, item.y)
            if x < -30 or x > self.width + 30 or y < -30 or y > self.height + 30:
                continue
            colour = palette.get(item.power_up or item.kind, (235, 244, 224))
            radius = 11 if item.kind == "badge" else 8
            pygame.draw.circle(screen, (10, 48, 65), (round(x), round(y)), radius + 4)
            pygame.draw.circle(screen, colour, (round(x), round(y)), radius)
            pygame.draw.circle(screen, (255, 255, 242), (round(x - 2), round(y - 2)), max(2, radius // 3))

    def _draw_exit(self, screen: pygame.Surface, game: Game) -> None:
        x, y, width, height = game.world.exit_bounds
        screen_x, screen_y = game.camera.world_to_screen(x, y)
        rect = pygame.Rect(round(screen_x), round(screen_y), round(width), round(height))
        if rect.right < 0 or rect.left > self.width:
            return
        guardian_defeated = (game.bonus_encounter is not None and game.bonus_encounter.defeated) if game.is_bonus else game.bosses.defeated
        open_gate = game.puzzle.completed and (
            (game.is_bonus and guardian_defeated) or (not game.is_bonus and (not game.world.boss_id or guardian_defeated))
        )
        fill = (20, 109, 94) if open_gate else (35, 67, 87)
        trim = (159, 245, 220) if open_gate else (116, 161, 181)
        pygame.draw.rect(screen, fill, rect, border_radius=28)
        pygame.draw.rect(screen, trim, rect, width=4, border_radius=28)
        pygame.draw.ellipse(screen, (211, 255, 234), rect.inflate(-18, -22), width=2)
        if not open_gate:
            lock = self.small_font.render("SEALED", True, (216, 233, 239))
            screen.blit(lock, (rect.centerx - lock.get_width() // 2, rect.centery - 8))


    @staticmethod
    def _draw_dashed_line(
        screen: pygame.Surface,
        colour: tuple[int, int, int],
        start: tuple[float, float],
        end: tuple[float, float],
        *,
        dash_length: float = 13.0,
        gap_length: float = 8.0,
        width: int = 2,
    ) -> None:
        """Draw replay echoes with a broken line so they differ from live sonar."""
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dy)
        if length <= 0.001:
            return
        ux, uy = dx / length, dy / length
        offset = 0.0
        while offset < length:
            finish = min(length, offset + dash_length)
            a = (round(start[0] + ux * offset), round(start[1] + uy * offset))
            b = (round(start[0] + ux * finish), round(start[1] + uy * finish))
            pygame.draw.line(screen, colour, a, b, width)
            offset = finish + gap_length

    def _draw_acoustic_memory(self, screen: pygame.Surface, game: Game) -> None:
        """Show the optional Level 7 chamber, material returns and replay console."""
        puzzle = game.puzzle
        if not hasattr(puzzle, "chamber_bounds"):
            return
        left, top, width, height = puzzle.chamber_bounds
        sx, sy = game.camera.world_to_screen(left, top)
        chamber = pygame.Rect(round(sx), round(sy), round(width), round(height))
        if chamber.right < 0 or chamber.left > self.width:
            return
        veil = pygame.Surface((chamber.width, chamber.height), pygame.SRCALPHA)
        veil.fill((86, 74, 145, 22))
        screen.blit(veil, chamber.topleft)
        pygame.draw.rect(screen, (177, 157, 255), chamber, width=2, border_radius=10)

        material_colours = {
            "stone": (174, 190, 213),
            "hollow": (207, 165, 255),
            "absorbing": (105, 117, 145),
        }
        for surface_id, x, y, w, h, material in ECHO_SURFACES:
            if not surface_id.startswith("memory-"):
                continue
            px, py = game.camera.world_to_screen(x, y)
            rect = pygame.Rect(round(px), round(py), round(w), round(h))
            colour = material_colours[material]
            pygame.draw.rect(screen, (17, 24, 55), rect, border_radius=6)
            pygame.draw.rect(screen, colour, rect, width=3, border_radius=6)
            signature = "STONE / SHARP" if material == "stone" else "HOLLOW / RING"
            label = self.small_font.render(signature, True, (230, 225, 255))
            screen.blit(label, (rect.centerx - label.get_width() // 2, rect.top - 20))

        cx, cy = game.camera.world_to_screen(puzzle.console[0], puzzle.console[1])
        console = (round(cx), round(cy))
        pygame.draw.circle(screen, (19, 27, 62), console, 34)
        pygame.draw.circle(screen, (198, 174, 255), console, 27, width=3)
        pygame.draw.circle(screen, (231, 220, 255), console, 8)
        pygame.draw.circle(screen, (231, 220, 255), console, 17, width=1)
        prompt = "E: CANCEL" if puzzle.playback_active else "E: REPLAY"
        label = self.small_font.render(
            f"MEMORY CONSOLE  {prompt}  Q RECORD {puzzle.recording_count}/4",
            True, (244, 238, 255),
        )
        screen.blit(label, (console[0] - label.get_width() // 2, console[1] + 39))

        for pulse in puzzle.recordings:
            ox, oy = pulse["origin"]
            px, py = game.camera.world_to_screen(ox, oy)
            colour = (215, 197, 255) if pulse["player_index"] == 0 else (134, 220, 255)
            pygame.draw.circle(screen, colour, (round(px), round(py)), 7, width=2)
            tag = self.small_font.render(f"P{int(pulse['player_index']) + 1}", True, colour)
            screen.blit(tag, (round(px) + 9, round(py) - 8))
        for trace in puzzle.echo_traces:
            x1, y1 = game.camera.world_to_screen(trace["x1"], trace["y1"])
            x2, y2 = game.camera.world_to_screen(trace["x2"], trace["y2"])
            intensity = max(0.15, min(1.0, float(trace["intensity"])))
            colour = (180, 205, 235) if trace["signature"] == "sharp" else (207, 165, 255)
            colour = tuple(round(channel * intensity) for channel in colour)
            pygame.draw.line(screen, colour, (round(x1), round(y1)), (round(x2), round(y2)), 2)
        for trace in puzzle.playback_echoes:
            x1, y1 = game.camera.world_to_screen(trace["x1"], trace["y1"])
            x2, y2 = game.camera.world_to_screen(trace["x2"], trace["y2"])
            intensity = max(0.15, min(1.0, float(trace["intensity"])))
            colour = (180, 205, 235) if trace["signature"] == "sharp" else (207, 165, 255)
            colour = tuple(round(channel * intensity) for channel in colour)
            self._draw_dashed_line(
                screen, colour, (x1, y1), (x2, y2), dash_length=13.0, gap_length=8.0, width=2
            )
        for wave in puzzle.playback_waves:
            ox, oy = wave["origin"]
            px, py = game.camera.world_to_screen(ox, oy)
            progress = 1.0 - max(0.0, float(wave["remaining"])) / float(wave["duration"])
            radius = max(4, round(float(wave["range"]) * progress))
            colour = (232, 214, 255) if wave["player_index"] == 0 else (134, 220, 255)
            pygame.draw.circle(screen, colour, (round(px), round(py)), radius, width=3)
            pygame.draw.circle(screen, colour, (round(px), round(py)), 9, width=2)

    def _draw_norns_shade(self, screen: pygame.Surface, game: Game) -> None:
        """Render Level 19's sonar returns, gravity rune field and translucent shade."""
        if game.world.number != 19:
            return
        puzzle = game.puzzle
        camera = game.camera
        material_colours = {
            "stone": (174, 190, 213), "crystal": (182, 222, 255),
            "soft": (197, 165, 211), "absorbing": (105, 117, 145),
        }
        signatures = {"stone": "SHARP", "crystal": "FACETED", "soft": "MUFFLED", "absorbing": "DAMPED"}
        for surface in LEVEL_NINETEEN_ECHO_SURFACES:
            if surface.id not in puzzle.revealed_surfaces:
                continue
            sx, sy = camera.world_to_screen(surface.x, surface.y)
            rect = pygame.Rect(round(sx), round(sy), round(surface.width), round(surface.height))
            if rect.right < 0 or rect.left > self.width or rect.bottom < 0 or rect.top > self.height:
                continue
            colour = material_colours[surface.material]
            pygame.draw.rect(screen, (14, 30, 55), rect, border_radius=6)
            pygame.draw.rect(screen, colour, rect, width=3, border_radius=6)
            label = self.small_font.render(signatures[surface.material], True, (233, 244, 255))
            screen.blit(label, (rect.centerx - label.get_width() // 2, rect.top - 19))

        polarity = int(puzzle.states["fjord-gravity-anchor"])
        if puzzle.states["tide-rune"] and polarity in (1, 2):
            gx, gy, radius, _strength, _stop = FJORD_GRAVITY_FIELD
            sx, sy = camera.world_to_screen(gx, gy)
            colour = (120, 213, 255) if polarity == 1 else (255, 183, 142)
            pygame.draw.circle(screen, colour, (round(sx), round(sy)), round(radius), width=1)
            pygame.draw.circle(screen, colour, (round(sx), round(sy)), 18, width=3)

        actor = game.shade.actor if game.shade is not None else None
        if actor is not None:
            sx, sy = camera.world_to_screen(float(actor["x"]), float(actor["y"]))
            rect = pygame.Rect(round(sx), round(sy), round(float(actor["width"])), round(float(actor["height"])))
            layer = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.ellipse(layer, (174, 196, 255, 82), layer.get_rect())
            pygame.draw.ellipse(layer, (225, 235, 255, 190), layer.get_rect(), width=2)
            pygame.draw.ellipse(layer, (231, 238, 255, 100), layer.get_rect().inflate(-12, -10), width=1)
            screen.blit(layer, rect.topleft)
            label = self.small_font.render("NORN'S SHADE", True, (224, 234, 255))
            screen.blit(label, (rect.centerx - label.get_width() // 2, rect.top - 18))

    def _draw_vent_echoes(self, screen: pygame.Surface, game: Game) -> None:
        """Render Level 8 sonar surfaces once the player has revealed them."""
        puzzle = game.puzzle
        revealed = getattr(puzzle, "revealed_surfaces", set())
        if not revealed:
            return
        colours = {
            "absorbing": (116, 132, 157),
            "hollow": (207, 165, 255),
            "stone": (174, 190, 213),
        }
        for surface in LEVEL_EIGHT_ECHO_SURFACES:
            if surface.id not in revealed:
                continue
            x, y = game.camera.world_to_screen(surface.x, surface.y)
            rect = pygame.Rect(round(x), round(y), round(surface.width), round(surface.height))
            if rect.right < 0 or rect.left > self.width:
                continue
            colour = colours[surface.material]
            pygame.draw.rect(screen, (17, 24, 55), rect, border_radius=6)
            pygame.draw.rect(screen, colour, rect, width=3, border_radius=6)
            label = self.small_font.render(surface.material.upper(), True, (230, 225, 255))
            screen.blit(label, (rect.centerx - label.get_width() // 2, rect.top - 20))

    def _draw_rift_echoes(self, screen: pygame.Surface, game: Game) -> None:
        """Draw sonar-revealed Level 9 returns with their authored material signature."""
        revealed = getattr(game.puzzle, "revealed_surfaces", set())
        colours = {
            "stone": (174, 190, 213),
            "hollow": (207, 165, 255),
            "absorbing": (105, 117, 145),
        }
        for surface in LEVEL_NINE_ECHO_SURFACES:
            if surface.id not in revealed:
                continue
            sx, sy = game.camera.world_to_screen(surface.x, surface.y)
            rect = pygame.Rect(round(sx), round(sy), round(surface.width), round(surface.height))
            if rect.right < 0 or rect.left > self.width:
                continue
            colour = colours[surface.material]
            pygame.draw.rect(screen, (17, 24, 55), rect, border_radius=6)
            pygame.draw.rect(screen, colour, rect, width=3, border_radius=6)
            label = self.small_font.render(surface.material.upper(), True, (230, 225, 255))
            screen.blit(label, (rect.centerx - label.get_width() // 2, rect.top - 20))

    def _draw_devices(self, screen: pygame.Surface, game: Game) -> None:
        camera = game.camera
        active_colours = {
            "outer-bud": (255, 193, 145),
            "bubble-vent": (129, 231, 218),
            "seedshot-bud": (151, 238, 195),
            "shell-organism": (249, 218, 153),
            "nursery-bud": (143, 226, 190),
            "reef-anemone": (208, 170, 255),
            "gate-bud": (255, 165, 143),
            "tide-heart": (109, 220, 232),
            "glow-heart": (255, 208, 126),
            "deep-echo-shell": (191, 176, 255),
            "root-heart": (149, 222, 160),
            "echo-anchor": (190, 174, 255),
            "current-anchor": (104, 221, 235),
            "light-anchor": (255, 224, 153),
            "seedling-bud": (159, 231, 160),
            "kelp-fan": (119, 214, 154),
            "side-root-switch": (188, 224, 145),
            "heart-root-gate": (232, 199, 128),
            "tide-valve": (111, 220, 232),
            "tide-deflector": (165, 236, 208),
            "west-floe": (190, 231, 247), "middle-floe": (190, 231, 247), "east-floe": (190, 231, 247),
            "west-current-valve": (126, 222, 236), "middle-current-valve": (126, 222, 236), "east-current-valve": (126, 222, 236),
            "refraction-mirror": (192, 230, 250), "ice-cyan-receiver": (98, 231, 255), "ice-amber-receiver": (255, 180, 94),
            "west-mooring": (150, 231, 207), "middle-mooring": (150, 231, 207), "east-mooring": (150, 231, 207),
            "spore-pillar-a": (236, 188, 112),
            "spore-pillar-b": (115, 213, 192),
            "spore-pillar-c": (181, 154, 231),
            "root-current-switch": (171, 224, 147),
            "shore-mirror": (155, 232, 247),
            "blue-mirror": (115, 199, 238),
            "hidden-frost-receiver": (184, 245, 255),
            "aurora-mirror": (190, 219, 255),
            "shore-prism": (98, 231, 255),
            "shore-ice-prism": (255, 180, 94),
            "frost-prism": (174, 241, 255),
            "aurora-prism": (98, 231, 255),
            "aurora-ice-prism": (255, 180, 94),
            "low-beacon": (151, 231, 255), "vault-beacon": (176, 222, 255),
            "crown-beacon": (218, 198, 255), "hidden-archive-receiver": (229, 248, 255),
            "prism-wheel": (190, 219, 255), "vault-frost-relay": (160, 235, 255),
            "north-station-valve": (92, 213, 226), "north-pressure-core": (115, 224, 206),
            "north-pressure-cradle": (140, 238, 216), "north-deflector": (105, 204, 235),
            "hidden-sponge-receiver": (167, 245, 214), "lower-lock-valve": (86, 199, 222),
            "transit-relief-wheel": (123, 221, 235),
            "hidden-smoker-receiver": (174, 245, 220), "west-basalt-baffle": (126, 216, 226),
            "smoker-burst-valve": (255, 190, 118), "smoker-core": (170, 212, 224),
            "smoker-cradle": (140, 230, 211), "east-basalt-baffle": (128, 222, 230),
            "smoker-regulator": (165, 244, 210), "smoker-thermal-relay": (255, 160, 112),
            "shore-rune": (225, 205, 151), "tide-rune": (114, 216, 232),
            "sky-rune": (194, 214, 255), "fjord-gravity-anchor": (171, 194, 255),
            "fjord-gate": (197, 224, 247), "fjord-prism": (135, 228, 255),
            "shade-memory-sigil": (211, 180, 255), "shade-memory-plate": (198, 184, 255),
            "shade-secret-switch": (255, 219, 163), "shade-secret-switch": (255, 219, 163), "shade-memory-cache": (236, 214, 166),
            "west-root-weight": (165, 221, 207), "west-root-plate": (130, 228, 198),
            "root-current-valve": (111, 220, 232), "yggdrasil-gravity-anchor": (171, 194, 255),
            "yggdrasil-repel-anchor": (255, 188, 143), "hidden-root-rune-a": (191, 220, 255),
            "hidden-root-rune-b": (191, 220, 255), "east-root-weight": (165, 221, 207),
            "east-root-plate": (130, 228, 198), "world-tree-mirror": (190, 219, 255),
            "world-root-prism": (135, 228, 255),
            "fjord-rune-a": (225, 205, 151), "fjord-rune-b": (114, 216, 232),
            "fjord-rune-c": (194, 214, 255), "ragnarok-gravity-anchor": (171, 194, 255),
            "root-valve": (111, 220, 232), "root-anchor": (165, 221, 207),
            "root-cradle": (130, 228, 198), "hidden-aurora-receiver": (229, 248, 255),
            "sanctum-wheel": (190, 219, 255), "sanctum-prism": (135, 228, 255),
            "sanctum-solo-switch": (255, 219, 163), "sanctum-duet-cache": (236, 214, 166),
        }
        if hasattr(game.puzzle, "frost_bounds") and game.puzzle.states.get("vault-beacon", False):
            fx, fy, fw, fh = game.puzzle.frost_bounds
            sx, sy = camera.world_to_screen(fx, fy)
            frost_rect = pygame.Rect(round(sx), round(sy), round(fw), round(fh))
            if frost_rect.right >= 0 and frost_rect.left <= self.width:
                frost_layer = pygame.Surface(frost_rect.size, pygame.SRCALPHA)
                frost_layer.fill((157, 224, 255, 36))
                screen.blit(frost_layer, frost_rect.topleft)
                pygame.draw.rect(screen, (155, 224, 255), frost_rect, width=2, border_radius=8)
                label = self.small_font.render("AURORA FROST  ·  EXPOSURE", True, (220, 247, 255))
                screen.blit(label, (frost_rect.left + 8, frost_rect.top + 8))
        if hasattr(game.puzzle, "water_surface_y"):
            basin_x, basin_y, basin_w, basin_h = game.puzzle.water_volume
            bx, by = camera.world_to_screen(basin_x, basin_y)
            basin_rect = pygame.Rect(round(bx), round(by), round(basin_w), round(basin_h))
            if basin_rect.right >= 0 and basin_rect.left <= self.width:
                water_layer = pygame.Surface(basin_rect.size, pygame.SRCALPHA)
                water_layer.fill((34, 157, 181, 24))
                screen.blit(water_layer, basin_rect.topleft)
                _, surface_y = camera.world_to_screen(0, game.puzzle.water_surface_y)
                pygame.draw.line(screen, (102, 225, 222), (basin_rect.left, round(surface_y)), (basin_rect.right, round(surface_y)), 3)
                pygame.draw.rect(screen, (73, 185, 196), basin_rect, width=1, border_radius=8)
        if getattr(game.puzzle, "pressure_pulse_seconds", 0) > 0:
            ex, ey = camera.world_to_screen(700, 340)
            cx, cy = camera.world_to_screen(game.puzzle.core.x, game.puzzle.core.y)
            pygame.draw.line(screen, (119, 239, 223), (round(ex), round(ey)), (round(cx), round(cy)), 4)
            pygame.draw.circle(screen, (201, 255, 242), (round(cx), round(cy)), 9, width=2)
        for device in game.puzzle.devices:
            if device.hidden and device.id not in getattr(game.puzzle, "revealed", set()):
                continue
            active = game.puzzle.states[device.id]
            colour = active_colours.get(device.id, (153, 191, 181)) if active else (117, 165, 172)
            if device.id == "rift-resonant-crystal":
                world_x, world_y = game.puzzle.crystal_position
            elif device.id == "root-seed-stone":
                world_x, world_y = game.puzzle.seed_stone_position
            elif device.id in ("west-floe", "middle-floe", "east-floe"):
                world_x, world_y = game.puzzle.floe_position(device.id)
            elif device.id == "west-root-weight":
                world_x, world_y = game.puzzle.west_weight_position
            elif device.id == "east-root-weight":
                world_x, world_y = game.puzzle.east_weight_position
            elif device.id == "root-anchor":
                world_x, world_y = game.puzzle.root_anchor_position
            else:
                world_x, world_y = device.x, device.y
            x, y = camera.world_to_screen(world_x, world_y)
            if device.shootable and not game.puzzle.states["outer-bud"] and not active:
                continue
            if device.id in ("west-root-weight", "east-root-weight"):
                weight = pygame.Rect(round(x - 26), round(y - 21), 52, 42)
                pygame.draw.rect(screen, (19, 48, 69), weight.inflate(10, 8), border_radius=7)
                pygame.draw.rect(screen, colour if active else (117, 153, 171), weight, border_radius=5)
                pygame.draw.rect(screen, (225, 247, 248), weight, width=2, border_radius=5)
                pygame.draw.line(screen, (48, 93, 112), (weight.left + 9, weight.centery), (weight.right - 9, weight.centery), 3)
            elif device.id in ("west-root-plate", "east-root-plate"):
                plate = pygame.Rect(round(x - 52), round(y - 25), 104, 50)
                pygame.draw.rect(screen, (18, 48, 68), plate.inflate(8, 8), border_radius=7)
                pygame.draw.rect(screen, colour if active else (111, 148, 166), plate, width=3, border_radius=6)
            elif device.id in ("yggdrasil-gravity-anchor", "yggdrasil-repel-anchor"):
                centre = (round(x), round(y))
                polarity = int(active)
                coil_colour = ((151, 181, 190), (111, 220, 255), (255, 180, 111))[polarity]
                pygame.draw.circle(screen, (18, 49, 66), centre, 28)
                pygame.draw.circle(screen, coil_colour, centre, 22, width=4)
                pygame.draw.circle(screen, coil_colour, centre, 13, width=2)
                sign = ("○", "+", "−")[polarity]
                label = self.font.render(sign, True, (245, 251, 237))
                screen.blit(label, (centre[0] - label.get_width() // 2, centre[1] - label.get_height() // 2))
            elif device.id == "world-tree-mirror":
                centre = (round(x), round(y))
                pygame.draw.circle(screen, (18, 49, 66), centre, 27)
                pygame.draw.circle(screen, colour if active == 2 else (112, 149, 166), centre, 21, width=4)
                angle = int(active) * math.pi / 4
                pygame.draw.line(screen, (235, 250, 255), (round(x - math.cos(angle) * 16), round(y - math.sin(angle) * 16)), (round(x + math.cos(angle) * 16), round(y + math.sin(angle) * 16)), 5)
            elif device.id in ("hidden-root-rune-a", "hidden-root-rune-b"):
                rune = (round(x), round(y))
                pygame.draw.circle(screen, (20, 42, 66), rune, 27)
                pygame.draw.polygon(screen, colour if active else (115, 145, 171), [
                    (rune[0], rune[1] - 22), (rune[0] + 18, rune[1]),
                    (rune[0], rune[1] + 22), (rune[0] - 18, rune[1]),
                ], width=4)
            elif device.id == "world-root-prism":
                centre = (round(x), round(y))
                pygame.draw.polygon(screen, colour if active else (105, 145, 171), [
                    (centre[0], centre[1] - 25), (centre[0] + 20, centre[1]),
                    (centre[0], centre[1] + 25), (centre[0] - 20, centre[1]),
                ], width=4)
            elif device.id in ("root-current-valve", "root-valve"):
                centre = (round(x), round(y))
                pygame.draw.circle(screen, (18, 49, 66), centre, 25)
                pygame.draw.circle(screen, colour if active else (126, 163, 179), centre, 19, width=4)
                for spoke in range(4):
                    angle = spoke * math.pi / 2 + math.pi / 4
                    pygame.draw.line(screen, colour, centre, (round(x + math.cos(angle) * 15), round(y + math.sin(angle) * 15)), 3)
            elif device.id in ("west-mooring", "middle-mooring", "east-mooring"):
                plate = pygame.Rect(round(x - 48), round(y - 12), 96, 24)
                pygame.draw.rect(screen, (19, 50, 67), plate.inflate(8, 8), border_radius=6)
                pygame.draw.rect(screen, (140, 235, 206) if active else (142, 175, 188), plate, width=3, border_radius=5)
                pygame.draw.arc(screen, (225, 247, 232), plate.inflate(-12, -6), math.pi, math.tau, 3)
            elif device.id in ("west-floe", "middle-floe", "east-floe"):
                floe = pygame.Rect(round(x - 29), round(y - 24), 58, 48)
                angle = game.puzzle.floe_angle(device.id)
                local_points = [(-29, -14), (-19, -24), (21, -20), (29, 12), (12, 24), (-17, 18)]
                def rotate_point(point: tuple[int, int]) -> tuple[int, int]:
                    px, py = point
                    return (round(x + px * math.cos(angle) - py * math.sin(angle)),
                            round(y + px * math.sin(angle) + py * math.cos(angle)))
                outline = [rotate_point(point) for point in local_points]
                pygame.draw.ellipse(screen, (24, 66, 91), floe.inflate(12, 10))
                pygame.draw.polygon(screen, (172, 224, 242), outline)
                pygame.draw.polygon(screen, (231, 250, 255), [rotate_point(p) for p in [(-19, -19), (21, -15), (-5, -6)]], width=2)
                pygame.draw.line(screen, (246, 254, 255), rotate_point((-12, 7)), rotate_point((15, 11)), 2)
            elif device.id in ("west-current-valve", "middle-current-valve", "east-current-valve"):
                wheel = (round(x), round(y))
                colour = (130, 231, 220) if active else (171, 197, 211)
                pygame.draw.circle(screen, (18, 49, 66), wheel, 25)
                pygame.draw.circle(screen, colour, wheel, 19, width=4)
                pygame.draw.circle(screen, colour, wheel, 5)
                for spoke in range(4):
                    angle = spoke * math.pi / 2 + math.pi / 4
                    pygame.draw.line(screen, colour, wheel, (round(x + math.cos(angle) * 16), round(y + math.sin(angle) * 16)), 3)
            elif device.id in ("ice-cyan-receiver", "ice-amber-receiver"):
                receiver = (round(x), round(y))
                colour = (98, 231, 255) if device.id == "ice-cyan-receiver" else (255, 180, 94)
                pygame.draw.circle(screen, (18, 49, 66), receiver, 25)
                pygame.draw.circle(screen, colour if active else (112, 149, 166), receiver, 18, width=4)
                pygame.draw.circle(screen, colour, receiver, 6)
            elif device.id == "north-pressure-core":
                angle = game.puzzle.core_angle
                local = [(-27, -22), (27, -22), (27, 22), (-27, 22)]
                def core_point(point: tuple[int, int]) -> tuple[int, int]:
                    px, py = point
                    return (round(x + px * math.cos(angle) - py * math.sin(angle)),
                            round(y + px * math.sin(angle) + py * math.cos(angle)))
                outline = [core_point(point) for point in local]
                pygame.draw.polygon(screen, (17, 47, 66), [
                    core_point((-32, -26)), core_point((32, -26)),
                    core_point((32, 26)), core_point((-32, 26)),
                ])
                pygame.draw.polygon(screen, (115, 224, 206) if active else (122, 161, 179), outline)
                pygame.draw.polygon(screen, (225, 251, 246), outline, width=2)
                pygame.draw.line(screen, (20, 66, 83), core_point((-18, 0)), core_point((18, 0)), 3)
            elif device.id == "smoker-core":
                core = pygame.Rect(round(x - 27), round(y - 22), 54, 44)
                pygame.draw.rect(screen, (17, 47, 66), core.inflate(10, 8), border_radius=8)
                pygame.draw.rect(screen, (122, 161, 179), core, border_radius=6)
                pygame.draw.rect(screen, (225, 251, 246), core, width=2, border_radius=6)
                pygame.draw.line(screen, (20, 66, 83), (core.left + 9, core.centery), (core.right - 9, core.centery), 3)
            elif device.id in ("west-basalt-baffle", "east-basalt-baffle", "north-deflector"):
                centre = (round(x), round(y))
                pygame.draw.circle(screen, (16, 43, 62), centre, 25)
                pygame.draw.circle(screen, colour, centre, 20, width=3)
                angle = int(active) * math.pi / 4
                pygame.draw.line(screen, (229, 248, 243), (round(x - math.cos(angle) * 16), round(y - math.sin(angle) * 16)), (round(x + math.cos(angle) * 16), round(y + math.sin(angle) * 16)), 5)
            elif device.id in ("smoker-burst-valve", "lower-lock-valve", "transit-relief-wheel"):
                centre = (round(x), round(y))
                pygame.draw.circle(screen, (15, 44, 62), centre, 25)
                pygame.draw.circle(screen, colour if active else (126, 163, 179), centre, 19, width=4)
                for spoke in range(4):
                    angle = spoke * math.pi / 2 + math.pi / 4
                    pygame.draw.line(screen, colour, centre, (round(x + math.cos(angle) * 15), round(y + math.sin(angle) * 15)), 3)
            elif device.id in ("smoker-thermal-relay", "hidden-smoker-receiver", "smoker-regulator"):
                centre = (round(x), round(y))
                pygame.draw.circle(screen, (16, 43, 62), centre, 23)
                pygame.draw.circle(screen, colour if active else (112, 149, 166), centre, 17, width=4)
                pygame.draw.circle(screen, (230, 252, 246), centre, 5)
            elif device.id == "refraction-mirror":
                centre = (round(x), round(y))
                pygame.draw.circle(screen, (22, 53, 69), centre, 25)
                pygame.draw.circle(screen, (173, 221, 240), centre, 19, width=4)
                angle = int(active) * math.pi / 4
                pygame.draw.line(screen, (255, 239, 191), (round(x - math.cos(angle) * 15), round(y - math.sin(angle) * 15)), (round(x + math.cos(angle) * 15), round(y + math.sin(angle) * 15)), 4)
            elif device.id == "rift-resonant-crystal":
                world_x, world_y = game.puzzle.crystal_position
            elif device.id == "root-seed-stone":
                world_x, world_y = game.puzzle.seed_stone_position
            else:
                world_x, world_y = device.x, device.y
            x, y = camera.world_to_screen(world_x, world_y)
            if x < -55 or x > self.width + 55 or y < -55 or y > self.height + 55:
                continue

            if device.id == "shade-memory-plate":
                px, py, pw, ph = SHADE_MEMORY_PLATE
                plate = pygame.Rect(round(x), round(y), round(pw), round(ph))
                pygame.draw.rect(screen, (26, 38, 70), plate.inflate(10, 8), border_radius=7)
                pygame.draw.rect(screen, (206, 192, 255) if active else (117, 139, 173), plate, width=3, border_radius=6)
                pygame.draw.arc(screen, (240, 233, 255), plate.inflate(-12, -8), math.pi, math.tau, 3)
            elif device.id in ("shore-rune", "tide-rune", "sky-rune"):
                rune = (round(x), round(y))
                pygame.draw.circle(screen, (20, 42, 66), rune, 27)
                pygame.draw.polygon(screen, active_colours.get(device.id, (200, 220, 245)) if active else (115, 145, 171), [
                    (rune[0], rune[1] - 22), (rune[0] + 18, rune[1]),
                    (rune[0], rune[1] + 22), (rune[0] - 18, rune[1]),
                ], width=4)
                pygame.draw.line(screen, (239, 248, 255), (rune[0] - 8, rune[1]), (rune[0] + 8, rune[1]), 2)
            elif device.id == "fjord-gravity-anchor":
                coil = (round(x), round(y))
                polarity = int(active)
                coil_colour = ((151, 181, 190), (111, 220, 255), (255, 180, 111))[polarity]
                pygame.draw.circle(screen, (18, 49, 66), coil, 28)
                pygame.draw.circle(screen, coil_colour, coil, 22, width=4)
                pygame.draw.circle(screen, coil_colour, coil, 13, width=2)
                sign = ("○", "+", "−")[polarity]
                label = self.font.render(sign, True, (245, 251, 237))
                screen.blit(label, (coil[0] - label.get_width() // 2, coil[1] - label.get_height() // 2))
            elif device.id == "fjord-gate":
                mirror = (round(x), round(y))
                pygame.draw.circle(screen, (22, 53, 69), mirror, 25)
                pygame.draw.circle(screen, (174, 213, 242) if active == 1 else (112, 149, 166), mirror, 19, width=4)
                angle = int(active) * math.pi / 4
                dx, dy = math.cos(angle) * 15, math.sin(angle) * 15
                pygame.draw.line(screen, (241, 247, 255), (round(x - dx), round(y - dy)), (round(x + dx), round(y + dy)), 4)
            elif device.id in ("sanctum-dawn-role", "sanctum-dusk-role"):
                plate = pygame.Rect(round(x - 55), round(y - 27), 110, 54)
                pygame.draw.rect(screen, (19, 42, 69), plate.inflate(8, 8), border_radius=8)
                plate_colour = (255, 215, 151) if device.id == "sanctum-dawn-role" else (160, 207, 255)
                pygame.draw.rect(screen, plate_colour if active else (106, 139, 165), plate, width=3, border_radius=6)
                rune_label = "DAWN · P1" if device.id == "sanctum-dawn-role" else "DUSK · P2"
                label = self.small_font.render(rune_label, True, (235, 246, 255))
                screen.blit(label, (plate.centerx - label.get_width() // 2, plate.centery - label.get_height() // 2))
            elif device.id == "sanctum-solo-switch":
                centre = (round(x), round(y))
                pygame.draw.circle(screen, (20, 46, 66), centre, 25)
                pygame.draw.circle(screen, (255, 219, 163) if active else (112, 149, 171), centre, 19, width=4)
                pygame.draw.line(screen, (255, 235, 190), (centre[0] - 10, centre[1]), (centre[0] + 10, centre[1]), 3)
                pygame.draw.line(screen, (255, 235, 190), (centre[0], centre[1] - 10), (centre[0], centre[1] + 10), 3)
            elif device.id == "sanctum-duet-cache":
                centre = (round(x), round(y))
                pygame.draw.circle(screen, (20, 46, 66), centre, 28)
                pygame.draw.circle(screen, (236, 214, 166) if active else (111, 143, 166), centre, 21, width=4)
                pygame.draw.circle(screen, (255, 244, 211), centre, 7, width=2)
            elif device.id == "fjord-prism":
                prism = (round(x), round(y))
                pygame.draw.circle(screen, (15, 50, 67), prism, 25)
                pygame.draw.polygon(screen, (150, 224, 255) if active else (106, 151, 174), [
                    (prism[0], prism[1] - 20), (prism[0] + 16, prism[1] - 2),
                    (prism[0] + 8, prism[1] + 18), (prism[0] - 8, prism[1] + 18),
                    (prism[0] - 16, prism[1] - 2),
                ])
            elif device.id == "rift-resonant-crystal":
                crystal = pygame.Rect(round(x - 24), round(y - 19), 48, 38)
                pygame.draw.ellipse(screen, (22, 30, 65), crystal.inflate(14, 12))
                pygame.draw.polygon(screen, (143, 111, 216), [
                    (crystal.centerx, crystal.top), (crystal.right, crystal.centery),
                    (crystal.centerx, crystal.bottom), (crystal.left, crystal.centery),
                ])
                pygame.draw.polygon(screen, (226, 209, 255), [
                    (crystal.centerx, crystal.top), (crystal.centerx, crystal.bottom),
                    (crystal.left, crystal.centery),
                ], width=2)
                pygame.draw.circle(screen, (255, 244, 202), crystal.center, 4)
            elif device.id == "weight-gallery":
                block = pygame.Rect(round(x - 24), round(y - 20), 48, 40)
                pygame.draw.polygon(screen, (111, 126, 128), [
                    (block.left + 5, block.top + 6),
                    (block.right - 8, block.top),
                    (block.right, block.bottom - 7),
                    (block.left + 7, block.bottom),
                ])
                pygame.draw.polygon(screen, (202, 212, 204), [
                    (block.left + 5, block.top + 6),
                    (block.right - 8, block.top),
                    (block.right - 5, block.top + 5),
                    (block.left + 8, block.top + 12),
                ])
                pygame.draw.rect(screen, (55, 74, 84), block, width=2, border_radius=4)
            elif device.id in ("colossus-pressure-plate", "colossus-core-cradle-west", "colossus-core-cradle-east"):
                plate = pygame.Rect(round(x - 35), round(y - 13), 70, 26)
                active_plate = bool(active)
                pygame.draw.rect(screen, (21, 51, 65), plate.inflate(8, 8), border_radius=6)
                pygame.draw.rect(screen, (136, 239, 195) if active_plate else (167, 187, 190), plate, width=3, border_radius=5)
                pygame.draw.arc(screen, (233, 239, 207), plate.inflate(-12, -6), math.pi, math.tau, 3)
            elif device.id == "colossus-magnetic-core":
                core = pygame.Rect(round(x - 27), round(y - 21), 54, 42)
                pygame.draw.ellipse(screen, (13, 49, 68), core.inflate(12, 12))
                pygame.draw.ellipse(screen, (82, 166, 194), core)
                pygame.draw.ellipse(screen, (204, 242, 245), core, width=3)
                pygame.draw.circle(screen, (255, 224, 159), core.center, 7)
                pygame.draw.circle(screen, (238, 250, 244), core.center, 3)
            elif device.id in ("colossus-attractor", "colossus-repeller"):
                coil = (round(x), round(y))
                polarity = int(active)
                coil_colour = ((154, 179, 190), (111, 220, 255), (255, 180, 111))[polarity]
                pygame.draw.circle(screen, (18, 49, 66), coil, 28)
                pygame.draw.circle(screen, coil_colour, coil, 22, width=4)
                pygame.draw.circle(screen, coil_colour, coil, 13, width=2)
                symbol = ("○", "+", "−")[polarity]
                label = self.font.render(symbol, True, (245, 251, 237))
                screen.blit(label, (coil[0] - label.get_width() // 2, coil[1] - label.get_height() // 2))
            elif device.id == "observatory-mirror":
                mirror = pygame.Rect(round(x - 22), round(y - 22), 44, 44)
                pygame.draw.circle(screen, (22, 53, 69), mirror.center, 25)
                pygame.draw.circle(screen, (174, 193, 194), mirror.center, 19, width=4)
                angle = int(active) * math.pi / 4
                dx, dy = math.cos(angle) * 15, math.sin(angle) * 15
                pygame.draw.line(screen, (255, 239, 191), (round(x - dx), round(y - dy)), (round(x + dx), round(y + dy)), 4)
            elif device.id == "colossus-prism":
                prism = (round(x), round(y))
                pygame.draw.circle(screen, (15, 50, 67), prism, 25)
                colour = (150, 238, 248) if active else (106, 151, 174)
                pygame.draw.polygon(screen, colour, [
                    (prism[0], prism[1] - 20),
                    (prism[0] + 16, prism[1] - 2),
                    (prism[0] + 8, prism[1] + 18),
                    (prism[0] - 8, prism[1] + 18),
                    (prism[0] - 16, prism[1] - 2),
                ])
                pygame.draw.polygon(screen, (235, 250, 235), [
                    (prism[0], prism[1] - 20),
                    (prism[0], prism[1] + 18),
                    (prism[0] - 16, prism[1] - 2),
                ], width=2)
            elif device.id in ("engine-valve-a", "engine-valve-b"):
                wheel = (round(x), round(y))
                valve_on = bool(active)
                wheel_colour = (144, 235, 190) if valve_on else (181, 190, 185)
                pygame.draw.circle(screen, (18, 49, 66), wheel, 27)
                pygame.draw.circle(screen, wheel_colour, wheel, 20, width=4)
                pygame.draw.circle(screen, wheel_colour, wheel, 5)
                for spoke in range(4):
                    angle = spoke * math.pi / 2 + math.pi / 4
                    end = (round(x + math.cos(angle) * 17), round(y + math.sin(angle) * 17))
                    pygame.draw.line(screen, wheel_colour, wheel, end, 3)
            elif device.id in ("reservoir-gate", "west-current-gate", "east-waterwheel-gate"):
                gate = pygame.Rect(round(x - 25), round(y - 30), 50, 60)
                pygame.draw.rect(screen, (23, 45, 59), gate.inflate(12, 8), border_radius=5)
                pygame.draw.rect(screen, (151, 170, 174), gate, width=3, border_radius=4)
                gate_open = bool(active)
                for slat in range(4):
                    slat_x = gate.left + 8 + slat * 11
                    if gate_open:
                        pygame.draw.line(screen, (128, 222, 194), (slat_x, gate.top + 5), (slat_x + 4, gate.top + 14), 3)
                    else:
                        pygame.draw.line(screen, (205, 190, 155), (slat_x, gate.top + 5), (slat_x, gate.bottom - 5), 4)
                pygame.draw.circle(screen, (126, 238, 201) if gate_open else (206, 164, 113), gate.midbottom, 5)
            elif device.id == "archive-polarity-control":
                coil = (round(x), round(y))
                polarity = int(active)
                coil_colour = ((151, 181, 190), (111, 220, 255), (255, 180, 111))[polarity]
                pygame.draw.circle(screen, (18, 49, 66), coil, 28)
                pygame.draw.circle(screen, coil_colour, coil, 22, width=4)
                pygame.draw.circle(screen, coil_colour, coil, 13, width=2)
                symbol = ("○", "+", "−")[polarity]
                label = self.font.render(symbol, True, (245, 251, 237))
                screen.blit(label, (coil[0] - label.get_width() // 2, coil[1] - label.get_height() // 2))
            elif device.id == "archive-iron-relic":
                relic = pygame.Rect(round(x - 26), round(y - 19), 52, 38)
                pygame.draw.rect(screen, (29, 49, 64), relic.inflate(10, 8), border_radius=6)
                pygame.draw.rect(screen, (139, 158, 171), relic, border_radius=4)
                pygame.draw.rect(screen, (222, 232, 224), relic, width=2, border_radius=4)
                pygame.draw.rect(screen, (65, 87, 100), relic.inflate(-16, -14), border_radius=2)
                pygame.draw.circle(screen, (239, 209, 157), relic.center, 4)
            elif device.id == "archive-weight":
                block = pygame.Rect(round(x - 24), round(y - 19), 48, 38)
                pygame.draw.rect(screen, (38, 48, 56), block.inflate(8, 8), border_radius=4)
                pygame.draw.polygon(screen, (135, 145, 147), [
                    (block.left + 4, block.top + 4),
                    (block.right - 5, block.top),
                    (block.right, block.bottom - 6),
                    (block.left + 7, block.bottom),
                ])
                pygame.draw.rect(screen, (195, 205, 198), block, width=2, border_radius=3)
                for mark in (-10, 0, 10):
                    pygame.draw.line(screen, (85, 100, 103), (round(x + mark), block.top + 7), (round(x + mark + 3), block.bottom - 7), 2)
            elif device.id in ("archive-magnetic-cradle", "archive-cradle"):
                plate = pygame.Rect(round(x - 32), round(y - 15), 64, 30)
                pygame.draw.rect(screen, (26, 51, 65), plate.inflate(8, 8), border_radius=6)
                pygame.draw.rect(screen, (161, 185, 183), plate, width=3, border_radius=5)
                pygame.draw.arc(screen, (229, 204, 151), plate.inflate(-8, -5), math.pi, math.tau, 3)
                pygame.draw.line(screen, (229, 204, 151), (plate.left + 8, plate.centery), (plate.right - 8, plate.centery), 2)
            elif device.id == "forecourt-iron-relic":
                relic = pygame.Rect(round(x - 26), round(y - 19), 52, 38)
                pygame.draw.rect(screen, (37, 54, 65), relic.inflate(10, 8), border_radius=7)
                pygame.draw.rect(screen, (144, 163, 173), relic, border_radius=5)
                pygame.draw.rect(screen, (220, 228, 218), relic, width=2, border_radius=5)
                pygame.draw.circle(screen, (68, 96, 111), relic.center, 7)
                pygame.draw.circle(screen, (232, 220, 179), relic.center, 3)
            elif device.id == "sentinel-shield":
                shield = pygame.Rect(round(x - 32), round(y - 24), 64, 48)
                pygame.draw.rect(screen, (31, 51, 65), shield.inflate(8, 8), border_radius=5)
                pygame.draw.rect(screen, (134, 154, 165), shield, border_radius=4)
                pygame.draw.rect(screen, (224, 225, 209), shield, width=2, border_radius=4)
                pygame.draw.line(screen, (55, 80, 95), shield.midleft, shield.midright, 2)
            elif device.id in ("forecourt-mirror", "gallery-mirror", "court-mirror", "sentinel-deflector", "shore-mirror", "blue-mirror", "aurora-mirror", "prism-wheel", "sanctum-wheel"):
                mirror = pygame.Rect(round(x - 22), round(y - 22), 44, 44)
                pygame.draw.circle(screen, (22, 53, 69), mirror.center, 25)
                pygame.draw.circle(screen, (174, 193, 194), mirror.center, 19, width=4)
                orientation = int(active) if isinstance(active, int) else 0
                angle = orientation * math.pi / 4
                dx, dy = math.cos(angle) * 15, math.sin(angle) * 15
                pygame.draw.line(
                    screen, (255, 239, 191),
                    (round(x - dx), round(y - dy)), (round(x + dx), round(y + dy)), 4,
                )
            elif device.id == "garden-shell-weight":
                shell_rect = pygame.Rect(round(x - 24), round(y - 16), 48, 32)
                pygame.draw.ellipse(screen, (14, 54, 74), shell_rect.inflate(10, 8))
                pygame.draw.ellipse(screen, (218, 191, 151), shell_rect)
                pygame.draw.arc(screen, (255, 239, 207), shell_rect.inflate(-6, -4), math.pi, math.tau, 3)
                for rib in (-12, 0, 12):
                    pygame.draw.line(screen, (142, 106, 92), (round(x + rib * 0.65), round(y - 10)), (round(x + rib), round(y + 9)), 2)
                pygame.draw.circle(screen, (255, 249, 226), (round(x), round(y - 1)), 4)
            elif device.id == "tide-deflector":
                mirror = (round(x), round(y))
                pygame.draw.circle(screen, (19, 52, 62), mirror, 27)
                pygame.draw.circle(screen, (177, 225, 209) if active == 1 else (112, 157, 150), mirror, 21, width=3)
                angle = int(active) * math.pi / 4
                dx, dy = math.cos(angle) * 17, math.sin(angle) * 17
                pygame.draw.line(screen, (226, 255, 215), (round(x - dx), round(y - dy)), (round(x + dx), round(y + dy)), 6)
                label = self.small_font.render(f"ORIENT {int(active)}", True, (235, 250, 221))
                screen.blit(label, (round(x - label.get_width()/2), round(y + 32)))
            elif device.id == "root-seed-stone":
                stone = pygame.Rect(round(x - 26), round(y - 21), 52, 42)
                pygame.draw.rect(screen, (49, 80, 65), stone.inflate(10, 8), border_radius=8)
                pygame.draw.rect(screen, (143, 177, 119), stone, border_radius=6)
                pygame.draw.line(screen, (211, 232, 174), stone.topleft, stone.bottomright, 3)
                pygame.draw.line(screen, (211, 232, 174), stone.topright, stone.bottomleft, 2)
            elif device.id == "root-cradle":
                plate = pygame.Rect(round(x - 52), round(y - 16), 104, 32)
                pygame.draw.rect(screen, (24, 58, 50), plate.inflate(8, 8), border_radius=8)
                pygame.draw.rect(screen, (166, 230, 153) if active else (106, 148, 112), plate, width=3, border_radius=6)
                pygame.draw.arc(screen, (226, 245, 186), plate.inflate(-18, -8), math.pi, math.tau, 3)
            elif device.id == "kelp-fan":
                fan = (round(x), round(y))
                pygame.draw.circle(screen, (17, 58, 60), fan, 29)
                pygame.draw.circle(screen, (151, 221, 159) if active == 1 else (100, 145, 127), fan, 23, width=3)
                angle = int(active) * math.pi / 2
                for blade in range(3):
                    a = angle + blade * math.tau / 3
                    tip = (round(x + math.cos(a) * 19), round(y + math.sin(a) * 19))
                    pygame.draw.line(screen, (197, 242, 174), fan, tip, 6)
                label = self.small_font.render(f"ORIENT {int(active)}", True, (235, 250, 221))
                screen.blit(label, (round(x - label.get_width()/2), round(y + 34)))
            elif device.id == "heart-root-gate":
                gate = pygame.Rect(round(x - 30), round(y - 34), 60, 68)
                pygame.draw.rect(screen, (20, 54, 53), gate.inflate(12, 8), border_radius=18)
                pygame.draw.rect(screen, (190, 231, 150) if active else (106, 148, 112), gate, width=4, border_radius=16)
                for root in (-16, 0, 16):
                    pygame.draw.arc(screen, (225, 245, 180), gate.inflate(root, -10), math.pi, math.tau, 3)
            elif device.id in ("basalt-baffle-a", "basalt-baffle-b", "rift-vent"):
                mirror = (round(x), round(y))
                orientation = int(active) % 4
                pygame.draw.circle(screen, (19, 39, 68), mirror, 27)
                pygame.draw.circle(screen, (177, 190, 211), mirror, 21, width=3)
                angle = orientation * math.pi / 4
                dx, dy = math.cos(angle) * 17, math.sin(angle) * 17
                pygame.draw.line(screen, (191, 231, 245), (round(x - dx), round(y - dy)), (round(x + dx), round(y + dy)), 6)
                pygame.draw.circle(screen, (255, 239, 191), mirror, 4)
                position = self.small_font.render(str(orientation), True, (245, 248, 255))
                screen.blit(position, (round(x + 25), round(y - 30)))
            else:
                base = active_colours.get(device.id, (153, 191, 181)) if active else (117, 165, 172)
                pygame.draw.circle(screen, (13, 57, 73), (round(x), round(y)), 26)
                pygame.draw.circle(screen, base, (round(x), round(y)), 18, width=3)
                for petal in range(5):
                    angle = petal * math.tau / 5 - math.pi / 2
                    px = round(x + math.cos(angle) * 13)
                    py = round(y + math.sin(angle) * 13)
                    pygame.draw.circle(screen, base, (px, py), 5 if active else 4)
                pygame.draw.circle(screen, (255, 242, 210), (round(x), round(y)), 5)

            if game.puzzle.nearby and game.puzzle.nearby.id == device.id:
                label = self.small_font.render(device.label, True, (243, 252, 240))
                screen.blit(label, (round(x - label.get_width() / 2), round(y - 43)))
                prompt = self.small_font.render("E  INTERACT", True, (255, 224, 168))
                screen.blit(prompt, (round(x - prompt.get_width() / 2), round(y + 29)))


    def _draw_level_two_living_systems(self, screen: pygame.Surface, game: Game) -> None:
        if game.world.number != 2:
            return
        puzzle = game.puzzle
        camera = game.camera
        sx, sy = camera.world_to_screen(puzzle.school_x, puzzle.school_y)
        centre = (round(sx), round(sy))
        # A small luminous school follows the authored route or the diver's whistle.
        pygame.draw.circle(screen, (24, 67, 82), centre, 25)
        for index, offset in enumerate((-19, -7, 6, 18)):
            fish_x = centre[0] + offset
            fish_y = centre[1] + round(math.sin(game.elapsed_seconds * 3 + index) * 4)
            fish = pygame.Rect(fish_x - 8, fish_y - 4, 16, 8)
            pygame.draw.ellipse(screen, (113, 231, 220), fish)
            pygame.draw.polygon(screen, (113, 231, 220), [
                (fish.left + 2, fish.centery), (fish.left - 5, fish.top - 2),
                (fish.left - 5, fish.bottom + 2),
            ])
            pygame.draw.circle(screen, (244, 255, 218), (fish.right - 4, fish.centery - 1), 1)
        if puzzle.school_follow_seconds > 0:
            pygame.draw.circle(screen, (147, 245, 232), centre, 31, width=2)
        plate_x, plate_y = camera.world_to_screen(3650, 420)
        plate = pygame.Rect(round(plate_x - 62), round(plate_y - 20), 124, 40)
        pygame.draw.ellipse(screen, (20, 54, 72), plate)
        pygame.draw.ellipse(
            screen,
            (121, 237, 197) if puzzle.states["garden-ecosystem-plate"] else (100, 161, 174),
            plate,
            width=3,
        )
        for x, y, call, owner, remaining in puzzle.call_waves:
            wx, wy = camera.world_to_screen(x, y)
            radius = round(12 + (720 - remaining) / 22)
            colour = (150, 236, 255) if call == "whistle" else (255, 220, 151)
            pygame.draw.circle(screen, colour, (round(wx), round(wy)), radius, width=2)

    def _draw_level_ten_living_systems(self, screen: pygame.Surface, game: Game) -> None:
        """Render growing kelp, its companion and the two authored root anchors."""
        if game.world.number != 10:
            return
        from .level_ten import LEVEL_TEN_ANCHORS, LEVEL_TEN_FIELDS

        puzzle = game.puzzle
        camera = game.camera
        for field in LEVEL_TEN_FIELDS:
            growth = puzzle.fields[field.id]
            if growth <= 0.02:
                continue
            height = round(field.height * (0.28 + growth * 0.72))
            x, y = camera.world_to_screen(field.x, field.y + field.height - height)
            rect = pygame.Rect(round(x), round(y), round(field.width), height)
            alpha = max(45, min(190, round(75 + growth * 100)))
            layer = pygame.Surface(rect.size, pygame.SRCALPHA)
            layer.fill((83, 184, 112, alpha))
            screen.blit(layer, rect.topleft)
            pygame.draw.rect(screen, (159, 226, 151), rect, width=2, border_radius=8)
            for strand in range(3):
                sx = rect.left + round((strand + 1) * rect.width / 4)
                sway = round(math.sin(game.elapsed_seconds * 2.4 + strand) * 7)
                pygame.draw.line(screen, (190, 241, 161), (sx, rect.bottom), (sx + sway, rect.top), 2)
            if field.gate and puzzle.gate_blocked(field.id):
                gx, gy, gw, gh = field.gate
                sx, sy = camera.world_to_screen(gx, gy)
                gate = pygame.Rect(round(sx), round(sy), round(gw), round(gh))
                pygame.draw.rect(screen, (127, 210, 135), gate, border_radius=5)
                pygame.draw.rect(screen, (215, 248, 180), gate, width=2, border_radius=5)

        from .level_ten import LEVEL_TEN_CURRENTS
        for current in LEVEL_TEN_CURRENTS:
            if puzzle.states[current.device_id] != current.active_value:
                continue
            left, top = camera.world_to_screen(current.x, current.y + current.height / 2)
            right, _ = camera.world_to_screen(current.x + current.width, current.y + current.height / 2)
            start_x, end_x = max(0, round(left)), min(self.width, round(right))
            if end_x <= start_x:
                continue
            y = round(top)
            for arrow_x in range(start_x + 24, end_x, 72):
                pygame.draw.line(screen, (117, 230, 184), (arrow_x, y), (arrow_x + 25, y), 2)
                pygame.draw.line(screen, (117, 230, 184), (arrow_x + 25, y), (arrow_x + 17, y - 6), 2)
                pygame.draw.line(screen, (117, 230, 184), (arrow_x + 25, y), (arrow_x + 17, y + 6), 2)

        for anchor in LEVEL_TEN_ANCHORS:
            x, y = camera.world_to_screen(anchor.x, anchor.y)
            centre = (round(x), round(y))
            held = puzzle.anchor_held is not None and puzzle.anchor_held.id == anchor.id
            pygame.draw.circle(screen, (24, 66, 60), centre, 19)
            pygame.draw.circle(screen, (197, 239, 154) if held else (119, 193, 145), centre, 13, width=3)
            pygame.draw.circle(screen, (225, 251, 194), centre, 5)
            pygame.draw.arc(screen, (173, 224, 154), pygame.Rect(round(x-28), round(y-28), 56, 56), math.pi, math.tau, 3)

        sx, sy = camera.world_to_screen(puzzle.companion_x, puzzle.companion_y)
        centre = (round(sx), round(sy))
        glow = (165, 255, 189) if puzzle.companion_mode == "assist" else (130, 224, 183)
        pygame.draw.circle(screen, (18, 68, 61), centre, 19)
        pygame.draw.ellipse(screen, glow, pygame.Rect(centre[0]-13, centre[1]-9, 26, 18))
        pygame.draw.circle(screen, (235, 255, 211), (centre[0]+5, centre[1]-3), 3)
        pygame.draw.circle(screen, (235, 255, 211), (centre[0]-5, centre[1]-3), 3)
        mode = self.small_font.render(f"KELP SPRITE · {puzzle.companion_mode.upper()}", True, (226, 255, 220))
        screen.blit(mode, (centre[0]-mode.get_width()//2, centre[1]-31))

    def _draw_level_eleven_living_systems(self, screen: pygame.Surface, game: Game) -> None:
        """Render the glowfish school, spore sprite, anchor and conditional crosswind."""
        if game.world.number != 11:
            return
        from .level_eleven import GARDEN_ANCHORS, GARDEN_CURRENT

        puzzle = game.puzzle
        camera = game.camera
        if puzzle.states["crosswind-fan"] == 1:
            left, top = camera.world_to_screen(GARDEN_CURRENT.x, GARDEN_CURRENT.y + GARDEN_CURRENT.height / 2)
            right, _ = camera.world_to_screen(GARDEN_CURRENT.x + GARDEN_CURRENT.width, GARDEN_CURRENT.y + GARDEN_CURRENT.height / 2)
            for arrow_x in range(max(0, round(left) + 24), min(self.width, round(right)), 76):
                y = round(top)
                pygame.draw.line(screen, (177, 248, 174), (arrow_x, y), (arrow_x + 28, y), 2)
                pygame.draw.line(screen, (177, 248, 174), (arrow_x + 28, y), (arrow_x + 19, y - 6), 2)
                pygame.draw.line(screen, (177, 248, 174), (arrow_x + 28, y), (arrow_x + 19, y + 6), 2)

        for anchor in GARDEN_ANCHORS:
            x, y = camera.world_to_screen(anchor.x, anchor.y)
            centre = (round(x), round(y))
            held = puzzle.anchor_held is not None and puzzle.anchor_held.id == anchor.id
            pygame.draw.circle(screen, (38, 64, 49), centre, 19)
            pygame.draw.circle(screen, (220, 247, 151) if held else (142, 205, 119), centre, 13, width=3)
            pygame.draw.circle(screen, (246, 255, 197), centre, 5)

        sx, sy = camera.world_to_screen(puzzle.school_x, puzzle.school_y)
        school_centre = (round(sx), round(sy))
        pygame.draw.circle(screen, (24, 72, 81), school_centre, 18)
        for offset in (-9, 0, 9):
            pygame.draw.ellipse(screen, (120, 236, 215), pygame.Rect(school_centre[0] + offset - 7, school_centre[1] - 4, 13, 8))
        pygame.draw.circle(screen, (239, 255, 206), (school_centre[0] + 8, school_centre[1] - 3), 2)

        cx, cy = camera.world_to_screen(puzzle.companion_x, puzzle.companion_y)
        companion_centre = (round(cx), round(cy))
        glow = (245, 220, 145) if puzzle.companion_mode == "assist" else (196, 184, 255)
        pygame.draw.circle(screen, (45, 54, 80), companion_centre, 18)
        pygame.draw.ellipse(screen, glow, pygame.Rect(companion_centre[0] - 13, companion_centre[1] - 9, 26, 18))
        pygame.draw.circle(screen, (255, 255, 224), (companion_centre[0] + 5, companion_centre[1] - 3), 3)
        label = self.small_font.render(f"SPORE SPRITE · {puzzle.companion_mode.upper()}", True, (245, 238, 210))
        screen.blit(label, (companion_centre[0] - label.get_width() // 2, companion_centre[1] - 31))

    def _draw_level_twelve_living_systems(self, screen: pygame.Surface, game: Game) -> None:
        """Render the cathedral sprite, root anchors and the two conditional currents."""
        if game.world.number != 12:
            return
        from .level_twelve import CATHEDRAL_ANCHORS, CATHEDRAL_CURRENTS

        puzzle = game.puzzle
        camera = game.camera
        for current in CATHEDRAL_CURRENTS:
            if not puzzle.states[current.device_id]:
                continue
            left, top = camera.world_to_screen(current.x, current.y + current.height / 2)
            right, _ = camera.world_to_screen(current.x + current.width, current.y + current.height / 2)
            for arrow_x in range(max(0, round(left) + 22), min(self.width, round(right)), 76):
                y = round(top)
                tip = arrow_x + 25
                pygame.draw.line(screen, (177, 248, 174), (arrow_x, y), (tip, y), 2)
                pygame.draw.line(screen, (177, 248, 174), (tip, y), (tip - 8, y - 6), 2)
                pygame.draw.line(screen, (177, 248, 174), (tip, y), (tip - 8, y + 6), 2)

        for anchor in CATHEDRAL_ANCHORS:
            x, y = camera.world_to_screen(anchor.x, anchor.y)
            centre = (round(x), round(y))
            held = puzzle.anchor_held is not None and puzzle.anchor_held.id == anchor.id
            pygame.draw.circle(screen, (35, 62, 49), centre, 19)
            pygame.draw.circle(screen, (224, 247, 158) if held else (142, 205, 119), centre, 13, width=3)
            pygame.draw.circle(screen, (246, 255, 197), centre, 5)

        cx, cy = camera.world_to_screen(puzzle.companion_x, puzzle.companion_y)
        centre = (round(cx), round(cy))
        glow = (245, 220, 145) if puzzle.companion_mode == "assist" else (196, 184, 255)
        pygame.draw.circle(screen, (45, 54, 80), centre, 18)
        pygame.draw.ellipse(screen, glow, pygame.Rect(centre[0] - 13, centre[1] - 9, 26, 18))
        pygame.draw.circle(screen, (255, 255, 224), (centre[0] + 5, centre[1] - 3), 3)
        label = self.small_font.render(f"KELP SPRITE · {puzzle.companion_mode.upper()}", True, (245, 238, 210))
        screen.blit(label, (centre[0] - label.get_width() // 2, centre[1] - 31))

    def _draw_level_thirteen_air_holes(self, screen: pygame.Surface, game: Game) -> None:
        """Show the five authored under-ice breathing holes and current air reserve."""
        if game.world.number != 13:
            return
        from .level_thirteen import BREATH_HOLES

        for index, (x, y, width, height) in enumerate(BREATH_HOLES, start=1):
            sx, sy = game.camera.world_to_screen(x, y)
            rect = pygame.Rect(round(sx), round(sy), round(width), round(height))
            pygame.draw.ellipse(screen, (13, 61, 93), rect)
            pygame.draw.ellipse(screen, (171, 235, 255), rect, width=3)
            pygame.draw.ellipse(screen, (227, 250, 255), rect.inflate(-18, -18), width=1)
            label = self.small_font.render(f"AIR {index}", True, (235, 252, 255))
            screen.blit(label, (rect.centerx - label.get_width() // 2, rect.top + 8))

    def _draw_projectiles(self, screen: pygame.Surface, game: Game) -> None:
        for projectile in game.projectiles:
            x, y = game.camera.world_to_screen(projectile.x, projectile.y)
            pygame.draw.circle(
                screen, (99, 242, 231), (round(x), round(y)), round(projectile.radius + 3)
            )
            pygame.draw.circle(
                screen, (238, 255, 250), (round(x), round(y)), round(projectile.radius)
            )

        for projectile in game.walkers.projectiles:
            x, y = game.camera.world_to_screen(projectile.x, projectile.y)
            colour = getattr(projectile, "colour", (255, 111, 111))
            pygame.draw.circle(
                screen, colour, (round(x), round(y)), round(projectile.radius + 2)
            )
            pygame.draw.circle(
                screen, (245, 255, 255), (round(x - 1), round(y - 1)),
                max(1, round(projectile.radius * 0.45)),
            )

        bonus_projectiles = game.bonus_encounter.projectiles if game.is_bonus and game.bonus_encounter else ()
        for projectile in (*game.bosses.projectiles, *bonus_projectiles):
            x, y = game.camera.world_to_screen(projectile.x, projectile.y)
            pygame.draw.circle(
                screen, projectile.colour,
                (round(x), round(y)),
                round(projectile.radius + 4),
            )
            pygame.draw.circle(
                screen, (255, 249, 235),
                (round(x - 1), round(y - 1)),
                max(2, round(projectile.radius * 0.55)),
            )

    def _draw_enemies(self, screen: pygame.Surface, game: Game) -> None:
        for enemy in game.walkers.living():
            if self.enemy_sprites.draw(screen, enemy, game.camera.x, game.camera.y):
                continue
            warning = self.small_font.render(
                f"{enemy.type.upper()} SPRITES FAILED TO LOAD",
                True,
                (255, 224, 168),
            )
            screen.blit(
                warning,
                (round(enemy.x - game.camera.x), round(enemy.y - game.camera.y - 16)),
            )

    def _draw_bonus_puzzle(self, screen: pygame.Surface, game: Game) -> None:
        """Render the active Echo stage's authored devices and moving props."""
        puzzle, camera = game.puzzle, game.camera
        for device in puzzle.devices:
            if device.hidden and device.id not in puzzle.revealed:
                continue
            x, y = camera.world_to_screen(device.x, device.y)
            centre = (round(x), round(y))
            value = puzzle.states.get(device.id, False)
            active = bool(value)
            colour = (255, 190, 132) if active else (117, 177, 190)
            if device.id in puzzle.objects:
                obj = puzzle.objects[device.id]
                width, height = int(obj.get("w", 48)), int(obj.get("h", 38))
                rect = pygame.Rect(centre[0]-width//2, centre[1]-height//2, width, height)
                pygame.draw.rect(screen, (24, 53, 78), rect, border_radius=8)
                pygame.draw.rect(screen, colour, rect, width=4, border_radius=8)
            elif "cradle" in device.id:
                rect = pygame.Rect(centre[0]-52, centre[1]-25, 104, 50)
                pygame.draw.rect(screen, (20, 49, 66), rect, border_radius=6)
                pygame.draw.rect(screen, colour, rect, width=3, border_radius=6)
            elif "mirror" in device.id:
                pygame.draw.circle(screen, (22, 53, 69), centre, 25)
                pygame.draw.circle(screen, colour, centre, 19, width=4)
                angle = int(value) * math.pi / 4
                pygame.draw.line(screen, (255, 239, 191),
                    (round(x-math.cos(angle)*15), round(y-math.sin(angle)*15)),
                    (round(x+math.cos(angle)*15), round(y+math.sin(angle)*15)), 4)
            elif "anchor" in device.id:
                pygame.draw.circle(screen, (18, 49, 66), centre, 27)
                pygame.draw.circle(screen, colour, centre, 21, width=4)
                sign = ("○", "+", "−")[int(value) % 3] if isinstance(value, int) else "○"
                label = self.font.render(sign, True, (245, 251, 237))
                screen.blit(label, (centre[0]-label.get_width()//2, centre[1]-label.get_height()//2))
            elif "prism" in device.id or "receiver" in device.id:
                pygame.draw.polygon(screen, colour, [(centre[0], centre[1]-22),
                    (centre[0]+17, centre[1]), (centre[0], centre[1]+22),
                    (centre[0]-17, centre[1])], width=4)
            elif "vane" in device.id or "switch" in device.id or "drum" in device.id:
                pygame.draw.circle(screen, (24, 55, 70), centre, 22)
                pygame.draw.circle(screen, colour, centre, 17, width=3)
                for angle in (0, math.pi/2, math.pi, math.pi*1.5):
                    pygame.draw.line(screen, colour, centre,
                        (round(x+math.cos(angle)*15), round(y+math.sin(angle)*15)), 3)
            else:
                pygame.draw.circle(screen, (24, 53, 78), centre, 19)
                pygame.draw.circle(screen, colour, centre, 13, width=4)
                pygame.draw.circle(screen, (244, 255, 247), centre, 4)
            label = self.small_font.render(device.id.replace("-", " ").upper(), True, (226, 245, 237))
            screen.blit(label, (centre[0]-label.get_width()//2, centre[1]+29))
        if puzzle.index == 3:
            label = "VOID TIDE · PULL" if puzzle.phase_active else "VOID TIDE · STILL"
            colour = (255, 191, 224) if puzzle.phase_active else (173, 206, 232)
            phase = self.small_font.render(label, True, colour)
            screen.blit(phase, (self.width//2-phase.get_width()//2, 128))
        elif puzzle.index == 6:
            label = "PRESSURE PULSE · SURGE" if puzzle.phase_active else "PRESSURE PULSE · SETTLE"
            colour = (126, 255, 226) if puzzle.phase_active else (173, 206, 232)
            phase = self.small_font.render(label, True, colour)
            screen.blit(phase, (self.width//2-phase.get_width()//2, 128))

    def _draw_boss(self, screen: pygame.Surface, game: Game) -> None:
        if game.is_bonus:
            encounter = game.bonus_encounter
            if encounter is None:
                return
            boss = encounter.boss
            boss_name, boss_id = boss.defn["name"], boss.id
            boss_health, boss_max = boss.health, boss.max_health
        else:
            boss = game.bosses.boss
            if boss is None:
                return
            boss_name, boss_id = boss.name, boss.id
            boss_health, boss_max = boss.health, boss.max_health

        if not self.boss_sprites.draw(screen, boss, game.camera.x, game.camera.y):
            warning = self.small_font.render(
                f"{boss_id.upper()} SPRITES FAILED TO LOAD",
                True,
                (255, 224, 168),
            )
            screen.blit(
                warning,
                (round(boss.x - game.camera.x), round(boss.y - game.camera.y - 22)),
            )

        if game.is_bonus and boss.bonus:
            if game.bonus_stage == 2:
                for marker in boss.bonus.get("markers", ()):
                    if marker.get("done"):
                        continue
                    mx, my = game.camera.world_to_screen(marker["x"], marker["y"])
                    pygame.draw.circle(screen, (255, 215, 150), (round(mx), round(my)), 18, width=2)
                    pygame.draw.circle(screen, (255, 244, 215), (round(mx), round(my)), 4)
            elif game.bonus_stage == 3:
                decoy = boss.bonus.get("decoy")
                if decoy:
                    dx, dy = game.camera.world_to_screen(decoy["x"], decoy["y"])
                    pygame.draw.circle(screen, (207, 151, 244), (round(dx), round(dy)), 34, width=2)
                    pygame.draw.circle(screen, (238, 215, 255), (round(dx), round(dy)), 7)
            elif game.bonus_stage == 4:
                for pod in boss.bonus.get("pods", ()):
                    px, py = game.camera.world_to_screen(pod["x"], pod["y"])
                    centre = (round(px), round(py))
                    pygame.draw.circle(screen, (37, 73, 52), centre, 22)
                    pygame.draw.circle(screen, (181, 244, 123), centre, 18, width=3)
                    pygame.draw.circle(screen, (244, 255, 203), centre, 5)
                    hp = self.small_font.render(str(pod["hp"]), True, (255, 255, 226))
                    screen.blit(hp, (centre[0]-hp.get_width()//2, centre[1]-hp.get_height()//2))
            elif game.bonus_stage == 5:
                angle = float(boss.bonus.get("angle", -math.pi / 2))
                cx, cy = game.camera.world_to_screen(boss.x + boss.w / 2, boss.y + boss.h / 2)
                end = (round(cx + math.cos(angle) * 92), round(cy + math.sin(angle) * 92))
                pygame.draw.line(screen, (190, 242, 255), (round(cx), round(cy)), end, 8)
                pygame.draw.circle(screen, (236, 252, 255), end, 10)
                if boss.bonus.get("flash", 0) > 0:
                    pygame.draw.circle(screen, (230, 250, 255), (round(cx), round(cy)), 74, width=3)
            elif game.bonus_stage == 6:
                for mine in boss.bonus.get("mines", ()):
                    if mine.get("gone"):
                        continue
                    mx, my = game.camera.world_to_screen(mine["x"], mine["y"])
                    pygame.draw.circle(screen, (22, 57, 72), (round(mx), round(my)), 12)
                    pygame.draw.circle(screen, (102, 255, 227), (round(mx), round(my)), 9, width=3)
                    pygame.draw.line(screen, (198, 255, 243), (round(mx-5), round(my)), (round(mx+5), round(my)), 2)
            elif game.bonus_stage == 7:
                state = boss.bonus
                sequence = state.get("seq", ())
                expected = sequence[state.get("prog", 0)] if state.get("mode") == "input" and state.get("prog", 0) < len(sequence) else None
                shown = sequence[min(len(sequence)-1, int(state.get("timer", 0) / 0.8))] if state.get("mode") == "show" and sequence else None
                for index, rune in enumerate(state.get("runes", ())):
                    rx, ry = game.camera.world_to_screen(rune["x"], rune["y"])
                    centre = (round(rx), round(ry))
                    colour = (255, 246, 205) if rune.get("flash", 0) > 0 else (196, 173, 255)
                    pygame.draw.circle(screen, (31, 39, 77), centre, 25)
                    pygame.draw.circle(screen, colour, centre, 21, width=4)
                    if index == expected or index == shown:
                        pygame.draw.circle(screen, (255, 221, 130), centre, 30, width=3)
                    glyph = self.font.render(str(index + 1), True, (246, 245, 255))
                    screen.blit(glyph, (centre[0]-glyph.get_width()//2, centre[1]-glyph.get_height()//2))
        bar_width = 250
        bar_height = 13
        bar_x = self.width - bar_width - 24
        bar_y = 56
        pygame.draw.rect(
            screen, (9, 34, 52),
            pygame.Rect(bar_x - 8, bar_y - 19, bar_width + 16, 49),
            border_radius=8,
        )
        label = self.small_font.render(
            f"{boss_name}  ·  PHASE {boss.phase}",
            True,
            (250, 244, 224),
        )
        screen.blit(label, (bar_x, bar_y - 16))
        pygame.draw.rect(
            screen, (52, 70, 83),
            pygame.Rect(bar_x, bar_y, bar_width, bar_height),
            border_radius=6,
        )
        ratio = max(0.0, min(1.0, boss_health / boss_max))
        if ratio > 0:
            pygame.draw.rect(
                screen, (232, 101, 82),
                pygame.Rect(bar_x, bar_y, round(bar_width * ratio), bar_height),
                border_radius=6,
            )
        if game.is_bonus:
            hud = game.bonus_encounter.hud()
            hint, colour_hex = hud if hud else ("ECHO GUARDIAN", "#ffe39a")
            hint_colour = tuple(int(colour_hex.lstrip("#")[i:i+2], 16) for i in (0, 2, 4))
        else:
            vulnerable = game.puzzle.is_boss_vulnerable() if hasattr(game.puzzle, "is_boss_vulnerable") else True
            hint = "CORE EXPOSED — FIRE!" if vulnerable else "BOSS SHIELDED — PRESS Q FOR SONAR"
            hint_colour = (255, 236, 166) if vulnerable else (177, 220, 236)
        hint_surface = self.small_font.render(hint, True, hint_colour)
        screen.blit(hint_surface, (bar_x, bar_y + 19))

    def _draw_player(self, screen: pygame.Surface, game: Game) -> None:
        x, y = game.camera.world_to_screen(game.player.x, game.player.y)
        if not self.character_sprites.draw(
            screen,
            game.player,
            screen_x=x,
            screen_y=y,
            animation_time=game.elapsed_seconds,
            shooting=game.input.is_down("shoot"),
        ):
            warning = self.small_font.render(
                f"{game.player.character_type.upper()} ORIGINAL SPRITES FAILED TO LOAD",
                True,
                (255, 224, 168),
            )
            screen.blit(warning, (round(x), round(y - 18)))

    def _draw_partner(self, screen: pygame.Surface, game: Game) -> None:
        player = game.partner
        if player is None:
            return
        x, y = game.camera.world_to_screen(player.x, player.y)
        if not self.character_sprites.draw(
            screen, player, screen_x=x, screen_y=y,
            animation_time=game.elapsed_seconds,
            shooting=game.partner_input.is_down("shoot"),
        ):
            pygame.draw.ellipse(screen, (255, 215, 120), (round(x), round(y), round(player.width), round(player.height)))
        label = self.small_font.render("P2", True, (255, 235, 155))
        screen.blit(label, (round(x + player.width / 2 - label.get_width() / 2), round(y - 17)))

    def _draw_hud(self, screen: pygame.Surface, game: Game) -> None:
        settings = getattr(game, "accessibility", {})
        scale = 1.28 if settings.get("large_text") else 1.0
        high = settings.get("high_contrast", False)
        font = pygame.font.Font(None, round(25 * scale))
        small = pygame.font.Font(None, round(20 * scale))
        primary = (255, 255, 255) if high else (235, 250, 246)
        secondary = (255, 245, 90) if high else (225, 242, 229)
        muted = (255, 255, 255) if high else (207, 236, 235)
        title = font.render("ORCA ADVENTURE", True, primary)
        profile = getattr(game, "profile_name", "")
        subtitle_text = (
            f"BONUS CAMPAIGN — ECHO {game.bonus_stage}"
            if game.is_bonus else f"{game.world.world_name} — Stage {game.world.number}"
        )
        subtitle_text += f"   ·   P1 {game.player.character_type.title()}"
        if game.partner is not None:
            subtitle_text += f"   ·   P2 {game.partner.character_type.title()}"
        if profile:
            subtitle_text += f"   ·   {profile}"
        subtitle = small.render(subtitle_text, True, secondary)
        solved, total = game.puzzle.progress
        status_text = (
            f"Lives {game.lives}   Score {game.score}   Badges {len(game.badges)}/21   "
            f"Objectives {solved}/{total}"
        )
        if game.world.number == 13:
            status_text += f"   Air {round(game.puzzle.air)}%"
        if game.pressure_depth is not None:
            status_text += f"   Pressure {round(game.pressure_depth.exposure)}%"
        if game.shade is not None:
            status_text += f"   Shade {game.shade.mode.upper()}"
        status = small.render(status_text, True, secondary)
        message = small.render(game.status_message, True, primary)
        controls_text = "P1 WASD / F shoot / E interact / Q sonar"
        if game.shade is not None:
            controls_text += "   ·   R record/stop shade / T replay"
        if game.partner is not None:
            controls_text += "   ·   P2 Arrows / RCtrl shoot / RShift interact / RAlt sonar"
        controls_text += "   ·   P pause / O options"
        controls = small.render(controls_text, True, muted)
        screen.blit(title, (22, 14))
        screen.blit(subtitle, (22, 43))
        screen.blit(status, (22, 68))
        screen.blit(message, (22, 93))
        screen.blit(controls, (22, self.height - controls.get_height() - 12))

    def _draw_completion(self, screen: pygame.Surface, game: Game) -> None:
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((2, 20, 34, 185))
        screen.blit(overlay, (0, 0))
        title = self.font.render(
            (f"ECHO {game.bonus_stage} — {game.world.world_name.upper()} COMPLETE" if game.is_bonus else f"{game.world.world_name.upper()} — DIVE {(game.world.number - 1) % 3 + 1} COMPLETE"),
            True,
            (239, 255, 244),
        )
        sub = self.small_font.render(
            (f"{game.bonus_encounter.name} has fallen. Echo {game.bonus_stage} is restored." if game.is_bonus and game.bonus_encounter else f"{game.world.name if hasattr(game.world, 'name') else game.world.world_name} objective complete."),
            True,
            (191, 231, 221),
        )
        screen.blit(title, (self.width // 2 - title.get_width() // 2, self.height // 2 - 22))
        screen.blit(sub, (self.width // 2 - sub.get_width() // 2, self.height // 2 + 12))

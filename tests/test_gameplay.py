import pytest

from orca_game.game import Game


def test_level_one_starts_with_closed_upper_reef_seal():
    game = Game()

    assert any(platform.id == "upper-reef-seal" for platform in game.active_platforms)
    game.puzzle.states["bubble-vent"] = True
    game._sync_puzzle_geometry()
    assert all(platform.id != "upper-reef-seal" for platform in game.active_platforms)


def test_powerup_pickup_applies_original_sea_berry_effect():
    game = Game()
    game.player.x, game.player.y = 520, 350

    game._collect_items()

    assert game.player.size_scale == 1.4
    assert game.player.jump_scale == 1.0
    assert game.player.protection_hits == 1
    assert "sea-berry-1-1" in game.collected_ids


def test_life_and_checkpoint_pickups_update_game_state():
    game = Game()
    game.lives = 2
    life = next(item for item in game.world.collectibles if item.kind == "life")
    game.player.x, game.player.y = life.x, life.y
    game._collect_items()
    assert game.lives == 3

    checkpoint = next(item for item in game.world.collectibles if item.kind == "checkpoint")
    game.player.x, game.player.y = checkpoint.x, checkpoint.y
    game._collect_items()
    assert game.checkpoint == (checkpoint.x, checkpoint.y - game.player.height)


def test_hazard_uses_bubble_protection_before_consuming_a_life():
    game = Game()
    game.player.x, game.player.y = 690, 430
    game.player.invulnerability_seconds = 0
    game.player.protection_hits = 1
    game.player.active_power_up = "bubble-shell"

    game._apply_hazards()
    assert game.lives == 3
    assert game.player.protection_hits == 0
    assert game.player.invulnerability_seconds > 0

    game.player.invulnerability_seconds = 0
    game._apply_hazards()
    assert game.lives == 2


def test_last_life_recovery_restores_three_lives_at_checkpoint():
    game = Game()
    game.checkpoint = (2200, 372)
    game.lives = 1
    game.player.active_power_up = "sea-berry"
    game.player.size_scale = 1.4
    game.player.protection_hits = 0
    game.player.invulnerability_seconds = 0

    game._take_damage("test hazard")

    assert game.lives == 3
    assert game.deaths == 1
    assert (game.player.x, game.player.y) == (2200, 430 - game.player.height)
    assert game.player.grounded
    assert game.player.size_scale == 1.0
    assert game.player.protection_hits == 0


def test_exit_does_not_complete_until_all_required_puzzle_devices_are_awake():
    game = Game()
    x, y, _, _ = game.world.exit_bounds
    game.player.x, game.player.y = x, y

    game._check_exit()
    assert not game.level_complete

    for device_id in ("outer-bud", "bubble-vent", "shell-organism", "nursery-bud", "reef-anemone", "gate-bud"):
        game.puzzle.states[device_id] = True
    game._check_exit()

    assert game.level_complete


def test_shooting_uses_seedshot_projectiles_and_double_shot_pair():
    game = Game()
    game.input.press_key("f")
    game.player.double_shot = True

    game._update_shooting(1 / 60)

    assert len(game.projectiles) == 2
    assert game.projectiles[0].vx == 560
    assert game.projectiles[1].vx == 560


def test_both_divers_share_seedshot_creation_with_independent_cooldowns():
    game = Game(level_number=1, coop=True)
    partner = game.partner
    assert partner is not None

    game.player.x, game.player.y = 120.0, 100.0
    game.player.facing = -1
    game.player.double_shot = True
    partner.x, partner.y = 350.0, 200.0
    partner.facing = 1

    game.input.press_key("f")
    game.partner_input.press_key("right ctrl")
    game._update_shooting(1 / 60)
    game._update_partner_shooting(1 / 60)

    assert len(game.projectiles) == 3
    player_shots = game.projectiles[:2]
    partner_shot = game.projectiles[2]
    assert [shot.x for shot in player_shots] == pytest.approx(
        [game.player.x - 10, game.player.x - 10]
    )
    assert [shot.y for shot in player_shots] == pytest.approx([
        game.player.y + game.player.height * 0.48 - 3,
        game.player.y + game.player.height * 0.48 + 3,
    ])
    assert [shot.vx for shot in player_shots] == [-560, -560]
    assert [shot.vy for shot in player_shots] == [-65, 65]
    assert partner_shot.x == pytest.approx(partner.x + partner.width + 2)
    assert partner_shot.y == pytest.approx(partner.y + partner.height * 0.48)
    assert (partner_shot.vx, partner_shot.vy) == (560, 0)
    assert game.shoot_cooldown == pytest.approx(0.22)
    assert game.partner_shoot_cooldown == pytest.approx(0.22)
    assert game.audio_events == [("shoot", {}), ("shoot", {})]

    # Player 2 can fire again when its cooldown expires, without waiting for
    # Player 1's separate cooldown.
    game.partner_shoot_cooldown = 0.0
    game._update_partner_shooting(1 / 60)
    assert len(game.projectiles) == 4
    assert game.shoot_cooldown == pytest.approx(0.22)
    assert game.partner_shoot_cooldown == pytest.approx(0.22)


def test_size_powerups_preserve_player_feet_position():
    game = Game()
    game.player.y = 400
    original_feet = game.player.y + game.player.height

    game._apply_power_up("sea-berry")
    assert game.player.y + game.player.height == original_feet

    game._apply_power_up("golden-krill")
    assert game.player.y + game.player.height == original_feet

    game._clear_power_up()
    assert game.player.y + game.player.height == original_feet
    assert game.player.height == 43



def test_enemy_projectile_hits_player_and_uses_shared_damage_rules():
    from orca_game.enemies import EnemyProjectile

    game = Game()
    game.player.invulnerability_seconds = 0
    game.walkers.projectiles.append(
        EnemyProjectile(
            x=game.player.center_x,
            y=game.player.center_y,
            vx=0,
            vy=0,
        )
    )

    game.update(1 / 60)

    assert game.lives == 2
    assert game.player.invulnerability_seconds > 0
    assert not game.walkers.projectiles


def test_enemy_projectile_is_absorbed_by_bubble_shell_without_losing_life():
    from orca_game.enemies import EnemyProjectile

    game = Game()
    game.player.invulnerability_seconds = 0
    game.player.protection_hits = 1
    game.player.active_power_up = "bubble-shell"
    game.walkers.projectiles.append(
        EnemyProjectile(
            x=game.player.center_x,
            y=game.player.center_y,
            vx=0,
            vy=0,
        )
    )

    game.update(1 / 60)

    assert game.lives == 3
    assert game.player.protection_hits == 0
    assert game.player.invulnerability_seconds > 0
    assert not game.walkers.projectiles



@pytest.mark.parametrize("difficulty", ["easy", "hard"])
def test_score_awards_one_extra_life_per_crossed_ten_thousand(difficulty):
    game = Game(1, difficulty=difficulty)
    game.score = 9_999

    assert game.add_score(0) == ()
    assert game.lives == 3

    assert game.add_score(1) == (10_000,)
    assert game.score == 10_000
    assert game.lives == 4

    # A single award can cross multiple milestones.
    assert game.add_score(20_000) == (20_000, 30_000)
    assert game.score == 30_000
    assert game.lives == 6


def test_score_milestone_lives_respect_the_ninety_nine_life_cap():
    game = Game()
    game.lives = 98
    game.score = 9_999

    assert game.add_score(20_001) == (10_000, 20_000, 30_000)
    assert game.lives == 99


@pytest.mark.parametrize("points", [-1, float("inf"), float("-inf"), float("nan"), True])
def test_score_rejects_negative_non_finite_and_boolean_awards(points):
    game = Game()
    with pytest.raises(ValueError, match="finite non-negative"):
        game.add_score(points)
    assert game.score == 0
    assert game.lives == 3

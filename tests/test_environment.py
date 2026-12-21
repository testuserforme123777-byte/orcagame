from __future__ import annotations

import pytest

from types import SimpleNamespace

from orca_game.environment import (
    BioluminescenceSystem,
    TrenchLightingSystem,
    BreathPocket,
    BreathSystem,
    DirectionalPressureField,
    LightPropagationSystem,
    PressureDepthSystem,
    PressureDome,
    PressureEmitter,
    PressureRelay,
    PressureNetwork,
    apply_pressure_fields,
)
from orca_game.models import Player
from orca_game.game import Game
from orca_game.world import TrenchLightSource, create_campaign_level
from orca_game.config import SIMULATION_STEP


class Camera:
    @staticmethod
    def world_to_screen(x: float, y: float) -> tuple[float, float]:
        return x - 100, y





def test_breath_and_pressure_share_finite_zone_and_timer_validation():
    zone = (0.0, 0.0, 100.0, 100.0)
    pocket = BreathPocket("safe", 10.0, 10.0, 20.0, 20.0)
    dome = PressureDome("safe", 10.0, 10.0, 20.0, 20.0)

    invalid_zones = (
        (0.0, 0.0, float("nan"), 100.0),
        (0.0, 0.0, 100.0, float("inf")),
    )
    for invalid_zone in invalid_zones:
        with pytest.raises(ValueError, match="system values must be finite numbers"):
            BreathSystem(zone=invalid_zone, pockets=(pocket,))
        with pytest.raises(ValueError, match="system values must be finite numbers"):
            PressureDepthSystem(invalid_zone, (dome,))

    for invalid_timer in (
        {"warning_at": float("nan")},
        {"grace_seconds": float("inf")},
        {"damage_interval_seconds": float("nan")},
    ):
        with pytest.raises(ValueError, match="system values must be finite numbers"):
            BreathSystem(zone=zone, pockets=(pocket,), **invalid_timer)
        with pytest.raises(ValueError, match="system values must be finite numbers"):
            PressureDepthSystem(zone, (dome,), **invalid_timer)


def test_breath_system_keeps_component_delta_unclamped():
    system = BreathSystem(
        zone=(0, 0, 1000, 500),
        pockets=(BreathPocket("safe", 400, 400, 50, 50),),
        drain_per_second=10,
        refill_per_second=20,
        grace_seconds=1,
        damage_interval_seconds=1,
    )
    diver = Player(x=40, y=100)

    drained = system.update(diver, 1.0)
    assert drained["air"] == pytest.approx(90.0)

    state = system.state_for(0)
    state.air = 50
    state.grace_remaining = 0.5
    state.damage_remaining = 0.5
    refilled = system.update(Player(x=410, y=410), 1.0)
    assert refilled["air"] == pytest.approx(70.0)
    assert refilled["grace_remaining"] == pytest.approx(1.0)
    assert refilled["damage_remaining"] == pytest.approx(1.0)

    state.air = 0
    state.grace_remaining = 0.5
    state.damage_remaining = 0.5
    depleted = system.update(diver, 1.0)
    assert depleted["grace_remaining"] == pytest.approx(0.0)
    assert depleted["damage"] is False


def test_breath_system_tracks_air_independently_for_two_divers():
    system = BreathSystem(
        zone=(0, 0, 1000, 500),
        pockets=(BreathPocket("surface-shaft", 400, 50, 120, 120),),
    )
    diver_one = Player(x=40, y=250)
    diver_two = Player(x=450, y=80)

    first = system.update(diver_one, 2.0, 0)
    second = system.update(diver_two, 2.0, 1)

    assert first["air"] == 92
    assert second["air"] == 100
    assert second["pocket_id"] == "surface-shaft"
    assert system.state_for(0).air != system.state_for(1).air


def test_breath_system_applies_grace_then_damage_and_resets_outside_zone():
    system = BreathSystem(
        zone=(0, 0, 500, 500),
        pockets=(BreathPocket("safe", 400, 400, 20, 20),),
        max_air=4,
        drain_per_second=4,
        warning_at=3,
        grace_seconds=1.0,
        damage_interval_seconds=1.0,
    )
    diver = Player(x=30, y=100)

    result = system.update(diver, 1.0)
    assert result["air"] == 0
    assert result["warning_started"] is False
    assert result["damage"] is False
    # The source starts the grace timer on depletion, then applies a full
    # damage interval after grace expires.
    assert system.update(diver, 1.0)["damage"] is False
    assert system.update(diver, 0.1)["damage"] is False
    assert system.update(diver, 0.9)["damage"] is True

    diver.x = 700
    reset = system.update(diver, 0.1)
    assert reset["air"] == 4
    assert reset["warning"] is False


def test_pressure_system_uses_authored_safe_dome_and_recovers_exposure():
    system = PressureDepthSystem(
        (0, 0, 1000, 500),
        (PressureDome("entry", 20, 20, 180, 160),
         PressureDome("powered", 420, 20, 180, 160, "valve", True)),
    )
    diver = Player(x=250, y=200)

    exposed = system.update(diver, 3.0, {})
    assert exposed["exposure"] == 48
    assert exposed["protected"] is False

    diver.x = 440
    diver.y = 80
    protected = system.update(diver, 1.0, {"valve": True})
    assert protected["protected"] is True
    assert protected["dome_id"] == "powered"
    # Source default recovery is 32 exposure units per second.
    assert protected["exposure"] == 16
    assert protected["recovering"] is True


def test_pressure_dome_gate_requires_exact_puzzle_state_type():
    system = PressureDepthSystem(
        (0, 0, 1000, 500),
        (PressureDome("integer-valve-dome", 20, 20, 180, 160, "valve", 1),),
    )
    diver = Player(x=40, y=40)

    # A boolean True must not power a dome authored for integer state 1.
    unpowered = system.update(diver, 0.1, {"valve": True})
    assert unpowered["protected"] is False
    assert unpowered["dome_id"] is None

    powered = system.update(diver, 0.1, {"valve": 1})
    assert powered["protected"] is True
    assert powered["dome_id"] == "integer-valve-dome"


def test_directional_pressure_field_gate_requires_exact_puzzle_state_type():
    field = DirectionalPressureField(
        "integer-gated-field", 0, 0, 180, 140, 100, -40,
        1.0, "valve", 1,
    )
    diver = Player(x=20, y=20)

    # A boolean True must not activate a field authored for integer state 1.
    apply_pressure_fields((field,), {"valve": True}, (diver,), 0.05)
    assert diver.vx == 0.0
    assert diver.vy == 0.0

    apply_pressure_fields((field,), {"valve": 1}, (diver,), 0.05)
    assert diver.vx == pytest.approx(5.0)
    assert diver.vy == pytest.approx(-2.0)


def test_bioluminescence_builds_bounded_emitters_from_authored_decorations():
    decorations = (
        SimpleNamespace(kind="crystal", x=200, y=240),
        SimpleNamespace(kind="angler", x=500, y=180),
        SimpleNamespace(kind="ordinary-coral", x=800, y=300),
    )
    system = BioluminescenceSystem.from_decorations(decorations)

    visible = system.visible_sources(Camera(), 400, 300)
    assert len(system.sources) == 2
    assert [source.id for source, _, _ in visible] == [
        "decoration-0-crystal", "decoration-1-angler"
    ]
    assert visible[0][1:] == (100, 216)


def test_light_propagation_facade_keeps_reflection_and_occlusion_in_shared_tracer():
    system = LightPropagationSystem({
        "sources": [{
            "id": "test", "x": 0, "y": 0,
            "direction": {"x": 1, "y": 0}, "maxDistance": 100,
        }],
        "receivers": [{"id": "target", "x": 80, "y": 0, "radius": 8}],
    })
    blocked = system.configure(system.network, (
        {"id": "wall", "x": 40, "y": -10, "w": 5, "h": 20},
    ))

    assert blocked["segments"][0]["hit_type"] == "obstacle"
    assert blocked["receivers"][0]["active"] is False
    open_path = system.configure(system.network, ())
    assert open_path["receivers"][0]["active"] is True



def test_campaign_levels_use_shared_environment_systems_for_each_active_diver():
    arctic = Game(level_number=13, coop=True)
    assert arctic.breath_system is not None
    arctic.player.x, arctic.player.y = 80, 250
    arctic.partner.x, arctic.partner.y = 450, 80
    first = arctic.breath_system.update(arctic.player, 1.0, 0)
    second = arctic.breath_system.update(arctic.partner, 1.0, 1)
    assert first["air"] == 96
    assert second["air"] == 100

    hadal = Game(level_number=18, coop=True)
    assert hadal.pressure_depth is not None
    assert hadal.pressure_depth_partner is not None
    assert hadal.pressure_depth is not hadal.pressure_depth_partner


def test_bioluminescence_sources_are_authored_in_trench_worlds():
    game = Game(level_number=7)
    assert game.bioluminescence.sources
    assert all(source.radius > 0 for source in game.bioluminescence.sources)


def test_bioluminescence_has_authored_landmarks_across_all_campaign_worlds():
    expected = {
        1: "coral-coast",
        4: "sunken-ruins",
        7: "deep-sea-trench",
        10: "kelp-forest",
        13: "arctic-ice-shelf",
        16: "hadal-depths",
        19: "nordic-realms",
    }
    for level_number, world_id in expected.items():
        game = Game(level_number=level_number)
        assert game.world.world_id == world_id
        assert game.bioluminescence.sources, f"{world_id} has no authored light landmarks"
        assert len(game.bioluminescence.sources) <= 64
        assert all(source.radius > 0 and 0 < source.intensity <= 1
                   for source in game.bioluminescence.sources)



def test_environment_transition_moves_linked_water_breath_and_pressure_geometry_without_resetting_state():
    game = Game(level_number=13, coop=True)
    game.pressure_depth = PressureDepthSystem(
        (0, 0, 1000, 500), (PressureDome("old-dome", 10, 10, 100, 100),)
    )
    game.pressure_depth_partner = PressureDepthSystem(
        (0, 0, 1000, 500), (PressureDome("old-dome", 10, 10, 100, 100),)
    )

    breath_one = game.breath_system.state_for(0)
    breath_two = game.breath_system.state_for(1)
    breath_one.air, breath_one.grace_remaining = 23.0, 1.5
    breath_two.air, breath_two.damage_remaining = 61.0, 0.75
    pressure_one = game.pressure_depth
    pressure_two = game.pressure_depth_partner
    pressure_one.exposure, pressure_one.grace_remaining = 72.0, 2.0
    pressure_two.exposure, pressure_two.damage_cooldown = 84.0, 1.25
    game.surface_system.state_for(0).airtime = 0.4

    new_domes = (PressureDome("new-dome", 200, 30, 120, 100, "gate", True),)
    game.transition_environment(
        waterline_y=90.0,
        pressure_zone=(0, 30, 1000, 450),
        pressure_domes=new_domes,
    )

    assert game.surface_system.surface_y == 90.0
    assert game.surface_system.profile.holes[0][2] == 90.0
    assert game.breath_system.zone == (0.0, 90.0, float(game.world.width), float(game.world.height - 90.0))
    assert game.breath_system.pockets[0].y == 90.0
    assert (breath_one.air, breath_one.grace_remaining) == (23.0, 1.5)
    assert (breath_two.air, breath_two.damage_remaining) == (61.0, 0.75)
    assert game.surface_system.state_for(0).airtime == 0.4
    for system in (pressure_one, pressure_two):
        assert system.zone == (0.0, 30.0, 1000.0, 450.0)
        assert system.domes == new_domes
    assert (pressure_one.exposure, pressure_one.grace_remaining) == (72.0, 2.0)
    assert (pressure_two.exposure, pressure_two.damage_cooldown) == (84.0, 1.25)


def test_environment_transition_validates_all_geometry_before_mutating_any_system():
    import pytest

    game = Game(level_number=13)
    original_waterline = game.surface_system.surface_y
    original_breath_zone = game.breath_system.zone
    with pytest.raises(ValueError, match="Pressure zone"):
        game.transition_environment(
            waterline_y=95.0,
            pressure_zone=(0, 0, float("nan"), 100),
        )
    assert game.surface_system.surface_y == original_waterline
    assert game.breath_system.zone == original_breath_zone


def test_shared_pressure_network_fires_connected_relay_for_multiple_divers():
    network = PressureNetwork(
        PressureEmitter(
            "coil", 0.0, 100.0, (0.0, -1.0), 300.0, 0.6, 190.0, 1.4
        ),
        (PressureRelay(
            "crossflow", 0.0, 40.0, (1.0, 0.0), 300.0, 0.8, 0.82
        ),),
    )
    player = Player(x=100.0, y=0.0)
    partner = Player(x=150.0, y=0.0)

    bursts = network.fire((player, partner))

    assert len(bursts) == 2
    assert bursts[0]["emitter_id"] == "coil"
    assert bursts[0]["relay_id"] is None
    assert bursts[0]["affected_players"] == 0
    assert bursts[1]["relay_id"] == "crossflow"
    assert bursts[1]["strength"] == 190.0 * 0.82
    assert bursts[1]["affected_players"] == 2
    assert player.vx == pytest.approx(190.0 * 0.82)
    assert partner.vx == pytest.approx(190.0 * 0.82)


def test_shared_pressure_network_only_fires_relays_inside_primary_cone():
    network = PressureNetwork(
        PressureEmitter("coil", 0.0, 100.0, (0.0, -1.0), 300.0, 0.4, 100.0),
        (
            PressureRelay("connected", 0.0, 50.0, (1.0, 0.0), 200.0, 0.8, 0.5),
            PressureRelay("off-axis", 200.0, 100.0, (1.0, 0.0), 200.0, 0.8, 0.5),
        ),
    )
    actor = Player(x=100.0, y=40.0)

    bursts = network.fire((actor,))

    assert [burst["relay_id"] for burst in bursts] == [None, "connected"]


def test_shared_pressure_network_validates_source_geometry_and_caps_impulses():
    with pytest.raises(ValueError, match="direction"):
        PressureNetwork(PressureEmitter("bad", 0, 0, (0.0, 0.0), 10, 0.5, 10))
    with pytest.raises(ValueError, match="unique"):
        PressureNetwork(
            PressureEmitter("coil", 0, 0, (0.0, -1.0), 10, 0.5, 10),
            (
                PressureRelay("same", 0, -1, (1.0, 0.0), 10, 0.5),
                PressureRelay("same", 0, -2, (1.0, 0.0), 10, 0.5),
            ),
        )

    network = PressureNetwork(
        PressureEmitter("coil", 0, 100, (0.0, -1.0), 300, 0.5, 500)
    )
    actor = Player(x=0, y=0)
    actor.vx, actor.vy = 350.0, -290.0
    network.fire((actor,))
    assert actor.vx == 350.0
    assert actor.vy == -300.0


def test_game_step_updates_coop_breath_state_for_each_diver_independently():
    game = Game(level_number=13, coop=True)
    game.player.x, game.player.y = 80.0, 250.0
    game.partner.x, game.partner.y = 450.0, 80.0
    player_air = game.breath_system.state_for(0)
    partner_air = game.breath_system.state_for(1)
    player_air.air = 40.0
    partner_air.air = 65.0

    game._step(0.05)

    assert player_air.air < 40.0
    assert partner_air.air > 65.0  # refills gradually (refill_per_second), not instantly
    assert player_air.air != partner_air.air


def test_game_step_updates_coop_pressure_exposure_independently():
    game = Game(level_number=18, coop=True)
    assert game.pressure_depth is not None
    assert game.pressure_depth_partner is not None
    game.player.x, game.player.y = 1000.0, 120.0  # Outside every authored safe dome.
    game.partner.x, game.partner.y = 150.0, 260.0  # Inside the entry dome.
    game.pressure_depth.exposure = 50.0
    game.pressure_depth_partner.exposure = 50.0

    game._step(0.05)

    assert game.pressure_depth.exposure > 50.0
    assert game.pressure_depth_partner.exposure < 50.0
    assert game.pressure_depth is not game.pressure_depth_partner

def test_breath_system_rejects_source_incompatible_configuration_bounds():
    import pytest

    zone = (0.0, 0.0, 100.0, 100.0)
    pocket = BreathPocket("safe", 10.0, 10.0, 20.0, 20.0)
    for kwargs in (
        {"refill_per_second": 0.0},
        {"warning_at": 100.0},
        {"grace_seconds": 0.999},
        {"damage_interval_seconds": 0.999},
    ):
        with pytest.raises(ValueError):
            BreathSystem(zone=zone, pockets=(pocket,), **kwargs)
    for pockets in (
        (),
        tuple(BreathPocket(str(i), 1.0, 1.0, 1.0, 1.0) for i in range(33)),
        (pocket, BreathPocket("safe", 40.0, 40.0, 10.0, 10.0)),
        (BreathPocket("outside", 90.0, 90.0, 20.0, 20.0),),
    ):
        with pytest.raises(ValueError):
            BreathSystem(zone=zone, pockets=pockets)


def test_pressure_depth_system_rejects_source_incompatible_settings_and_domes():
    import pytest

    zone = (0.0, 0.0, 200.0, 200.0)
    dome = PressureDome("safe", 10.0, 10.0, 40.0, 40.0)
    for kwargs in (
        {"exposure_per_second": 0.0},
        {"recovery_per_second": 0.0},
        {"warning_at": 100.0},
        {"grace_seconds": 0.999},
        {"damage_interval_seconds": 0.999},
    ):
        with pytest.raises(ValueError):
            PressureDepthSystem(zone, (dome,), **kwargs)
    for domes in (
        (),
        tuple(PressureDome(str(i), 1.0, 1.0, 1.0, 1.0) for i in range(13)),
        (dome, PressureDome("safe", 60.0, 60.0, 10.0, 10.0)),
        (PressureDome("outside", 190.0, 190.0, 20.0, 20.0),),
        (PressureDome("bad-device", 10.0, 10.0, 20.0, 20.0, ""),),
    ):
        with pytest.raises(ValueError):
            PressureDepthSystem(zone, domes)



def test_breath_and_pressure_accept_source_collection_caps_and_one_second_timers():
    zone = (0.0, 0.0, 1000.0, 1000.0)
    pockets = tuple(
        BreathPocket(f"pocket-{index}", float(index * 20), 10.0, 10.0, 10.0)
        for index in range(32)
    )
    breath = BreathSystem(
        zone=zone, pockets=pockets, grace_seconds=1.0, damage_interval_seconds=1.0
    )
    assert len(breath.pockets) == 32

    domes = tuple(
        PressureDome(f"dome-{index}", float(index * 20), 100.0, 10.0, 10.0)
        for index in range(12)
    )
    pressure = PressureDepthSystem(
        zone, domes, grace_seconds=1.0, damage_interval_seconds=1.0
    )
    assert len(pressure.domes) == 12


def test_pressure_depth_default_recovery_matches_javascript_contract():
    system = PressureDepthSystem(
        (0.0, 0.0, 200.0, 200.0),
        (PressureDome("safe", 10.0, 10.0, 40.0, 40.0),),
    )
    assert system.recovery_per_second == 32.0




@pytest.mark.parametrize("level_number, expected_sources", [
    (7, (
        ("trench-glowfish-west", 520, 300, 138, "glowfish"),
        ("trench-glowfish-east", 2360, 270, 152, "glowfish"),
        ("trench-glow-sponge", 4210, 250, 116, "sponge"),
    )),
    (8, (
        ("abyss-glowfish-west", 960, 315, 142, "glowfish"),
        ("abyss-glow-crystal", 2300, 300, 126, "crystal"),
        ("abyss-glow-sponge", 4200, 250, 118, "sponge"),
    )),
    (9, (
        ("rift-glowfish-west", 1250, 315, 144, "glowfish"),
        ("rift-glow-crystal", 2460, 280, 132, "crystal"),
        ("rift-glowfish-east", 3830, 300, 148, "glowfish"),
    )),
])
def test_trench_lighting_uses_source_authored_lights(level_number, expected_sources):
    level = create_campaign_level(level_number)
    system = TrenchLightingSystem(level.trench_lights)
    lights = system.sources_for((Player(x=10, y=20), None))

    assert tuple(
        (source.id, source.x, source.y, source.radius, source.kind)
        for source in level.trench_lights
    ) == expected_sources
    assert system.ambient_alpha == pytest.approx(0.72)
    assert [light.id for light in lights] == [
        "player-lantern-0", *(item[0] for item in expected_sources)
    ]
    assert lights[0].radius == pytest.approx(184)
    assert [light.radius for light in lights[1:]] == [
        item[3] for item in expected_sources
    ]
    assert [light.kind for light in lights[1:]] == [
        item[4] for item in expected_sources
    ]


def test_trench_lighting_reserves_two_player_lanterns_and_caps_total_lights():
    system = TrenchLightingSystem(create_campaign_level(7).trench_lights)
    players = (Player(x=10, y=20), Player(x=100, y=120))
    projectiles = [SimpleNamespace(x=index * 10, y=200, alive=True) for index in range(20)]
    lights = system.sources_for(players, projectiles)
    assert [light.kind for light in lights[:2]] == ["lantern", "lantern"]
    assert sum(light.kind == "lantern" for light in lights) == 2
    assert sum(light.kind == "spore" for light in lights) == 7
    assert len(lights) == system.MAX_LIGHTS
    assert lights[-1].radius == pytest.approx(96)


def test_trench_lighting_ignores_non_trench_levels_and_dead_projectiles():
    system = TrenchLightingSystem(create_campaign_level(10).trench_lights)
    assert system.ambient_alpha == 0
    assert system.sources_for((Player(),), (SimpleNamespace(x=1, y=2, alive=False),)) == ()


def test_trench_light_visibility_stops_at_platform_edges():
    system = TrenchLightingSystem(create_campaign_level(7).trench_lights)
    light = system.sources_for((Player(x=0, y=0),))[0]
    wall = SimpleNamespace(x=100, y=-50, width=20, height=100)
    polygon = system.visibility_polygon(light, (wall,))
    assert len(polygon) >= 32
    # The ray pointing east meets the wall's near face, rather than passing through.
    east = min(polygon, key=lambda point: abs(point[1] - light.y))
    assert east[0] <= 100.01


def test_trench_visibility_skips_obstacles_marked_as_non_blocking():
    system = TrenchLightingSystem(create_campaign_level(7).trench_lights)
    light = system.sources_for((Player(x=0, y=0),))[0]
    wall = {"x": 100, "y": -50, "w": 20, "h": 100, "blocksLight": True}
    window = {**wall, "blocksLight": False}

    blocked = system.visibility_polygon(light, (wall,))
    unblocked = system.visibility_polygon(light, (window,))

    blocked_east = min(blocked, key=lambda point: abs(point[1] - light.y))
    unblocked_east = min(unblocked, key=lambda point: abs(point[1] - light.y))
    assert blocked_east[0] <= 100.01
    assert unblocked_east[0] == pytest.approx(light.x + light.radius)


@pytest.mark.parametrize(("ambient", "expected"), [(-0.5, 0.0), (1.5, 1.0)])
def test_trench_lighting_clamps_ambient_alpha_and_light_radii(monkeypatch, ambient, expected):
    monkeypatch.setattr(TrenchLightingSystem, "AMBIENT_ALPHA", ambient)
    monkeypatch.setattr(TrenchLightingSystem, "PLAYER_RADIUS", 400.0)
    monkeypatch.setattr(TrenchLightingSystem, "SPORE_RADIUS", 400.0)
    system = TrenchLightingSystem(create_campaign_level(7).trench_lights)

    lights = system.sources_for(
        (Player(x=0, y=0),),
        (SimpleNamespace(x=100, y=100, alive=True),),
    )

    assert system.ambient_alpha == expected
    assert lights[0].radius == system.MAX_RADIUS
    assert lights[-1].radius == system.MAX_RADIUS


def test_game_passes_authored_trench_lights_from_campaign_level_data():
    for level_number in (7, 8, 9):
        game = Game(level_number=level_number)
        assert game.trench_lighting.authored_sources == tuple(
            TrenchLightingSystem(game.world.trench_lights).authored_sources
        )
    for level_number in (6, 10, 13):
        game = Game(level_number=level_number)
        assert game.world.trench_lights == ()
        assert game.trench_lighting.ambient_alpha == 0.0
        assert game.trench_lighting.sources_for((game.player,)) == ()


def test_trench_lighting_rejects_duplicate_and_invalid_profile_records():
    with pytest.raises(ValueError, match="Invalid authored trench light"):
        TrenchLightSource("", 0, 0, 10, "glowfish")
    with pytest.raises(ValueError, match="Invalid authored trench light"):
        TrenchLightSource("bad-radius", 0, 0, float("nan"), "glowfish")

    valid = TrenchLightSource("same", 100, 100, 100, "glowfish")
    with pytest.raises(ValueError, match="Invalid authored trench light source"):
        TrenchLightingSystem((valid, valid))



def test_game_bounds_breath_system_calls_to_simulation_steps_after_long_frames(monkeypatch):
    game = Game(level_number=13)
    original_update = game.breath_system.update
    received_steps = []

    def recording_update(player, delta_time, player_index=0):
        received_steps.append(delta_time)
        return original_update(player, delta_time, player_index)

    monkeypatch.setattr(game.breath_system, "update", recording_update)
    game.update(1.0)  # Game.update clamps the frame to 1/15 s before sub-stepping.

    assert received_steps
    assert len(received_steps) == 4
    assert all(0.0 < step <= SIMULATION_STEP for step in received_steps)


def test_environment_transition_rejects_breath_pockets_outside_candidate_zone_atomically():
    game = Game(level_number=13)
    original_zone = game.breath_system.zone
    original_pockets = game.breath_system.pockets
    original_waterline = game.surface_system.surface_y

    with pytest.raises(ValueError, match="Invalid breathing-pocket definition"):
        game.transition_environment(
            waterline_y=95.0,
            breath_zone=(0.0, game.world.height - 10.0, float(game.world.width), 10.0),
        )

    assert game.surface_system.surface_y == original_waterline
    assert game.breath_system.zone == original_zone
    assert game.breath_system.pockets == original_pockets


def test_environment_transition_rejects_uncontained_replacement_breath_pockets():
    game = Game(level_number=13)
    original_zone = game.breath_system.zone
    original_pockets = game.breath_system.pockets

    with pytest.raises(ValueError, match="Invalid breathing-pocket definition"):
        game.transition_environment(
            breath_pockets=(BreathPocket("outside", -20.0, 20.0, 30.0, 30.0),),
        )

    assert game.breath_system.zone == original_zone
    assert game.breath_system.pockets == original_pockets


def test_environment_transition_rejects_pressure_domes_outside_candidate_zone_atomically():
    game = Game(level_number=13)
    existing = (PressureDome("safe", 10.0, 10.0, 40.0, 40.0),)
    game.pressure_depth = PressureDepthSystem(
        (0.0, 0.0, 500.0, 500.0), existing,
    )
    game.pressure_depth_partner = PressureDepthSystem(
        (0.0, 0.0, 500.0, 500.0), existing,
    )
    before = tuple(
        (system.zone, system.domes)
        for system in (game.pressure_depth, game.pressure_depth_partner)
    )

    with pytest.raises(ValueError, match="Invalid pressure dome definition"):
        game.transition_environment(
            pressure_zone=(0.0, 200.0, 500.0, 300.0),
        )

    assert tuple(
        (system.zone, system.domes)
        for system in (game.pressure_depth, game.pressure_depth_partner)
    ) == before


def test_environment_transition_enforces_survival_profile_collection_caps_atomically():
    game = Game(level_number=13)
    game.pressure_depth = PressureDepthSystem(
        (0.0, 0.0, 500.0, 500.0),
        (PressureDome("safe", 10.0, 10.0, 40.0, 40.0),),
    )
    original_pockets = game.breath_system.pockets
    original_domes = game.pressure_depth.domes

    with pytest.raises(ValueError, match="between 1 and 32 pockets"):
        game.transition_environment(breath_pockets=())
    with pytest.raises(ValueError, match="between 1 and 12 domes"):
        game.transition_environment(
            pressure_domes=tuple(
                PressureDome(f"dome-{index}", 10.0, 10.0, 10.0, 10.0)
                for index in range(13)
            )
        )

    assert game.breath_system.pockets == original_pockets
    assert game.pressure_depth.domes == original_domes


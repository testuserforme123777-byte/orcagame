# Python/Pygame Port — Slice 11 Handoff: Level 7 sonar-buffer test correction

- Feature branch: `fix/pygame-level7-sonar-origin-test-main`
- Base branch: `main`
- Scope: correct a stale expected coordinate in the Level 7 acoustic-memory buffer regression test and its port README status.
- Status: code/documentation change committed; pytest execution and gameplay acceptance pending.
- Main JavaScript game: unchanged.

## Files changed

- `ports/pygame/tests/test_level_seven.py`
  - Corrected the bounded-buffer assertion from 2333 to 2300.
  - The test helper `player_at(center_x, center_y)` subtracts half the player dimensions before constructing the player, so the supplied x coordinate is already the player's centre. `LevelSevenPuzzle.sonar()` records `Player.center_x`; the oldest retained pulse after six recordings is therefore centred at 2300.
  - No gameplay implementation change was required.
- `ports/pygame/README.md`
  - Replaced the stale claim that the current implementation records the swimmer's left edge with the actual test-fixture mismatch.

## Verification

- Inspected `Player.center_x` in `orca_game/models.py`, the sonar origin in `orca_game/level_seven.py`, and the test fixture in `tests/test_level_seven.py`.
- **Not run:** `python -m pytest tests/test_level_seven.py`, full `python -m pytest`, desktop launch, Pygbag build/browser smoke test.
- No GitHub Actions workflow was triggered, following the existing Pygame migration handoff's local-verification preference.
- Do not claim the test passes until it is run in an environment with the port's dependencies installed.

## Remaining work

- Run the focused and full pytest suites from `ports/pygame/` when the Pygame CE environment is available.
- Continue with the confirmed parity gaps in `ports/pygame/README.md` and `MIGRATION_STATUS.md`; the next substantial source gap currently documented is the Level 18 Pressure Throne puzzle and its valve-gated water, pressure fields, relay and boss-station dependencies.
- Desktop and Pygbag/browser visual acceptance remain outstanding.

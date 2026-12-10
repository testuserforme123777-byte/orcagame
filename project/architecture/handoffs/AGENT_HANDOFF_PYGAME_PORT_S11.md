# Python/Pygame Port — Slice 11 Handoff: Level 7 sonar-buffer test correction

- Agent number and module: Slice 11 — Level 7 acoustic-memory regression test/documentation
- Feature branch: `fix/pygame-level7-sonar-origin-test-main`
- Base branch: `main`
- Scope: correct a stale expected coordinate in the Level 7 bounded sonar-recording test and align the port README with the actual implementation.
- Status: changes committed; test execution and desktop/browser acceptance are pending.
- Main JavaScript game: unchanged.

## Source files created/modified

- Modified `ports/pygame/tests/test_level_seven.py`:
  - Changed the oldest retained recording-origin expectation from `2333` to `2300`.
  - Added a comment clarifying that the test helper takes centre coordinates.
- Modified `ports/pygame/README.md`:
  - Removed the incorrect claim that the implementation records the swimmer's left edge.
- Added this handoff.

## Public API (exports, args, return values, events)

- No production API, event contract, or runtime behavior changed.
- No new exports, arguments, return values, or events were introduced.
- The test continues to exercise `LevelSevenPuzzle.sonar(player)` and the four-recording buffer.

## Dependencies and expected interfaces

- Python 3.10+.
- `pygame-ce` as specified by the port's project configuration; pytest for tests.
- The focused test imports `LevelSevenPuzzle`, `Player`, and `create_campaign_level`.
- The corrected expectation relies on the existing `Player.center_x` property and the `player_at(center_x, center_y)` test helper.

## State fields read

- `Player.center_x`, `Player.center_y`.
- `LevelSevenPuzzle.recordings` and `LevelSevenPuzzle.recording_count`.

## State fields this module may mutate

- No production state is mutated by this change.
- The regression test invokes `sonar()`, which appends recordings and enforces the existing `max_pulses = 4` buffer limit on its test-local puzzle instance.

## Root cause and correction

The test helper is:

```python
def player_at(center_x: float, center_y: float) -> Player:
    return Player(x=center_x - 33, y=center_y - 21.5)
```

The player width is 66, so `Player.center_x` resolves to the supplied `center_x`. `LevelSevenPuzzle.sonar()` records its origin as `(player.center_x, player.center_y)`. After sonar calls at 2100, 2200, 2300, 2400, 2500 and 2600, the four-entry buffer discards the first two recordings; its oldest retained origin is therefore 2300. The previous expected value, 2333, incorrectly treated the supplied centre coordinate as a left-edge coordinate and added half the player width again.

This is a test-expectation correction, not a gameplay fix.

## Setup and usage instructions

From `ports/pygame/`:

```powershell
py -m pip install -e ".[test,web]"
py -m pytest tests/test_level_seven.py
py -m pytest
py main.py
py -m pygbag .
```

The focused test should be run before the full suite. Desktop playtesting and Pygbag/browser acceptance are separate checks and must not be inferred from pytest results.

## Test command

Focused regression:

`py -m pytest tests/test_level_seven.py`

Full suite:

`py -m pytest`

## Tests actually executed

- No pytest command was executed for this change.
- Static inspection was performed on the test helper, `Player.center_x`, and `LevelSevenPuzzle.sonar()` to verify the coordinate contract.
- No desktop launch, Pygbag build, browser smoke test, or visual playthrough was performed.
- No GitHub Actions workflow was triggered.

## Passed / failed / not run

- Static source-contract inspection: completed.
- Focused pytest: not run.
- Full pytest: not run.
- Desktop Pygame acceptance: not run.
- Pygbag build/browser acceptance: not run.

## Requirement status

- Test expectation and README correction: implemented and committed, execution unverified.
- Level 7 gameplay implementation: unchanged by this slice.
- Port-wide test and gameplay acceptance: pending.

## Known issues and limitations

- Do not describe the corrected test as passing until the focused command has actually been run.
- The full Python suite, desktop playthroughs and Pygbag/browser runtime still require verification on the same commit.
- The Level 7 acoustic-memory implementation retains the limitations recorded in the Slice 10 handoff; this slice does not expand acoustic propagation or presentation behavior.

## Integration notes and initialization order

- No runtime integration or initialization-order changes.
- No save schema, serialized state, or JavaScript runtime changes.
- Branch is based on current `main`; the branch comparison at handoff update showed it three commits ahead and zero commits behind.

## Next work / handoff guidance

Use `ports/pygame/MIGRATION_STATUS.md` and `ports/pygame/README.md` as the current source of truth for remaining port work. The next documented cross-cutting partial-parity items include:

- F-03 Sound Radar and Sonar Captions, including persisted settings and off-screen device indicators.
- F-05 The Surface, including data-authored water/air regions, momentum-based breach, spyhop and ice-cover traversal.
- F-06 Ecosystem puzzles, including generic attractor/repeller behavior, deterministic predator/prey interactions and safe snapshot behavior.
- The source-vs-Python feature audit and outstanding end-to-end/visual acceptance.

Do not treat Level 18's unpowered optional pressure domes as a missing Pygame puzzle to invent: the current JavaScript source has no `PUZZLE_LEVELS[18]` device definitions for those conditional dome links. The Pygame port already includes the documented Pressure Throne layout, pressure-depth exposure/safe-dome runtime and Hadal Sovereign arena. Preserve that source-data boundary unless the JavaScript reference is deliberately changed first.

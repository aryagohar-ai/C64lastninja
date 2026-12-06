# Changelog

## 2026-12-06 — Planning

- Added `docs/plans/story-plan-2026-12-06.md`: a proposed story, cast and act arcs, graphics and lighting pass, combat and difficulty changes, stealth, and a six-milestone plan.
- Status: proposal only. No game code changed for this entry. Awaiting approval of the plan before implementation.

## Edo-era tribute upgrade (three-Act campaign)

A summary of what changed, for anyone picking this code up.

### Art — `src/engine/sprites.py`
- All art is still procedural; there are no external assets.
- Props: kawara-tiled curved roofs (`house`, `palace`), shoji lattice walls, torii with wood grain, cherry blossom trees (`cherry`), animated ishidoro stone lanterns and braziers (`ishidoro`, `fire`, 4 frames each), castle walls, and wooden and stone gates (`gate_wood`, `gate_stone`).
- Floor tiles: tatami, raked gravel, wood floor, and a pressure plate (`plate`).
- Figures: 7 types (player, samurai, shadow ninja, guardian, archer, Iron Warden, Shogun Kunitoki). Each has 8 screen facings, with 4 walk, 3 attack and 1 jump frame per facing. Figures get a 1px outline.

### Auto-play — `src/engine/pathfinding.py`, `main.py`
- Grid A* (8-connected, no corner cutting). It avoids walls, props and water, and adds a cost for traps.
- Objective priority: enemies, then uncollected items, then pressure plates, then gates whose requirements are met, then exits. Exits are chosen by a BFS over the screen graph toward the nearest unfinished screen, or the boss chamber.
- Tactics: jumps over traps and onto stepping stones, picks the best-DPS weapon in reach, throws shuriken at archers, eats an apple below 55 HP, and has a stuck breaker.
- Known limit: it does not cross water. It goes around channels and uses stepping stones.

### Combat AI — `src/entities/actors.py`
- Enemies telegraph attacks with a windup. A player hit during the windup parries (no damage, enemy staggers).
- Archers keep distance and fire bolts.
- Bosses have two phases. At 50% HP they summon two shadow ninjas. At 25% HP they enrage: faster movement and an 8-way fire ring every 3.2 s.
- Facing is now 8-way, from screen-space angle.

### Campaign — `src/world/levels.py`
- **Act I, The Island of Lin-Fen:** the original map. The finale is now an Iron Warden in the Inner Sanctum, who drops the Ninja Seal.
- **Act II, The Palace Gardens & Dungeons:** a linear chain of gates. The Palace Gate needs 2 fragments, the Dungeon Gate needs pressure plates A and B, and the Vault Gate needs a key. The boss is the Iron Warden in the Hall of Blades.
- **Act III, Shogun Kunitoki's Inner Keep:** the Bridge Gate needs lever A, the Inner Gate needs levers B and C, and the Throne Gate needs 2 fragments. The boss is Kunitoki in the Throne Hall.
- Gates and plates are defined per screen. A gate opens when the player is near it and its item and flag requirements are met. Opened gates remove their props.
- The boss drops the Ninja Seal. Collecting it ends the act: an act card shows between acts, and collecting the Act III seal shows the victory screen.

### Game flow — `main.py`
- New states: `ACT_CARD` between acts, and a per-act story crawl.
- Water falls respawn the player at the last safe cell on the current screen.
- Objective hint text at the top, with a live "needs:" line when near a gate.
- Minimap shows the current act, visited screens and the boss chamber.
- Cherry petals drift near sakura trees.

### Tests — `tests/test_game.py`
- Run with `python -m unittest discover -s tests`. No display or audio is needed.
- Covers A* routing and corner rules, that each act has 12 reachable screens with mirrored exits, that every prop, item and tile has art, and a headless launch.

### Verification
- Headless full-campaign autoplay (`seeds 1, 2, 3`): each run goes Act I → II → III and reaches VICTORY at about 130 s of game time.
- The three seeds gave identical outcomes, so the seed is not yet varying play much. Not investigated further.
- Autoplay visits 10 of the 12 screens in each act and skips some side rooms.
- Not yet playtested by hand. Difficulty and feel are unverified.

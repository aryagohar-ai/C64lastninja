"""Headless tests: run with `python -m unittest discover -s tests` (no display or audio needed)."""

import os
import sys
import unittest
from collections import deque

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engine.constants import GRID_COLS, GRID_ROWS  # noqa: E402
from src.engine.pathfinding import find_path  # noqa: E402
from src.world.levels import build_act, NUM_ACTS  # noqa: E402


OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}


class PathfindingTests(unittest.TestCase):
    def test_routes_around_wall(self):
        blocked = {(2, r) for r in range(0, 5)}  # wall with gap at row 5+
        path = find_path((0, 0), (4, 0), lambda c, r: (c, r) not in blocked, bounds=(8, 8))
        self.assertIsNotNone(path)
        self.assertEqual(path[0], (0, 0))
        self.assertEqual(path[-1], (4, 0))
        self.assertTrue(all((c, r) not in blocked for c, r in path))

    def test_no_route_returns_none(self):
        self.assertIsNone(find_path((0, 0), (5, 5), lambda c, r: (c, r) == (0, 0), bounds=(8, 8)))

    def test_no_corner_cutting(self):
        # Diagonal move (0,0)->(1,1) is forbidden when (1,0) and (0,1) are both walls.
        passable = lambda c, r: (c, r) in {(0, 0), (1, 1)}  # noqa: E731
        self.assertIsNone(find_path((0, 0), (1, 1), passable, bounds=(3, 3)))


class ActGraphTests(unittest.TestCase):
    def test_every_act_has_12_screens_and_mirrored_exits(self):
        for n in range(1, NUM_ACTS + 1):
            act = build_act(n)
            screens = act.screens
            self.assertEqual(len(screens), 12, f"act {n}")
            for key, sc in screens.items():
                for d, target in sc.exits.items():
                    self.assertIn(target, screens, f"act {n} {key} exit {d} -> missing {target}")
                    self.assertEqual(screens[target].exits.get(OPP[d]), key,
                                     f"act {n}: {key} {d} is not mirrored by {target}")

    def test_every_screen_reachable_from_start(self):
        for n in range(1, NUM_ACTS + 1):
            act = build_act(n)
            seen = {act.start_key}
            q = deque([act.start_key])
            while q:
                sc = act.screens[q.popleft()]
                for target in sc.exits.values():
                    if target not in seen:
                        seen.add(target)
                        q.append(target)
            self.assertEqual(len(seen), 12, f"act {n} unreachable: {set(act.screens) - seen}")

    def test_seal_is_dropped_by_boss_not_placed_for_act_two_and_three(self):
        # Boss is in the boss chamber; the seal appears only when the boss dies (see main.py).
        for n in range(1, NUM_ACTS + 1):
            act = build_act(n)
            boss_sc = act.screens[act.boss_key]
            self.assertTrue(any(e.is_boss for e in boss_sc.enemies), f"act {n} has no boss in {act.boss_key}")
            self.assertFalse(any(i.kind == "seal" for sc in act.screens.values() for i in sc.items))


class SpriteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import pygame
        pygame.init()
        pygame.display.set_mode((10, 10))
        from src.engine.sprites import SpriteBank, FACINGS8
        cls.bank = SpriteBank()
        cls.facings = FACINGS8

    def test_eight_facings_with_walk_attack_jump(self):
        for name in self.bank.figs:
            self.assertEqual(set(self.bank.figs[name]), set(self.facings), name)
            for f in self.facings:
                anim = self.bank.figs[name][f]
                self.assertEqual(len(anim["walk"]), 4)
                self.assertEqual(len(anim["attack"]), 3)
                self.assertEqual(len(anim["jump"]), 1)

    def test_all_enemy_and_player_kinds_have_figures(self):
        from src.entities.actors import Enemy
        for kind in list(Enemy.STATS) + ["player"]:
            self.assertIn(kind, self.bank.figs)

    def test_every_level_item_and_prop_has_art(self):
        for n in range(1, NUM_ACTS + 1):
            act = build_act(n)
            for sc in act.screens.values():
                for ptype, _, _ in sc.props:
                    self.assertIn(ptype, self.bank.props, f"act {n} prop {ptype}")
                for it in sc.items:
                    self.assertIn(it.kind, self.bank.items, f"act {n} item {it.kind}")
                for t in {t for row in sc.tiles for t in row}:
                    self.assertIn(t, self.bank.tiles, f"act {n} tile {t}")


class LaunchTests(unittest.TestCase):
    def test_headless_launch_and_autoplay_frames(self):
        import main
        g = main.Game()
        g.state = "PLAY"
        g.auto_play = True
        for _ in range(180):
            g.update_play(1 / 60)
            g.draw_play()
        self.assertIn(g.state, ("PLAY", "REVIVE"))


class WeaponAndDifficultyTests(unittest.TestCase):
    def test_weapon_table_has_realistic_fields(self):
        from src.engine.constants import WEAPONS
        for name, w in WEAPONS.items():
            for key in ("damage", "range", "cooldown", "lethal", "bleed", "stagger", "pull", "riposte", "name"):
                self.assertIn(key, w, f"{name} missing {key}")
            self.assertGreater(w["cooldown"], 0)
        # Heavy blades are slower and hit harder than the short blade
        self.assertGreater(WEAPONS["katana"]["damage"], WEAPONS["tanto"]["damage"])
        self.assertGreater(WEAPONS["katana"]["cooldown"], WEAPONS["tanto"]["cooldown"])
        self.assertTrue(WEAPONS["katana"]["riposte"])
        self.assertGreater(WEAPONS["naginata"]["range"], WEAPONS["katana"]["range"])

    def test_difficulty_levels_are_ordered(self):
        from src.engine.constants import DIFFICULTY
        order = ["novice", "ronin", "shinobi", "shogun"]
        windows = [DIFFICULTY[k]["parry_window"] for k in order]
        dmg = [DIFFICULTY[k]["dmg_mult"] for k in order]
        self.assertEqual(windows, sorted(windows, reverse=True))  # tighter parry window at higher levels
        self.assertEqual(dmg, sorted(dmg))                         # more damage at higher levels
        self.assertFalse(DIFFICULTY["shinobi"]["autoplay"])
        self.assertFalse(DIFFICULTY["shogun"]["autoplay"])

    def test_timed_parry_window(self):
        from src.entities.actors import Enemy
        Enemy.PARRY_WINDOW = 0.3
        e = Enemy("samurai", 5, 5)
        e.windup = 0.5
        self.assertFalse(e.try_parry())  # too early
        e.windup = 0.2
        self.assertTrue(e.try_parry())   # inside the window


class NpcAndEndingTests(unittest.TestCase):
    def test_kikuno_and_prisoners_exist(self):
        act2 = build_act(2)
        npcs = [n for sc in act2.screens.values() for n in sc.npcs]
        self.assertTrue(any(n.name == "Kikuno" and n.choice for n in npcs))
        self.assertGreaterEqual(sum(1 for n in npcs if n.kind == "prisoner"), 2)

    def test_act_four_is_final_and_act_three_is_not(self):
        self.assertTrue(build_act(4).final)
        self.assertFalse(build_act(3).final)
        self.assertEqual(NUM_ACTS, 4)

    def test_endings_depend_on_spare_and_honour(self):
        import main
        g = main.Game()
        g.flags.add("spared")
        g.player.honor = 60
        self.assertEqual(g._choose_ending()[0], "THE BINDING IS BROKEN")
        g.player.honor = 20
        self.assertEqual(g._choose_ending()[0], "THE KEEPER OF THE DEAD")
        g.flags.discard("spared")
        g.player.honor = 90
        self.assertEqual(g._choose_ending()[0], "THE KEEPER OF THE DEAD")

    def test_freeing_prisoners_adds_allies_up_to_limit(self):
        import main
        g = main.Game()
        act2 = build_act(2)
        g.load_act(2)
        sc = g.world[(1, 2)] if False else g.current_screen()
        for n in [n for s in g.world.values() for n in s.npcs if n.kind == "prisoner"]:
            g._interact(n)
        self.assertLessEqual(len(g.allies), main.MAX_ALLIES)
        self.assertGreaterEqual(len(g.allies), 1)


class ObjectPlacementTests(unittest.TestCase):
    def test_no_item_sits_on_a_blocking_prop(self):
        from main import BLOCKING_PROPS
        for n in range(1, NUM_ACTS + 1):
            for key, sc in build_act(n).screens.items():
                blocked = {(pc, pr) for ptype, pc, pr in sc.props if ptype in BLOCKING_PROPS}
                for it in sc.items:
                    self.assertNotIn((int(it.col), int(it.row)), blocked,
                                     f"Act {n} {key}: {it.kind} placed inside a blocking prop")


class ExitSafetyTests(unittest.TestCase):
    def test_no_exit_lands_on_a_hazard_tile(self):
        from main import HAZARD_TILES
        from src.engine.constants import GRID_COLS, GRID_ROWS
        entry = {"E": (0, 5), "W": (GRID_COLS - 1, 5), "S": (5, 0), "N": (5, GRID_ROWS - 1)}
        for n in range(1, NUM_ACTS + 1):
            world = build_act(n).screens
            for key, sc in world.items():
                for d, tgt in sc.exits.items():
                    c, r = entry[d]
                    # the cell on the far side of the exit gap, where the hero arrives
                    ec, er = {"E": (0, 5), "W": (GRID_COLS - 1, 5), "S": (5, 0), "N": (5, GRID_ROWS - 1)}[d]
                    tile = world[tgt].tiles[er][ec]
                    self.assertNotIn(tile, HAZARD_TILES, f"Act {n}: {key}->{tgt} arrives on {tile}")


if __name__ == "__main__":
    unittest.main()

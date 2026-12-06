"""The Last Ninja: Lin-Fen — Main Game Entrypoint (three-Act campaign)."""

import math
import random
import sys

import pygame

from src.engine.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, VIEW_HEIGHT, FPS, GRID_COLS, GRID_ROWS,
    TILE_W, WEAPONS, C64_WHITE, C64_RED, C64_CYAN, C64_GREEN, GOLD, C64_YELLOW,
)
from src.engine.iso import grid_to_screen, iso_depth
from src.engine.sprites import SpriteBank
from src.engine.particles import EffectsManager
from src.engine.pathfinding import find_path
from src.audio.sound import SoundEngine
from src.entities.actors import Player, Shuriken, Enemy, EnemyBolt, vec_to_iso_facing
from src.world.levels import build_act, NUM_ACTS, WorldItem
from src.ui.screens import (
    draw_hud, draw_title_screen, draw_story_crawl, draw_act_card, draw_pause_menu, draw_end_screen,
    draw_controls_corner, draw_minimap, draw_revive_screen,
)

# Props that physically block movement (decor such as fire/plates does not).
BLOCKING_PROPS = {
    "wall", "castle_wall", "house", "palace", "shrine_gate", "torii", "pine",
    "cherry", "bamboo", "ishidoro", "gate_wood", "gate_stone",
}
ANIMATED_PROPS = {"fire", "ishidoro"}


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("The Last Ninja: Lin-Fen (2.5D HD Isometric)")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()

        self.font_lg = pygame.font.SysFont("consolas", 34, bold=True)
        self.font_md = pygame.font.SysFont("consolas", 20, bold=True)
        self.font_sm = pygame.font.SysFont("consolas", 15)

        self.sprites = SpriteBank()
        self.sound = SoundEngine()
        self.fx = EffectsManager()

        self.state = "TITLE"  # TITLE, STORY, PLAY, PAUSE, REVIVE, ACT_CARD, VICTORY, GAMEOVER
        self.control_mode = "WASD"  # WASD or CLASSIC_ISO
        self.auto_play = False
        self.time = 0.0
        self.act_no = 1
        self.next_act_no = 2
        self.bolts: list[EnemyBolt] = []
        self.hint = ""
        self.hint_timer = 0.0
        self.last_safe = (2.5, 6.0, (0, 0))
        self.reset_game()

    # ----------------------------------------------------------- campaign flow
    def reset_game(self):
        """Start the whole campaign from Act I with a fresh hero."""
        self.player = Player(2.5, 6.0)
        self.load_act(1)

    def load_act(self, number: int):
        self.act_no = number
        self.act = build_act(number)
        self.world = self.act.screens
        self.screen_key = self.act.start_key
        self.player.col, self.player.row = self.act.start_pos
        self.player.z = self.player.vz = 0.0
        self.shurikens: list[Shuriken] = []
        self.bolts = []
        self.flags: set[str] = set()
        self.visited = {self.screen_key}
        self.fx = EffectsManager()
        self.ap_path = None
        self.ap_goal = None
        self.ap_timer = 0.0
        self.ap_cool = 0.0
        self.ap_stuck_t = 0.0
        self.ap_stuck_pos = (self.player.col, self.player.row)
        self.ap_skip_enemies = 0.0
        self.last_safe = (self.player.col, self.player.row, self.screen_key)
        self.set_hint(self.act.title, 3.0)

    def set_hint(self, text: str, seconds: float = 2.5):
        self.hint = text
        self.hint_timer = seconds

    def current_screen(self):
        return self.world[self.screen_key]

    # ---------------------------------------------------------------- physics
    def is_walkable(self, col: float, row: float, airborne: bool = False) -> bool:
        if col < 0.3 or col > GRID_COLS - 0.3 or row < 0.3 or row > GRID_ROWS - 0.3:
            return False
        sc = self.current_screen()
        ci, ri = int(col), int(row)
        if 0 <= ci < GRID_COLS and 0 <= ri < GRID_ROWS:
            if sc.tiles[ri][ci] == "water" and not airborne:
                return False
        for ptype, pc, pr in sc.props:
            if ptype not in BLOCKING_PROPS:
                continue
            if ptype == "shrine_gate" and not sc.shrine_locked:
                continue
            if abs(col - (pc + 0.5)) < 0.65 and abs(row - (pr + 0.5)) < 0.65:
                return False
        return True

    def _cell_passable(self, c: int, r: int) -> bool:
        if not (0 <= c < GRID_COLS and 0 <= r < GRID_ROWS):
            return False
        return self.is_walkable(c + 0.5, r + 0.5, False)

    # ------------------------------------------------------------ world events
    def _gate_ready(self, gate) -> bool:
        if any(self.player.items.get(k, 0) < n for k, n in gate.need_items.items()):
            return False
        return all(f in self.flags for f in gate.need_flags)

    def _update_gates_and_plates(self, sc):
        p = self.player
        for gate in sc.gates:
            if gate.open:
                continue
            near = min(math.hypot(p.col - (c + 0.5), p.row - (r + 0.5)) for c, r in gate.cells)
            if near < 2.2 and self._gate_ready(gate):
                for k, n in gate.need_items.items():
                    p.items[k] = p.items.get(k, 0) - n
                gate.open = True
                for c, r in gate.cells:
                    if (gate.ptype, c, r) in sc.props:
                        sc.props.remove((gate.ptype, c, r))
                self.sound.play("pickup")
                self.fx.trigger_shake(3.0, 0.2)
                self.fx.spawn_floating_text(gate.cells[0][0], gate.cells[0][1], 0.8, "GATE OPENS", GOLD)
                self.set_hint(f"{gate.label}: opened", 2.5)
        for c, r, flag in sc.plates:
            if flag not in self.flags and math.hypot(p.col - (c + 0.5), p.row - (r + 0.5)) < 0.9:
                self.flags.add(flag)
                self.sound.play("step")
                self.fx.spawn_floating_text(c, r, 0.5, f"{flag.upper().replace('_', ' ')} SET", GOLD)
                self.set_hint(f"Pressure plate {flag.split('_')[-1].upper() if '_' in flag else flag} engaged", 2.0)

    def _nearest_gate_hint(self, sc) -> str:
        p = self.player
        best = None
        for gate in sc.gates:
            if gate.open:
                continue
            d = min(math.hypot(p.col - (c + 0.5), p.row - (r + 0.5)) for c, r in gate.cells)
            if d < 3.5 and (best is None or d < best[0]):
                best = (d, gate)
        if not best:
            return ""
        gate = best[1]
        needs = [f"{n} {k}" for k, n in gate.need_items.items()]
        needs += [f"plate:{f}" for f in gate.need_flags if f not in self.flags]
        return f"{gate.label}  -  needs: {', '.join(needs) if needs else 'ready'}"

    def _spawn_seal_for_boss(self, sc, en):
        sc.items.append(WorldItem("seal", en.col, en.row))
        self.fx.trigger_shake(8.0, 0.45)
        self.fx.spawn_floating_text(en.col, en.row, 0.8, "THE NINJA SEAL!", GOLD)
        self.set_hint("The boss has fallen - take the Ninja Seal!", 3.0)

    def _enemy_down(self, sc, en):
        if en in sc.enemies:
            sc.enemies.remove(en)
        self.player.score += en.score_value
        if en.is_boss:
            self._spawn_seal_for_boss(sc, en)

    def _advance_act(self):
        """Collecting the Ninja Seal ends the act: victory after Act III, else the next act card."""
        if self.act.final:
            self.state = "VICTORY"
            return
        self.next_act_no = self.act_no + 1
        self.state = "ACT_CARD"

    # ------------------------------------------------------------------ input
    def handle_events(self):
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_m:
                    self.sound.toggle_mute()

                if self.state == "TITLE":
                    if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.state = "STORY"
                        self.sound.start_music()
                elif self.state == "STORY":
                    if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.state = "PLAY"
                elif self.state == "ACT_CARD":
                    if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.load_act(self.next_act_no)
                        self.state = "STORY"
                elif self.state == "REVIVE":
                    if ev.key == pygame.K_y:
                        self.player.hp = self.player.max_hp
                        self.player.invuln_timer = 1.5
                        self.state = "PLAY"
                    elif ev.key in (pygame.K_n, pygame.K_ESCAPE):
                        self.state = "GAMEOVER"
                elif self.state in ("VICTORY", "GAMEOVER"):
                    if ev.key == pygame.K_RETURN:
                        self.reset_game()
                        self.state = "PLAY"
                    elif ev.key == pygame.K_ESCAPE:
                        pygame.quit()
                        sys.exit()
                elif self.state == "PAUSE":
                    if ev.key == pygame.K_ESCAPE:
                        self.state = "PLAY"
                    elif ev.key == pygame.K_c:
                        self.control_mode = "CLASSIC_ISO" if self.control_mode == "WASD" else "WASD"
                    elif ev.key == pygame.K_r:
                        self.load_act(self.act_no)
                        self.state = "PLAY"
                elif self.state == "PLAY":
                    if ev.key == pygame.K_ESCAPE:
                        self.state = "PAUSE"
                    elif ev.key == pygame.K_SPACE:
                        self.player.jump()
                    elif ev.key in (pygame.K_1, pygame.K_TAB):
                        self.player.cycle_weapon()
                    elif ev.key in (pygame.K_2, pygame.K_q):
                        self.player.cycle_item()
                    elif ev.key in (pygame.K_j, pygame.K_RETURN):
                        self.perform_attack()
                    elif ev.key == pygame.K_k:
                        self.use_active_item()
                    elif ev.key == pygame.K_p:
                        self.auto_play = not self.auto_play
                        self.ap_path = None
            if ev.type == pygame.MOUSEBUTTONDOWN and self.state == "PLAY":
                if ev.button == 1:
                    self.perform_attack()
                elif ev.button == 3:
                    self.use_active_item()

    # ----------------------------------------------------------------- combat
    def perform_attack(self):
        p = self.player
        if p.attack_timer > 0:
            return
        w = WEAPONS[p.equipped_weapon]
        p.attack_timer = w["cooldown"]
        p.attack_total = w["cooldown"]
        self.sound.play("whoosh")

        ang = math.atan2(p.dir_vec[1], p.dir_vec[0])
        self.fx.spawn_slash(p.col + p.dir_vec[0] * 0.5, p.row + p.dir_vec[1] * 0.5, p.z, ang, w["color"])

        sc = self.current_screen()
        for en in list(sc.enemies):
            dist = math.hypot(en.col - p.col, en.row - p.row)
            if dist > w["range"]:
                continue
            if en.try_parry():
                self.sound.play("clang")
                self.fx.spawn_burst(en.col, en.row, 0.5, C64_WHITE, count=10, speed=110.0)
                self.fx.spawn_floating_text(en.col, en.row, 0.6, "PARRIED!", C64_YELLOW)
                self.fx.trigger_hitstop(0.06)
                continue
            en.hp -= w["damage"]
            en.hit_flash = 0.14
            self.sound.play("clang")
            self.fx.trigger_hitstop(0.04)
            self.fx.trigger_shake(4.0, 0.12)
            self.fx.spawn_burst(en.col, en.row, 0.4, C64_RED, count=12)
            self.fx.spawn_floating_text(en.col, en.row, 0.4, f"-{w['damage']}", C64_WHITE)

            if not en.armed and w["lethal"]:
                p.adjust_honor(-8)
                self.fx.spawn_floating_text(p.col, p.row, 0.6, "-Honor", C64_RED)
            elif en.hp <= 0:
                p.adjust_honor(w["honor_bonus"])
                p.hp = min(p.max_hp, p.hp + 15)
                self.fx.spawn_floating_text(p.col, p.row, 0.6, f"+{w['honor_bonus']} Honor  +15 HP", GOLD)
                self._enemy_down(sc, en)

    def use_active_item(self):
        p = self.player
        item = p.active_item
        if p.items.get(item, 0) <= 0:
            return
        if item == "shuriken":
            p.items["shuriken"] -= 1
            self.sound.play("shuriken")
            self.shurikens.append(Shuriken(p.col, p.row, p.dir_vec[0], p.dir_vec[1]))
        elif item == "apple":
            if p.hp < p.max_hp:
                p.items["apple"] -= 1
                p.hp = min(p.max_hp, p.hp + 50)
                self.sound.play("pickup")
                self.fx.spawn_floating_text(p.col, p.row, 0.5, "+50 HP", C64_GREEN)

    # -------------------------------------------------------------- autopilot
    def _autopilot_goal(self, sc):
        """Pick the next objective: enemy > item > plate > open-able gate > exit."""
        p = self.player
        if sc.enemies and self.ap_skip_enemies <= 0:
            en = min(sc.enemies, key=lambda e: math.hypot(e.col - p.col, e.row - p.row))
            return "enemy", (int(en.col), int(en.row)), en
        for it in sc.items:
            if not it.collected:
                return "item", (int(it.col), int(it.row)), it
        for c, r, flag in sc.plates:
            if flag not in self.flags:
                return "plate", (c, r), None
        for gate in sc.gates:
            if not gate.open and self._gate_ready(gate):
                best = None
                for gc, gr in gate.cells:
                    for nc, nr in ((gc, gr - 1), (gc, gr + 1), (gc - 1, gr), (gc + 1, gr)):
                        if (nc, nr) in gate.cells or not self._cell_passable(nc, nr):
                            continue
                        d = math.hypot(nc - p.col, nr - p.row)
                        if best is None or d < best[0]:
                            best = (d, (nc, nr))
                if best:
                    return "gate", best[1], gate
        d = self._route_exit(sc)
        if d is not None:
            cells = {"N": (5, 0), "S": (5, GRID_ROWS - 1), "W": (0, 5), "E": (GRID_COLS - 1, 5)}
            return "exit", cells[d], d
        return None, None, None

    def _gate_side(self, gate) -> str:
        c, r = gate.cells[0]
        return "S" if r == GRID_ROWS - 2 else ("E" if c == GRID_COLS - 2 else "?")

    def _route_exit(self, sc):
        """BFS over the screen graph toward the nearest screen with unfinished business
        (uncollected items or unset plates), else toward the boss chamber. Only gates
        that are open or currently satisfiable are treated as passable."""
        def has_work(s):
            return any(not i.collected for i in s.items) or any(f not in self.flags for _, _, f in s.plates)

        targets = {k for k, s in self.world.items() if has_work(s) and k != self.screen_key}
        if not targets:
            targets = {self.act.boss_key}
        frontier = [(self.screen_key, None)]
        came = {self.screen_key: None}
        while frontier:
            nxt = []
            for key, first in frontier:
                if key in targets and first is not None:
                    return first
                node = self.world[key]
                for d, tgt in node.exits.items():
                    if tgt in came:
                        continue
                    side_gates = [g for g in node.gates if not g.open and self._gate_side(g) == d]
                    if any(not self._gate_ready(g) for g in side_gates):
                        continue
                    came[tgt] = key
                    nxt.append((tgt, first if first is not None else d))
            frontier = nxt
        # No route: fall back to any exit
        return next(iter(sc.exits), None)

    def _pick_weapon(self, dist: float):
        p = self.player
        best_name, best_dps = None, -1.0
        for name in p.weapons_owned:
            st = WEAPONS[name]
            if st["range"] >= dist * 0.95:
                dps = st["damage"] / st["cooldown"]
                if dps > best_dps:
                    best_name, best_dps = name, dps
        if best_name is None:  # nothing reaches: take the longest reach
            best_name = max(p.weapons_owned, key=lambda n: WEAPONS[n]["range"])
        p.set_weapon(best_name)

    def autopilot(self, dt: float, sc):
        """Grid A* auto-play. Returns a (vx, vy) grid-space move vector."""
        p = self.player
        self.ap_cool -= dt
        self.ap_skip_enemies = max(0.0, self.ap_skip_enemies - dt)

        # Survival: eat when hurt, otherwise keep the best item selected.
        if p.hp < 55 and p.items.get("apple", 0) > 0:
            p.active_item = "apple"
            self.use_active_item()

        kind, goal, obj = self._autopilot_goal(sc)
        if kind == "enemy":
            d = math.hypot(obj.col - p.col, obj.row - p.row)
            self._pick_weapon(d)
            if obj.ranged and 2.6 < d <= 6.0 and p.items.get("shuriken", 0) > 0 and self.ap_cool <= 0:
                p.active_item = "shuriken"
                dx, dy = obj.col - p.col, obj.row - p.row
                mag = math.hypot(dx, dy) or 1.0
                p.dir_vec = (dx / mag, dy / mag)
                p.facing = vec_to_iso_facing(dx, dy)
                self.use_active_item()
                self.ap_cool = 0.9
            if d <= WEAPONS[p.equipped_weapon]["range"] * 0.9:
                # in reach: face the enemy and swing
                dx, dy = obj.col - p.col, obj.row - p.row
                mag = math.hypot(dx, dy) or 1.0
                p.dir_vec = (dx / mag, dy / mag)
                p.facing = vec_to_iso_facing(dx, dy)
                self.perform_attack()
                if not obj.ranged:
                    return 0.0, 0.0
        elif kind is None:
            return 0.0, 0.0

        if kind == "exit":
            # Final approach: push outward through the gap
            outward = {"N": (0.0, -1.0), "S": (0.0, 1.0), "W": (-1.0, 0.0), "E": (1.0, 0.0)}[obj]

        cur = (int(p.col), int(p.row))
        need_plan = (
            self.ap_path is None or self.ap_goal != goal or self.ap_timer <= 0
            or not self.ap_path or (self.ap_path[0] != cur and not (len(self.ap_path) > 1 and self.ap_path[1] == cur))
        )
        if need_plan:
            self.ap_path = find_path(cur, goal, self._cell_passable, lambda c, r: 6.0 if sc.tiles[r][c] == "trap" else 0.0,
                                     (GRID_COLS, GRID_ROWS))
            self.ap_goal = goal
            self.ap_timer = 0.4
            if self.ap_path is None and kind == "enemy":
                self.ap_skip_enemies = 3.0  # unreachable: pursue something else for a while
                return 0.0, 0.0
            if self.ap_path is None:
                # no route (e.g. goal sealed): step straight toward it
                tx, ty = goal[0] + 0.5, goal[1] + 0.5
                return tx - p.col, ty - p.row
        if self.ap_path and self.ap_path[0] != cur and len(self.ap_path) > 1 and self.ap_path[1] == cur:
            self.ap_path.pop(0)

        if kind == "exit" and cur == goal:
            # Line up with the gap centre first, then push outward through it
            return goal[0] + 0.5 - p.col + outward[0], goal[1] + 0.5 - p.row + outward[1]
        if not self.ap_path or len(self.ap_path) < 2:
            # Arrived at the goal cell: close the last gap to the exact object position
            if kind in ("item", "enemy") and obj is not None:
                return obj.col - p.col, obj.row - p.row
            return 0.0, 0.0

        nxt = self.ap_path[1]
        tx, ty = nxt[0] + 0.5, nxt[1] + 0.5
        dist = math.hypot(tx - p.col, ty - p.row)
        # Timed jumps: over traps, and onto stepping stones from the approach
        tile = sc.tiles[nxt[1]][nxt[0]]
        if tile in ("trap", "stepping") and dist < 0.7 and p.z <= 0.01:
            p.jump()
        return tx - p.col, ty - p.row

    # ------------------------------------------------------------------ update
    def update_play(self, dt: float):
        if self.fx.hitstop_timer > 0:
            self.fx.hitstop_timer = max(0.0, self.fx.hitstop_timer - dt)
            self.fx.update(dt)
            return

        keys = pygame.key.get_pressed()
        vx, vy = 0.0, 0.0
        sc = self.current_screen()
        p = self.player
        if self.auto_play:
            vx, vy = self.autopilot(dt, sc)
        elif self.control_mode == "WASD":
            sx = (1 if keys[pygame.K_d] or keys[pygame.K_RIGHT] else 0) - (1 if keys[pygame.K_a] or keys[pygame.K_LEFT] else 0)
            sy = (1 if keys[pygame.K_s] or keys[pygame.K_DOWN] else 0) - (1 if keys[pygame.K_w] or keys[pygame.K_UP] else 0)
            vx = sx * 0.5 + sy * 0.5
            vy = sy * 0.5 - sx * 0.5
        else:
            if keys[pygame.K_w] or keys[pygame.K_UP]:
                vy -= 1.0
            if keys[pygame.K_s] or keys[pygame.K_DOWN]:
                vy += 1.0
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                vx -= 1.0
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                vx += 1.0

        mag = math.hypot(vx, vy)
        moving = mag > 0.01
        if moving:
            vx /= mag
            vy /= mag
            p.dir_vec = (vx, vy)
            p.facing = vec_to_iso_facing(vx, vy)
            spd = 4.2 * dt
            nc = p.col + vx * spd
            nr = p.row + vy * spd
            if self.is_walkable(nc, p.row, p.z > 0.15):
                p.col = nc
            if self.is_walkable(p.col, nr, p.z > 0.15):
                p.row = nr
            if p.step_timer >= 0.24 and p.z <= 0.01:
                p.step_timer = 0.0
                self.sound.play("step")

        p.update_physics(dt, moving)

        # Auto-play stuck breaker: if we have not moved for a while, hop and re-plan.
        if self.auto_play:
            if math.hypot(p.col - self.ap_stuck_pos[0], p.row - self.ap_stuck_pos[1]) < 0.05:
                self.ap_stuck_t += dt
                if self.ap_stuck_t > 1.6:
                    self.ap_stuck_t = 0.0
                    self.ap_path = None
                    p.jump()
            else:
                self.ap_stuck_t = 0.0
                self.ap_stuck_pos = (p.col, p.row)

        sc = self.current_screen()
        # Shrine gate (Act I): unlock with a key or high honor
        if sc.shrine_locked and (p.items.get("key", 0) > 0 or p.honor >= 70):
            if math.hypot(p.col - 5.5, p.row - 10.0) < 2.2:
                sc.shrine_locked = False
                if p.items.get("key", 0) > 0 and p.honor < 70:
                    p.items["key"] -= 1
                self.sound.play("pickup")
                self.fx.spawn_floating_text(5.5, 10.0, 0.8, "SHRINE UNLOCKED!", GOLD)

        self._update_gates_and_plates(sc)

        # Tile hazards (water / trap)
        ci, ri = max(0, min(GRID_COLS - 1, int(p.col))), max(0, min(GRID_ROWS - 1, int(p.row)))
        tile = sc.tiles[ri][ci]
        if tile == "water" and p.z <= 0.05:
            p.hp -= 20
            sx_safe, sy_safe, key_safe = self.last_safe
            if key_safe != self.screen_key:
                self.screen_key = key_safe
                sc = self.current_screen()
            p.col, p.row = sx_safe, sy_safe
            self.sound.play("splash")
            self.fx.spawn_burst(p.col, p.row, 0.1, C64_CYAN, count=14)
        elif tile == "trap" and p.z <= 0.05 and p.invuln_timer <= 0:
            p.hp -= 12
            p.invuln_timer = 0.6
            self.sound.play("clang")
            self.fx.trigger_shake(4.0, 0.12)
            self.fx.spawn_floating_text(p.col, p.row, 0.4, "-12 TRAP", C64_RED)

        if tile not in ("water", "trap") and p.z <= 0.01:
            self.last_safe = (p.col, p.row, self.screen_key)

        # Item pickups
        for it in sc.items:
            if it.collected or math.hypot(p.col - it.col, p.row - it.row) >= 0.85:
                continue
            it.collected = True
            self.sound.play("pickup")
            p.score += 50
            if it.kind in WEAPONS:
                if it.kind not in p.weapons_owned:
                    p.weapons_owned.append(it.kind)
                p.equipped_weapon = it.kind
                self.fx.spawn_floating_text(it.col, it.row, 0.5, f"Got {WEAPONS[it.kind]['name']}!", GOLD)
            elif it.kind == "seal":
                self.fx.spawn_floating_text(it.col, it.row, 0.8, "NINJA SEAL RECLAIMED", GOLD)
                self._advance_act()
                return
            else:
                p.items[it.kind] = p.items.get(it.kind, 0) + (3 if it.kind == "shuriken" else 1)
                self.fx.spawn_floating_text(it.col, it.row, 0.5, f"+{it.kind.replace('_', ' ').title()}", GOLD)

        # Player shurikens
        for sh in list(self.shurikens):
            if not sh.update(dt):
                self.shurikens.remove(sh)
                continue
            for en in list(sc.enemies):
                if math.hypot(en.col - sh.col, en.row - sh.row) < 0.7:
                    if en.try_parry():
                        self.fx.spawn_floating_text(en.col, en.row, 0.5, "DEFLECTED", C64_YELLOW)
                    else:
                        en.hp -= sh.damage
                        en.hit_flash = 0.12
                        self.sound.play("clang")
                        self.fx.spawn_burst(en.col, en.row, 0.4, C64_CYAN, count=8)
                        if en.hp <= 0:
                            self._enemy_down(sc, en)
                    if sh in self.shurikens:
                        self.shurikens.remove(sh)
                    break

        # Enemies: AI update, events, summons, projectiles
        for en in list(sc.enemies):
            dmg = en.update(dt, p, lambda c, r: self.is_walkable(c, r, False))
            for ev in en.events:
                if ev == "parry":
                    self.fx.spawn_floating_text(p.col, p.row, 0.5, "BLOCKED!", C64_WHITE)
                elif ev == "summon":
                    self.fx.trigger_shake(7.0, 0.35)
                    self.fx.spawn_floating_text(en.col, en.row, 0.9, "SHADOWS RISE!", C64_RED)
                    self.set_hint(f"{en.name} summons shadow ninjas!", 2.5)
                elif ev == "enrage":
                    self.fx.trigger_shake(9.0, 0.5)
                    self.fx.spawn_floating_text(en.col, en.row, 0.9, "ENRAGED!", C64_RED)
                    self.set_hint(f"{en.name} is enraged - fire rings incoming!", 3.0)
            en.events.clear()
            for kind, c, r in en.pending_spawns:
                if self.is_walkable(c, r, False):
                    sc.enemies.append(Enemy(kind, c, r))
            en.pending_spawns.clear()
            self.bolts.extend(en.pending_bolts)
            en.pending_bolts.clear()
            if dmg > 0:
                p.hp -= dmg
                p.invuln_timer = 0.55
                self.sound.play("clang")
                self.fx.trigger_shake(5.0, 0.15)
                self.fx.spawn_floating_text(p.col, p.row, 0.5, f"-{dmg}", C64_RED)

        # Enemy bolts (arrows / fire rings)
        for b in list(self.bolts):
            if not b.update(dt):
                self.bolts.remove(b)
                continue
            if not self.is_walkable(b.col, b.row, True):
                self.bolts.remove(b)
                continue
            if math.hypot(b.col - p.col, b.row - p.row) < 0.45 and p.z < 0.45 and p.invuln_timer <= 0:
                p.hp -= b.damage
                p.invuln_timer = 0.4
                self.sound.play("clang")
                self.fx.trigger_shake(3.0, 0.1)
                self.fx.spawn_floating_text(p.col, p.row, 0.5, f"-{b.damage}", C64_RED)
                self.bolts.remove(b)

        if p.hp <= 0:
            p.hp = 0
            self.state = "REVIVE"
            return

        # Screen edge transitions
        if p.col >= GRID_COLS - 0.45 and "E" in sc.exits:
            self._change_screen(sc.exits["E"], "E")
        elif p.col <= 0.45 and "W" in sc.exits:
            self._change_screen(sc.exits["W"], "W")
        elif p.row >= GRID_ROWS - 0.45 and "S" in sc.exits:
            self._change_screen(sc.exits["S"], "S")
        elif p.row <= 0.45 and "N" in sc.exits:
            self._change_screen(sc.exits["N"], "N")

        self.fx.update(dt)
        self._ambient(sc, dt)

    def _change_screen(self, key, direction: str):
        p = self.player
        self.screen_key = key
        self.visited.add(key)
        if direction == "E":
            p.col = 0.8
        elif direction == "W":
            p.col = GRID_COLS - 0.8
        elif direction == "S":
            p.row = 0.8
        else:
            p.row = GRID_ROWS - 0.8
        self.shurikens.clear()
        self.bolts.clear()
        self.ap_path = None

    def _ambient(self, sc, dt: float):
        """Drifting cherry petals near sakura trees; fire flicker is in draw."""
        for ptype, pc, pr in sc.props:
            if ptype == "cherry" and random.random() < dt * 1.2:
                sx, sy = grid_to_screen(pc + 0.5, pr + 0.5, 1.6)
                self.fx.spawn_petal(sx + random.uniform(-30, 30), sy + random.uniform(-10, 10))

    # ------------------------------------------------------------------ draw
    def _prop_surf(self, ptype: str):
        surf = self.sprites.props[ptype]
        if isinstance(surf, list):
            return surf[int(self.time * 8.0) % len(surf)]
        return surf

    def draw_play(self):
        self.screen.fill((14, 16, 24))
        sc = self.current_screen()
        ox, oy = self.fx.get_shake_offset()

        # 1. Floor tiles
        water_frame = int(self.time * 4) % 4
        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                frames = self.sprites.tiles[sc.tiles[r][c]]
                surf = frames[water_frame % len(frames)]
                sx, sy = grid_to_screen(c, r)
                self.screen.blit(surf, (int(sx - TILE_W // 2 - 1 + ox), int(sy - 1 + oy)))

        # 2. Pressure plates (flat, drawn with the floor) and exit markers
        for ptype, pc, pr in sc.props:
            if ptype == "plate":
                sx, sy = grid_to_screen(pc + 0.5, pr + 0.5)
                self.screen.blit(self.sprites.props["plate"], (int(sx - TILE_W // 2 + ox), int(sy - 18 + oy)))
        exit_coords = {"E": (GRID_COLS - 0.5, 6.0), "W": (0.5, 6.0), "S": (6.0, GRID_ROWS - 0.5), "N": (6.0, 0.5)}
        pulse = 0.6 + 0.4 * math.sin(self.time * 5.0)
        for direction in sc.exits:
            ec, er = exit_coords[direction]
            ex, ey = grid_to_screen(ec, er)
            pygame.draw.circle(self.screen, GOLD, (int(ex + ox), int(ey + 12 + oy)), int(10 * pulse) + 6, 2)

        # 3. Depth-sorted drawables
        drawables = []
        for ptype, pc, pr in sc.props:
            if ptype == "plate" or (ptype == "shrine_gate" and not sc.shrine_locked):
                continue
            psurf = self._prop_surf(ptype)
            sx, sy = grid_to_screen(pc + 0.5, pr + 0.5)
            d = iso_depth(pc + 0.5, pr + 0.5, 0.0)
            drawables.append((d, psurf, int(sx - psurf.get_width() // 2 + ox), int(sy - psurf.get_height() + 18 + oy)))

        for it in sc.items:
            if not it.collected:
                isurf = self.sprites.items[it.kind]
                bob = math.sin(self.time * 5.0 + it.col) * 3.0
                sx, sy = grid_to_screen(it.col, it.row)
                d = iso_depth(it.col, it.row, 0.05)
                drawables.append((d, isurf, int(sx - 12 + ox), int(sy - 18 + bob + oy)))

        for en in sc.enemies:
            if en.action() == "attack":
                frame = 0 if en.windup > 0 else 1
            else:
                frame = en.frame
            esurf = self.sprites.figure(en.kind, en.facing, en.action(), frame)
            sx, sy = grid_to_screen(en.col, en.row, en.z)
            d = iso_depth(en.col, en.row, 0.1)
            drawables.append((d, esurf, int(sx - esurf.get_width() // 2 + ox), int(sy - esurf.get_height() + 10 + oy)))

        p = self.player
        if p.z > 0.02:
            pact, pframe = "jump", 0
        elif p.attack_timer > 0:
            pact, pframe = "attack", p.attack_phase()
        else:
            pact, pframe = "walk", p.frame
        psurf = self.sprites.figure("player", p.facing, pact, pframe)
        sx, sy = grid_to_screen(p.col, p.row, p.z)
        d = iso_depth(p.col, p.row, 0.12)
        drawables.append((d, psurf, int(sx - psurf.get_width() // 2 + ox), int(sy - psurf.get_height() + 10 + oy)))

        for sh in self.shurikens:
            sx, sy = grid_to_screen(sh.col, sh.row, 0.4)
            drawables.append((iso_depth(sh.col, sh.row, 0.15), self.sprites.items["shuriken"], int(sx - 12 + ox), int(sy - 12 + oy)))

        drawables.sort(key=lambda x: x[0])
        for _, surf, x, y in drawables:
            self.screen.blit(surf, (x, y))

        # Enemy bolts: arrows as oriented shafts, fire rings as glowing orbs
        for b in self.bolts:
            bx, by = grid_to_screen(b.col, b.row, 0.6)
            if b.kind == "fire":
                pygame.draw.circle(self.screen, (255, 130, 40), (int(bx + ox), int(by + oy)), 5)
                pygame.draw.circle(self.screen, (255, 230, 120), (int(bx + ox), int(by + oy)), 2)
            else:
                tx, ty = grid_to_screen(b.col + b.vc * 0.05, b.row + b.vr * 0.05, 0.6)
                ang = math.atan2(ty - by, tx - bx)
                ex, ey = bx + math.cos(ang) * 10, by + math.sin(ang) * 10
                pygame.draw.line(self.screen, (232, 226, 200), (int(bx - math.cos(ang) * 6 + ox), int(by - math.sin(ang) * 6 + oy)),
                                 (int(ex + ox), int(ey + oy)), 2)

        # 4. Dynamic flickering torchlight glow
        for lc, lr in sc.lights:
            sx, sy = grid_to_screen(lc + 0.5, lr + 0.5)
            flicker = 1.0 + math.sin(self.time * 9.0 + lc) * 0.06
            gw = int(self.sprites.glow_surf.get_width() * flicker)
            glow = pygame.transform.scale(self.sprites.glow_surf, (gw, gw))
            self.screen.blit(glow, (int(sx - gw // 2 + ox), int(sy - gw // 2 - 18 + oy)))

        # 5. Particles & floating text
        self.fx.draw(self.screen, self.font_sm, ox, oy)

        # 6. HUD, minimap, legend, hints
        mode = self.control_mode + (" + A*AUTO" if self.auto_play else "")
        draw_hud(self.screen, self.player, sc, self.sprites, self.font_sm, self.font_md, mode)
        draw_minimap(self.screen, self.world, self.screen_key, self.font_sm,
                     boss_key=self.act.boss_key, title=f"ACT {self.act_no} MAP", visited=self.visited)
        draw_controls_corner(self.screen, self.font_sm)
        self._draw_objective(sc)

    def _draw_objective(self, sc):
        gate_hint = self._nearest_gate_hint(sc)
        text = gate_hint or self.hint
        if text:
            col = GOLD if gate_hint else C64_WHITE
            surf = self.font_sm.render(text, True, col)
            box = pygame.Surface((surf.get_width() + 24, 26), pygame.SRCALPHA)
            box.fill((14, 16, 24, 200))
            self.screen.blit(box, (SCREEN_WIDTH // 2 - box.get_width() // 2, 10))
            self.screen.blit(surf, (SCREEN_WIDTH // 2 - surf.get_width() // 2, 14))

    def run(self):
        while True:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.time += dt
            if self.hint_timer > 0:
                self.hint_timer -= dt
                if self.hint_timer <= 0:
                    self.hint = ""
            self.handle_events()

            if self.state == "TITLE":
                draw_title_screen(self.screen, self.time, self.font_lg, self.font_md, self.font_sm)
            elif self.state == "STORY":
                draw_story_crawl(self.screen, self.time, self.font_md, self.font_sm, self.act.crawl)
            elif self.state == "ACT_CARD":
                draw_act_card(self.screen, self.act_no, self.next_act_no, self.font_lg, self.font_md, self.font_sm)
            elif self.state == "PLAY":
                self.update_play(dt)
                self.draw_play()
            elif self.state == "PAUSE":
                self.draw_play()
                draw_pause_menu(self.screen, self.control_mode, self.sound.muted, self.font_lg, self.font_md, self.font_sm,
                                act_label=f"Act {self.act_no}")
            elif self.state == "REVIVE":
                self.draw_play()
                draw_revive_screen(self.screen, self.player, self.font_lg, self.font_md, self.font_sm)
            elif self.state in ("VICTORY", "GAMEOVER"):
                draw_end_screen(self.screen, self.state == "VICTORY", self.player, self.font_lg, self.font_md, self.font_sm)

            pygame.display.flip()


if __name__ == "__main__":
    Game().run()

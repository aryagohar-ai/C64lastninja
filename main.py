"""The Last Ninja: Lin-Fen — Main Game Entrypoint (four-Act campaign)."""

import math
import random
import sys

import pygame

from src.engine.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, VIEW_HEIGHT, FPS, GRID_COLS, GRID_ROWS,
    TILE_W, WEAPONS, DIFFICULTY, C64_WHITE, C64_RED, C64_CYAN, C64_GREEN, GOLD, C64_YELLOW,
)
from src.engine.iso import grid_to_screen, iso_depth
from src.engine.sprites import SpriteBank
from src.engine.particles import EffectsManager
from src.engine.pathfinding import find_path
from src.engine.backdrop import make_backdrop
from src.audio.sound import SoundEngine
from src.entities.actors import Player, Shuriken, Enemy, EnemyBolt, Ally, vec_to_iso_facing
from src.world.levels import build_act, WorldItem
from src.ui.screens import (
    draw_hud, draw_title_screen, draw_story_crawl, draw_act_card, draw_pause_menu, draw_end_screen,
    draw_controls_corner, draw_minimap, draw_revive_screen, draw_dialog,
)

# Props that physically block movement (decor such as fire/plates does not).
BLOCKING_PROPS = {
    "wall", "castle_wall", "house", "palace", "shrine_gate", "torii", "pine",
    "cherry", "bamboo", "ishidoro", "gate_wood", "gate_stone",
}
# Tiles that drop the player (respawn at the last safe cell).
HAZARD_TILES = ("water", "gorge")
# Ambient darkness per Act (overlay alpha), on top of per-screen cave darkness.
ACT_DARKNESS = {1: 0, 2: 0, 3: 40, 4: 70}
ACT_WEATHER = {3: "rain", 4: "fog"}
MAX_ALLIES = 3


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
        self.difficulty = "ronin"
        self.time = 0.0
        self.act_no = 1
        self.next_act_no = 2
        self.bolts: list[EnemyBolt] = []
        self.allies: list[Ally] = []
        self.corpses: list[dict] = []
        self.dialog: dict | None = None
        self.spare_prompt = False
        self.spare_decided = False
        self.ending: tuple[str, list[str]] | None = None
        self.hint = ""
        self.hint_timer = 0.0
        self.last_safe = (2.5, 6.0, (0, 0))
        self.fog_band = self._make_fog_band()
        self.rain = [(random.uniform(0, SCREEN_WIDTH), random.uniform(0, VIEW_HEIGHT)) for _ in range(90)]
        self.apply_difficulty()
        self.reset_game()

    # ------------------------------------------------------------ difficulty
    def apply_difficulty(self):
        d = DIFFICULTY[self.difficulty]
        Enemy.PARRY_WINDOW = d["parry_window"]
        Enemy.WINDUP_MULT = d["windup_mult"]

    def set_difficulty(self, key: str):
        self.difficulty = key
        self.apply_difficulty()
        if self.state == "TITLE":
            self.reset_game()  # rebuild enemies with the new windup timing

    def damage_multiplier(self) -> float:
        return DIFFICULTY[self.difficulty]["dmg_mult"]

    # ----------------------------------------------------------- campaign flow
    def reset_game(self):
        """Start the whole campaign from Act I with a fresh hero."""
        self.player = Player(2.5, 6.0)
        self.allies = []
        self.spare_decided = False
        self.ending = None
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
        self.corpses = []
        self.dialog = None
        self.spare_prompt = False
        self.flags: set[str] = set()
        self.visited = {self.screen_key}
        self.fx = EffectsManager()
        self.backdrop = make_backdrop(number, SCREEN_WIDTH, SCREEN_HEIGHT)
        self.ap_path = None
        self.ap_goal = None
        self.ap_timer = 0.0
        self.ap_cool = 0.0
        self.ap_stuck_t = 0.0
        self.ap_stuck_pos = (self.player.col, self.player.row)
        self.ap_skip_enemies = 0.0
        self.ap_bad: set = set()  # (screen, cell) objectives the autopilot cannot reach
        self.last_safe = (self.player.col, self.player.row, self.screen_key)
        self._place_allies()
        self.set_hint(self.act.title, 3.0)

    def _place_allies(self):
        for i, a in enumerate(self.allies):
            a.col = self.player.col - 0.8 - 0.6 * i
            a.row = self.player.row + 0.6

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
            if sc.tiles[ri][ci] in HAZARD_TILES and not airborne:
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
        if "seal_dropped" in self.flags:
            return  # only one seal per Act
        self.flags.add("seal_dropped")
        sc.items.append(WorldItem("seal", en.col, en.row))
        self.fx.trigger_shake(8.0, 0.45)
        self.fx.spawn_floating_text(en.col, en.row, 0.8, "THE NINJA SEAL!", GOLD)
        self.set_hint("The boss has fallen - take the Ninja Seal!", 3.0)

    def _enemy_down(self, sc, en):
        if en in sc.enemies:
            sc.enemies.remove(en)
        self.corpses.append({"kind": en.kind, "facing": en.facing, "col": en.col, "row": en.row, "t": 0.0})
        self.player.score += en.score_value
        if en.is_boss:
            self._spawn_seal_for_boss(sc, en)

    def _advance_act(self):
        """Collecting the Ninja Seal ends an Act. After the last Act, the ending is decided."""
        if self.act.final:
            self.ending = self._choose_ending()
            self.state = "VICTORY"
            return
        self.next_act_no = self.act_no + 1
        self.state = "ACT_CARD"

    def _choose_ending(self) -> tuple[str, list[str]]:
        honour = self.player.honor
        if "spared" in self.flags and honour >= 50:
            return ("THE BINDING IS BROKEN", [
                "Kunitoki laid down his blade on the shrine steps.",
                "The Koga Scrolls burned, and the bound dead of Lin-Fen",
                "rose one last time and went to rest. Mizuki went with them.",
                "Armakuni walked down the mountain carrying no sword.",
            ])
        return ("THE KEEPER OF THE DEAD", [
            "Kunitoki died on his throne with the binding intact.",
            "The spirits of Lin-Fen remain bound, and they answer now",
            "to Armakuni. He is the last of the clan, and its keeper.",
            "Vengeance is complete. Whether it was worth the cost is his to carry.",
        ])

    # --------------------------------------------------------------- dialogue
    def _open_dialog(self, npc):
        self.dialog = {"npc": npc, "idx": 0}
        npc.talked = True

    def _interact(self, npc, auto: bool = False):
        """Talk to an NPC: prisoners join as allies, Kikuno offers her plans."""
        if npc.kind == "prisoner":
            if npc.freed or len(self.allies) >= MAX_ALLIES:
                self.set_hint("Nothing more to be done here.", 1.5)
                return
            npc.freed = True
            self.allies.append(Ally(npc.name, npc.col, npc.row))
            self.sound.play("pickup")
            self.fx.spawn_floating_text(npc.col, npc.row, 0.6, "FREED!", GOLD)
            self.set_hint(f"A prisoner of Lin-Fen joins you ({len(self.allies)}/{MAX_ALLIES}).", 2.5)
            return
        if npc.talked and npc.choice is None:
            self.set_hint(f"{npc.name} has nothing more to say.", 1.5)
            return
        if auto and npc.choice:
            self._answer_choice(npc, True)
            npc.talked = True
            return
        self._open_dialog(npc)

    def _answer_choice(self, npc, yes: bool):
        prompt, flag_yes, honor_yes, flag_no, honor_no = npc.choice
        if yes:
            self.flags.add(flag_yes)
            self.player.adjust_honor(honor_yes)
        else:
            self.flags.add(flag_no)
            self.player.adjust_honor(honor_no)
        npc.choice = None
        self.set_hint(f"{npc.name}: {'the plans are yours' if yes else 'then go your own way'}", 3.0)

    def _nearest_npc(self, sc, reach: float = 1.6):
        p = self.player
        best = None
        for npc in sc.npcs:
            if npc.kind == "prisoner" and npc.freed:
                continue
            d = math.hypot(npc.col - p.col, npc.row - p.row)
            if d <= reach and (best is None or d < best[0]):
                best = (d, npc)
        return best[1] if best else None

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
                    keymap = {pygame.K_1: "novice", pygame.K_2: "ronin", pygame.K_3: "shinobi", pygame.K_4: "shogun"}
                    if ev.key in keymap:
                        self.set_difficulty(keymap[ev.key])
                    elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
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
                        self.player.stamina = self.player.max_stamina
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
                    if self.dialog is not None:
                        self._handle_dialog_key(ev.key)
                        continue
                    if ev.key == pygame.K_ESCAPE:
                        self.state = "PAUSE"
                    elif ev.key == pygame.K_SPACE:
                        self._jump()
                    elif ev.key in (pygame.K_1, pygame.K_TAB):
                        self.player.cycle_weapon()
                    elif ev.key in (pygame.K_2, pygame.K_q):
                        self.player.cycle_item()
                    elif ev.key in (pygame.K_j, pygame.K_RETURN):
                        self.perform_attack()
                    elif ev.key == pygame.K_k:
                        self.use_active_item()
                    elif ev.key == pygame.K_e:
                        npc = self._nearest_npc(self.current_screen())
                        if npc:
                            self._interact(npc)
                    elif ev.key == pygame.K_s and self.spare_prompt:
                        self._spare_kunitoki()
                    elif ev.key == pygame.K_f and self.spare_prompt:
                        self.spare_prompt = False
                        self.spare_decided = True
                        self.set_hint("No mercy. Kunitoki will fall by your blade.", 3.0)
                    elif ev.key == pygame.K_p:
                        if not DIFFICULTY[self.difficulty]["autoplay"]:
                            self.set_hint("Auto-play is disabled on Shinobi and Shogun.", 2.5)
                        else:
                            self.auto_play = not self.auto_play
                            self.ap_path = None
            if ev.type == pygame.MOUSEBUTTONDOWN and self.state == "PLAY" and self.dialog is None:
                if ev.button == 1:
                    self.perform_attack()
                elif ev.button == 3:
                    self.use_active_item()

    def _handle_dialog_key(self, key):
        d = self.dialog
        npc = d["npc"]
        last = d["idx"] >= len(npc.lines) - 1
        if npc.choice and last:
            if key == pygame.K_y:
                self._answer_choice(npc, True)
                self.dialog = None
            elif key == pygame.K_n:
                self._answer_choice(npc, False)
                self.dialog = None
        elif key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
            if last:
                self.dialog = None
            else:
                d["idx"] += 1

    def _jump(self):
        p = self.player
        if not p.can_act() or p.stamina < 12:
            return
        if p.z <= 0.01:
            p.stamina -= 12
        p.jump()

    def _spare_kunitoki(self):
        sc = self.current_screen()
        for en in sc.enemies:
            if en.kind == "kunitoki":
                en.yielded = True
                en.windup = 0.0
                en.attack_cd = 999.0
                self._spawn_seal_for_boss(sc, en)
        self.flags.add("spared")
        self.player.adjust_honor(15)
        self.spare_prompt = False
        self.spare_decided = True
        self.fx.spawn_floating_text(self.player.col, self.player.row, 0.8, "MERCY", GOLD)
        self.set_hint("You spare the Shogun. The binding weakens.", 3.5)

    # ----------------------------------------------------------------- combat
    def perform_attack(self):
        p = self.player
        if p.attack_timer > 0 or not p.can_act() or p.stamina < 8:
            return
        w = WEAPONS[p.equipped_weapon]
        p.stamina -= 8
        p.attack_timer = w["cooldown"]
        p.attack_total = w["cooldown"]
        self.sound.play("whoosh")

        ang = math.atan2(p.dir_vec[1], p.dir_vec[0])
        self.fx.spawn_slash(p.col + p.dir_vec[0] * 0.5, p.row + p.dir_vec[1] * 0.5, p.z, ang, w["color"])

        sc = self.current_screen()
        riposte = p.riposte > 0
        for en in list(sc.enemies):
            dist = math.hypot(en.col - p.col, en.row - p.row)
            if dist > w["range"]:
                continue
            if en.try_parry():
                self.sound.play("clang")
                self.fx.spawn_burst(en.col, en.row, 0.5, C64_WHITE, count=10, speed=110.0)
                self.fx.spawn_floating_text(en.col, en.row, 0.6, "PARRIED!", C64_YELLOW)
                self.fx.trigger_hitstop(0.06)
                if w["riposte"]:
                    p.riposte = 1.0  # a parry with the katana opens a riposte
                continue
            dmg = w["damage"] * (2 if riposte else 1)
            if riposte:
                self.fx.spawn_floating_text(en.col, en.row, 0.5, "RIPOSTE!", GOLD)
                p.riposte = 0.0
                riposte = False
            en.hp -= dmg
            en.hit_flash = 0.14
            self.sound.play("clang")
            self.fx.trigger_hitstop(0.04)
            self.fx.trigger_shake(4.0, 0.12)
            self.fx.spawn_burst(en.col, en.row, 0.4, C64_RED, count=12)
            self.fx.spawn_floating_text(en.col, en.row, 0.4, f"-{dmg}", C64_WHITE)
            if w["bleed"]:
                chance, dps, secs = w["bleed"]
                if en.apply_bleed(chance, dps, secs):
                    self.fx.spawn_floating_text(en.col, en.row, 0.7, "BLEEDING", C64_RED)
            if w["stagger"] and en.hp > 0:
                en.stagger = max(en.stagger, w["stagger"])
            if w["pull"] and en.hp > 0:
                dx, dy = p.col - en.col, p.row - en.row
                d = math.hypot(dx, dy) or 1.0
                step = min(w["pull"], max(0.0, d - 0.8))
                en.col += dx / d * step
                en.row += dy / d * step

            if not en.armed and w["lethal"]:
                p.adjust_honor(-8)
                self.fx.spawn_floating_text(p.col, p.row, 0.6, "-Honor", C64_RED)
            elif en.hp <= 0:
                p.adjust_honor(w["honor_bonus"])
                p.hp = min(p.max_hp, p.hp + 15)
                self.fx.spawn_floating_text(p.col, p.row, 0.6, f"+{w['honor_bonus']} Honor  +15 HP", GOLD)
                self._enemy_down(sc, en)

    def damage_player(self, dmg: int, src_col: float, src_row: float) -> int:
        """Apply enemy damage, reduced by a frontal block that costs stamina."""
        p = self.player
        dmg = int(round(dmg * self.damage_multiplier()))
        if p.blocking and p.stamina > 0:
            vx, vy = src_col - p.col, src_row - p.row
            fx, fy = p.dir_vec
            if vx * fx + vy * fy > 0:  # attack came from the front
                dmg = int(dmg * 0.2)
                p.stamina -= dmg * 3 + 4
                self.fx.spawn_floating_text(p.col, p.row, 0.4, "BLOCK", C64_WHITE)
                if p.stamina <= 0:
                    p.stamina = 0
                    p.stun = 1.2
                    p.blocking = False
                    self.set_hint("Guard broken!", 1.5)
        p.hp -= dmg
        p.invuln_timer = 0.55
        self.sound.play("clang")
        self.fx.trigger_shake(5.0, 0.15)
        self.fx.spawn_floating_text(p.col, p.row, 0.5, f"-{dmg}", C64_RED)
        return dmg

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
        """Pick the next objective: enemy > item > plate > gate > NPC > exit."""
        p = self.player
        if sc.enemies and self.ap_skip_enemies <= 0:
            en = min(sc.enemies, key=lambda e: math.hypot(e.col - p.col, e.row - p.row))
            return "enemy", (int(en.col), int(en.row)), en
        for it in sc.items:
            if not it.collected and (self.screen_key, (int(it.col), int(it.row))) not in self.ap_bad:
                return "item", (int(it.col), int(it.row)), it
        for c, r, flag in sc.plates:
            if flag not in self.flags and (self.screen_key, (c, r)) not in self.ap_bad:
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
        for npc in sc.npcs:
            if npc.kind == "prisoner" and not npc.freed and len(self.allies) < MAX_ALLIES:
                return "npc", (int(npc.col), int(npc.row)), npc
            if npc.kind != "prisoner" and not npc.talked:
                return "npc", (int(npc.col), int(npc.row)), npc
        d = self._route_exit(sc)
        if d is not None:
            cells = {"N": (5, 0), "S": (5, GRID_ROWS - 1), "W": (0, 5), "E": (GRID_COLS - 1, 5)}
            return "exit", cells[d], d
        return None, None, None

    def _gate_side(self, gate) -> str:
        c, r = gate.cells[0]
        return "S" if r == GRID_ROWS - 2 else ("E" if c == GRID_COLS - 2 else "?")

    def _route_exit(self, sc):
        """BFS over the screen graph toward the nearest screen with unfinished business.
        Only gates that are open or currently satisfiable are treated as passable."""
        def has_work(key, s):
            return (any(not i.collected and (key, (int(i.col), int(i.row))) not in self.ap_bad for i in s.items)
                    or any(f not in self.flags and (key, (c, r)) not in self.ap_bad for c, r, f in s.plates)
                    or any(n.kind == "prisoner" and not n.freed for n in s.npcs))

        targets = {k for k, s in self.world.items() if has_work(k, s) and k != self.screen_key}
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
        if best_name is None:
            best_name = max(p.weapons_owned, key=lambda n: WEAPONS[n]["range"])
        p.set_weapon(best_name)

    def autopilot(self, dt: float, sc):
        """Grid A* auto-play. Returns a (vx, vy) grid-space move vector."""
        p = self.player
        self.ap_cool -= dt
        self.ap_skip_enemies = max(0.0, self.ap_skip_enemies - dt)

        if p.hp < 55 and p.items.get("apple", 0) > 0:
            p.active_item = "apple"
            self.use_active_item()

        kind, goal, obj = self._autopilot_goal(sc)
        if kind == "npc":
            if math.hypot(obj.col - p.col, obj.row - p.row) <= 1.6:
                self._interact(obj, auto=True)
                self.ap_path = None
                return 0.0, 0.0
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
                self.ap_skip_enemies = 3.0
                return 0.0, 0.0
            if self.ap_path is None and kind in ("item", "plate", "gate"):
                self.ap_bad.add((self.screen_key, goal))  # unreachable: give up on it
                self.ap_path = None
                return 0.0, 0.0
        if self.ap_path and self.ap_path[0] != cur and len(self.ap_path) > 1 and self.ap_path[1] == cur:
            self.ap_path.pop(0)

        if kind == "exit" and cur == goal:
            return goal[0] + 0.5 - p.col + outward[0], goal[1] + 0.5 - p.row + outward[1]
        if not self.ap_path or len(self.ap_path) < 2:
            if kind in ("item", "enemy", "npc") and obj is not None:
                return obj.col - p.col, obj.row - p.row
            return 0.0, 0.0

        nxt = self.ap_path[1]
        tx, ty = nxt[0] + 0.5, nxt[1] + 0.5
        dist = math.hypot(tx - p.col, ty - p.row)
        tile = sc.tiles[nxt[1]][nxt[0]]
        if tile in ("trap", "stepping") and dist < 0.7 and p.z <= 0.01:
            self._jump()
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

        # Guard: hold L to block. Stamina drains while guarding and recovers otherwise.
        p.blocking = bool(keys[pygame.K_l]) and p.can_act() and p.stamina > 0 and not self.auto_play
        if p.blocking:
            p.stamina = max(0.0, p.stamina - 22.0 * dt)
            if p.stamina <= 0:
                p.blocking = False
                p.stun = 1.2
                self.set_hint("Guard broken!", 1.5)
        elif p.attack_timer <= 0:
            p.stamina = min(p.max_stamina, p.stamina + 16.0 * dt)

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
        if p.blocking or not p.can_act():
            vx, vy = vx * 0.3, vy * 0.3  # guarding or stunned: heavy footing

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

        if self.auto_play:
            if math.hypot(p.col - self.ap_stuck_pos[0], p.row - self.ap_stuck_pos[1]) < 0.05:
                self.ap_stuck_t += dt
                if self.ap_stuck_t > 1.6:
                    self.ap_stuck_t = 0.0
                    self.ap_path = None
                    self._jump()
            else:
                self.ap_stuck_t = 0.0
                self.ap_stuck_pos = (p.col, p.row)

        sc = self.current_screen()
        if sc.shrine_locked and (p.items.get("key", 0) > 0 or p.honor >= 70):
            if math.hypot(p.col - 5.5, p.row - 10.0) < 2.2:
                sc.shrine_locked = False
                if p.items.get("key", 0) > 0 and p.honor < 70:
                    p.items["key"] -= 1
                self.sound.play("pickup")
                self.fx.spawn_floating_text(5.5, 10.0, 0.8, "SHRINE UNLOCKED!", GOLD)

        self._update_gates_and_plates(sc)

        # Tile hazards (water / gorge fall / trap)
        ci, ri = max(0, min(GRID_COLS - 1, int(p.col))), max(0, min(GRID_ROWS - 1, int(p.row)))
        tile = sc.tiles[ri][ci]
        if tile in HAZARD_TILES and p.z <= 0.05:
            p.hp -= 20
            sx_safe, sy_safe, key_safe = self.last_safe
            if key_safe != self.screen_key:
                self.screen_key = key_safe
                sc = self.current_screen()
            p.col, p.row = sx_safe, sy_safe
            self.sound.play("splash")
            self.fx.spawn_burst(p.col, p.row, 0.1, C64_CYAN, count=14)
            self.set_hint("You fell. Back to the last firm ground.", 2.0)
        elif tile == "trap" and p.z <= 0.05 and p.invuln_timer <= 0:
            p.hp -= 12
            p.invuln_timer = 0.6
            self.sound.play("clang")
            self.fx.trigger_shake(4.0, 0.12)
            self.fx.spawn_floating_text(p.col, p.row, 0.4, "-12 TRAP", C64_RED)

        if tile not in HAZARD_TILES and tile != "trap" and p.z <= 0.01:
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

        # Enemies: AI, events, summons, projectiles, bleeding deaths
        for en in list(sc.enemies):
            dmg = en.update(dt, p, lambda c, r: self.is_walkable(c, r, False))
            if en.hp <= 0:
                self._enemy_down(sc, en)
                continue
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
                self.damage_player(dmg, en.col, en.row)

        # Kunitoki's mercy decision: offered once his strength is nearly spent
        if self.act_no == 3 and not self.spare_decided:
            for en in sc.enemies:
                if en.kind == "kunitoki" and not en.yielded and en.hp <= en.max_hp * 0.25:
                    self.spare_prompt = True

        # Allies fight beside the player
        for ally in self.allies:
            hits = ally.update(dt, p, sc.enemies, lambda c, r: self.is_walkable(c, r, False))
            for en, adm in hits:
                en.hp -= adm
                en.hit_flash = 0.1
                self.fx.spawn_burst(en.col, en.row, 0.4, C64_GREEN, count=6)
                if en.hp <= 0:
                    self._enemy_down(sc, en)

        # Enemy bolts (arrows / fire rings)
        for b in list(self.bolts):
            if not b.update(dt):
                self.bolts.remove(b)
                continue
            if not self.is_walkable(b.col, b.row, True):
                self.bolts.remove(b)
                continue
            if math.hypot(b.col - p.col, b.row - p.row) < 0.45 and p.z < 0.45 and p.invuln_timer <= 0:
                self.damage_player(b.damage, b.col, b.row)
                self.bolts.remove(b)

        for c in self.corpses:
            c["t"] += dt
        self.corpses = [c for c in self.corpses if c["t"] < 2.4]

        if p.hp <= 0:
            p.hp = 0
            self.state = "REVIVE"
            return

        # Exit trigger is wider than the 2-cell gap so a stunned hero still leaves.
        if p.col >= GRID_COLS - 0.6 and "E" in sc.exits:
            self._change_screen(sc.exits["E"], "E")
        elif p.col <= 0.6 and "W" in sc.exits:
            self._change_screen(sc.exits["W"], "W")
        elif p.row >= GRID_ROWS - 0.6 and "S" in sc.exits:
            self._change_screen(sc.exits["S"], "S")
        elif p.row <= 0.6 and "N" in sc.exits:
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
        self.corpses.clear()
        self.spare_prompt = False
        self.ap_path = None
        # Never arrive on a hazard: take the nearest safe, walkable cell instead.
        p.col, p.row = self._safe_entry(self.current_screen(), p.col, p.row)
        self.last_safe = (p.col, p.row, key)
        self._place_allies()

    def _safe_entry(self, sc, col: float, row: float):
        # Stay one tile in from every edge so the arrival is outside the exit trigger band.
        cands = sorted(((c + 0.5, r + 0.5) for c in range(1, GRID_COLS - 1) for r in range(1, GRID_ROWS - 1)),
                       key=lambda q: math.hypot(q[0] - col, q[1] - row))
        for c, r in cands:
            if sc.tiles[int(r)][int(c)] not in HAZARD_TILES and self.is_walkable(c, r):
                return c, r
        return col, row

    def _ambient(self, sc, dt: float):
        """Drifting cherry petals near sakura trees."""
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

    def _make_fog_band(self) -> pygame.Surface:
        band = pygame.Surface((SCREEN_WIDTH * 2, 260), pygame.SRCALPHA)
        rng = random.Random(4)
        for x in range(0, SCREEN_WIDTH * 2, 6):
            h = int(120 + 90 * math.sin(x / 140.0) + rng.randint(-20, 20))
            pygame.draw.rect(band, (170, 180, 196, 70), (x, 260 - h, 6, h))
        return band

    def _draw_backdrop(self):
        bw = self.backdrop.get_width()
        p = self.player
        off = int((bw - SCREEN_WIDTH) / 2 + (p.col - p.row) * -6)
        off = max(0, min(bw - SCREEN_WIDTH, off))
        self.screen.blit(self.backdrop, (-off, 0))

    def _draw_darkness(self, sc):
        alpha = max(sc.dark, ACT_DARKNESS.get(self.act_no, 0))
        if alpha <= 0:
            return
        overlay = pygame.Surface((SCREEN_WIDTH, VIEW_HEIGHT), pygame.SRCALPHA)
        overlay.fill((4, 6, 12, alpha))
        self.screen.blit(overlay, (0, 0))

    def _draw_weather(self):
        kind = ACT_WEATHER.get(self.act_no)
        if kind == "rain":
            for x, y in self.rain:
                yy = (y + self.time * 520.0) % VIEW_HEIGHT
                xx = (x - self.time * 60.0) % SCREEN_WIDTH
                pygame.draw.line(self.screen, (150, 170, 200), (int(xx), int(yy)), (int(xx) - 4, int(yy) + 10), 1)
        elif kind == "fog":
            off = int((self.time * 18.0) % SCREEN_WIDTH)
            self.screen.blit(self.fog_band, (-off, VIEW_HEIGHT - 260))

    def draw_play(self):
        sc = self.current_screen()
        self._draw_backdrop()
        ox, oy = self.fx.get_shake_offset()

        # 1. Floor tiles
        water_frame = int(self.time * 4) % 4
        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                frames = self.sprites.tiles[sc.tiles[r][c]]
                surf = frames[water_frame % len(frames)]
                sx, sy = grid_to_screen(c, r)
                self.screen.blit(surf, (int(sx - TILE_W // 2 - 1 + ox), int(sy - 1 + oy)))

        # 2. Pressure plates and exit markers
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

        for npc in sc.npcs:
            if npc.kind == "prisoner" and npc.freed:
                continue
            nsurf = self.sprites.figure("samurai" if npc.kind != "geisha" else "archer", "S", "walk", 0)
            sx, sy = grid_to_screen(npc.col, npc.row)
            d = iso_depth(npc.col, npc.row, 0.09)
            drawables.append((d, nsurf, int(sx - nsurf.get_width() // 2 + ox), int(sy - nsurf.get_height() + 10 + oy)))

        for en in sc.enemies:
            if en.action() == "attack":
                frame = 0 if en.windup > 0 else 1
            else:
                frame = en.frame
            esurf = self.sprites.figure(en.kind, en.facing, en.action(), frame)
            sx, sy = grid_to_screen(en.col, en.row, en.z)
            d = iso_depth(en.col, en.row, 0.1)
            drawables.append((d, esurf, int(sx - esurf.get_width() // 2 + ox), int(sy - esurf.get_height() + 10 + oy)))
            if en.in_parry_window():
                cue = self.font_md.render("!", True, C64_YELLOW)
                drawables.append((d + 0.01, cue, int(sx - cue.get_width() // 2 + ox), int(sy - esurf.get_height() - 8 + oy)))

        for ally in self.allies:
            asurf = self.sprites.figure(ally.kind, ally.facing, "walk", ally.frame)
            sx, sy = grid_to_screen(ally.col, ally.row)
            d = iso_depth(ally.col, ally.row, 0.095)
            drawables.append((d, asurf, int(sx - asurf.get_width() // 2 + ox), int(sy - asurf.get_height() + 10 + oy)))

        p = self.player
        if p.z > 0.02:
            pact, pframe = "jump", 0
        elif p.attack_timer > 0:
            pact, pframe = "attack", p.attack_phase()
        elif p.blocking or not p.can_act():
            pact, pframe = "crouch", 0
        else:
            pact, pframe = "walk", p.frame
        psurf = self.sprites.figure("player", p.facing, pact, pframe)
        sx, sy = grid_to_screen(p.col, p.row, p.z)
        d = iso_depth(p.col, p.row, 0.12)
        drawables.append((d, psurf, int(sx - psurf.get_width() // 2 + ox), int(sy - psurf.get_height() + 10 + oy)))

        for sh in self.shurikens:
            sx, sy = grid_to_screen(sh.col, sh.row, 0.4)
            drawables.append((iso_depth(sh.col, sh.row, 0.15), self.sprites.items["shuriken"], int(sx - 12 + ox), int(sy - 12 + oy)))

        # Corpses lie flat, drawn under the living
        for c in self.corpses:
            frames = self.sprites.figs[c["kind"]][c["facing"]]["death"]
            fi = min(len(frames) - 1, int(c["t"] / 0.25))
            csurf = frames[fi]
            sx, sy = grid_to_screen(c["col"], c["row"])
            self.screen.blit(csurf, (int(sx - csurf.get_width() // 2 + ox), int(sy - csurf.get_height() // 2 + 8 + oy)))

        drawables.sort(key=lambda x: x[0])
        for _, surf, x, y in drawables:
            self.screen.blit(surf, (x, y))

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

        # Darkness before the lights, so torches cut through it
        self._draw_darkness(sc)
        for lc, lr in sc.lights:
            sx, sy = grid_to_screen(lc + 0.5, lr + 0.5)
            flicker = 1.0 + math.sin(self.time * 9.0 + lc) * 0.06
            gw = int(self.sprites.glow_surf.get_width() * flicker)
            glow = pygame.transform.scale(self.sprites.glow_surf, (gw, gw))
            self.screen.blit(glow, (int(sx - gw // 2 + ox), int(sy - gw // 2 - 18 + oy)))

        self._draw_weather()
        self.fx.draw(self.screen, self.font_sm, ox, oy)

        mode = self.control_mode + (" + A*AUTO" if self.auto_play else "") + f"  [{DIFFICULTY[self.difficulty]['name']}]"
        draw_hud(self.screen, self.player, sc, self.sprites, self.font_sm, self.font_md, mode)
        self._draw_stamina()
        draw_minimap(self.screen, self.world, self.screen_key, self.font_sm,
                     boss_key=self.act.boss_key, title=f"ACT {self.act_no} MAP", visited=self.visited)
        draw_controls_corner(self.screen, self.font_sm)
        self._draw_objective(sc)
        if self.spare_prompt:
            msg = self.font_md.render("KUNITOKI FALTERS:  [S] Spare him   [F] Finish him", True, GOLD)
            box = pygame.Surface((msg.get_width() + 24, 34), pygame.SRCALPHA)
            box.fill((14, 16, 24, 220))
            self.screen.blit(box, (SCREEN_WIDTH // 2 - box.get_width() // 2, 48))
            self.screen.blit(msg, (SCREEN_WIDTH // 2 - msg.get_width() // 2, 53))

    def _draw_stamina(self):
        p = self.player
        y0 = VIEW_HEIGHT
        pygame.draw.rect(self.screen, (60, 60, 70), (24, y0 + 84, 180, 12))
        w = int(176 * p.stamina / p.max_stamina)
        col = C64_CYAN if p.stamina > 25 else C64_RED
        pygame.draw.rect(self.screen, col, (26, y0 + 86, w, 8))
        self.screen.blit(self.font_sm.render("STAMINA  [L] Guard", True, (176, 176, 188)), (24, y0 + 98))

    def _draw_objective(self, sc):
        gate_hint = self._nearest_gate_hint(sc)
        npc = self._nearest_npc(sc, 1.6)
        if self.dialog is None and npc is not None:
            text, col = f"[E] Talk to {npc.name}", C64_CYAN
        else:
            text = gate_hint or self.hint
            col = GOLD if gate_hint else C64_WHITE
        if text:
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
                draw_title_screen(self.screen, self.time, self.font_lg, self.font_md, self.font_sm,
                                  difficulty=self.difficulty, names={k: v["name"] for k, v in DIFFICULTY.items()})
            elif self.state == "STORY":
                draw_story_crawl(self.screen, self.time, self.font_md, self.font_sm, self.act.crawl)
            elif self.state == "ACT_CARD":
                draw_act_card(self.screen, self.act_no, self.next_act_no, self.font_lg, self.font_md, self.font_sm)
            elif self.state == "PLAY":
                if self.dialog is not None:
                    self.draw_play()
                    d = self.dialog
                    draw_dialog(self.screen, d["npc"].name, d["npc"].lines, d["idx"], self.font_md, self.font_sm,
                                d["npc"].choice[0] if d["npc"].choice else None)
                else:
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
                title, lines = self.ending if (self.state == "VICTORY" and self.ending) else (None, None)
                draw_end_screen(self.screen, self.state == "VICTORY", self.player, self.font_lg, self.font_md, self.font_sm,
                                ending_title=title, ending_lines=lines)

            pygame.display.flip()


if __name__ == "__main__":
    Game().run()
